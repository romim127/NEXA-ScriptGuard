"""Internal byte and encoding inspection. Raw text is never serialized here."""
from dataclasses import dataclass, field
import codecs
from hashlib import sha256
from io import BytesIO
import re
from time import monotonic
import tokenize

from .ingestion import InputError, Source
from .limits import ScanLimits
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
class SourcePosition:
    offset: int
    line: int  # One-based
    codepoint_column: int  # Zero-based
    utf8_column: int  # Zero-based, in normalized UTF-8 coordinates
    utf16_column: int  # Zero-based, in UTF-16 units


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

    def unicode_summary(self, timeout_seconds: float) -> UnicodeSummary | None:
        if self._text is None:
            return None
        deadline = monotonic() + timeout_seconds
        return load_unicode_snapshot().summarize(self._text, deadline)

    def position(self, index: int) -> SourcePosition:
        """Map a decoded character boundary to the original byte snapshot."""
        if self._text is None or self.encoding is None:
            raise ValueError("Source has no verified decoding")
        if not 0 <= index <= len(self._text):
            raise ValueError("Character boundary outside decoded source")
        prefix = self._text[:index]
        # CRLF is one line break. CR, LF and no other controls delimit source lines.
        logical = prefix.replace("\r\n", "\n").replace("\r", "\n")
        line_text = logical.rsplit("\n", 1)[-1]
        offset = (self.bom.end if self.bom else 0) + len(prefix.encode(self.encoding))
        return SourcePosition(
            offset, logical.count("\n") + 1, len(line_text),
            len(line_text.encode("utf-8")), len(line_text.encode("utf-16-le")) // 2,
        )


def inspect_source(source: Source, limits: ScanLimits | None = None) -> SourceInspection:
    """Inspect a bounded snapshot, separately from language parsing or rule coverage."""
    limits = limits or ScanLimits()
    deadline = monotonic() + limits.timeout_seconds
    data = source.data
    size = len(data)
    if size > limits.max_input_bytes:
        raise InputError("Source snapshot exceeds the input byte limit")
    whole = (ByteInterval(0, size),) if size else ()
    identity = dict(sha256=sha256(data).hexdigest(), size=size, read=whole)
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
