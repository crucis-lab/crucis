"""Bounded canonical S6 snapshots and typed references (DLV-08/09/10)."""
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction
from functools import lru_cache
from graphlib import CycleError, TopologicalSorter
from hashlib import sha256
import json
import re

from jsonschema import Draft202012Validator

from crucis_causal.execution.codec import check_tree, loads
from crucis_causal.execution.model import ExecutionError, canonical, walk
from crucis_causal.measurement.codec import Limits as WireLimits

from .grammar import (
    DEFS, ENVELOPE, FORMAT, PAYLOADS, VERSION, object_shape, enum, use, KEY,
)


class WireError(ValueError):
    def __init__(self, code, path=""):
        self.code = f"s6.{code.split('.')[-1]}"
        self.path = path
        super().__init__(f"{self.code}: {path}" if path else self.code)


@dataclass(frozen=True, slots=True)
class Limits:
    wire: WireLimits = WireLimits()
    artifact_bytes: int = 8_388_608
    all_artifact_bytes: int = 33_554_432
    occurrence_checks: int = 32_768

    def __post_init__(self):
        if not isinstance(self.wire, WireLimits):
            raise WireError("invalid_wire_limits")
        caps = {"artifact_bytes": 8_388_608, "all_artifact_bytes": 33_554_432, "occurrence_checks": 32_768}
        for name, cap in caps.items():
            value = getattr(self, name)
            if type(value) is not int or not 0 < value <= cap:
                raise WireError("invalid_limit", name)


@dataclass(frozen=True, slots=True)
class Snapshot:
    source_bytes: bytes
    snapshot_id: str
    account_id: str
    digest: str

    @property
    def package(self):
        return json.loads(self.source_bytes)


def contract(name, version=VERSION):
    return {"name": name, "version": version}


def local(target_id, kind, *, selector=None):
    result = {"ref_kind": "local", "target_id": target_id, "expected_contract": contract(kind)}
    if selector is not None:
        result["selector"] = selector
    return result


def external(dependency_key, target_id, kind, version=VERSION, *, selector=None):
    result = {
        "ref_kind": "external", "dependency_key": dependency_key,
        "target_id": target_id, "expected_contract": contract(kind, version),
    }
    if selector is not None:
        result["selector"] = selector
    return result


def pin(raw):
    if type(raw) is not bytes:
        raise WireError("immutable_bytes_required")
    return {"algorithm": "sha256", "value": sha256(raw).hexdigest(), "length": str(len(raw))}


def exact_number(number):
    if type(number) is int:
        return {"number_kind": "int", "text": str(number)}
    if not isinstance(number, Fraction):
        raise WireError("exact_number_required")
    return {
        "number_kind": "rational",
        "numerator": str(number.numerator),
        "denominator": str(number.denominator),
    }


def _decimal(text, limits, path, *, signed=False):
    pattern = r"0|-?[1-9][0-9]*" if signed else r"0|[1-9][0-9]*"
    if not re.fullmatch(pattern, text) or len(text.lstrip("-")) > limits.wire.integer_digits:
        raise WireError("invalid_decimal", path)
    return int(text)


def read_number(number, limits=Limits()):
    _shape(_validator("number"), number, "")
    if number["number_kind"] == "int":
        return _decimal(number["text"], limits, "", signed=True)
    n = _decimal(number["numerator"], limits, "", signed=True)
    d = _decimal(number["denominator"], limits, "")
    if d == 0:
        raise WireError("zero_denominator")
    value = Fraction(n, d)
    if (value.numerator, value.denominator) != (n, d):
        raise WireError("noncanonical_rational")
    return value


@lru_cache(maxsize=None)
def _validator(name, *, record=False):
    if name == "envelope":
        schema = ENVELOPE
    elif not record:
        schema = use(name)
    else:
        kind = "s6." + name
        schema = object_shape({
            "id": KEY,
            "kind": enum(kind),
            "contract": {"const": contract(kind)},
            "payload": PAYLOADS[name],
        })
    return Draft202012Validator({"$defs": DEFS, **schema})


