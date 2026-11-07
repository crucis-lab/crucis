
"""Admit and record S5 assessments through an explicit S3 journal."""

from dataclasses import dataclass, replace
from hashlib import sha256
import json
import re
from threading import RLock
from uuid import UUID, uuid4

from crucis_causal.execution import api
from crucis_causal.execution.codec import loads
from crucis_causal.execution.journal import delta_binding
from crucis_causal.execution.model import Builder, canonical, digest, scope

from .planning import RuleDescriptor, RuleRegistry, prepare
from .resolution import pin


def _key(account, invocation, phase):
    raw = canonical(["s5.work", account, invocation, phase])
    return str(UUID(bytes=sha256(raw).digest()[:16], version=4))


@dataclass(frozen=True, slots=True)
class Evaluator:
    descriptor: RuleDescriptor
    implementation: bytes
    evaluate: object

    def __post_init__(self):
        if not isinstance(self.descriptor, RuleDescriptor) or not callable(self.evaluate):
            raise TypeError("s5.evaluator_required")
        if (type(self.implementation) is not bytes
                or sha256(self.implementation).hexdigest() != self.descriptor.implementation_digest):
            raise ValueError("s5.evaluator_implementation_mismatch")


@dataclass(frozen=True, slots=True)
class Work:
    invocation: str
    basis_digest: str | None
    state: str
    occurrence: str | None = None
    event_bytes: bytes | None = None
    issues: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Effect:
    state: str
    issue: str | None = None
    receipt: bytes | None = None
    journal_view: api.PinnedView | None = None
    event_id: str | None = None
    event_bytes: bytes | None = None


