"""Exact boundary maps for the inspected source snapshot."""
from array import array
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from time import monotonic


@dataclass(frozen=True)
class SourcePosition:
    offset: int
    line: int
    codepoint_column: int
    utf8_column: int
    utf16_column: int


class CoordinateIndex:
    """Logical lines follow Python newlines. Tree-sitter lines follow raw LF."""

    def __init__(self, text, encoding, bom_size, source_size, limits):
        deadline = monotonic() + limits.timeout_seconds
        # Include the input, decoded storage and headroom for array overallocation.
        lf_count = text.count("\n")
        estimate = (source_size + 24 * (len(text) + 1)
                    + 8 * (text.count("\r") + 2 * lf_count + 2))
        if estimate > limits.max_memory_bytes or max(source_size, len(text) * 4) >= 2**32:
            raise ValueError("Coordinate index memory budget exceeded")
        self._byte = array("I", [bom_size])
        self._utf8 = array("I", [0])
        self._utf16 = array("I", [0])
        self._lines = array("I", [0])
        self._lf_bytes = array("I", [0])
        self._crlf_interior = array("I")
        original = bom_size
        utf8 = utf16 = 0
        for index, char in enumerate(text, 1):
            if index % 4096 == 0 and monotonic() >= deadline:
                raise ValueError("Coordinate index time budget exceeded")
            point = ord(char)
            width8 = 1 + (point >= 0x80) + (point >= 0x800) + (point >= 0x10000)
            width16 = 1 + (point >= 0x10000)
            if encoding == "utf-8":
                original += width8
            elif encoding.startswith("utf-16"):
                original += 2 * width16
            elif encoding.startswith("utf-32"):
                original += 4
            else:
                original += 1
            utf8 += width8
            utf16 += width16
            self._byte.append(original)
            self._utf8.append(utf8)
            self._utf16.append(utf16)
            if char == "\n":
                self._lf_bytes.append(original)
                self._lines.append(index)
            elif char == "\r":
                if index < len(text) and text[index] == "\n":
                    self._crlf_interior.append(index)
                else:
                    self._lines.append(index)
        if original != source_size:
            raise ValueError("Decoded text does not match original source length")
        if monotonic() >= deadline:
            raise ValueError("Coordinate index time budget exceeded")
        self._tree_sitter = encoding in {"utf-8", "ascii"}

    @staticmethod
    def _exact(values, value):
        index = bisect_left(values, value)
        if index == len(values) or values[index] != value:
            raise ValueError("Coordinate has no exact character boundary")
        return index

    def codepoint_from_byte(self, offset: int) -> int:
        return self._exact(self._byte, offset)

    def byte_from_codepoint(self, index: int) -> int:
        if not 0 <= index < len(self._byte):
            raise ValueError("Character boundary outside decoded source")
        return self._byte[index]

    def position(self, index: int) -> SourcePosition:
        offset = self.byte_from_codepoint(index)
        interior = bisect_left(self._crlf_interior, index)
        if interior < len(self._crlf_interior) and self._crlf_interior[interior] == index:
            raise ValueError("No logical position inside CRLF")
        row = bisect_right(self._lines, index) - 1
        start = self._lines[row]
        return SourcePosition(offset, row + 1, index - start,
                              self._utf8[index] - self._utf8[start],
                              self._utf16[index] - self._utf16[start])

    def from_line(self, line: int, column: int, unit="codepoint") -> int:
        """Return a code-point boundary from a one-based logical line."""
        if not 1 <= line <= len(self._lines) or column < 0:
            raise ValueError("Line or column outside decoded source")
        start = self._lines[line - 1]
        if unit == "codepoint":
            index = start + column
        elif unit in {"utf8", "utf16"}:
            values = self._utf8 if unit == "utf8" else self._utf16
            index = self._exact(values, values[start] + column)
        else:
            raise ValueError("Unknown coordinate unit")
        if self.position(index).line != line:
            raise ValueError("Column outside line")
        return index

    def from_python_ast(self, line: int, utf8_column: int) -> int:
        return self.from_line(line, utf8_column, "utf8")

    def tree_sitter_point(self, index: int) -> tuple[int, int]:
        if not self._tree_sitter:
            raise ValueError("Tree-sitter adapter requires original UTF-8 bytes")
        offset = self.byte_from_codepoint(index)
        row = bisect_right(self._lf_bytes, offset) - 1
        return row, offset - self._lf_bytes[row]

    def from_tree_sitter(self, row: int, byte_column: int) -> int:
        if not self._tree_sitter or not 0 <= row < len(self._lf_bytes) or byte_column < 0:
            raise ValueError("Invalid Tree-sitter point")
        index = self.codepoint_from_byte(self._lf_bytes[row] + byte_column)
        if self.tree_sitter_point(index)[0] != row:
            raise ValueError("Column outside Tree-sitter row")
        return index
