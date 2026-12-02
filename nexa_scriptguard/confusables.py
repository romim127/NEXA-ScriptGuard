"""UTS #39 revision 30 internalSkeleton with Unicode 16.0.0 data."""
from functools import lru_cache

from .unicode_properties import _records, load_unicode_snapshot


@lru_cache(maxsize=1)
def _canonical_data():
    decomposition = {}
    combining = {}
    for code, _, _, combining_class, _, mapping, *_ in _records("UnicodeData.txt"):
        character = chr(int(code, 16))
        if combining_class != "0":
            combining[character] = int(combining_class)
        if mapping and not mapping.startswith("<"):
            decomposition[character] = _characters(mapping)
    return decomposition, combining


def _characters(points):
    return "".join(chr(int(point, 16)) for point in points.split())


def _decompose(character, mappings):
    hangul = ord(character) - 0xAC00
    if 0 <= hangul < 11172:
        initial, remainder = divmod(hangul, 588)
        vowel, trailing = divmod(remainder, 28)
        return chr(0x1100 + initial) + chr(0x1161 + vowel) + (chr(0x11A7 + trailing) if trailing else "")
    if character not in mappings:
        return character
    return "".join(_decompose(item, mappings) for item in mappings[character])


def canonical_decomposition(text: str) -> str:
    """Apply Unicode 16 canonical decomposition and stable combining-class order."""
    mappings, combining = _canonical_data()
    result = []
    marks = []
    for character in text:
        for part in _decompose(character, mappings):
            if part in combining:
                marks.append(part)
            else:
                result.extend(sorted(marks, key=combining.__getitem__))
                marks.clear()
                result.append(part)
    result.extend(sorted(marks, key=combining.__getitem__))
    return "".join(result)


@lru_cache(maxsize=1)
def _prototypes():
    data = {}
    for source, target, kind in _records("confusables.txt"):
        exemplar = _characters(source)
        if len(exemplar) != 1 or kind != "MA" or exemplar in data:
            raise ValueError("Unexpected Unicode confusables mapping")
        data[exemplar] = _characters(target)
    return data


def internal_skeleton(text: str) -> str:
    """Return a private intermediate form, without bidi reordering."""
    if len(text) > 256:
        raise ValueError("Confusable input exceeds character budget")
    prototypes = _prototypes()
    snapshot = load_unicode_snapshot()
    mapped = "".join(prototypes.get(item, item) for item in canonical_decomposition(text)
                     if not snapshot.properties(item).default_ignorable)
    return canonical_decomposition(mapped)
