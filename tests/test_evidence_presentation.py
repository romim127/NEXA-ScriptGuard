from dataclasses import asdict, replace
import json
from pathlib import Path
from time import monotonic
import unittest

from nexa_scriptguard.analysis import analyze
from nexa_scriptguard.character_context import LexicalSpan
from nexa_scriptguard.evidence_presentation import query_identity_evidence
from nexa_scriptguard.identity_evidence import _anchor, integrate_identity
from nexa_scriptguard.ingestion import Source
from nexa_scriptguard.limits import ScanLimits
from nexa_scriptguard.redaction import prepare_report
from nexa_scriptguard.reports import render_html, render_json, render_sarif, validate_report, validate_sarif
from nexa_scriptguard.rules import RULES_PATH
from nexa_scriptguard.source_identity import analyze_source_identity
from nexa_scriptguard.source_inspection import ByteInterval, inspect_source


def evidence_fixture(language, text):
    path = Path("synthetic." + language)
    source = Source(path, text.encode("utf-8"), 0, 0)
    report = analyze(path, source=source, _include_identity_evidence=True)
    return report, inspect_source(source)


def review(report, inspection, evidence_id=None):
    return query_identity_evidence(
        report, inspection, authorized_sha256=report.sha256,
        evidence_id=evidence_id or report.identity_evidence.evidence[0].id,
    )


class EvidencePresentationTests(unittest.TestCase):
    def test_exact_multibyte_range_and_sita_are_metadata_only(self):
        report, inspection = evidence_fixture("sh", "alias ｅｖａｌ=printf\neval '1'\n")
        item = report.identity_evidence.evidence[0]
        view = review(report, inspection)
        self.assertEqual(view.availability, "available")
        self.assertEqual(view.object_sha256, report.sha256)
        self.assertEqual(view.scope_kind, "bash_document")
        self.assertEqual(view.unicode_version, "16.0.0")
        self.assertEqual(view.anchors[0].anchor.span, ByteInterval(6, 18))
        self.assertEqual(view.anchors[0].anchor.location.start_column, 7)
        self.assertEqual(view.anchors[0].anchor.location.end_column, 11)
        self.assertIn("skeleton_match", view.observations)
        self.assertEqual(view.inferences, ("possible_identity_confusion",))
        self.assertEqual(view.visual_identity, "not_assessed")
        link, = view.corroboration
        self.assertEqual(link.evidence_id, item.id)
        self.assertEqual(link.reference_id, "target")
        repeat_report, repeat_inspection = evidence_fixture("sh", "alias ｅｖａｌ=printf\neval '1'\n")
        self.assertEqual(view, review(repeat_report, repeat_inspection))
        self.assertEqual(review(report, inspection, "unknown").availability, "unavailable")

    def test_collision_and_partial_coverage_remain_distinct(self):
        report, inspection = evidence_fixture("py", "a = 1\nａ = 2\nprint('synthetic')\n")
        view = review(report, inspection)
        self.assertIn("semantic_collision", view.observations)
        self.assertEqual(view.coverage, "partial")
        self.assertEqual(view.inferences, ())
        self.assertEqual(view.corroboration, ())

    def test_scope_mismatch_and_invalid_boundaries(self):
        report, inspection = evidence_fixture("py", "a=1\nａ=2\n")
        _, other = evidence_fixture("py", "b=1\nｂ=2\n")
        with self.assertRaisesRegex(PermissionError, "authorized evidence scope"):
            review(report, other)
        sidecar = report.identity_evidence
        item = sidecar.evidence[0]
        left, right = item.anchors
        report.identity_evidence = replace(sidecar, evidence=(
            replace(item, anchors=(left, replace(right, span=ByteInterval(right.span.start + 1, right.span.end)))),
        ))
        view = review(report, inspection)
        self.assertEqual(view.availability, "unavailable")
        self.assertFalse(view.anchors)
        self.assertFalse(view.corroboration)
        report.identity_evidence = None
        self.assertEqual(review(report, inspection, item.id).coverage, "unavailable")

    def test_withheld_before_all_preview_encodings(self):
        # Exercise the renderer against synthetic anchors containing types of
        # source text that the current identifier analyzer normally cannot emit.
        for candidate in (
            "synthetic-secret-42", "C:\\Users\\sample\\private.txt",
            "<script>synthetic_active()</script>", "\x1b[31mSYNTHETIC\x1b[0m",
            "\u202e\u200b",
        ):
            with self.subTest(kind=repr(candidate)):
                report, inspection = evidence_fixture("py", "a=1\nａ=2\n# " + candidate + "\n")
                item = report.identity_evidence.evidence[0]
                start = inspection._text.index(candidate)
                end = start + len(candidate)
                index = inspection.coordinates
                anchor = _anchor(index, LexicalSpan("comment", index.byte_from_codepoint(start),
                                                   index.byte_from_codepoint(end)))
                report.identity_evidence = replace(
                    report.identity_evidence, evidence=(replace(item, anchors=(item.anchors[0], anchor)),),
                )
                view = review(report, inspection)
                preview = view.anchors[1].preview
                self.assertEqual(preview.text, "[REDACTED]")
                self.assertEqual(bytes.fromhex(preview.hexadecimal).decode(), preview.text)
                self.assertEqual("".join(chr(int(byte, 2)) for byte in preview.binary.split()), preview.text)
                self.assertEqual(preview.unicode.encode("ascii").decode("unicode_escape"), preview.text)
                rendered = json.dumps(asdict(view), ensure_ascii=False)
                self.assertNotIn(candidate, rendered)
                self.assertNotIn(candidate.encode().hex(), rendered)
                self.assertNotIn("\\u202e", rendered)
                self.assertNotIn("<script>", rendered)
                self.assertEqual(view.anchors[1].bidi_control_present, candidate.startswith("\u202e"))
                self.assertEqual(view.anchors[1].default_ignorable_present, candidate.startswith("\u202e"))

    def test_truncation_preserves_only_metadata_and_exports_do_not_change(self):
        report, inspection = evidence_fixture("sh", "alias ｅｖａｌ=printf\neval '1'\n")
        rules = json.loads(RULES_PATH.read_text(encoding="utf-8"))
        before = prepare_report(report.to_dict())
        validate_report(before)
        before_sarif = render_sarif(before, rules)
        validate_sarif(before_sarif)
        review(report, inspection)
        after = prepare_report(report.to_dict())
        self.assertEqual(render_json(before), render_json(after))
        self.assertEqual(render_html(before), render_html(after))
        self.assertEqual(before_sarif, render_sarif(after, rules))
        report.findings[0].evidence_truncated = True
        data = "alias ｅｖａｌ=printf\neval '1'\n".encode()
        report.identity_evidence = integrate_identity(report, inspection, analyze_source_identity(inspection, data),
                                                      monotonic() + 5, ScanLimits())
        view = review(report, inspection)
        self.assertFalse(view.corroboration)
        self.assertEqual(view.anchors[1].preview.text, "[REDACTED]")
