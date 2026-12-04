
"""Read-only mapping of source-reported v1 findings."""

from dataclasses import dataclass
from decimal import DecimalException

from crucis_causal.measurement import legacy
from crucis_causal.protocol.kinds import BY_ID, VERDICTS

from .codec import Limits, WireError


@dataclass(frozen=True, slots=True)
class LegacyFinding:
    capture: legacy.LegacyCapture
    finding_id: str
    state: str
    reason: str

    @property
    def reported(self):
        if self.state != "reported":
            return None
        body = self.capture.reported_payload
        if self.capture.attribution.route == "legacy.certificate.v1":
            body = body["body"]
        row = next(entry for entry in body["findings"] if entry["id"] == self.finding_id)
        return {"audit": body["audit"], "protocol": body["protocol"], "battery": body["battery"],
                "finding": row, "provenance": "reported_legacy"}


def capture_legacy(raw, attribution, finding_id, limits=Limits()):
    """Preserve one finding's source, or a precise hold on interpretation."""
    try:
        capture = legacy.capture_legacy(raw, attribution, limits.wire)
    except ValueError as exc:
        code = getattr(exc, "code", None)
        if code is None:
            raise
        raise WireError(code.removeprefix("s4.")) from exc
    if capture.state != "interpreted":
        return LegacyFinding(capture, finding_id, capture.state, capture.reason)
    route = attribution.route
    if route not in {"legacy.report.v1", "legacy.certificate.v1"} or attribution.selector:
        return LegacyFinding(capture, finding_id, "opaque", "finding_source_contract_unestablished")
    body = capture.reported_payload
    if route == "legacy.certificate.v1":
        body = body["body"]
        if not isinstance(body, dict) or body.get("certificate_format") != "audit-certificate/1":
            return LegacyFinding(capture, finding_id, "opaque", "certificate_version_unestablished")
    protocol = body.get("protocol")
    if not isinstance(protocol, dict) or protocol.get("version") != "1.0":
        return LegacyFinding(capture, finding_id, "opaque", "finding_protocol_unestablished")
    rows = body.get("findings")
    if (not isinstance(rows, list) or len(rows) > limits.wire.collection_items
            or not all(isinstance(row, dict) and isinstance(row.get("id"), str) for row in rows)
            or not {"audit", "battery"} <= body.keys()):
        return LegacyFinding(capture, finding_id, "held", "historical_finding_shape")
    matches = [row for row in rows if row["id"] == finding_id]
    known = BY_ID.get(finding_id)
    if len(matches) != 1 or known is None:
        return LegacyFinding(capture, finding_id, "held", "historical_finding_unresolved")
    chosen = matches[0]
    if (chosen.get("kind") != known["kind"] or chosen.get("verdict") not in VERDICTS
            or not isinstance(chosen.get("label"), str)):
        return LegacyFinding(capture, finding_id, "held", "historical_finding_contract")
    return LegacyFinding(capture, finding_id, "reported", "reported_finding_scope")


_EXTERNAL = {
    "legacy.ab06.p9.v1": (("predictions", "P9"), {"claim", "metric", "systems", "entry_rule", "supported", "refuted"}),
    "legacy.ab06.p10.v1": (("predictions", "P10"), {"claim", "metric", "supported", "refuted"}),
    "legacy.bnd08.m3.v1": (("M3",), {"labels_only", "data_only", "n", "verdict"}),
}


@dataclass(frozen=True, slots=True)
class LegacyRuleStatement:
    capture: legacy.LegacyCapture
    state: str
    reason: str

    @property
    def reported(self):
        if self.state != "reported":
            return None
        path, _ = _EXTERNAL[self.capture.attribution.route]
        return legacy._selected(self.capture.raw, path)


def capture_external_rule(raw, attribution, limits=Limits()):
    """Preserve a distinct external rule or reported verdict with exact attribution."""
    captured = legacy.capture_legacy(raw, attribution, limits.wire)
    if captured.state == "held" or attribution is None:
        return LegacyRuleStatement(captured, captured.state, captured.reason)
    route = _EXTERNAL.get(attribution.route)
    if route is None or attribution.selector or not attribution.source_reference:
        return LegacyRuleStatement(captured, "opaque", "external_rule_contract_unestablished")
    path, required = route
    try:
        selected = legacy._selected(raw, path, limits.wire.integer_digits)
        if not required <= selected.keys():
            raise ValueError("missing rule fields")
    except (ValueError, UnicodeError, RecursionError, DecimalException):
        return LegacyRuleStatement(captured, "held", "external_rule_payload_unestablished")
    return LegacyRuleStatement(captured, "reported", "external_reported_scope")