def _shape(validator, obj, path):
    problem = next(validator.iter_errors(obj), None)
    if problem is not None:
        segments = "".join(f"/{part}" for part in problem.absolute_path)
        raise WireError("shape", path + segments)


def check_reference(ref):
    if not isinstance(ref, dict):
        raise WireError("reference_shape")
    _shape(_validator("artifact" if ref.get("ref_kind") == "artifact" else "ref"), ref, "")


def _ordered_keys(values, path):
    if values != sorted(set(values)):
        raise WireError("duplicate_or_unordered_key", path)


def _check_dag(edges, code):
    try:
        tuple(TopologicalSorter(edges).static_order())
    except CycleError as exc:
        raise WireError(code) from exc


def _array_order(path, value, parent):
    field = path.rsplit("/", 1)[-1]
    if field == "records":
        _ordered_keys([item["id"] for item in value], path)
    elif value and all(isinstance(item, dict) and "key" in item for item in value):
        _ordered_keys([item["key"] for item in value], path)
    elif field == "keys" and isinstance(parent, dict) and parent.get("locator_kind") == "json_member_path":
        return
    elif field == "diagnostics":
        if len(value) != len(set(value)):
            raise WireError("duplicate_sequence_member", path)
    else:
        _ordered_keys([canonical(item) for item in value], path)


def _check_map_and_checks(record, path):
    payload = record["payload"]
    if record["kind"] == "s6.check_plan":
        edges = {check["key"]: check["prerequisites"] for check in payload["checks"]}
        if any(set(prereq) - edges.keys() for prereq in edges.values()):
            raise WireError("unknown_check_prerequisite", path)
        _check_dag(edges, "check_cycle")
    if record["kind"] == "s6.render_plan":
        edges = {item["key"]: item["context"] for item in payload["occurrences"]}
        if any(set(context) - edges.keys() for context in edges.values()):
            raise WireError("unknown_occurrence_context", path)
        _check_dag(edges, "occurrence_context_cycle")


def _record_invariants(record, path):
    payload = record["payload"]
    kind = record["kind"]
    if kind == "s6.frontier" and bool(payload["entries"]) == ("empty_basis" in payload):
        raise WireError("frontier_extent", path)
    if kind == "s6.capture" and payload["availability"]["state"] == "captured" and not payload["artifacts"]:
        raise WireError("capture_bytes_unpinned", path)
    if kind == "s6.disclosure" and ("destination" in payload) != ("effect" in payload):
        raise WireError("disclosure_effect_binding", path)
    if kind == "s6.claim" and payload["claim_kind"] == "coverage":
        number = payload["value"]["number"]
        if number["number_kind"] != "int" or number["text"].startswith("-"):
            raise WireError("invalid_coverage_count", path)
    _check_map_and_checks(record, path)


def _tree_forms(root, limits, path=""):
    """Walk once with parents for collection ordering and exact value bounds."""
    pending = [(path, root, None)]
    while pending:
        path, value, parent = pending.pop()
        if isinstance(value, list):
            _array_order(path, value, parent)
            pending.extend((f"{path}/{i}", child, value) for i, child in enumerate(value))
        elif isinstance(value, dict):
            if "number_kind" in value:
                read_number(value, limits)
            if value.get("algorithm") == "sha256":
                _decimal(value["length"], limits, path)
                if not re.fullmatch(r"[a-f0-9]{64}", value["value"]):
                    raise WireError("invalid_digest", path)
            for field in ("revision", "expected_revision"):
                if field in value:
                    _decimal(value[field], limits, path)
            if value.get("locator_kind") == "utf8_span":
                start = _decimal(value["start"], limits, path)
                end = _decimal(value["end_exclusive"], limits, path)
                if not start < end <= limits.artifact_bytes:
                    raise WireError("invalid_locator_extent", path)
            if value.get("boundary_kind") == "observed_time":
                try:
                    datetime.fromisoformat(value["utc"][:-1] + "+00:00")
                except ValueError as exc:
                    raise WireError("invalid_utc", path) from exc
            pending.extend((f"{path}/{key}", child, value) for key, child in value.items())


