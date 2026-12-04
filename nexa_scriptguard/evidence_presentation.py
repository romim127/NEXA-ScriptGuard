"""Internal, plain-text CIE views over an already authorized source snapshot."""
from dataclasses import dataclass
from typing import Literal

from .character_context import LexicalSpan
from .identity_evidence import IdentityAnchor, SitaAssociation, _anchor
from .model import AnalysisReport
from .source_inspection import SourceInspection
from .unicode_properties import UCD_VERSION, load_unicode_snapshot


@dataclass(frozen=True)
class RedactedPreview:
    text: str
    hexadecimal: str
    binary: str
    unicode: str
    origin: Literal["redaction-marker"] = "redaction-marker"


def _redacted_preview() -> RedactedPreview:
    # No source text is accepted by this renderer. Every view encodes the same
    # constant marker, independently of the original contents or their length.
    marker = "[REDACTED]"
    return RedactedPreview(
        marker, marker.encode("ascii").hex(" "),
        " ".join(f"{byte:08b}" for byte in marker.encode("ascii")),
        "".join(f"\\u{ord(char):04x}" for char in marker),
    )


@dataclass(frozen=True)
class AnchorView:
    anchor: IdentityAnchor
    bidi_control_present: bool
    default_ignorable_present: bool
    preview: RedactedPreview


@dataclass(frozen=True)
class IdentityEvidenceView:
    availability: Literal["available", "unavailable"]
    coverage: str
    limitations: tuple[str, ...]
    evidence_id: str | None = None
    object_sha256: str | None = None
    scope_offset: int | None = None
    scope_kind: str | None = None
    unicode_version: str | None = None
    technique: str | None = None
    anchors: tuple[AnchorView, ...] = ()
    observations: tuple[str, ...] = ()
    inferences: tuple[str, ...] = ()
    corroboration: tuple[SitaAssociation, ...] = ()
    visual_identity: Literal["not_assessed"] = "not_assessed"


def query_identity_evidence(
    report: AnalysisReport,
    inspection: SourceInspection,
    *,
    authorized_sha256: str,
    evidence_id: str,
) -> IdentityEvidenceView:
    """Read one private record. The trusted caller supplies its authorized object scope."""
    if report.sha256 != authorized_sha256 or inspection.sha256 != authorized_sha256:
        raise PermissionError("Source is outside the authorized evidence scope")

    sidecar = report.identity_evidence
    if sidecar is None:
        return IdentityEvidenceView("unavailable", "unavailable", ("No private CIE evidence was retained.",))
    item = next((entry for entry in sidecar.evidence if entry.id == evidence_id), None)
    if item is None:
        return IdentityEvidenceView("unavailable", sidecar.coverage, sidecar.limitations)
    if item.object_sha256 != authorized_sha256:
        raise PermissionError("Evidence record is outside the authorized source scope")

    try:
        expected_language = ".sh" if item.scope_kind == "bash_document" else ".py"
        if inspection._language != expected_language or item.unicode_version != UCD_VERSION:
            raise ValueError("Evidence provenance does not match this view")
        snapshot = load_unicode_snapshot()
        index = inspection.coordinates
        views = []
        for anchor in item.anchors:
            span = LexicalSpan(anchor.lexical_kind, anchor.span.start, anchor.span.end)
            if _anchor(index, span) != anchor:
                raise ValueError("Evidence location does not match its byte range")
            start = index.codepoint_from_byte(span.start)
            end = index.codepoint_from_byte(span.end)
            if end - start > 256:
                raise ValueError("Evidence anchor is outside the presentation budget")
            bidi = ignorable = False
            for position in range(start, end):
                properties = snapshot.properties(inspection._text[position])
                bidi |= properties.bidi_control
                ignorable |= properties.default_ignorable
            views.append(AnchorView(anchor, bidi, ignorable, _redacted_preview()))
    except (OSError, ValueError):
        return IdentityEvidenceView(
            "unavailable", sidecar.coverage,
            sidecar.limitations + ("Exact evidence could not be verified for presentation.",),
        )
    return IdentityEvidenceView(
        "available", sidecar.coverage, sidecar.limitations, evidence_id=item.id,
        object_sha256=item.object_sha256, scope_offset=item.scope_offset, scope_kind=item.scope_kind,
        unicode_version=item.unicode_version, technique=item.technique, anchors=tuple(views),
        observations=tuple(kind for kind in item.observations if kind != "possible_identity_confusion"),
        inferences=("possible_identity_confusion",) if "possible_identity_confusion" in item.observations else (),
        corroboration=tuple(link for link in sidecar.associations if link.evidence_id == item.id),
    )
