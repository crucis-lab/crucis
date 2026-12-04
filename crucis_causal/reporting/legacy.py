"""Read-only legacy reporting and scoped certificate compatibility."""
from dataclasses import dataclass
from decimal import Decimal, DecimalException
from hashlib import sha256
import json
import re

from crucis_causal.execution.codec import _depth
from crucis_causal.execution.model import ExecutionError

from crucis_causal.measurement.legacy import LegacyAttribution, capture_legacy as capture_measurement

from . import codec

REPORT = "legacy.report.v1"
MARKDOWN = "legacy.markdown.v1"
CERTIFICATE = "legacy.certificate.v1"


@dataclass(frozen=True, slots=True)
class Capture:
    raw: bytes
    digest: str
    state: str
    route: str
    origin: str
    reason: str = ""


@dataclass(frozen=True, slots=True)
class ReceiptBinding:
    certificate_digest: str
    receipt_digest: str
    source: str
    procedure: str
    comparison_basis: str


@dataclass(frozen=True, slots=True)
class LegacyReceipt:
    raw: bytes
    binding: ReceiptBinding
    state: str
    tolerance: str = ""
    compared: int | None = None
    same_environment: bool | None = None
    reason: str = ""


def capture_legacy(raw, attribution, limits=codec.Limits()):
    """Preserve exact source bytes and admit only known reported meanings."""
    if type(raw) is not bytes or len(raw) > limits.wire.snapshot_bytes:
        raise codec.WireError("legacy_capture_limit")
    digest = sha256(raw).hexdigest()
    if not isinstance(attribution, LegacyAttribution):
        return Capture(raw, digest, "opaque", "", "", "source_attribution_unestablished")
    route, origin = attribution.route, attribution.source_reference
    if digest != attribution.expected_sha256:
        return Capture(raw, digest, "held", route, origin, "historical_bytes_changed")
    if not origin or attribution.selector or route not in {REPORT, MARKDOWN, CERTIFICATE}:
        return Capture(raw, digest, "opaque", route, origin, "historical_scope_unestablished")
    if route == MARKDOWN:
        try:
            raw.decode("utf-8", errors="strict")
        except UnicodeError:
            return Capture(raw, digest, "opaque", route, origin, "historical_text_encoding")
        return Capture(raw, digest, "preserved", route, origin)
    result = capture_measurement(raw, attribution, limits.wire)
    if result.state != "interpreted":
        return Capture(raw, digest, result.state, route, origin, result.reason)
    payload = result.reported_payload
    if route == CERTIFICATE:
        body = payload["body"]
        if not isinstance(body, dict) or body.get("certificate_format") != "audit-certificate/1":
            return Capture(raw, digest, "opaque", route, origin, "certificate_version_unestablished")
        payload = body
    protocol = payload.get("protocol")
    if not isinstance(protocol, dict) or protocol.get("version") != "1.0":
        return Capture(raw, digest, "opaque", route, origin, "historical_protocol_unestablished")
    return Capture(raw, digest, "reported", route, origin)


def capture_receipt(raw, certificate, binding, limits=codec.Limits()):
    """Record a supplied legacy verifier receipt with its actual checked extent."""
    if type(raw) is not bytes or len(raw) > limits.wire.snapshot_bytes:
        raise codec.WireError("legacy_receipt_limit")
    if not isinstance(binding, ReceiptBinding):
        raise codec.WireError("legacy_receipt_attribution_required")
    if (not isinstance(certificate, Capture) or certificate.route != CERTIFICATE
            or certificate.state != "reported" or binding.certificate_digest != certificate.digest
            or binding.receipt_digest != sha256(raw).hexdigest()
            or binding.procedure != "legacy.audit-certificate/1.verify" or not binding.source
            or not re.fullmatch(r"[0-9a-f]{64}", binding.comparison_basis)):
        return LegacyReceipt(raw, binding, "held", reason="legacy_receipt_binding_mismatch")
    try:
        text = raw.decode("utf-8", errors="strict")
        _depth(text, limits.wire.depth)

        def unique(pairs):
            keys = dict(pairs)
            if len(keys) != len(pairs):
                raise ValueError("duplicate receipt key")
            return keys

        def reject_constant(value):
            raise ValueError("nonfinite receipt constant")

        def bounded_int(value):
            if len(value.lstrip("-")) > limits.wire.integer_digits:
                raise ValueError("legacy receipt integer limit")
            return int(value)

        data = json.loads(text, parse_float=Decimal, parse_int=bounded_int,
                          parse_constant=reject_constant, object_pairs_hook=unique)
        passed, compared, same = data["pass"], data["numbers_compared"], data["same_host"]
        tolerance = data["tolerance"]
        source = json.loads(certificate.raw)["body"]["numbers"]
        if (type(passed) is not bool or type(same) is not bool
                or type(compared) is not int or not isinstance(source, dict) or compared != len(source)
                or tolerance != (Decimal("1e-9") if same else Decimal("0.001"))):
            raise ValueError("legacy receipt shape")
        if any(not isinstance(data[field], list) for field in ("files_changed", "number_mismatches", "verdict_changes")):
            raise ValueError("legacy receipt diagnostics")
        if passed and (data["hash_ok"] is not True or any(
                data[field] for field in ("files_changed", "number_mismatches", "verdict_changes"))):
            raise ValueError("contradictory legacy receipt")
    except (KeyError, TypeError, ValueError, UnicodeError, RecursionError, ExecutionError, DecimalException):
        return LegacyReceipt(raw, binding, "held", reason="legacy_receipt_unestablished")
    return LegacyReceipt(raw, binding, "passed" if passed else "failed",
                         "1e-9" if same else "0.001", compared, same)


def reconcile_receipts(first, second):
    """Keep exact historical receipts and compare only like-for-like extents."""
    if first.state not in {"passed", "failed"} or second.state not in {"passed", "failed"}:
        return "held"
    left = (first.binding.certificate_digest, first.binding.procedure,
            first.binding.comparison_basis, first.tolerance, first.compared)
    right = (second.binding.certificate_digest, second.binding.procedure,
             second.binding.comparison_basis, second.tolerance, second.compared)
    if left != right:
        return "different_scope"
    return first.state if first.state == second.state else "disputed"
