"""Exact S6 drafts recorded through the existing S3 journal."""
from dataclasses import dataclass
import json
from uuid import UUID, uuid5

from crucis_causal.execution import api
from crucis_causal.execution.journal import delta_binding
from crucis_causal.execution.model import Builder, canonical, digest, scope

from . import codec
from .resolution import ResolutionError


@dataclass(frozen=True, slots=True)
class RecordIntent:
    account_bytes: bytes
    expected_revision: str
    transaction: str
    records_bytes: bytes
    expected_digest: bytes

    @property
    def account(self):
        return json.loads(self.account_bytes)

    @property
    def delta(self):
        return api.CommitDelta(tuple(json.loads(self.records_bytes)))

    @property
    def binding(self):
        return json.loads(self.expected_digest)


@dataclass(frozen=True, slots=True)
class RecordObservation:
    state: str
    receipt_bytes: bytes | None = None
    issue: str = ""

    @property
    def receipt(self):
        return json.loads(self.receipt_bytes) if self.receipt_bytes is not None else None


def _bound(account, revision, delta):
    return digest(canonical({
        "account": account, "expected_revision": revision, "delta": delta_binding(delta),
    }))


def _identity(transaction, role):
    return str(UUID(bytes=uuid5(transaction, role).bytes, version=4))


def prepare_record(snapshot, head, transaction_id, limits=codec.Limits()):
    """Freeze an exact S6 snapshot in a bounded diagnostic record and pin its delta."""
    if not isinstance(snapshot, codec.Snapshot) or codec.inspect(snapshot.source_bytes, limits) != snapshot:
        raise ResolutionError("verified_snapshot_required")
    if not isinstance(head, api.JournalHead):
        raise ResolutionError("journal_head_required")
    try:
        tx = UUID(transaction_id)
    except (TypeError, ValueError, AttributeError) as exc:
        raise ResolutionError("transaction_identity_required") from exc
    if str(tx) != transaction_id:
        raise ResolutionError("transaction_identity_required")
    detail = canonical({
        "snapshot_id": snapshot.snapshot_id, "pin": codec.pin(snapshot.source_bytes),
        "canonical_snapshot": snapshot.source_bytes.decode("utf-8"),
    })
    if len(detail) > limits.wire.scalar_bytes:
        raise ResolutionError("journal_record_scalar_limit")
    builder = Builder("S6 scoped report recorder", package_id=_identity(tx, "s6-record-carrier"),
                      producer_id=_identity(tx, "s6-recorder"))
    report = builder.add("diagnostic", {
        "code": "s6.record.snapshot", "scope": scope(head.account),
        "details": detail.decode("utf-8"), "evidence": [],
    }, record_id=_identity(tx, "s6-report-record"))
    delta = api.CommitDelta(tuple(builder.package(report)["records"]))
    return RecordIntent(canonical(head.account), head.revision, transaction_id,
                        canonical(list(delta.records)), canonical(_bound(head.account, head.revision, delta)))


def _validate(intent):
    if not isinstance(intent, RecordIntent) or _bound(intent.account, intent.expected_revision, intent.delta) != intent.binding:
        raise ResolutionError("record_binding_mismatch")


def record(intent, journal, write_context):
    _validate(intent)
    result = journal.append(intent.account, intent.expected_revision, intent.transaction, intent.delta, write_context)
    if result.state == "completed" and result.value.binding_digest == intent.binding:
        return RecordObservation("committed", canonical(result.value.receipt))
    issue = result.issues[0].code if result.issues else "s6.record_unconfirmed"
    if issue in {"s3.transaction_binding_conflict", "s3.stale_journal_revision"}:
        return RecordObservation("conflict", issue=issue)
    return RecordObservation("unknown", issue=issue)


def lookup_record(intent, journal, read_context):
    _validate(intent)
    result = journal.lookup_transaction(intent.account, intent.transaction, intent.binding, read_context)
    if result.state != "completed":
        issue = result.issues[0].code if result.issues else "s6.lookup_unconfirmed"
        return RecordObservation("unknown", issue=issue)
    value = result.value
    if value.transaction != intent.transaction or value.binding_digest != intent.binding:
        return RecordObservation("conflict", issue="s6.lookup_binding_mismatch")
    if value.state == "committed" and value.commit["state"] == "known":
        return RecordObservation("committed", canonical(value.commit["value"]))
    return RecordObservation(value.state if value.state != "committed" else "unknown")
