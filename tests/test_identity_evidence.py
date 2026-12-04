from dataclasses import asdict, replace
import json
from pathlib import Path
from time import monotonic
import unittest

from nexa_scriptguard.analysis import analyze
from nexa_scriptguard.identity_evidence import integrate_identity
from nexa_scriptguard.ingestion import Source
from nexa_scriptguard.limits import ScanLimits
from nexa_scriptguard.redaction import prepare_report
from nexa_scriptguard.reports import render_html, render_json, render_sarif, rules_for_report, validate_report, validate_sarif
from nexa_scriptguard.rules import RULES_PATH
from nexa_scriptguard.source_identity import analyze_source_identity
from nexa_scriptguard.source_inspection import inspect_source


def sample(name, content, enabled=True):
    path = Path(name)
    source = Source(path, content.encode("utf-8"), 0, 0)
    return source, analyze(path, source=source, _include_identity_evidence=enabled)


class IdentityEvidenceTests(unittest.TestCase):
    def test_exact_corroboration_leaves_existing_reporting_identical(self):
        text = "alias \uff45\uff56\uff41\uff4c=printf\neval '1'\n"
        source, enriched = sample("synthetic.sh", text)
        _, baseline = sample("synthetic.sh", text, False)
        baseline.analyzed_at_utc = enriched.analyzed_at_utc
        evidence, = enriched.identity_evidence.evidence
        relation, = enriched.identity_evidence.associations
        self.assertEqual(evidence.object_sha256, enriched.sha256)
        self.assertEqual(source.data[evidence.anchors[1].span.start:evidence.anchors[1].span.end], b"eval")
        self.assertEqual(relation.evidence_id, evidence.id)
        self.assertEqual((relation.resource_ids, relation.boundary_ids), (("SYS-13",), ("TB-02",)))
        self.assertEqual(enriched.findings, baseline.findings)
        left, right = (prepare_report(report.to_dict()) for report in (baseline, enriched))
        validate_report(right)
        self.assertEqual(render_json(left), render_json(right))
        self.assertEqual(render_html(left), render_html(right))
        bash_rules = json.loads(RULES_PATH.read_text(encoding="utf-8"))
        sarif = render_sarif(right, rules_for_report(right, bash_rules))
        validate_sarif(sarif)
        self.assertEqual(render_sarif(left, rules_for_report(left, bash_rules)), sarif)
        self.assertNotIn(evidence.id, render_html(right))
        inspection = inspect_source(source)
        identity = analyze_source_identity(inspection, source.data)
        repeated = replace(identity, relations=identity.relations * 2)
        self.assertEqual(integrate_identity(enriched, inspection, repeated, monotonic() + 5, ScanLimits()),
                         enriched.identity_evidence)
        enriched.findings[0].evidence_truncated = True
        self.assertFalse(integrate_identity(enriched, inspection, identity, monotonic() + 5, ScanLimits()).associations)

    def test_no_causality_by_name_or_nearby_finding_and_no_execution(self):
        _, report = sample("synthetic.py", "a = 1\n\uff41 = 2\neval('1')\nraise RuntimeError('sentinel')\n")
        relation, = report.identity_evidence.evidence
        self.assertIn("semantic_collision", relation.observations)
        self.assertEqual(report.identity_evidence.coverage, "partial")
        self.assertFalse(report.identity_evidence.associations)
        self.assertEqual([finding.rule_id for finding in report.findings], ["PY-001"])
        _, lookalike = sample("synthetic.py", "a = 1\n\u0430 = 2\n")
        self.assertNotIn("semantic_collision", lookalike.identity_evidence.evidence[0].observations)
        self.assertFalse(lookalike.findings)

    def test_metadata_without_spellings_and_unavailable_state(self):
        _, report = sample("synthetic.py", "private_marker = 1\nprivate_m\u0430rker = 2\n"
                           "api_token = 'synthetic-private-value'\n")
        self.assertTrue(report.identity_evidence.evidence)
        self.assertNotIn("private_", repr(asdict(report.identity_evidence)))
        self.assertNotIn(b"private_marker".hex(), repr(asdict(report.identity_evidence)))
        self.assertNotIn(b"synthetic-private-value", render_json(prepare_report(report.to_dict())))
        _, partial = sample("synthetic.py", "unfinished = (")
        self.assertEqual(partial.identity_evidence.coverage, "unavailable")
        self.assertFalse(partial.identity_evidence.evidence)
