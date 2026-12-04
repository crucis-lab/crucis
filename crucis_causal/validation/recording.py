"""Record S7 assessment bytes and admit compatible immutable revisions."""
from dataclasses import dataclass

from crucis_causal.execution.authority import Authority
from crucis_causal.execution.model import ExecutionError
from crucis_causal.reporting.recording import record as append, lookup_record as recover

from . import codec
from .journalio import identity_for, prepare_event
from .resolution import ResolutionError, identity, whole


def prepare_record(snapshot, head, transaction_key, limits=codec.Limits()):
    if not isinstance(snapshot, codec.Snapshot) or codec.inspect(snapshot.source_bytes, limits) != snapshot:
        raise ResolutionError("verified_snapshot_required")
    return prepare_event(head, transaction_key, identity_for(head.account, transaction_key, "snapshot"),
                         "s7.record.snapshot", {"snapshot_id": snapshot.snapshot_id,
                         "pin": codec.pin(snapshot.source_bytes),
                         "snapshot": snapshot.source_bytes.decode("utf-8"),
                         "previous_revision": head.revision}, limits)


@dataclass(frozen=True, slots=True)
class Revision:
    predecessor: tuple
    successor: tuple
    opportunity: tuple
    changed_evidence: tuple
    old_frontier: tuple
    new_frontier: tuple
    change: str


def revision_binding(reader, successor_ref, *, anchor=None):
    successor = whole(reader, successor_ref, "s7.assessment", anchor)
    body = successor.value["payload"]
    if "revision" not in body:
        raise ResolutionError("revision_required")
    revision = body["revision"]
    parent = whole(reader, revision["predecessor"], "s7.assessment", successor.package_id)
    earlier = parent.value["payload"]
    opportunity = whole(reader, body["opportunity"], "s7.opportunity", successor.package_id)
    original = whole(reader, earlier["opportunity"], "s7.opportunity", parent.package_id)
    if identity(original) != identity(opportunity):
        raise ResolutionError("revision_opportunity_mismatch")
    if identity(reader.read(body["audience"], successor.package_id)) != identity(
        reader.read(earlier["audience"], parent.package_id)
    ):
        raise ResolutionError("revision_scope_mismatch")
    if body["adjudication"] != earlier["adjudication"]:
        raise ResolutionError("revision_policy_mismatch")
    old = whole(reader, earlier["frontier"], "s7.frontier", parent.package_id)
    new = whole(reader, body["frontier"], "s7.frontier", successor.package_id)
    old_scope = whole(reader, old.value["payload"]["scope"], "s7.scope", old.package_id)
    new_scope = whole(reader, new.value["payload"]["scope"], "s7.scope", new.package_id)
    if identity(old_scope) != identity(new_scope):
        raise ResolutionError("revision_scope_mismatch")
    evidence = tuple(identity(reader.read(ref, successor.package_id)) for ref in revision["basis"])
    if identity(old) == identity(new) or not evidence:
        raise ResolutionError("reassessment_frontier_required")
    if revision["change"] != "association" and "evaluation" in earlier:
        if ("evaluation" not in body or
                identity(reader.read(body["evaluation"], successor.package_id))
                != identity(reader.read(earlier["evaluation"], parent.package_id))):
            raise ResolutionError("reassessment_occurrence_mismatch")
    return Revision(identity(parent), identity(successor), identity(opportunity), evidence,
                    identity(old), identity(new), revision["change"])


def authority_binding(revision):
    return {
        "predecessor": list(revision.predecessor), "successor": list(revision.successor),
        "opportunity": list(revision.opportunity), "basis": [list(item) for item in revision.changed_evidence],
        "frontier": list(revision.new_frontier), "change": revision.change,
    }


def prepare_reassessment(reader, successor_ref, authority: Authority, grant, qualify_frontier, *, anchor=None):
    revision = revision_binding(reader, successor_ref, anchor=anchor)
    try:
        authority.check(grant, authority_binding(revision))
    except ExecutionError as exc:
        raise ResolutionError("adjudication_denied") from exc
    if qualify_frontier(revision) is not True:
        raise ResolutionError("reassessment_basis_unqualified")
    return revision
