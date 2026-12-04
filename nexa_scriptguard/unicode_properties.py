"""Offline Unicode properties pinned to one official UCD snapshot."""
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from time import monotonic

UCD_VERSION = "16.0.0"
_RESOURCE = Path(__file__).with_name("unicode_resources") / UCD_VERSION
RESOURCE_DIGESTS = {
    "Scripts.txt": "9e88f0a677df47311106340be8ede2ecdacd9c1c931831218d2be6d5508e0039",
    "ScriptExtensions.txt": "049117ce26b9769fe2749b06eef51a50a89faef4a97764dd2d81daa715980700",
    "PropertyValueAliases.txt": "440fd3e5460b9bfe31da67b6f923992e1989d31fe2ed91e091c4b8f8e2620bf9",
    "PropList.txt": "53d614508e2a0b2305a8aa21cd60d993de9326cdf65993660dfcce4503548583",
    "DerivedCoreProperties.txt": "39d35161f2954497f69e08bdb9e701493f476a3d30222de20028feda36c1dabd",
    "confusables.txt": "95bd0aad6dced5ebc63436f459c06ab21a8d107cd842fb57f5c3a1e91bca8611",
    "UnicodeData.txt": "ff58e5823bd095166564a006e47d111130813dcf8bf234ef79fa51a870edb48f",
    "LICENSE.txt": "e7a93b009565cfce55919a381437ac4db883e9da2126fa28b91d12732bc53d96",
}


def verified_resource(name: str, data: bytes) -> bytes:
    if sha256(data).hexdigest() != RESOURCE_DIGESTS[name]:
        raise ValueError(f"Invalid Unicode snapshot resource: {name}")
    return data


def _records(name):
    with (_RESOURCE / name).open("rb") as stream:
        data = verified_resource(name, stream.read(3 * 1024 * 1024 + 1))
    for line in data.decode("utf-8").splitlines():
        fields = line.partition("#")[0].strip()
        if fields:
            yield tuple(field.strip() for field in fields.split(";"))


@dataclass(frozen=True)
class _Ranges:
    starts: tuple[int, ...]
    ends: tuple[int, ...]
    values: tuple[str, ...]

    @classmethod
    def from_records(cls, records):
        ranges = []
        for span, value, *_ in records:
            lower, _, upper = span.partition("..")
            ranges.append((int(lower, 16), int(upper or lower, 16), value))
        ranges.sort()
        starts, ends, values = zip(*ranges)
        if any(end >= start for end, start in zip(ends, starts[1:])):
            raise ValueError("Overlapping ranges in Unicode snapshot")
        return cls(starts, ends, values)

    def at(self, codepoint: int, default=None) -> str | None:
        candidate = bisect_right(self.starts, codepoint) - 1
        if candidate >= 0 and codepoint <= self.ends[candidate]:
            return self.values[candidate]
        return default


@dataclass(frozen=True)
class CharacterProperties:
    script: str
    script_extensions: tuple[str, ...]
    bidi_control: bool
    default_ignorable: bool


@dataclass(frozen=True)
class UnicodeSummary:
    codepoints: int
    script_counts: tuple[tuple[str, int], ...]
    bidi_controls: int
    default_ignorable: int
    complete: bool


@dataclass(frozen=True)
class UnicodeSnapshot:
    scripts: _Ranges
    extensions: _Ranges
    bidi: _Ranges
    ignorable: _Ranges

    def properties(self, character: str) -> CharacterProperties:
        point = ord(character)
        script = self.scripts.at(point, "Zzzz")
        extensions = self.extensions.at(point, script).split()
        return CharacterProperties(script, tuple(extensions), bool(self.bidi.at(point)),
                                   bool(self.ignorable.at(point)))

    def summarize(self, decoded_text: str, deadline: float) -> UnicodeSummary:
        scripts: Counter[str] = Counter()
        bidi = ignored = examined = 0
        for index, character in enumerate(decoded_text):
            if index % 4096 == 0 and monotonic() >= deadline:
                break
            properties = self.properties(character)
            scripts[properties.script] += 1
            bidi += properties.bidi_control
            ignored += properties.default_ignorable
            examined += 1
        return UnicodeSummary(examined, tuple(sorted(scripts.items())), bidi, ignored,
                              examined == len(decoded_text))


@lru_cache(maxsize=1)
def load_unicode_snapshot() -> UnicodeSnapshot:
    aliases = {field: short for prop, short, *names in _records("PropertyValueAliases.txt")
               if prop == "sc" for field in names}
    scripts = _Ranges.from_records((span, aliases[name]) for span, name in _records("Scripts.txt"))
    return UnicodeSnapshot(
        scripts,
        _Ranges.from_records(_records("ScriptExtensions.txt")),
        _Ranges.from_records(fields for fields in _records("PropList.txt") if fields[1] == "Bidi_Control"),
        _Ranges.from_records(fields for fields in _records("DerivedCoreProperties.txt")
                             if fields[1] == "Default_Ignorable_Code_Point"),
    )