class Coordinator:
    def __init__(self, journal, account, context, evaluators, *, checkpoint=None):
        evaluators = tuple(evaluators)
        self._evaluators = {(item.descriptor.name, item.descriptor.version): item for item in evaluators}
        self._registry = RuleRegistry(item.descriptor for item in evaluators)
        self._journal = journal
        self._account = canonical(account)
        self._context = context
        self._checkpoint = checkpoint
        self._pending = {}
        self._lock = RLock()

    @property
    def account(self):
        return json.loads(self._account)

    def _head(self):
        found = self._journal.head(self.account, self._context)
        return found.value if found.state == "completed" else None

    def _bind(self, event):
        account = self.account
        invocation, phase = event["invocation"], event["phase"]
        builder = Builder("S5 finding journal",
                          producer_id=_key(account, "finding-recorder", "component"))
        ident = _key(account, invocation, phase)
        builder.add("diagnostic", {"code": "s5.work." + phase, "scope": scope(account),
                                   "details": canonical(event).decode("utf-8"), "evidence": []},
                    record_id=ident)
        delta = api.CommitDelta(tuple(builder._records.values()))
        rev = event["previous_revision"]
        expected = digest(canonical({"account": account, "expected_revision": rev,
                                     "delta": delta_binding(delta)}))
        effect_phase = phase + ".tx"
        if phase == "result":
            effect_phase += "." + rev
        return ident, _key(account, invocation, effect_phase), delta, expected

    def _append(self, event):
        ident, transaction, delta, expected = self._bind(event)
        result = self._journal.append(self.account, event["previous_revision"], transaction,
                                      delta, self._context)
        if result.state == "completed" and result.value.binding_digest == expected:
            receipt = canonical(result.value.receipt)
            return Effect("committed", receipt=receipt, event_id=ident), result.value.head
        issue = result.issues[0].code if result.issues else "s5.commit_unconfirmed"
        state = ("disputed" if issue == "s3.transaction_binding_conflict"
                 else "unresolved" if issue in {"s3.journal_commit_unconfirmed", "s5.commit_unconfirmed"}
                 else "held")
        return Effect(state, issue), None

    def _find(self, head, invocation, phase):
        ident = _key(self.account, invocation, phase)
        for record in head.snapshot.records:
            if record["id"] != ident:
                continue
            payload = record["payload"]
            if record["record_type"] != "s3.diagnostic" or payload["code"] != "s5.work." + phase:
                raise ValueError("s5.journal_event_contract")
            raw = payload["details"].encode("utf-8")
            event = json.loads(raw)
            if raw != canonical(event) or event["invocation"] != invocation or event["phase"] != phase:
                raise ValueError("s5.journal_event_contract")
            return event
        return None

    def _lookup(self, head, event):
        ident, transaction, _, expected = self._bind(event)
        result = self._journal.lookup_transaction(self.account, transaction, expected, self._context)
        if result.state != "completed":
            return Effect("unresolved", "s5.commit_lookup_unresolved")
        lookup = result.value
        if lookup.state == "committed":
            return Effect("committed", receipt=canonical(lookup.commit), journal_view=head.snapshot,
                          event_id=ident, event_bytes=canonical(event))
        return Effect(lookup.state, "s5.commit_" + lookup.state)

    def _pause(self, label):
        if self._checkpoint is not None:
            self._checkpoint(label)

    def execute(self, ref, invocation, view):
        if not isinstance(invocation, str) or re.fullmatch(r"[a-zA-Z0-9._-]{1,128}", invocation) is None:
            raise ValueError("s5.invocation_id")
        prepared = prepare(ref, view, self._registry)
        basis = prepared.basis_digest
        if prepared.state != "ready":
            return Work(invocation, basis, "held", issues=prepared.issues)
        head = self._head()
        if head is None:
            return Work(invocation, basis, "held", issues=("s5.journal_head_unavailable",))
        if self._find(head, invocation, "hold") is not None:
            return Work(invocation, basis, "held", issues=("s5.invocation_already_recorded",))
        previous = self._find(head, invocation, "intent")
        if previous is not None:
            code = "s5.invocation_already_admitted" if previous["basis"] == basis else "s5.invocation_basis_conflict"
            return Work(invocation, basis, "held", issues=(code,))
        with self._lock:
            if len(self._pending) >= view.limits.wire.records:
                return Work(invocation, basis, "held", issues=("s5.work_capacity",))
        claim = uuid4().hex
        rule = prepared.rule.value["payload"]["definition"]
        event = {"invocation": invocation, "basis": basis, "claim": claim,
                 "assessment": list(pin(prepared.assessment)), "rule": list(pin(prepared.rule)),
                 "phase": "intent", "previous_revision": head.revision}
        outcome, intent = self._append(event)
        if intent is None:
            return Work(invocation, basis, outcome.state, issues=(outcome.issue,))
        self._pause("after_intent")
        occurrence = _key(self.account, invocation, "occurrence." + claim)
        entry = {**event, "phase": "entry", "previous_revision": intent.revision, "occurrence": occurrence}
        outcome, entered = self._append(entry)
        if entered is None:
            return Work(invocation, basis, outcome.state, issues=(outcome.issue,))
        self._pause("after_entry")
        evaluator = self._evaluators[(rule["name"], rule["version"])]
        try:
            decision = evaluator.evaluate(prepared)
            if type(decision) is not bytes or len(decision) > 16384:
                raise ValueError("s5.decision_draft_limit")
            value = loads(decision, prepared.limits.wire.execution_limits())
            if (canonical(value) != decision or not isinstance(value, dict)
                    or value.get("state") not in {"met", "missed", "inconclusive", "held"}
                    or not isinstance(value.get("trace"), list)):
                raise ValueError("s5.decision_draft_contract")
            state = "evaluated" if value["state"] != "held" else "evaluated_hold"
        except Exception:
            # Native exception text has no place in the journal.
            value, state = {"state": "failed", "reason": "evaluator_failed"}, "failed"
        recorded = {**entry, "phase": "result", "entry_revision": entered.revision,
                    "previous_revision": entered.revision, "decision": value, "state": state}
        work = Work(invocation, basis, state, occurrence, canonical(recorded))
        with self._lock:
            self._pending[invocation] = work
        return work

    def record(self, work):
        if not isinstance(work, Work) or work.event_bytes is None:
            return Effect("held", "s5.observed_work_required")
        head = self._head()
        if head is None:
            return Effect("unresolved", "s5.journal_head_unavailable")
        event = json.loads(work.event_bytes)
        if (event.get("invocation"), event.get("basis"), event.get("occurrence"), event.get("state")) != (
                work.invocation, work.basis_digest, work.occurrence, work.state):
            return Effect("held", "s5.observed_work_required")
        previous = self._find(head, work.invocation, "result")
        if previous is not None:
            if canonical(previous) != work.event_bytes:
                return Effect("disputed", "s5.work_conflict")
            effect = self._lookup(head, previous)
        else:
            with self._lock:
                if self._pending.get(work.invocation) is not work:
                    return Effect("held", "s5.observed_work_required")
            effect, _ = self._append(event)
        if effect.state == "committed":
            with self._lock:
                self._pending.pop(work.invocation, None)
        return effect

    def reprepare_record(self, work):
        """Rebind the same observation after confirmed absence on a stale head."""
        with self._lock:
            if not isinstance(work, Work) or self._pending.get(work.invocation) is not work:
                return None
            head = self._head()
            if head is None or self._find(head, work.invocation, "result") is not None:
                return None
            event = json.loads(work.event_bytes)
            if event["previous_revision"] == head.revision:
                return work
            if self._lookup(head, event).state != "not_committed":
                return None
            revised = replace(work, event_bytes=canonical({**event, "previous_revision": head.revision}))
            self._pending[work.invocation] = revised
            return revised

    def record_hold(self, ref, invocation, view):
        prepared = prepare(ref, view, self._registry)
        if prepared.state != "held" or not prepared.basis_digest:
            return Effect("held", "s5.prepared_hold_required")
        if not isinstance(invocation, str) or re.fullmatch(r"[a-zA-Z0-9._-]{1,128}", invocation) is None:
            raise ValueError("s5.invocation_id")
        head = self._head()
        if head is None:
            return Effect("unresolved", "s5.journal_head_unavailable")
        if self._find(head, invocation, "intent") is not None:
            return Effect("disputed", "s5.invocation_already_admitted")
        old = self._find(head, invocation, "hold")
        if old is not None:
            return (self._lookup(head, old) if old["basis"] == prepared.basis_digest
                    else Effect("disputed", "s5.work_conflict"))
        effect, _ = self._append({"invocation": invocation, "phase": "hold", "basis": prepared.basis_digest,
                                  "assessment": list(pin(prepared.assessment)),
                                  "reasons": list(prepared.issues), "previous_revision": head.revision})
        return effect

    def recover(self, invocation, basis_digest):
        head = self._head()
        if head is None:
            return Effect("unresolved", "s5.journal_head_unavailable")
        hold = self._find(head, invocation, "hold")
        if hold is not None:
            if hold["basis"] != basis_digest:
                return Effect("disputed", "s5.work_basis_conflict")
            return self._lookup(head, hold)
        seen = [self._find(head, invocation, phase) for phase in ("intent", "entry", "result")]
        if not any(seen):
            return Effect("unresolved", "s5.no_intent_observed")
        if seen[0] is None or seen[2] is not None and seen[1] is None:
            return Effect("disputed", "s5.work_history_conflict")
        latest = None
        for event, state in zip(seen, ("intent_observed", "entry_observed", "recorded")):
            if event is None:
                break
            if any(event[key] != seen[0][key] for key in ("claim", "assessment", "rule")) or event["basis"] != basis_digest:
                return Effect("disputed", "s5.work_basis_conflict")
            if ("occurrence" in event and event["occurrence"] !=
                    _key(self.account, invocation, "occurrence." + event["claim"])):
                return Effect("disputed", "s5.work_occurrence_conflict")
            latest = self._lookup(head, event)
            if latest.state != "committed":
                return latest
            last_state = state
        return replace(latest, state=last_state)
