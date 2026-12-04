"""Bounded, immutable S7 snapshots and local proof checks."""
from dataclasses import dataclass
from datetime import datetime
import json
from functools import lru_cache
from hashlib import sha256

from jsonschema import Draft202012Validator

from crucis_causal.execution.codec import check_tree, loads
from crucis_causal.execution.model import ExecutionError, walk
from crucis_causal.reporting import codec as shared
from crucis_causal.reporting.grammar import object_shape, use, KEY

from .grammar import DEFS, ENVELOPE, FORMAT, PAYLOADS, VERSION


class WireError(ValueError):
    def __init__(self, code, path=""):
        self.code = "s7." + code.split(".")[-1]
        self.path = path
        super().__init__(f"{self.code}: {path}" if path else self.code)


Limits = shared.Limits
pin = shared.pin
exact_number = shared.exact_number
read_number = shared.read_number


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
    return shared.local(target_id, kind, selector=selector)


def external(dependency_key, target_id, kind, version=VERSION, *, selector=None):
    return shared.external(dependency_key, target_id, kind, version, selector=selector)


@lru_cache(maxsize=None)
def _validator(name):
    if name == "envelope":
        shape = ENVELOPE
    elif name in {"ref", "artifact"}:
        shape = use(name)
    else:
        kind = "s7." + name
        shape = object_shape({"id": KEY, "kind": {"const": kind},
                              "contract": {"const": contract(kind)}, "payload": PAYLOADS[name]})
    return Draft202012Validator({"$defs": DEFS, **shape})


def _shape(name, obj, path=""):
    issue = next(_validator(name).iter_errors(obj), None)
    if issue is not None:
        raise WireError("shape", path + "".join(f"/{item}" for item in issue.absolute_path))


def check_reference(ref):
    _shape("artifact" if isinstance(ref, dict) and ref.get("ref_kind") == "artifact" else "ref", ref)


def _slot_target(slot, expected):
    if slot["state"] == "bound" and slot["ref"].get("expected_contract") != contract(expected):
        raise WireError("role_contract")


_PROFILE_INPUTS = {
    "p.capture": ({"capture"}, set()),
    "c.realization": ({"assignment", "realization"}, set()),
    "c.delivery": ({"scope", "receipts"}, {"consumer"}),
    "o.expectation": ({"expectation"}, {"construction"}),
    "m.measurement": ({"expectation", "evaluation", "result", "eligibility"}, set()),
    "d.verdict": ({"expectation", "evaluation", "verdict", "selection"}, {"consumed_premises"}),
    "r.fidelity": ({"view", "plan", "representation", "occurrence", "expectation", "observation"}, set()),
    "r.integrity": ({"subject", "observation", "integrity_pin"}, set()),
    "r.lineage": ({"subject", "observation", "lineage"}, set()),
    "r.replay": ({"subject", "observation", "replay"}, set()),
    "r.delivery": ({"subject", "observation", "delivery"}, set()),
}


def _check_inputs(body):
    prefix = "s7.profile."
    contract_pin = body["profile"]
    name = contract_pin["name"]
    if not name.startswith(prefix) or contract_pin["version"] != VERSION:
        raise WireError("unknown_profile")
    roles = _PROFILE_INPUTS.get(name[len(prefix):])
    if roles is None:
        raise WireError("unknown_profile")
    required, optional = roles
    supplied = {row["key"] for row in body["inputs"]}
    if not required <= supplied <= required | optional:
        raise WireError("profile_input_roles")


def _record_rules(record):
    body = record["payload"]
    kind = record["kind"]
    if kind == "s7.frontier" and bool(body["sources"]) == ("empty_basis" in body):
        raise WireError("frontier_extent")
    if kind == "s7.account":
        if any(row["ref"]["ref_kind"] != "local" or "selector" in row["ref"] for row in body["entries"]):
            raise WireError("local_account_entry_required")
    if kind == "s7.check":
        _check_inputs(body)
    if kind == "s7.assessment":
        _slot_target(body["expected"], "s7.expectation")
        _slot_target(body["realization"], "s7.realization")
        if body["comparison"]["state"] in {"passed", "failed"}:
            if "evaluation" not in body or any(body[key]["state"] != "bound" for key in ("expected", "observed")):
                raise WireError("comparison_evidence")
    if kind == "s7.expectation" and body["response"]["kind"] == "range":
        response = body["response"]
        if read_number(response["lower"]) > read_number(response["upper"]):
            raise WireError("inverted_range")


