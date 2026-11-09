"""Explicit view selection and typed S4/S5 claim bindings (DLV-08/09/10)."""
from dataclasses import dataclass
import json

from . import codec
from .resolution import ResolutionError, identity, whole

EXACT_POLICY = codec.contract("s6.selection.exact")


@dataclass(frozen=True, slots=True)
class Selection:
    state: str
    assessment: object
    view: object = None
    claims: tuple = ()
    issue: str = ""


def _same(left, right, issue):
    if identity(left) != identity(right):
        raise ResolutionError(issue)


def _audience(reader, ref, anchor):
    return whole(reader, ref, "s3.audience", anchor)


def _disclosure(reader, ref, audience, scope, anchor):
    disclosure = whole(reader, ref, "s6.disclosure", anchor)
    data = disclosure.value["payload"]
    _same(_audience(reader, data["audience"], disclosure.package_id), audience, "disclosure_audience_mismatch")
    _same(whole(reader, data["scope"], "s6.scope", disclosure.package_id), scope, "disclosure_scope_mismatch")
    for basis in data["basis"]:
        reader.read(basis, disclosure.package_id)
    return disclosure


def _frontier(reader, ref, scope, anchor):
    frontier = whole(reader, ref, "s6.frontier", anchor)
    value = frontier.value["payload"]
    _same(whole(reader, value["scope"], "s6.scope", frontier.package_id), scope, "frontier_scope_mismatch")
    if "empty_basis" in value:
        reader.read(value["empty_basis"], frontier.package_id)
    for entry in value["entries"]:
        if "position" in entry:
            reader.read(entry["position"], frontier.package_id)
        elif "basis" in entry["gap"]:
            reader.read(entry["gap"]["basis"], frontier.package_id)
    return frontier


def _read_view(reader, view):
    data = view.value["payload"]
    anchor = view.package_id
    request = whole(reader, data["request"], "s6.request", anchor)
    requested = request.value["payload"]
    if data["selection_policy"] != EXACT_POLICY or requested["selection_policy"] != EXACT_POLICY:
        raise ResolutionError("unsupported_selection_policy")
    audience = _audience(reader, data["audience"], anchor)
    envelope = reader.account.snapshot
    if anchor == envelope.snapshot_id:
        _same(audience, _audience(reader, envelope.package["audience"], anchor), "envelope_audience_mismatch")
    _same(audience, _audience(reader, requested["audience"], request.package_id), "request_audience_mismatch")
    scope = whole(reader, data["scope"], "s6.scope", anchor)
    _same(scope, whole(reader, requested["scope"], "s6.scope", request.package_id), "request_scope_mismatch")
    frontier = _frontier(reader, data["frontier"], scope, anchor)
    _disclosure(reader, data["disclosure"], audience, scope, anchor)
    cutoff = requested["cutoff_requirement"]
    if cutoff["kind"] == "at_frontier":
        _same(frontier, whole(reader, cutoff["frontier"], "s6.frontier", request.package_id), "request_cutoff_mismatch")
    roster = requested["roster"]
    roles = {entry["key"]: entry for entry in data["roles"]}
    if roster["extent"] == "closed":
        reader.read(roster["basis"], request.package_id)
        if set(roles) != set(roster["keys"]):
            raise ResolutionError("closed_roster_mismatch")
    elif not set(roles) <= set(roster["known_keys"]):
        raise ResolutionError("limited_roster_mismatch")
    claims = {}
    for entry in roles.values():
        for ref in entry.get("claims", ()):
            item = whole(reader, ref, "s6.claim", anchor)
            # Claims are owned by the frozen view in which they were authored.
            if item.package_id != view.package_id:
                raise ResolutionError("claim_owner_mismatch")
            item_data = item.value["payload"]
            _same(scope, whole(reader, item_data["scope"], "s6.scope", item.package_id), "claim_scope_mismatch")
            claims[identity(item)] = item
        if entry["state"] == "excluded":
            reader.read(entry["basis"], anchor)
        if entry["state"] == "gap" and "basis" in entry["gap"]:
            reader.read(entry["gap"]["basis"], anchor)
    return request, frontier, scope, audience, tuple(claims.values())


def read_view(reader, view_ref, anchor=None):
    view = whole(reader, view_ref, "s6.view", anchor)
    return view, *_read_view(reader, view)


def select(account, selection_ref):
    """Check the explicitly selected immutable view or preserve its recorded hold."""
    reader = account.reader()
    assessment = whole(reader, selection_ref, "s6.selection")
    data = assessment.value["payload"]
    try:
        request = whole(reader, data["request"], "s6.request", assessment.package_id)
        requested = request.value["payload"]
        scope = whole(reader, requested["scope"], "s6.scope", request.package_id)
        frontier = _frontier(reader, data["frontier"], scope, assessment.package_id)
        for reference in data["examined"]:
            reader.read(reference, assessment.package_id)
        result = data["result"]
        if result["state"] == "held":
            if "basis" in result["gap"]:
                reader.read(result["gap"]["basis"], assessment.package_id)
            return Selection("held", assessment, issue=result["gap"]["reason"])
        view, selected_request, actual, _, _, claims = read_view(reader, result["view"], assessment.package_id)
        _same(selected_request, request, "selection_request_mismatch")
        _same(actual, frontier, "selection_frontier_mismatch")
        return Selection("selected", assessment, view, claims)
    except ResolutionError as exc:
        return Selection("held", assessment, issue=exc.code)


