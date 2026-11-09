"""S6 replay delegates to the qualified upstream work coordinators."""
from dataclasses import dataclass
import json

from crucis_causal.finding.planning import prepare as prepare_finding
from crucis_causal.finding.work import Coordinator as FindingCoordinator
from crucis_causal.measurement.planning import plan as plan_measurement
from crucis_causal.measurement.reproduction import ExactComparator, ReplayGoal, compare
from crucis_causal.measurement.work import Coordinator as MeasurementCoordinator

from . import codec
from .resolution import ResolutionError, identity, whole

DECISION = "s6.check.decision_replay"
MEASUREMENT = "s6.check.measurement_replay"


@dataclass(frozen=True, slots=True)
class ReplayPlan:
    method: str
    request_bytes: bytes
    parameters_bytes: bytes
    basis: str
    original_invocation: str
    evidence: object
    registry: object


@dataclass(frozen=True, slots=True)
class ReplayObservation:
    state: str
    invocation: str
    basis: str
    reason: str = ""


@dataclass(frozen=True, slots=True)
class ReplayComparison:
    state: str
    method: str
    parameters: bytes
    original: str | None = None
    replay: str | None = None
    observation_pins: tuple = ()
    reason: str = ""
    evidence_views: tuple = ()


def _basis(method, request, evidence, registry):
    if method == DECISION:
        prepared = prepare_finding(request, evidence, registry)
        return prepared.basis_digest if prepared.state == "ready" else None
    if method == MEASUREMENT:
        prepared = plan_measurement(request, evidence, registry)
        return prepared.basis_digest if prepared.outputs else None
    raise ResolutionError("replay_method_unqualified")


def _parameters(method, parameters):
    if method == DECISION:
        if (parameters.keys() != {"comparison", "roles"} or parameters["comparison"] != "exact_trace"
                or parameters["roles"] != ["operands", "outcome", "trace"]):
            raise ResolutionError("decision_trace_roles_unqualified")
        return None
    if method == MEASUREMENT:
        if (parameters.keys() != {"comparison", "boundary", "output", "diagnostics", "compare_undefined"}
                or parameters["comparison"] != "s4_exact" or parameters["boundary"] != "selected_roles"
                or parameters["compare_undefined"] is not False):
            raise ResolutionError("measurement_comparator_unqualified")
        return ExactComparator(parameters["output"], tuple(parameters["diagnostics"]))
    raise ResolutionError("replay_method_unqualified")


def prepare_replay(method, request, evidence, registry, parameters, original_invocation, original_basis):
    _parameters(method, parameters)
    basis = _basis(method, request, evidence, registry)
    if basis is None:
        raise ResolutionError("replay_basis_unavailable")
    if basis != original_basis:
        raise ResolutionError("replay_basis_mismatch")
    return ReplayPlan(method, codec.canonical(request), codec.canonical(parameters), basis,
                      original_invocation, evidence, registry)


def _require_service(plan, service):
    expected = FindingCoordinator if plan.method == DECISION else MeasurementCoordinator
    if not isinstance(service, expected):
        raise ResolutionError("qualified_replay_coordinator_required")


def execute_replay(plan, invocation, coordinator):
    """Explicitly admit, execute and record one distinct upstream work occurrence."""
    _require_service(plan, coordinator)
    if invocation == plan.original_invocation:
        raise ResolutionError("separate_replay_invocation_required")
    request = json.loads(plan.request_bytes)
    if _basis(plan.method, request, plan.evidence, plan.registry) != plan.basis:
        raise ResolutionError("replay_basis_mismatch")
    work = coordinator.execute(request, invocation, plan.evidence)
    if work.basis_digest != plan.basis:
        return ReplayObservation("held", invocation, plan.basis, "replay_basis_mismatch")
    completed = "evaluated" if plan.method == DECISION else "completed"
    if work.state != completed:
        return ReplayObservation(work.state, invocation, plan.basis, "upstream_work_unestablished")
    result = coordinator.record(work)
    return ReplayObservation(result.state, invocation, plan.basis)


def recover_replay(plan, invocation, coordinator):
    _require_service(plan, coordinator)
    return coordinator.recover(invocation, plan.basis)


def _evidence(recovered, decision):
    view = recovered.journal_view if decision else recovered.evidence_view
    record = recovered.event_id if decision else recovered.evidence_record_id
    if view is None or record is None:
        raise ResolutionError("replay_journal_evidence_unavailable")
    return (view.package_id, view.digest["value"], record), view


