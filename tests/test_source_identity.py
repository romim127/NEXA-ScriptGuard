import ast
from dataclasses import asdict
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from nexa_scriptguard.confusables import canonical_decomposition, internal_skeleton
from nexa_scriptguard.ingestion import Source
from nexa_scriptguard.limits import ScanLimits
from nexa_scriptguard.source_identity import analyze_source_identity
from nexa_scriptguard.source_inspection import inspect_source
from nexa_scriptguard.unicode_properties import verified_resource


def analyze(text, suffix=".py", limits=None, **options):
    data = text.encode("utf-8")
    inspection = inspect_source(Source(Path("synthetic" + suffix), data, 0, 0), limits)
    return analyze_source_identity(inspection, data, **options)


class ConfusablesTests(unittest.TestCase):
    def test_reference_mappings_and_canonical_order(self):
        # MA records U+0391, U+0430 and U+006D, including a multicodepoint prototype.
        for source, expected in (("Α", "A"), ("а", "a"), ("m", "rn"), ("a\u200d", "a")):
            self.assertEqual(internal_skeleton(source), expected)
        self.assertEqual(internal_skeleton("m"), internal_skeleton("rn"))
        self.assertNotEqual(internal_skeleton("a"), internal_skeleton("b"))
        self.assertEqual(canonical_decomposition("각"), "\u1100\u1161\u11a8")
        self.assertEqual(canonical_decomposition("a\u0315\u0300"), "a\u0300\u0315")
        with self.assertRaises(ValueError):
            verified_resource("confusables.txt", b"altered")
        with self.assertRaises(ValueError):
            internal_skeleton("A" * 257)

    def test_exact_python_identity_and_scope(self):
        text = "a = 1\r\nａ = 2\r\ndef first():\r\n    x = 1\ndef second():\n    х = 2\n"
        report = analyze(text)
        self.assertTrue(report.complete)
        relation, = report.relations
        self.assertTrue(relation.identity_collision)
        self.assertFalse(relation.canonical_equivalent)
        data = text.encode()
        self.assertEqual(data[relation.second.start:relation.second.end], "ａ".encode())
        self.assertEqual(data[relation.first.start:relation.first.end], b"a")
        self.assertEqual(ast.parse(text).body[1].targets[0].id, "a")
        self.assertFalse(analyze("α = 1\nשלום = 2\n変数 = 3\n").relations)
        self.assertFalse(analyze("x = 1\ndef f():\n    global x\n    ｘ = 2\n").relations)
        self.assertFalse(analyze("x = 1\nunfinished = (").complete)

    def test_distinguishes_collision_from_contextual_confusion(self):
        for text in ("a = 1\nа = 2\n", "m = 1\nrn = 2\n", "mixed = 1\nmіxed = 2\n"):
            result = analyze(text)
            relation, = result.relations
            self.assertTrue(relation.possible_confusion)
            self.assertFalse(relation.identity_collision)
            self.assertTrue(relation.binary_distinct)
        self.assertTrue(relation.mixed_script)
        self.assertTrue(analyze("é = 1\ne\u0301 = 2\n").relations[0].canonical_equivalent)

    def test_bash_static_names_and_dynamic_command(self):
        result = analyze("alias a=echo\nа\nvalue=42\n\"$cmd\"\n", ".sh")
        relation, = result.relations
        self.assertEqual({relation.first.kind, relation.second.kind}, {"alias", "command"})
        self.assertTrue(relation.possible_confusion)
        self.assertFalse(relation.identity_collision)
        self.assertGreater(result.unresolved, 0)
        self.assertFalse(analyze("value=42\nprintf '%s' \"$value\"\n", ".sh").relations)
        self.assertFalse(analyze("if true; then\n", ".sh").complete)

    def test_bom_crlf_and_scope_positions_use_exact_boundaries(self):
        text = "\ufeffdef f():\r\n    a = 1\r    а = 2\n"
        relation, = analyze(text).relations
        data = text.encode()
        self.assertEqual(relation.scope_offset, 3)
        self.assertEqual(data[relation.second.start:relation.second.end], "а".encode())
        index = inspect_source(Source(Path("s.py"), data, 0, 0)).coordinates
        with self.assertRaises(ValueError):
            index.codepoint_from_byte(1)
        with self.assertRaises(ValueError):
            index.codepoint_from_byte(relation.second.start + 1)
        with self.assertRaisesRegex(ValueError, "CRLF"):
            index.position(index.codepoint_from_byte(data.index(b"\n")))
        self.assertEqual(index.byte_from_codepoint(len(text) - 1), len(data))

    def test_budgets_and_no_sensitive_names_in_serialized_metadata(self):
        text = "private_marker = 1\nprivate_mаrker = 2\n"
        report = analyze(text)
        self.assertTrue(report.relations)
        output = json.dumps(asdict(report), ensure_ascii=False)
        self.assertNotIn("private_", output)
        self.assertNotIn("private_marker".encode().hex(), output)
        self.assertFalse(analyze(text, max_identifiers=1).complete)
        self.assertFalse(analyze(text, max_length=4).complete)
        self.assertFalse(analyze("m=1\nrn=2\nｒｎ=3\n", max_comparisons=1).complete)
        self.assertFalse(analyze(text, limits=ScanLimits(max_memory_bytes=16 * 1024 * 1024)).complete)
        with patch("nexa_scriptguard.source_identity.monotonic", side_effect=[0, 11]):
            self.assertFalse(analyze(text).complete)

    def test_reproducible_relations_across_processes(self):
        program = (
            "import json; from dataclasses import asdict; from pathlib import Path; "
            "from nexa_scriptguard.ingestion import Source; "
            "from nexa_scriptguard.source_inspection import inspect_source; "
            "from nexa_scriptguard.source_identity import analyze_source_identity; "
            "data=bytes.fromhex('613d310ad0b03d320a'); "
            "s=inspect_source(Source(Path('synthetic.py'),data,0,0)); "
            "print(json.dumps(asdict(analyze_source_identity(s,data)),sort_keys=True))"
        )
        first = subprocess.check_output([sys.executable, "-c", program])
        self.assertIn(b'"possible_confusion": true', first)
        self.assertEqual(first, subprocess.check_output([sys.executable, "-c", program]))
