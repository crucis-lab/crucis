"""Small S7 carrier over the existing S3 journal and receipt bindings."""
import json
from uuid import UUID, uuid5

from crucis_causal.execution import api
from crucis_causal.execution.model import Builder, canonical, scope
from crucis_causal.reporting.recording import RecordIntent, _bound, record, lookup_record

from .codec import Limits


def identity_for(account, key, purpose):
    value = uuid5(UUID(account["target"]), f"s7:{key}:{purpose}")
    return str(UUID(bytes=value.bytes, version=4))


def prepare_event(head, transaction, record_id, code, event, limits=Limits()):
    if not isinstance(head, api.JournalHead) or str(UUID(transaction)) != transaction:
        raise ValueError("journal_intent_binding_required")
    raw = canonical(event)
    if len(raw) > limits.wire.scalar_bytes:
        raise ValueError("journal_record_scalar_limit")
    builder = Builder("S7 scoped recorder",
                      producer_id=identity_for(head.account, transaction, "recorder"))
    builder.add("diagnostic", {"code": code, "scope": scope(head.account),
                               "details": raw.decode("utf-8"), "evidence": []}, record_id=record_id)
    delta = api.CommitDelta(tuple(builder._records.values()))
    return RecordIntent(canonical(head.account), head.revision, transaction,
                        canonical(list(delta.records)), canonical(_bound(head.account, head.revision, delta)))


def find_event(head, record_id, code):
    for row in head.snapshot.records:
        if row["id"] == record_id:
            body = row["payload"]
            if row["record_type"] != "s3.diagnostic" or body["code"] != code:
                raise ValueError("journal_event_binding_conflict")
            raw = body["details"].encode("utf-8")
            value = json.loads(raw)
            if canonical(value) != raw:
                raise ValueError("journal_event_binding_conflict")
            return value
    return None


def reopen_event(head, journal, context, transaction, record_id, code):
    observed = find_event(head, record_id, code)
    if observed is None:
        return None, None
    revision = observed["previous_revision"]
    earlier = api.JournalHead(head.account, revision, head.snapshot)
    intent = prepare_event(earlier, transaction, record_id, code, observed)
    return observed, lookup_record(intent, journal, context)
