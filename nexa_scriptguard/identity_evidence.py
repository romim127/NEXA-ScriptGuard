"""Private CIE evidence and corroboration using existing SITA references."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from time import monotonic

from .model import Location
from .source_identity import IdentityAnalysis, analyze_source_identity
from .source_inspection import ByteInterval, inspect_source


@dataclass(frozen=True)
class IdentityAnchor:
    span: ByteInterval
    location: Location
    lexical_kind: str


@dataclass(frozen=True)
class IdentityEvidence:
    id: str
    object_sha256: str
    anchors: tuple[IdentityAnchor, IdentityAnchor]
    scope_offset: int
    scope_kind: str
    observations: tuple[str, ...]
    unicode_version: str
    python_identity_version: str | None
    technique: str = "UTS39-r30/internalSkeleton"
    source: str = "Unicode 16.0.0: confusables.txt, UnicodeData.txt, DerivedCoreProperties.txt"
    precision: str = "exact-original-bytes"
    redaction: str = "metadata-only"


@dataclass(frozen=True)
class SitaAssociation:
    evidence_id: str
    finding_id: str
    reference_id: str
    resource_ids: tuple[str, ...]
    boundary_ids: tuple[str, ...]


@dataclass(frozen=True)
class IdentityEvidenceReport:
    coverage: str
    limitations: tuple[str, ...]
    evidence: tuple[IdentityEvidence, ...] = ()
    associations: tuple[SitaAssociation, ...] = ()
    unresolved_contexts: int = 0


def _anchor(index, span):
    if span.start >= span.end:
        raise ValueError("Empty identity anchor")
    start = index.position(index.codepoint_from_byte(span.start))
    end = index.position(index.codepoint_from_byte(span.end))
    return IdentityAnchor(ByteInterval(span.start, span.end),
                          Location(start.line, start.codepoint_column + 1,
                                   end.line, end.codepoint_column + 1), span.kind)


def _corroboration(report, inspection, evidence, deadline, max_checks):
    # Require the independently established sink to identify exactly the same
    # source range. An enclosing instruction or a matching name is insufficient.
    references = {}
    checks = 0
    for finding in report.findings:
        if monotonic() >= deadline:
            return (), False
        impact = finding.impact_analysis
        if (finding.evidence_truncated or not finding.finding_id or not impact
                or impact.coverage not in {"syntax", "correlated"}):
            continue
        for reference in impact.references:
            checks += 1
            if checks > max_checks or monotonic() >= deadline:
                return (), False
            if reference.role != "sink" or reference.id != "target" or not reference.range:
                continue
            resources = tuple(sorted({item.id for item in impact.resources
                                      if item.status in {"potential", "conditional"}
                                      and reference.id in item.evidence}))
            boundaries = tuple(sorted({item.id for item in impact.boundaries
                                       if item.status in {"potential", "conditional"}
                                       and reference.id in item.evidence}))
            if not resources or not boundaries:
                continue
            start, end = reference.location["start"], reference.location["end"]
            position = Location(start["line"], start["column"], end["line"], end["column"])
            left, right = reference.range["start"], reference.range["end"]
            if not 0 <= left < right <= len(finding.instruction):
                continue
            references.setdefault(position, []).append(
                (finding.finding_id, reference.id, resources, boundaries, finding.instruction[left:right]),
            )
    links = set()
    for item in evidence:
        if not {"semantic_collision", "possible_identity_confusion"}.intersection(item.observations):
            continue
        for anchor in item.anchors:
            for finding, reference, resources, boundaries, visible in references.get(anchor.location, ()):
                checks += 1
                if checks > max_checks or monotonic() >= deadline:
                    return (), False
                start = inspection.coordinates.codepoint_from_byte(anchor.span.start)
                end = inspection.coordinates.codepoint_from_byte(anchor.span.end)
                if visible == inspection._text[start:end]:
                    links.add(SitaAssociation(item.id, finding, reference, resources, boundaries))
    return tuple(sorted(links, key=lambda link: (link.evidence_id, link.finding_id, link.reference_id,
                                                 link.resource_ids, link.boundary_ids))), True


def integrate_identity(report, inspection, identity: IdentityAnalysis, deadline, limits):
    if inspection.sha256 != report.sha256:
        raise ValueError("Identity evidence belongs to a different source object")
    limitations = ["Selected lexical contexts only; no runtime identity, effect or intention is inferred."]
    coverage = "selected_contexts" if identity.complete else "partial"
    if not identity.complete or identity.unresolved:
        limitations.append("Some lexical contexts are insufficient or outside the adapter.")
        coverage = "partial"
    if not identity.relations:
        if not identity.complete and not identity.compared:
            coverage = "unavailable"
        return IdentityEvidenceReport(coverage, tuple(limitations), unresolved_contexts=identity.unresolved)
    evidence = {}
    budget = min(limits.max_findings, limits.max_memory_bytes // 4096)
    try:
        index = inspection.coordinates
        for count, relation in enumerate(identity.relations, 1):
            if count > budget or monotonic() >= deadline:
                coverage = "partial"
                limitations.append("Identity evidence budget reached.")
                break
            anchors = tuple(sorted((_anchor(index, relation.first), _anchor(index, relation.second)),
                                   key=lambda anchor: (anchor.span.start, anchor.span.end, anchor.lexical_kind)))
            kinds = tuple(kind for kind, observed in (
                ("semantic_collision", relation.identity_collision),
                ("skeleton_match", relation.skeleton_match),
                ("possible_identity_confusion", relation.possible_confusion),
                ("mixed_scripts", relation.mixed_script),
                ("canonical_equivalence", relation.canonical_equivalent),
                ("binary_distinct", relation.binary_distinct),
            ) if observed)
            scope = ("bash_document" if inspection._language == ".sh" else
                     "python_function" if relation.scope_offset else "python_module")
            python_version = identity.python_identity_version if inspection._language == ".py" else None
            key = ("cie-evidence-v1", report.sha256, identity.unicode_data_version, python_version,
                   relation.scope_offset, scope, kinds,
                   [(anchor.span.start, anchor.span.end, anchor.lexical_kind) for anchor in anchors])
            evidence_id = sha256(json.dumps(key, separators=(",", ":")).encode()).hexdigest()
            evidence[evidence_id] = IdentityEvidence(evidence_id, report.sha256, anchors, relation.scope_offset,
                                                     scope, kinds, identity.unicode_data_version, python_version)
    except ValueError:
        coverage = "partial" if evidence else "unavailable"
        limitations.append("Some identity ranges could not be mapped exactly.")
    ordered = tuple(evidence[key] for key in sorted(evidence))
    if not ordered:
        return IdentityEvidenceReport(coverage, tuple(limitations), unresolved_contexts=identity.unresolved)
    text = inspection._text or ""
    bash_coordinates_differ = inspection._language == ".sh" and (
        inspection.bom is not None or text.count("\r") != text.count("\r\n")
    )
    python_coordinates_differ = inspection._language == ".py" and any(
        character in text for character in "\v\f\x1c\x1d\x1e\x85\u2028\u2029"
    )
    if bash_coordinates_differ or python_coordinates_differ:
        limitations.append("Parser and logical line conventions may diverge; SITA bridge omitted.")
        return IdentityEvidenceReport(coverage, tuple(limitations), ordered, unresolved_contexts=identity.unresolved)
    associations, complete = _corroboration(report, inspection, ordered, deadline, budget * 8)
    if not complete:
        coverage = "partial" if ordered else "unavailable"
        limitations.append("SITA corroboration budget reached.")
    return IdentityEvidenceReport(coverage, tuple(limitations), ordered, associations, identity.unresolved)


def collect_identity(report, source, deadline, limits):
    remaining = deadline - monotonic()
    if remaining <= 0 or len(source.data) > 256 * 1024:
        return IdentityEvidenceReport("unavailable", ("Identity analysis budget reached.",))
    inspection = inspect_source(source, replace(limits, timeout_seconds=remaining))
    remaining = deadline - monotonic()
    if remaining <= 0:
        return IdentityEvidenceReport("unavailable", ("Identity analysis budget reached.",))
    inspection = replace(inspection, _limits=replace(limits, timeout_seconds=remaining))
    identity = analyze_source_identity(inspection, source.data)
    return integrate_identity(report, inspection, identity, deadline, limits)
