"""Preserve legacy assertions and admit only qualified occurrence associations."""
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
import json

from crucis_causal.finding.legacy import capture_legacy as capture_finding
from crucis_causal.reporting.legacy import capture_legacy as capture_report
from crucis_causal.reporting.legacy import capture_receipt, reconcile_receipts

from .planning import ROUTE, digest, key
from .work import WorkObservation


def capture_legacy(raw, attribution, *, finding=None):
    if finding is None:
        return capture_report(raw, attribution)
    if finding not in {"K10", "K12"}:
        raise ValueError("unsupported_s7_finding")
    return capture_finding(raw, attribution, finding)


@dataclass(frozen=True, slots=True)
class Association:
    source_pin: str
    input_pin: str
    opportunity: str
    occurrence: str
    route: str
    receipt: bytes

    def __post_init__(self):
        digest(self.source_pin)
        digest(self.input_pin)
        key(self.opportunity)
        if not isinstance(self.occurrence, str) or not self.occurrence or type(self.receipt) is not bytes or not self.receipt:
            raise ValueError("association_receipt_required")


def _native(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {name: _native(item) for name, item in value.items()}
    if isinstance(value, list):
        return [_native(item) for item in value]
    return value


def qualify_observation(capture, intent, association, verify_association):
    """Use an installed scope verifier to bind original source bytes to observed work."""
    if capture.state != "reported":
        return WorkObservation("unknown", intent, issue="source_uninterpreted")
    if not isinstance(association, Association):
        return WorkObservation("unknown", intent, issue="association_unestablished")
    expected = sha256(capture.capture.raw).hexdigest(), intent.input_pin, intent.opportunity, ROUTE
    if (association.source_pin, association.input_pin, association.opportunity, association.route) != expected:
        return WorkObservation("disputed", intent, issue="association_binding_mismatch")
    if verify_association(association, capture.reported, intent) is not True:
        return WorkObservation("unknown", intent, issue="association_unqualified")
    row = _native(capture.reported["finding"])
    try:
        source = json.dumps({capture.finding_id: row}, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (ValueError, OverflowError):
        return WorkObservation("unknown", intent, issue="historical_number_unrepresentable")
    return WorkObservation("completed", intent, association.occurrence, source.encode("utf-8"),
                           evidence=(association.receipt,))
