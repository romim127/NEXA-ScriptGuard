"""Internal byte and encoding inspection. Raw text is never serialized here."""
from dataclasses import dataclass, field
import codecs
from functools import cached_property
from hashlib import sha256
from importlib.util import find_spec
from io import BytesIO
import re
from time import monotonic
import tokenize

from .ingestion import InputError, Source
from .limits import ScanLimits
from .source_coordinates import CoordinateIndex, SourcePosition
from .unicode_properties import UnicodeSummary, load_unicode_snapshot


_BOMS = (
    (codecs.BOM_UTF32_LE, "utf-32-le"), (codecs.BOM_UTF32_BE, "utf-32-be"),
    (codecs.BOM_UTF8, "utf-8"), (codecs.BOM_UTF16_LE, "utf-16-le"),
    (codecs.BOM_UTF16_BE, "utf-16-be"),
)
_DECLARED_CODECS = {"ascii", "utf-8", "iso8859-1", "cp1252"}
_PYTHON_COOKIE = re.compile(rb"^[ \t\f]*\#.*?coding[:=][ \t]*[-_.a-zA-Z0-9]+")


@dataclass(frozen=True)
class ByteInterval:
    start: int
    end: int  # Exclusive

    def __post_init__(self):
        if not 0 <= self.start <= self.end:
            raise ValueError("Invalid byte interval")


def covered_bytes(intervals: tuple[ByteInterval, ...], size: int) -> int | None:
    """Measure the union of intervals for one technique. Empty input is N/A."""
    total = right = 0
    if size < 0:
        raise ValueError("Negative object size")
    for interval in sorted(intervals, key=lambda span: span.start):
        if interval.end > size:
            raise ValueError("Interval exceeds source length")
        total += max(0, interval.end - max(interval.start, right))
        right = max(right, interval.end)
    return total if size else None


@dataclass(frozen=True)
class LanguageSupport:
    encoding: str  # Language encoding support, independent of successful decoding
    tokenization: str
    parsing: str


@dataclass(frozen=True)
class SourceInspection:
    sha256: str
    size: int
    encoding: str | None
    encoding_status: str
    bom: ByteInterval | None
    read: tuple[ByteInterval, ...]
    inspected: tuple[ByteInterval, ...]
    decoded: tuple[ByteInterval, ...]
    nul_byte_count: int | None
    error: ByteInterval | None = None
    reason: str | None = None
    _text: str | None = field(default=None, repr=False, compare=False)
    _language: str = field(default="", repr=False)
    _limits: ScanLimits = field(default_factory=ScanLimits, repr=False, compare=False)

    @property
    def representation_decoded(self) -> bool:
        return self._text is not None

    @property
    def tool_encoding_support(self) -> str:
        if self.encoding_status == "UNSUPPORTED":
            return "unsupported"
        if self.encoding is not None:
            return "supported"
        return "undetermined"

    @property
    def language_support(self) -> LanguageSupport:
        if self._language not in {".py", ".sh"}:
            return LanguageSupport("unknown", "unsupported", "unsupported")
        if self._text is None:
            return LanguageSupport("undetermined", "unavailable", "unavailable")
        if self._language == ".py" and self.encoding in _DECLARED_CODECS:
            return LanguageSupport("supported", "available", "available")
        if self._language == ".sh" and self.encoding in {"ascii", "utf-8"}:
            parser = "available" if find_spec("tree_sitter") and find_spec("tree_sitter_bash") else "unavailable"
            return LanguageSupport("locale-dependent", "parser-coupled", parser)
        encoding = "unsupported" if self._language == ".py" else "locale-dependent"
        return LanguageSupport(encoding, "unsupported", "unsupported")

    @cached_property
    def coordinates(self) -> CoordinateIndex:
        if self._text is None or self.encoding is None:
            raise ValueError("Source has no verified decoding")
        return CoordinateIndex(self._text, self.encoding, self.bom.end if self.bom else 0,
                               self.size, self._limits)

    def unicode_summary(self, timeout_seconds: float) -> UnicodeSummary | None:
        if self._text is None:
            return None
        deadline = monotonic() + timeout_seconds
        return load_unicode_snapshot().summarize(self._text, deadline)

    def position(self, index: int) -> SourcePosition:
        """Map a decoded character boundary to the original byte snapshot."""
        return self.coordinates.position(index)