def _measurement(reader, claim, scope, basis, value):
    anchor = claim.package_id
    result_ref = basis["result"]
    result = whole(reader, {k: v for k, v in result_ref.items() if k != "selector"}, "s4.result", anchor)
    payload = result.value["payload"]
    upstream_scope = whole(reader, payload["scope"], "s4.scope", result.package_id)
    actual_scope = upstream_scope.value["payload"]
    if value["quantity"] != actual_scope["quantity"] or value["unit"] != actual_scope["units"]:
        raise ResolutionError("quantity_or_unit_mismatch")
    if payload["outcome"]["tag"] != "defined":
        raise ResolutionError("measurement_not_defined")
    measured = (reader.read(result_ref, anchor).value if "selector" in result_ref
                else payload["outcome"]["value"])
    if "value" in measured and "key" in measured:
        measured = measured["value"]
    if value["kind"] == "point":
        matched = codec.read_number(measured) == codec.read_number(value["number"])
    else:
        expected_kind = {
            "s6.interval.outer": "outer_interval", "s6.interval.sampling": "sampling_interval",
        }.get(value["interpretation"]["name"])
        matched = (expected_kind is not None and measured.get("value_kind") == expected_kind
                   and all(codec.read_number(measured[k]) == codec.read_number(value[k]) for k in ("lower", "upper")))
    if not matched:
        raise ResolutionError("measurement_value_mismatch")
    subjects = [reader.read(ref, scope.package_id) for ref in scope.value["payload"]["subjects"]]
    if not any(identity(item) == identity(upstream_scope) for item in subjects):
        raise ResolutionError("measurement_scope_unbound")
    qualifications = tuple(reader.read(ref, anchor) for ref in basis["qualification"])
    if not qualifications:
        raise ResolutionError("measurement_qualification_unavailable")
    return result, qualifications


def _finding(reader, claim, scope, basis, value, kind):
    assessment = whole(reader, basis["assessment"], "s5.assessment", claim.package_id)
    data = assessment.value["payload"]
    question = whole(reader, data["question"], "s5.question", assessment.package_id)
    subjects = [reader.read(ref, scope.package_id) for ref in scope.value["payload"]["subjects"]]
    if not any(identity(item) == identity(question) for item in subjects):
        raise ResolutionError("finding_scope_unbound")
    if kind == "registration":
        observed = data["registration"]
        if observed["state"] == "assessed":
            registration = whole(reader, observed["registration"], "s5.registration", assessment.package_id)
            if registration.value["payload"]["determination"] != value:
                raise ResolutionError("registration_mismatch")
            return assessment, (registration,)
        if observed["state"] != "unresolved" or value != "unresolved" or basis["support"]["state"] != "gap":
            raise ResolutionError("registration_unestablished")
        return assessment, ()
    axis = data["decision"]
    if axis["state"] != "completed":
        raise ResolutionError("decision_unestablished")
    decision_ref = basis["decision"]
    selected = whole(reader, {k: v for k, v in decision_ref.items() if k != "selector"},
                     "s5.decision", claim.package_id)
    expected = whole(reader, axis["decision"], "s5.decision", assessment.package_id)
    _same(selected, expected, "decision_identity_mismatch")
    decision = selected.value["payload"]
    if decision["outcome"]["state"] != value:
        raise ResolutionError("verdict_mismatch")
    work = whole(reader, decision["work"], "s3.diagnostic", selected.package_id).value["payload"]
    if work["code"] != "s5.work.result":
        raise ResolutionError("decision_work_unestablished")
    try:
        event = json.loads(work["details"])
        observed = event["decision"]
        if event["state"] != "evaluated" or observed["state"] != value:
            raise ResolutionError("decision_work_mismatch")
    except (KeyError, TypeError, ValueError) as exc:
        if isinstance(exc, ResolutionError):
            raise
        raise ResolutionError("decision_work_unestablished") from exc
    if "selector" in decision_ref:
        reader.read(decision_ref, claim.package_id)
    return assessment, (selected,)


def check_lineage(reader, view_ref, claim_ref, qualification, anchor=None):
    """Check identity and typed value first, then apply installed scope qualification."""
    view, _, frontier, scope, _, claims = read_view(reader, view_ref, anchor)
    claim = whole(reader, claim_ref, "s6.claim", anchor)
    if identity(claim) not in {identity(item) for item in claims}:
        raise ResolutionError("claim_not_in_view")
    data = claim.value["payload"]
    basis, value, kind = data["basis"], data["value"], data["claim_kind"]
    if "source_frontier" in data:
        frontier = _frontier(reader, data["source_frontier"], scope, claim.package_id)
    for reference in data["qualifiers"]:
        reader.read(reference, claim.package_id)
    if kind == "measurement":
        source, support = _measurement(reader, claim, scope, basis, value)
    elif kind in {"verdict", "registration"}:
        source, support = _finding(reader, claim, scope, basis, value, kind)
    else:
        raise ResolutionError("unsupported_lineage_claim")
    if not callable(qualification):
        raise ResolutionError("lineage_qualification_unavailable")
    if qualification(reader, view, claim, source, support, frontier) is not True:
        raise ResolutionError("lineage_qualification_unestablished")
    return claim
