"""Scoped S6 check plans and verification on caller-supplied evidence."""
from dataclasses import dataclass
from graphlib import TopologicalSorter
import json

from . import codec
from .disclosure import project
from .rendering import REPRESENTATIONS, check_fidelity
from .resolution import ResolutionError, identity, whole
from .selection import check_lineage, read_view


@dataclass(frozen=True, slots=True)
class VerificationDraft:
    certificate: tuple
    check_key: str
    state: str
    payload_bytes: bytes
    issue: str = ""

    @property
    def payload(self):
        return json.loads(self.payload_bytes)


def _match(left, right, issue):
    if identity(left) != identity(right):
        raise ResolutionError(issue)


def _check_bindings(reader, bindings, anchor):
    for binding in bindings:
        ref = binding["artifact"]
        artifact = whole(reader, ref["artifact_record"], "s6.artifact", anchor)
        if artifact.value["payload"]["pin"] != ref["content_pin"]:
            raise ResolutionError("certificate_artifact_pin_mismatch")
        if "map" in binding:
            mapping = whole(reader, binding["map"], "s6.presentation_map", anchor)
            payload = mapping.value["payload"]
            declared = whole(reader, payload["artifact"], "s6.artifact", mapping.package_id)
            _match(declared, artifact, "certificate_map_artifact_mismatch")


def prepare_certificate(account, view_ref, check_plan_ref, bindings):
    """Declare scoped checks. The resulting payload contains no check outcomes."""
    reader = account.reader()
    view, _, _, _, _, _ = read_view(reader, view_ref)
    plan = whole(reader, check_plan_ref, "s6.check_plan")
    declared = whole(reader, plan.value["payload"]["view"], "s6.view", plan.package_id)
    _match(declared, view, "certificate_view_mismatch")
    ordered = sorted(bindings, key=lambda item: item["key"])
    _check_bindings(reader, ordered, account.snapshot.snapshot_id)
    return {
        "view": view_ref, "audience": view.value["payload"]["audience"],
        "check_plan": check_plan_ref, "bindings": ordered,
    }


def _work_order(checks, key):
    required, pending = set(), [key]
    while pending:
        key = pending.pop()
        if key in required:
            continue
        required.add(key)
        pending.extend(checks[key]["prerequisites"])
    graph = {key: checks[key]["prerequisites"] for key in required}
    return tuple(TopologicalSorter(graph).static_order())


def _verify_members(reader, release):
    for entry in release.value["payload"]["members"]:
        ref = entry["subject"]
        if ref.get("ref_kind") == "artifact":
            reader.read(ref, release.package_id)
        else:
            record = reader.read(ref["ref"], release.package_id)
            if codec.pin(record.selected_bytes) != ref["pin"]:
                raise ResolutionError("member_pin_mismatch")


def _verify_check(account, reader, cert, check, plan, observations, qualification, disclosure_policy, replay):
    subject = check["subject"]
    method = check["method"]["name"]
    criterion = check["criterion"]
    if criterion["contract"] != check["method"]:
        raise ResolutionError("criterion_contract_mismatch")
    parameters = criterion["parameters"]
    p = cert.value["payload"]
    plan_data = plan.value["payload"]
    if method == "s6.check.integrity":
        if subject["kind"] == "artifact":
            reader.read(subject["ref"], plan.package_id)
        elif subject["kind"] == "record":
            release = whole(reader, subject["ref"], "s6.release", plan.package_id)
            _verify_members(reader, release)
        else:
            raise ResolutionError("integrity_subject_contract")
    elif method == "s6.check.fidelity":
        if parameters["strategy"] != "canonical_rebuild" or parameters["representation"] not in REPRESENTATIONS.values():
            raise ResolutionError("fidelity_strategy_unqualified")
        if subject["kind"] != "artifact":
            raise ResolutionError("fidelity_subject_contract")
        target = whole(reader, subject["ref"]["artifact_record"], "s6.artifact", plan.package_id)
        ref = target.value["payload"]["plan"]
        plan_record = whole(reader, ref, "s6.render_plan", target.package_id)
        expected_view = whole(reader, plan_record.value["payload"]["view"], "s6.view", plan_record.package_id)
        actual_view = whole(reader, p["view"], "s6.view", cert.package_id)
        _match(expected_view, actual_view, "fidelity_view_mismatch")
        if plan_record.value["payload"]["representation"] != parameters["representation"]:
            raise ResolutionError("fidelity_representation_mismatch")
        matches = [
            binding for binding in p["bindings"] if "map" in binding
            and binding["artifact"]["content_pin"] == subject["ref"]["content_pin"]
            and identity(reader.read(binding["artifact"]["artifact_record"], cert.package_id)) == identity(target)
        ]
        if len(matches) != 1:
            raise ResolutionError("fidelity_map_unavailable")
        if cert.package_id != account.snapshot.snapshot_id or plan.package_id != cert.package_id:
            raise ResolutionError("fidelity_context_unqualified")
        check_fidelity(account, matches[0]["artifact"], matches[0]["map"])
    elif method == "s6.check.lineage":
        if subject["kind"] != "record":
            raise ResolutionError("lineage_subject_contract")
        check_lineage(reader, plan_data["view"], subject["ref"], qualification, plan.package_id)
    elif method == "s6.check.attributed_statement":
        if subject["kind"] != "record" or disclosure_policy is None:
            raise ResolutionError("outward_policy_required")
        if plan.package_id != account.snapshot.snapshot_id:
            raise ResolutionError("attribution_context_unqualified")
        projection = project(account, plan_data["view"], disclosure_policy)
        observed = reader.read(subject["ref"], plan.package_id)
        _, _, _, _, _, claims = read_view(reader, plan_data["view"], plan.package_id)
        if identity(observed) not in {identity(claim) for claim in claims
                                      if claim.value["payload"]["claim_kind"] in {"attributed", "status"}}:
            raise ResolutionError("attribution_subject_mismatch")
        _match(projection.view, whole(reader, p["view"], "s6.view", cert.package_id), "attribution_view_mismatch")
    elif method in {"s6.check.decision_replay", "s6.check.measurement_replay"}:
        if not observations:
            return "unperformed", "replay_unperformed"
        if replay is None or check["key"] not in replay:
            raise ResolutionError("replay_method_unqualified")
        from .replay import validate_comparison
        outcome = validate_comparison(replay[check["key"]], method, reader, subject,
                                      parameters, observations, plan.package_id)
        if outcome not in {"passed", "failed"}:
            raise ResolutionError("replay_evidence_unavailable")
        return outcome, "" if outcome == "passed" else "replay_comparison_mismatch"
    else:
        raise ResolutionError("method_unqualified")
    return "passed", ""