def inspect_source(source: Source, limits: ScanLimits | None = None) -> SourceInspection:
    """Inspect a bounded snapshot, separately from language parsing or rule coverage."""
    limits = limits or ScanLimits()
    deadline = monotonic() + limits.timeout_seconds
    data = source.data
    size = len(data)
    if size > limits.max_input_bytes:
        raise InputError("Source snapshot exceeds the input byte limit")
    whole = (ByteInterval(0, size),) if size else ()
    identity = dict(sha256=sha256(data).hexdigest(), size=size, read=whole,
                    _language=source.path.suffix.lower(), _limits=limits)
    if size > limits.max_memory_bytes // 8:
        return SourceInspection(
            **identity, encoding=None, encoding_status="RESOURCE_LIMIT_REACHED",
            bom=None, inspected=(), decoded=(), nul_byte_count=None,
            reason="Estimated representation work exceeds the configured memory budget",
        )
    marker, encoding = next(
        ((prefix, codec) for prefix, codec in _BOMS if data.startswith(prefix)), (b"", None)
    )
    start = len(marker)
    bom = ByteInterval(0, start) if start else None
    metadata = dict(**identity, bom=bom, inspected=whole, nul_byte_count=data.count(b"\x00"))
    if monotonic() >= deadline:
        return SourceInspection(
            **metadata, encoding=None, encoding_status="RESOURCE_LIMIT_REACHED", decoded=(),
            reason="Time budget reached before decoding",
        )
    status = "DETECTED" if bom else "INFERRED"
    if source.path.suffix.lower() == ".py" and encoding in {None, "utf-8"}:
        try:
            declared, consumed = tokenize.detect_encoding(BytesIO(data).readline)
            declared = codecs.lookup(declared).name
        except SyntaxError:
            # A malformed first line can make tokenize fail before a declaration
            # is found. Keep the failure distinct from a successful byte decoding.
            return SourceInspection(
                **metadata, encoding=encoding, encoding_status="INVALID", decoded=(),
                reason="Python encoding detection failed",
            )
        if declared not in _DECLARED_CODECS | {"utf-8-sig"}:
            return SourceInspection(
                **metadata, encoding=None, encoding_status="UNSUPPORTED", decoded=(),
                reason="Declared codec is outside the verified mapping set",
            )
        encoding = "utf-8" if declared == "utf-8-sig" else declared
        if any(_PYTHON_COOKIE.match(line) for line in consumed):
            status = "DECLARED"
    if encoding is None:
        encoding = "ascii" if data.isascii() or not size else "utf-8"
    try:
        decoded = data[start:].decode(encoding, errors="strict")
    except UnicodeDecodeError as exc:
        status = "AMBIGUOUS" if not bom and encoding == "utf-8" and status == "INFERRED" else "INVALID"
        return SourceInspection(
            **metadata, encoding=encoding, encoding_status=status, decoded=(),
            error=ByteInterval(start + exc.start, start + exc.end),
            reason="Strict decoding failed. No fallback encoding was selected.",
        )
    if monotonic() >= deadline:
        return SourceInspection(
            **metadata, encoding=encoding, encoding_status="RESOURCE_LIMIT_REACHED", decoded=(),
            reason="Time budget reached before accepting decoded text",
        )
    return SourceInspection(
        **metadata, encoding=encoding, encoding_status=status,
        decoded=(ByteInterval(start, size),) if start < size else (), _text=decoded,
    )