def compare_replay(plan, observation, original, replay):
    """Read the original and replay journals and return a scoped comparison."""
    _require_service(plan, original)
    _require_service(plan, replay)
    parameters = json.loads(plan.parameters_bytes)
    comparator = _parameters(plan.method, parameters)
    if observation.invocation == plan.original_invocation or observation.basis != plan.basis:
        return ReplayComparison("held", plan.method, plan.parameters_bytes, reason="replay_binding_mismatch")
    left = recover_replay(plan, plan.original_invocation, original)
    right = recover_replay(plan, observation.invocation, replay)
    if left.state != "recorded" or right.state != "recorded":
        return ReplayComparison("held", plan.method, plan.parameters_bytes, reason="replay_work_unavailable")
    is_decision = plan.method == DECISION
    evidence, views = zip(*(_evidence(item, is_decision) for item in (left, right)))
    if not is_decision:
        goal = ReplayGoal.bind(json.loads(plan.request_bytes), plan.original_invocation,
                               observation.invocation, plan.basis, observation.basis, comparator)
        result = compare(goal, plan.evidence, plan.registry, original, replay)
        state = {"agreement": "passed", "disagreement": "failed"}.get(result.state, "held")
        return ReplayComparison(state, plan.method, plan.parameters_bytes,
                                result.original_occurrence, result.replay_occurrence, evidence, result.reason, views)
    a, b = json.loads(left.event_bytes), json.loads(right.event_bytes)
    if (a["occurrence"] == b["occurrence"] or a["basis"] != b["basis"]
            or a["rule"] != b["rule"] or a["assessment"] != b["assessment"]
            or a["state"] != "evaluated" or b["state"] != "evaluated"):
        return ReplayComparison("held", plan.method, plan.parameters_bytes, reason="decision_replay_basis_mismatch")
    state = "passed" if a["decision"] == b["decision"] else "failed"
    return ReplayComparison(state, plan.method, plan.parameters_bytes,
                            a["occurrence"], b["occurrence"], evidence, evidence_views=views)


def validate_comparison(comparison, method, reader, subject, parameters, observations, anchor):
    """Bind a scoped comparison to the exact checked subject and supplied observations."""
    if (not isinstance(comparison, ReplayComparison) or comparison.method != method
            or comparison.parameters != codec.canonical(parameters)
            or comparison.state not in {"passed", "failed"}):
        raise ResolutionError("replay_comparison_unavailable")
    if subject["kind"] != "record" or [row["key"] for row in observations] != ["original", "replay"]:
        raise ResolutionError("replay_observation_roles")
    original, replayed = [whole(reader, row["ref"], "s3.diagnostic", anchor) for row in observations]
    if (identity(original), identity(replayed)) != comparison.observation_pins:
        raise ResolutionError("replay_observation_mismatch")
    claim = whole(reader, subject["ref"], "s6.claim", anchor)
    data = claim.value["payload"]
    if method == DECISION and data["claim_kind"] == "verdict":
        decision = data["basis"]["decision"]
        source = whole(reader, {k: v for k, v in decision.items() if k != "selector"},
                       "s5.decision", claim.package_id)
        work = source.value["payload"]["work"]
        original_work = whole(reader, work, "s3.diagnostic", source.package_id)
    elif method == MEASUREMENT and data["claim_kind"] == "measurement":
        result = data["basis"]["result"]
        source = whole(reader, {k: v for k, v in result.items() if k != "selector"},
                       "s4.result", claim.package_id)
        origin = source.value["payload"]["origin"]
        if origin["origin_kind"] != "computed" or origin["emission_key"] != parameters["output"]:
            raise ResolutionError("measurement_replay_subject_mismatch")
        calculation = whole(reader, origin["calculation"], "s4.calculation", source.package_id)
        candidates = [reader.read(ref, calculation.package_id) for ref in calculation.value["payload"]["observations"]]
        if len(candidates) != 1 or candidates[0].contract["name"] != "s3.diagnostic":
            raise ResolutionError("measurement_replay_basis_unavailable")
        original_work = candidates[0]
    else:
        raise ResolutionError("replay_subject_contract")
    if original_work.record_id != original.record_id or original_work.selected_bytes != original.selected_bytes:
        raise ResolutionError("replay_subject_basis_mismatch")
    return comparison.state
