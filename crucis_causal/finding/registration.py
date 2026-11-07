
"""Scoped commitment and exposure assessments (DLV-08/09)."""

from dataclasses import dataclass
from datetime import datetime
import re

from crucis_causal.execution.api import ReadCapability, supplied_read
from crucis_causal.execution.model import canonical

from .binding import Dependencies, contract, local, record
from .codec import FORMAT, dumps, inspect
from .resolution import ResolutionError, ResolvedView, pin, resolve, whole


_TIME = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z", re.ASCII)


@dataclass(frozen=True, slots=True)
class TimeWindow:
    clock: str
    first: str
    last: str

    def bounds(self):
        if not self.clock or not all(_TIME.fullmatch(value) for value in (self.first, self.last)):
            raise ValueError("s5.comparable_time_required")
        a, b = (datetime.fromisoformat(value[:-1] + "+00:00") for value in (self.first, self.last))
        if a > b:
            raise ValueError("s5.time_window_order")
        return a, b


@dataclass(frozen=True, slots=True)
class RegistrationFacts:
    rule_pin: tuple
    question_pin: tuple
    commitment: TimeWindow
    exposure: TimeWindow
    conformance: str
    allowed_amendment: str = "none"


@dataclass(frozen=True, slots=True)
class RegistrationPolicy:
    name: str
    version: str
    check: object


@dataclass(frozen=True, slots=True)
class RegistrationDraft:
    status: str
    reason: str
    evidence: tuple[tuple, ...] = ()
    decision: tuple | None = None


def chronology(facts):
    if facts.conformance not in ("established", "contradicted", "unresolved"):
        return "unresolved", "conformance_unresolved"
    if facts.allowed_amendment not in ("none", "established"):
        return "unresolved", "amendment_unestablished"
    try:
        c_low, c_high = facts.commitment.bounds()
        e_low, e_high = facts.exposure.bounds()
    except (TypeError, ValueError):
        return "unresolved", "chronology_unresolved"
    if facts.commitment.clock != facts.exposure.clock:
        return "unresolved", "incomparable_clocks"
    if e_high < c_low:
        return "exploratory", "commitment_after_exposure"
    if c_high < e_low and facts.conformance == "established":
        return "confirmatory", "prior_commitment_and_conformance"
    if facts.conformance == "contradicted":
        return "disputed", "conformance_contradicted"
    return "unresolved", "ordering_or_conformance_unresolved"


def assess_registration(target, policy, resolved_view, read_context):
    """Check an explicit policy over a target and caller-selected evidence.

    The installed policy interprets authenticated material. Core checks exact
    target pins, access, and conservative time-window ordering.
    """
    if (not isinstance(policy, RegistrationPolicy) or not callable(policy.check)
            or not isinstance(resolved_view, ResolvedView) or not isinstance(read_context, ReadCapability)):
        raise TypeError("s5.registration_policy_and_read_context_required")
    if not isinstance(target, dict) or target.keys() != {"assessment", "evidence"}:
        return RegistrationDraft("unresolved", "registration_target_required")
    try:
        access = supplied_read({key for key in read_context.packages
                                if read_context.permits(key) and resolved_view.access.permits(key)})
        reader = resolve(resolved_view.snapshot, resolved_view.supplied, access, resolved_view.limits).reader()
        assessment = whole(reader, target["assessment"], "s5.assessment")
        ap = assessment.value["payload"]
        question = whole(reader, ap["question"], "s5.question", assessment.package_id)
        rule = whole(reader, ap["rule"], "s5.rule", assessment.package_id)
        refs = target["evidence"]
        if (not isinstance(refs, (tuple, list)) or not refs
                or len(refs) > resolved_view.limits.wire.collection_items):
            return RegistrationDraft("unresolved", "registration_evidence_required")
        evidence = tuple(reader.read(ref) for ref in refs)
        if len({pin(item) for item in evidence}) != len(evidence):
            return RegistrationDraft("unresolved", "registration_evidence_duplicate")
        decision = None
        if ap["decision"]["state"] == "completed":
            decision = pin(whole(reader, ap["decision"]["decision"], "s5.decision", assessment.package_id))
        facts = policy.check(reader, question, rule, evidence)
        if not isinstance(facts, RegistrationFacts) or (facts.question_pin, facts.rule_pin) != (pin(question), pin(rule)):
            return RegistrationDraft("unresolved", "registration_scope_unestablished")
        state, reason = chronology(facts)
        return RegistrationDraft(state, reason, tuple(pin(item) for item in evidence), decision)
    except ResolutionError as exc:
        return RegistrationDraft("unresolved", exc.code)