def _evaluate(account, reader, cert, check, plan, observations, qualification, disclosure_policy, replay):
    inputs = []
    actual = []
    try:
        for row in check["dependencies"]:
            if row["evidence"]["state"] != "resolved":
                raise ResolutionError("check_dependency_unavailable")
            ref = row["evidence"]["ref"]
            reader.read(ref, plan.package_id)
            inputs.append({"key": row["key"], "ref": ref})
        for row in observations:
            reader.read(row["ref"], plan.package_id)
            actual.append(row)
        state, issue = _verify_check(account, reader, cert, check, plan, observations, qualification,
                                     disclosure_policy, replay)
    except (ResolutionError, codec.WireError) as exc:
        issue = exc.code
        unavailable = (
            "unavailable", "denied", "unqualified", "unestablished", "policy_required",
            "not_approved", "unsupported", "byte_limit", "visit_limit",
        )
        state = "unavailable" if any(value in issue for value in unavailable) else "failed"
    return state, issue, inputs, actual


def verify_supplied(account, certificate_ref, check_key, *, verifier, boundary, access_scope,
                    observations=None, qualification=None, disclosure_policy=None, replay=None):
    """Evaluate the named check and its pure prerequisites on actual supplied evidence."""
    reader = account.reader()
    cert = whole(reader, certificate_ref, "s6.certificate")
    if cert.package_id != account.snapshot.snapshot_id:
        raise ResolutionError("certificate_local_context_required")
    data = cert.value["payload"]
    plan = whole(reader, data["check_plan"], "s6.check_plan", cert.package_id)
    if plan.package_id != cert.package_id:
        raise ResolutionError("check_plan_local_context_required")
    view, _, _, _, audience, _ = read_view(reader, data["view"], cert.package_id)
    observed_audience = whole(reader, data["audience"], "s3.audience", cert.package_id)
    _match(audience, observed_audience, "certificate_audience_mismatch")
    _match(view, whole(reader, plan.value["payload"]["view"], "s6.view", plan.package_id),
           "certificate_view_mismatch")
    reader.read(verifier)
    whole(reader, access_scope, "s6.scope")
    reader.read(boundary.get("position", boundary.get("basis")))
    checks = {check["key"]: check for check in plan.value["payload"]["checks"]}
    if check_key not in checks:
        raise ResolutionError("unknown_certificate_check")
    observations = {} if observations is None else observations
    states = {}
    for key in _work_order(checks, check_key):
        check = checks[key]
        rows = sorted(observations.get(key, ()), key=lambda item: item["key"])
        if any(states[p] != "passed" for p in check["prerequisites"]):
            state, issue, inputs, actual = "unavailable", "check_prerequisite_unestablished", [], []
        else:
            state, issue, inputs, actual = _evaluate(account, reader, cert, check, plan, rows, qualification,
                                                     disclosure_policy, replay)
        states[key] = state
    if state == "unavailable":
        outcome = {"state": state, "gap": {"state": "gap", "reason": issue.removeprefix("s6."), "scope": access_scope}}
    elif state == "unperformed":
        outcome = {"state": state, "reason": issue}
    else:
        outcome = {"state": state, "observations": actual}
    payload = {
        "certificate": certificate_ref, "check_key": check_key, "subject": check["subject"],
        "verifier": verifier, "method": check["method"], "boundary": boundary, "access_scope": access_scope,
        "inputs": inputs, "outcome": outcome,
    }
    return VerificationDraft(identity(cert), check_key, state, codec.canonical(payload), issue)
