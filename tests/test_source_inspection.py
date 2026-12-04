import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from time import monotonic

from nexa_scriptguard.ingestion import InputError, Source
from nexa_scriptguard.limits import ScanLimits
from nexa_scriptguard.source_inspection import ByteInterval, covered_bytes, inspect_source
from nexa_scriptguard.unicode_properties import load_unicode_snapshot, verified_resource


class SourceInspectionTests(unittest.TestCase):
    def inspect(self, payload, suffix=".sh", limits=None):
        return inspect_source(Source(Path("synthetic" + suffix), payload, 0, 0), limits)

    def test_interval_union_overlap_gaps_and_empty(self):
        self.assertEqual(covered_bytes((ByteInterval(5, 8), ByteInterval(2, 7)), 10), 6)
        self.assertIsNone(covered_bytes((), 0))
        with self.assertRaises(ValueError):
            covered_bytes((ByteInterval(0, 11),), 10)

    def test_bom_and_exact_coordinates(self):
        for encoding, bom in (
            ("utf-8", b"\xef\xbb\xbf"), ("utf-16-le", b"\xff\xfe"),
            ("utf-16-be", b"\xfe\xff"), ("utf-32-le", b"\xff\xfe\x00\x00"),
            ("utf-32-be", b"\x00\x00\xfe\xff"),
        ):
            with self.subTest(encoding=encoding):
                prefix = "a\r\n🙂"
                data = bom + (prefix + "z").encode(encoding)
                result = self.inspect(data)
                self.assertEqual(result.sha256, hashlib.sha256(data).hexdigest())
                self.assertEqual(result.bom, ByteInterval(0, len(bom)))
                self.assertEqual(result.decoded, (ByteInterval(len(bom), len(data)),))
                position = result.position(len(prefix))
                self.assertEqual(position.offset, len(bom + prefix.encode(encoding)))
                self.assertEqual((position.line, position.codepoint_column, position.utf8_column,
                                  position.utf16_column), (2, 1, 4, 2))

    def test_python_declared_legacy_codec_and_conflict(self):
        source = b"# coding: cp1252\n# \x80"
        result = self.inspect(source, ".py")
        self.assertEqual((result.encoding, result.encoding_status), ("cp1252", "DECLARED"))
        self.assertEqual(result.position(len(source)).offset, len(source))
        conflict = self.inspect(b"\xef\xbb\xbf# coding: cp1252\n", ".py")
        self.assertEqual((conflict.encoding_status, conflict.decoded), ("INVALID", ()))

    def test_invalid_and_limits(self):
        invalid = self.inspect(b"a\xf0\x9f")
        self.assertEqual(invalid.encoding_status, "AMBIGUOUS")
        self.assertEqual(invalid.error, ByteInterval(1, 3))
        self.assertEqual(invalid.decoded, ())
        utf16 = self.inspect(b"\xff\xfea")
        self.assertEqual((utf16.encoding_status, utf16.error), ("INVALID", ByteInterval(2, 3)))
        limited = self.inspect(b"abc", limits=ScanLimits(max_memory_bytes=8))
        self.assertEqual(limited.encoding_status, "RESOURCE_LIMIT_REACHED")
        self.assertEqual(limited.inspected, ())
        with self.assertRaises(InputError):
            self.inspect(b"abc", limits=ScanLimits(max_input_bytes=2))

    def test_cli_reports_metadata_without_source_or_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.py"
            path.write_bytes(b"raise AssertionError('synthetic sentinel')\n")
            process = subprocess.run(
                [sys.executable, "-m", "nexa_scriptguard", str(path), "--inspect-source", "--unicode-summary"],
                capture_output=True, text=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                encoding="utf-8", check=True,
            )
            limited = subprocess.run(
                [sys.executable, "-m", "nexa_scriptguard", str(path), "--inspect-source", "--max-output-bytes", "64"],
                capture_output=True, text=True, encoding="utf-8",
            )
        self.assertIn("Syntax and rules: not evaluated", process.stdout)
        self.assertIn("Unicode 16.0.0:", process.stdout)
        self.assertNotIn("synthetic sentinel", process.stdout + process.stderr)
        self.assertEqual((limited.returncode, limited.stdout), (4, ""))
        self.assertIn("Terminal output exceeds the 64-byte limit", limited.stderr)

    def test_unicode_snapshot_distinguishes_script_and_properties(self):
        snapshot = load_unicode_snapshot()
        for character, script in zip("aаΑاא字あア한अ🙂",
                                     ("Latn", "Cyrl", "Grek", "Arab", "Hebr", "Hani", "Hira",
                                      "Kana", "Hang", "Deva", "Zyyy")):
            with self.subTest(character=character):
                self.assertEqual(snapshot.properties(character).script, script)
        self.assertEqual(snapshot.properties("ー").script_extensions, ("Hira", "Kana"))
        control = chr(0x2067)
        self.assertTrue(snapshot.properties(control).bidi_control)
        self.assertTrue(snapshot.properties(control).default_ignorable)
        self.assertFalse(snapshot.properties("א").bidi_control)
        summary = snapshot.summarize("aа" + control, monotonic() + 10)
        self.assertEqual((summary.codepoints, summary.bidi_controls, summary.complete), (3, 1, True))
        self.assertFalse(snapshot.summarize("abc", monotonic() - 1).complete)

    def test_unicode_snapshot_rejects_changed_data(self):
        with self.assertRaisesRegex(ValueError, "Invalid Unicode snapshot"):
            verified_resource("Scripts.txt", b"synthetic modified dataset")
