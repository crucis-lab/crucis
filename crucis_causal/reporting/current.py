"""S6 current selection and pointer-effect boundaries for qualified local owners."""
from dataclasses import dataclass

from crucis_causal.execution import api
from crucis_causal.execution.pointer_read import LocalPointerReader, PointerReading
from crucis_causal.measurement.publication import AuthorizedStorage

from .publication import CarrierDraft, read_carrier
from .resolution import ResolutionError


@dataclass(frozen=True, slots=True)
class PointerIntent:
    destination: str
    name: str
    expected_revision: str
    target: CarrierDraft
    commit: api.PublicationReceipt


@dataclass(frozen=True, slots=True)
class PointerEffect:
    state: str
    receipt: object = None
    issue: str = ""


@dataclass(frozen=True, slots=True)
class StatusEvidence:
    """Qualified observation by the explicitly supplied status owner."""
    destination: str
    instance: str
    target: tuple
    boundary: int
    state: str
    reference: tuple


@dataclass(frozen=True, slots=True)
class CurrentAssessment:
    state: str
    target: tuple | None = None
    revision: str | None = None
    boundary: int | None = None
    evidence: tuple = ()
    issue: str = ""


def prepare_pointer(destination, name, revision, target, commit):
    if (not isinstance(target, CarrierDraft) or not isinstance(commit, api.PublicationReceipt)
            or (commit.package_id, commit.digest, commit.commit_state)
            != (target.outer.package_id, target.outer.digest, "committed")):
        raise ResolutionError("pointer_commit_required")
    if not isinstance(revision, str) or not revision.isascii() or not revision.isdecimal():
        raise ResolutionError("pointer_revision_required")
    if revision != "0" and revision.startswith("0"):
        raise ResolutionError("pointer_revision_required")
    read_carrier(target)
    return PointerIntent(destination, name, revision, target, commit)


def advance_pointer(intent, storage):
    if not isinstance(storage, AuthorizedStorage) or storage.store.namespace != intent.destination:
        raise ResolutionError("pointer_owner_mismatch")
    outer = intent.target.outer
    root = outer.package["roots"][0]
    selected = api.PinnedSelection({**root, "binding": "external", "package_id": outer.package_id},
                                   outer, intent.commit)
    result = storage.store.cas_pointer(intent.destination, intent.name, intent.expected_revision, selected,
                                       storage.grants, storage.issue_token, storage.context)
    if result.state == "completed" and isinstance(result.value, api.PointerReceipt):
        value = result.value
        if (value.namespace, value.name, value.previous_revision, value.selection) == (
                intent.destination, intent.name, intent.expected_revision, selected):
            return PointerEffect("applied", value)
        return PointerEffect("unknown", issue="s6.pointer_receipt_mismatch")
    issue = result.issues[0].code if result.issues else "s6.pointer_unconfirmed"
    if issue == "s3.pointer_revision_conflict":
        return PointerEffect("conflict", issue=issue)
    if result.effects and all(effect.boundary == "not_crossed" for effect in result.effects):
        return PointerEffect("denied", issue=issue)
    return PointerEffect("unknown", issue=issue)


def assess_current(before, status, after, *, max_span_ns, status_only=False):
    if not isinstance(before, PointerReading) or not isinstance(after, PointerReading):
        raise ResolutionError("qualified_pointer_observations_required")
    if type(max_span_ns) is not int or max_span_ns <= 0:
        raise ResolutionError("status_freshness_policy_required")
    if before.state != "observed" or after.state != "observed":
        return CurrentAssessment("held", issue="pointer_unavailable")
    same = (before.destination, before.instance, before.name, before.revision, before.target)
    if same != (after.destination, after.instance, after.name, after.revision, after.target):
        return CurrentAssessment("held", issue="pointer_changed")
    if not isinstance(status, StatusEvidence) or not status.reference:
        return CurrentAssessment("held", issue="status_unavailable")
    if (status.destination, status.instance, status.target) != (
            before.destination, before.instance, before.target):
        return CurrentAssessment("held", issue="status_target_mismatch")
    if not before.boundary <= status.boundary <= after.boundary or after.boundary - before.boundary > max_span_ns:
        return CurrentAssessment("held", issue="status_stale")
    required = "status_only_eligible" if status_only else "eligible"
    if status.state != required:
        return CurrentAssessment("held", issue="status_not_established")
    return CurrentAssessment("established", before.target, before.revision, status.boundary, status.reference)


def observe_current(owner, destination, name, access, grant, status_source, *, max_span_ns, status_only=False):
    """Read, consult the qualified status owner, and re-read the same key."""
    if not isinstance(owner, LocalPointerReader) or not callable(status_source):
        raise ResolutionError("pointer_and_status_owner_required")
    before = owner.observe(destination, name, access, grant)
    if before.state != "observed":
        return CurrentAssessment("held", issue="pointer_unavailable")
    status = status_source(before)
    after = owner.observe(destination, name, access, grant)
    return assess_current(before, status, after, max_span_ns=max_span_ns, status_only=status_only)