def _links(package, records, dependencies, limits):
    edges = {key: set() for key in records}
    subjects = [(None, package["root"]), (None, package["audience"])]
    subjects.extend((rec["id"], rec["payload"]) for rec in package["records"])
    count = 0
    for owner, subject in subjects:
        for path, value, _ in walk(subject):
            if not isinstance(value, dict) or "ref_kind" not in value:
                continue
            count += 1
            if count > limits.wire.reference_nodes:
                raise WireError("reference_count_limit", path)
            kind = value["ref_kind"]
            if kind == "artifact" and value["artifact_record"]["expected_contract"]["name"] not in {
                "s1.artifact_snapshot", "s6.artifact",
            }:
                raise WireError("artifact_target_contract", path)
            if kind == "external" and value["dependency_key"] not in dependencies:
                raise WireError("undeclared_dependency", path)
            if kind != "local":
                continue
            target = records.get(value["target_id"])
            if target is None or target["contract"] != value["expected_contract"]:
                raise WireError("reference_target", path)
            navigation = owner and records[owner]["kind"] == "s7.account" and path.startswith("/navigation/")
            if owner and not navigation:
                edges[owner].add(target["id"])
    shared._check_dag(edges, "proof_cycle")


def _tree_forms(package, limits):
    pending = [("", package, None)]
    while pending:
        path, value, parent = pending.pop()
        if isinstance(value, list):
            shared._array_order(path, value, parent)
            pending.extend((f"{path}/{i}", child, value) for i, child in enumerate(value))
        elif isinstance(value, dict):
            if "number_kind" in value:
                read_number(value, limits)
            if value.get("algorithm") == "sha256":
                shared._decimal(value["length"], limits, path)
            if value.get("boundary_kind") == "observed_time":
                try:
                    datetime.fromisoformat(value["utc"][:-1] + "+00:00")
                except ValueError as exc:
                    raise WireError("invalid_utc", path) from exc
            pending.extend((f"{path}/{key}", child, value) for key, child in value.items())


def _validate(package, limits):
    _shape("envelope", package)
    if len(package["records"]) > limits.wire.records:
        raise WireError("record_limit")
    if len(package["dependencies"]) > limits.wire.external_snapshots:
        raise WireError("dependency_limit")
    records = {}
    for index, record in enumerate(package["records"]):
        kind = record["kind"]
        if not kind.startswith("s7.") or kind[3:] not in PAYLOADS:
            raise WireError("record_contract", f"/records/{index}")
        _shape(kind[3:], record, f"/records/{index}")
        _record_rules(record)
        records[record["id"]] = record
    _tree_forms(package, limits)
    deps = {row["key"]: row for row in package["dependencies"]}
    identities = {(row["format"]["name"], row["package_id"]) for row in deps.values()}
    if len(identities) != len(deps) or (FORMAT, package["snapshot_id"]) in identities:
        raise WireError("duplicate_dependency_identity")
    if package["root"]["ref_kind"] != "local":
        raise WireError("local_root_required")
    _links(package, records, deps, limits)
    if records[package["root"]["target_id"]]["payload"]["account_id"] != package["account_id"]:
        raise WireError("account_identity_mismatch")


def dumps(package, limits=Limits()):
    try:
        check_tree(package, limits.wire.execution_limits())
        _validate(package, limits)
        return shared._encode(package, limits.wire.snapshot_bytes)
    except (ExecutionError, shared.WireError) as exc:
        raise WireError(exc.code, exc.path) from exc


def inspect(raw, limits=Limits()):
    try:
        package = loads(raw, limits.wire.execution_limits())
        _validate(package, limits)
        if shared._encode(package, limits.wire.snapshot_bytes) != raw:
            raise WireError("noncanonical_bytes")
    except (ExecutionError, shared.WireError) as exc:
        raise WireError(exc.code, exc.path) from exc
    return Snapshot(raw, package["snapshot_id"], package["account_id"], sha256(raw).hexdigest())


@dataclass(frozen=True, slots=True)
class OpaqueCapture:
    source_bytes: bytes
    digest: str
    origin: str


def preserve_opaque(raw, origin, limits=Limits()):
    if type(raw) is not bytes or len(raw) > limits.wire.snapshot_bytes:
        raise WireError("opaque_capture_limit")
    if not isinstance(origin, str) or not origin or len(origin.encode("utf-8")) > limits.wire.scalar_bytes:
        raise WireError("opaque_origin")
    return OpaqueCapture(raw, sha256(raw).hexdigest(), origin)