def materialize_registration(target, policy, view, read_context, snapshot_id):
    """Freeze a linked status update over the pinned earlier decision."""
    draft = assess_registration(target, policy, view, read_context)
    if draft.status not in {"confirmatory", "exploratory"}:
        raise ResolutionError("registration_status_unestablished")
    access = supplied_read({key for key in read_context.packages
                            if read_context.permits(key) and view.access.permits(key)})
    narrowed = resolve(view.snapshot, view.supplied, access, view.limits)
    reader = narrowed.reader()
    prior = whole(reader, target["assessment"], "s5.assessment")
    payload = prior.value["payload"]
    dependencies = Dependencies(narrowed)

    def rebase(ref, anchor=None):
        return dependencies.selected(reader.read(ref, anchor), ref.get("selector"))

    refs = {key: rebase(payload[key], prior.package_id) for key in ("question", "rule", "basis")}
    basis = whole(reader, payload["basis"], "s5.basis", prior.package_id)
    material = tuple(reader.read(ref) for ref in target["evidence"])
    if tuple(pin(value) for value in material) != draft.evidence:
        raise ResolutionError("registration_evidence_changed")
    # Registration evidence is selected as whole typed records, preserving its
    # original identity and source. Artifact selections are a separate profile.
    if any(not hasattr(value, "contract") for value in material):
        raise ResolutionError("registration_record_required")
    evidence = sorted((dependencies.selected(value) for value in material), key=canonical)
    registration_basis = local("registration-basis", "basis")
    assessment = local("assessment", "assessment")
    history = local("history", "history")
    registration = local("registration", "registration")
    axes = {}
    for key in ("applicability", "execution", "sufficiency", "decision"):
        axis = payload[key]
        axes[key] = {name: rebase(value, prior.package_id) if name in {"basis", "decision"} else value
                     for name, value in axis.items()}
    origin = {"mode": "attributed", "issuer": policy.name}
    rows = [
        record("account", "account", origin=origin, items=[assessment], history=[history]),
        record("assessment", "assessment", **refs, origin=origin, **axes,
               registration={"state": "assessed", "registration": registration}),
        record("history", "history", subject=assessment, related=[dependencies.selected(prior)],
               relationship="update", dimensions=["registration"]),
        record("registration", "registration", question=refs["question"], rule=refs["rule"],
               basis=registration_basis, policy={"name": policy.name, "version": policy.version},
               determination=draft.status, evidence=evidence),
        record("registration-basis", "basis", question=refs["question"], rule=refs["rule"],
               selection=rebase(basis.value["payload"]["selection"], basis.package_id),
               entries=[{"key": f"receipt.{i:05}", "role": "registration",
                         "evidence": {"state": "selected", "reference": ref}}
                        for i, ref in enumerate(evidence)]),
    ]
    audience = rebase(view.snapshot.package["audience"])
    package = {"format": contract(FORMAT), "account_id": view.snapshot.account_id,
               "snapshot_id": snapshot_id, "audience": audience,
               "frontier": [{"key": f"receipt.{i:05}", "position": ref} for i, ref in enumerate(evidence)],
               "roots": [local("account", "account")], "records": rows,
               "dependencies": sorted(dependencies.descriptors.values(), key=lambda row: row["key"])}
    snapshot = inspect(dumps(package, view.limits), view.limits)
    return resolve(snapshot, dependencies.supplied,
                   supplied_read({snapshot_id, *dependencies.supplied}), view.limits)
