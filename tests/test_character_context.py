import ast
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from nexa_scriptguard.character_context import (
    bidi_balance, compare_normalization, inspect_codepoint, lexical_bidi_balance, lexical_context,
)
from nexa_scriptguard.ingestion import Source
from nexa_scriptguard.limits import ScanLimits
from nexa_scriptguard.source_inspection import inspect_source


def inspect(data, extension=".py", limits=None):
    return inspect_source(Source(Path("synthetic" + extension), data, 0, 0), limits)


class SourceCoordinatesTests(unittest.TestCase):
    def test_bidirectional_exact_coordinates_with_bom_and_mixed_newlines(self):
        source = "a🙂\r\ne\u0301\rz\n"
        for encoding, marker in (("utf-8", b"\xef\xbb\xbf"), ("utf-16-be", b"\xfe\xff"),
                                 ("utf-32-le", b"\xff\xfe\0\0")):
            with self.subTest(encoding=encoding):
                data = marker + source.encode(encoding)
                index = inspect(data, ".sh").coordinates
                for point in range(len(source) + 1):
                    offset = len(marker + source[:point].encode(encoding))
                    self.assertEqual(index.byte_from_codepoint(point), offset)
                    self.assertEqual(index.codepoint_from_byte(offset), point)
                    if point == 3:
                        with self.assertRaisesRegex(ValueError, "CRLF"):
                            index.position(point)
                        continue
                    position = index.position(point)
                    for unit in ("codepoint", "utf8", "utf16"):
                        self.assertEqual(index.from_line(position.line, getattr(position, unit + "_column"), unit),
                                         point)
                with self.assertRaises(ValueError):
                    index.codepoint_from_byte(0)
                with self.assertRaises(ValueError):
                    index.codepoint_from_byte(index.byte_from_codepoint(1) + 1)
                with self.assertRaises(ValueError):
                    index.from_line(1, 2, "utf16")
                self.assertEqual(index.position(len(source)).line, 4)

    def test_actual_python_ast_and_tree_sitter_coordinates(self):
        data = b"# coding: cp1252\r\n\xe9 = 42\rprint(\xe9)"
        result = inspect(data)
        self.assertEqual(result.language_support.encoding, "supported")
        tree = ast.parse(data)
        constant = tree.body[0].value
        index = result.coordinates
        self.assertEqual(index.byte_from_codepoint(index.from_python_ast(constant.lineno, constant.col_offset)),
                         data.index(b"42"))
        self.assertEqual(index.position(len(data)).line, 3)
        bash = "echo 'é'\r\necho ok\r".encode()
        from tree_sitter import Language, Parser
        import tree_sitter_bash

        command = Parser(Language(tree_sitter_bash.language())).parse(bash).root_node.named_children[1]
        bash_index = inspect(bash, ".sh").coordinates
        self.assertEqual(bash_index.tree_sitter_point(bash_index.codepoint_from_byte(command.start_byte)),
                         tuple(command.start_point))
        self.assertEqual(bash_index.byte_from_codepoint(bash_index.from_tree_sitter(*command.start_point)),
                         command.start_byte)
        self.assertEqual(bash_index.tree_sitter_point(len(bash.decode())), (1, 8))

    def test_limits_unsupported_and_empty(self):
        self.assertEqual(inspect(b"").position(0).offset, 0)
        with self.assertRaises(ValueError):
            inspect(b"a\xf0\x9f", ".sh").coordinates
        for extension in (".py", ".sh"):
            result = inspect(b"\xff\xfea\0", extension)
            self.assertTrue(result.decoded)
            self.assertTrue(result.representation_decoded)
            self.assertEqual(result.tool_encoding_support, "supported")
            self.assertEqual(result.language_support.parsing, "unsupported")
            self.assertFalse(lexical_context(result, b"\xff\xfea\0").complete)
        unsupported = inspect(b"# coding: shift_jis\n")
        self.assertEqual(unsupported.tool_encoding_support, "unsupported")
        self.assertFalse(unsupported.representation_decoded)
        result = inspect(b"x" * 128, limits=ScanLimits(max_memory_bytes=2048))
        with self.assertRaisesRegex(ValueError, "memory budget"):
            result.coordinates
        result = inspect(b"hello")
        with patch("nexa_scriptguard.source_coordinates.monotonic", side_effect=[0, 11]):
            with self.assertRaisesRegex(ValueError, "time budget"):
                result.coordinates
        self.assertIs(result.coordinates, result.coordinates)


class CharacterContextTests(unittest.TestCase):
    def test_normalization_and_character_details_are_internal(self):
        self.assertTrue(all(dict(compare_normalization("é", "e\u0301").equal_by_form).values()))
        self.assertEqual(dict(compare_normalization("Ａ", "A").equal_by_form),
                         {"NFC": False, "NFD": False, "NFKC": True, "NFKD": True})
        data = "שלום あ e\u0301 🙂".encode()
        result = inspect(data)
        point = inspect_codepoint(result, len(data.decode()) - 1)
        self.assertEqual((point.value, point.end - point.start), (0x1F642, 4))
        self.assertFalse(point.properties.bidi_control)

    def test_lexical_balance_and_scope_boundary(self):
        opened = chr(0x2067)
        embedded = chr(0x202B)
        pdf = chr(0x202C)
        pdi = chr(0x2069)
        self.assertEqual(bidi_balance(embedded + opened + pdf + pdi + pdf).unmatched_closers, 1)
        self.assertEqual(bidi_balance(opened + embedded + pdi).implicit_embedding_closures, 1)
        self.assertEqual(bidi_balance(opened + "\n" + pdi).unclosed_openers, 1)
        self.assertFalse(bidi_balance(opened * 126).complete)
        for extension, code in (
            (".py", "# " + opened + "abc\r\nx = '" + pdi + "'\n"),
            (".sh", "# " + opened + "abc\necho '" + pdi + "'\n"),
        ):
            with self.subTest(extension=extension):
                data = code.encode()
                result = inspect(data, extension)
                context = lexical_context(result, data)
                self.assertTrue(context.complete)
                by_kind = {span.kind: lexical_bidi_balance(result, span) for span in context.spans}
                self.assertEqual(by_kind["comment"].unclosed_openers, 1)
                self.assertEqual(by_kind["string"].unmatched_closers, 1)
                with self.assertRaises(ValueError):
                    lexical_context(result, b" " * len(data))
        malformed = b"v = ("
        self.assertFalse(lexical_context(inspect(malformed), malformed).complete)

    def test_public_aggregate_does_not_disclose_alternative_representations(self):
        marker = "ＳＥＣＲＥＴ９３"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private-path.py"
            path.write_text("# " + marker, encoding="utf-8")
            args = [sys.executable, "-m", "nexa_scriptguard", str(path),
                    "--inspect-source", "--unicode-summary"]
            first = subprocess.check_output(args)
            self.assertEqual(first, subprocess.check_output(args))
        for value in (marker, "SECRET93", path.name, marker.encode().hex(), "U+FF33", "11101111"):
            self.assertNotIn(value.encode().lower(), first.lower())
        missing = subprocess.run(args, capture_output=True)
        self.assertEqual(missing.returncode, 4)
        self.assertNotIn(path.name.encode(), missing.stderr)