def _links(package, records, dependencies, limits):
    count = 0
    edges = {record_id: set() for record_id in records}
    subjects = [("", None, package["root"]), ("/audience", None, package["audience"])]
    subjects.extend((
        f"/records/{i}/payload", rec["id"], rec["payload"],
    ) for i, rec in enumerate(package["records"]))
    for scope, owner, subject in subjects:
        for path, value, _ in walk(subject):
            if not isinstance(value, dict) or "ref_kind" not in value:
                continue
            count += 1
            location = scope + path
            if count > limits.wire.reference_nodes:
                raise WireError("reference_count_limit", location)
            kind = value["ref_kind"]
            if kind == "artifact":
                ref = value["artifact_record"]
                if ref["ref_kind"] == "local":
                    artifact = records.get(ref["target_id"])
                    if (artifact is None or artifact["kind"] != "s6.artifact"
                            or artifact["payload"]["pin"] != value["content_pin"]):
                        raise WireError("artifact_pin_mismatch", location)
                continue
            if kind == "external" and value["dependency_key"] not in dependencies:
                raise WireError("undeclared_dependency", location)
            if kind != "local":
                continue
            target = records.get(value["target_id"])
            if target is None or target["contract"] != value["expected_contract"]:
                raise WireError("reference_target", location)
            is_navigation = owner and records[owner]["kind"] == "s6.account" and path.startswith("/navigation/")
            if owner and not is_navigation:
                edges[owner].add(target["id"])
    _check_dag(edges, "proof_cycle")


def _validate(package, limits):
    _shape(_validator("envelope"), package, "")
    if len(package["records"]) > limits.wire.records:
        raise WireError("record_limit")
    if len(package["dependencies"]) > limits.wire.external_snapshots:
        raise WireError("dependency_limit")
    records = {}
    occurrence_count = 0
    for i, record in enumerate(package["records"]):
        kind = record.get("kind")
        path = f"/records/{i}"
        if not isinstance(kind, str) or not kind.startswith("s6.") or kind[3:] not in PAYLOADS:
            raise WireError("record_contract", path)
        _shape(_validator(kind[3:], record=True), record, path)
        records[record["id"]] = record
        _record_invariants(record, path)
        if kind == "s6.render_plan":
            occurrence_count += len(record["payload"]["occurrences"])
        elif kind == "s6.presentation_map":
            occurrence_count += len(record["payload"]["realizations"])
        if occurrence_count > limits.occurrence_checks:
            raise WireError("occurrence_limit", path)
    _tree_forms(package, limits)
    deps = {item["key"]: item for item in package["dependencies"]}
    package_ids = {item["package_id"] for item in deps.values()}
    if len(package_ids) != len(deps) or package["snapshot_id"] in package_ids:
        raise WireError("duplicate_dependency_identity")
    _links(package, records, deps, limits)
    root = records[package["root"]["target_id"]]["payload"]
    if root["account_id"] != package["account_id"]:
        raise WireError("account_identity_mismatch")
    if any(ref["entry"]["ref_kind"] != "local" for ref in root["entries"]):
        raise WireError("local_account_entry_required")


def _encode(value, maximum):
    result = bytearray()
    encoder = json.JSONEncoder(ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    for item in encoder.iterencode(value):
        chunk = item.encode("utf-8")
        if len(result) + len(chunk) > maximum:
            raise WireError("manifest_limit")
        result.extend(chunk)
    return bytes(result)


def dumps(package, limits=Limits()):
    try:
        check_tree(package, limits.wire.execution_limits())
    except ExecutionError as exc:
        raise WireError(exc.code, exc.path) from exc
    _validate(package, limits)
    return _encode(package, limits.wire.snapshot_bytes)


def inspect(raw, limits=Limits()):
    try:
        package = loads(raw, limits.wire.execution_limits())
    except ExecutionError as exc:
        raise WireError(exc.code, exc.path) from exc
    _validate(package, limits)
    if _encode(package, limits.wire.snapshot_bytes) != raw:
        raise WireError("noncanonical_bytes")
    return Snapshot(raw, package["snapshot_id"], package["account_id"], sha256(raw).hexdigest())
