"""Observed execution of the pinned local K10/K12 candidate route."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from uuid import uuid4

from crucis_causal import findings
from crucis_causal._support.cc_graph import truth_matrix
from crucis_causal.core.adapter import Capabilities
from crucis_causal.core.battery import Battery, Item
from crucis_causal.core.graph import Graph
from crucis_causal.core.runs import OK, RunRecord
from crucis_causal.execution.authority import Authority
from crucis_causal.execution.model import ExecutionError, canonical
from crucis_causal.metrics.l0 import score_record
from crucis_causal.reporting.recording import record

from .journalio import identity_for, prepare_event, reopen_event
from .inputs import panel_pin
from .planning import ROUTE, key


def candidate_digest():
    root = Path(findings.__file__).parent
    names = ("findings.py", "metrics/l0.py", "controls/effects.py", "trace/stages.py",
             "protocol/thresholds_v1.json", "protocol/kinds.py", "core/graph.py",
             "_support/cc_graph.py", "_support/score/paired.py", "validation/work.py")
    hashes = {name: sha256((root / name).read_bytes()).hexdigest() for name in names}
    return sha256(canonical(hashes)).hexdigest()


def candidate_configuration():
    return sha256(canonical({"route": ROUTE, "arm": "real", "stages": ["initial", "final"]})).hexdigest()


def evaluate_panel(pairs, scratch, *, _enter=None):
    """Run the existing scorer and finding entry point over supplied local fixture stages."""
    if _enter is not None:
        _enter()
    import numpy as np

    root = Path(scratch).resolve(strict=True)
    with TemporaryDirectory(prefix="s7-reference-", dir=root) as workspace:
        items, records, scored = [], [], {}
        for pair in pairs:
            if pair.output is None:
                continue
            n = max(vertex for edges in (pair.truth, pair.initial, pair.output)
                    for edge in edges for vertex in edge) + 1
            path = Path(workspace) / f"{pair.scenario}.npy"
            np.save(path, truth_matrix(pair.truth, n), allow_pickle=False)
            item = Item(pair.scenario, pair.scenario, "s7-controlled", (),
                        (("real", "npy:cc", str(path), "T1"),), n, ("real",))
            row = RunRecord("s7-controlled", pair.scenario, "real", OK, Graph.from_edges(n, pair.output),
                            variants={"initial": Graph.from_edges(n, pair.initial)})
            items.append(item)
            records.append(row)
            scored[(row.item, row.arm)] = score_record(row, item)
        context = {"adapter": SimpleNamespace(capabilities=Capabilities(frozenset(), frozenset({"->"}))),
                   "battery": Battery("s7-fixed", "v1", "development", items), "records": records,
                   "scored": scored, "arms": ("real",), "stage_names": ("initial", "final")}
        return {result["id"]: result for result in findings.evaluate(context) if result["id"] in {"K10", "K12"}}


@dataclass(frozen=True, slots=True)
class WorkIntent:
    plan_pin: str
    opportunity: str
    invocation: str
    input_pin: str
    candidate: str
    configuration: str

    @property
    def binding(self):
        return {"plan_pin": self.plan_pin, "opportunity": self.opportunity, "invocation": self.invocation,
                "input_pin": self.input_pin, "candidate": self.candidate,
                "configuration": self.configuration, "route": ROUTE}


@dataclass(frozen=True, slots=True)
class WorkObservation:
    state: str
    intent: WorkIntent
    occurrence: str | None = None
    result_bytes: bytes | None = None
    issue: str = ""
    evidence: tuple = ()

    @property
    def findings(self):
        return json.loads(self.result_bytes) if self.result_bytes is not None else None


def prepare_work(plan, opportunity, pairs, occurrence_key):
    key(occurrence_key)
    pairs = tuple(pairs)
    row = plan.select(opportunity)
    if tuple(pair.scenario for pair in pairs) != row.panel:
        raise ValueError("panel_binding_mismatch")
    return WorkIntent(plan.pin, opportunity, occurrence_key, panel_pin(pairs),
                      plan.candidate, plan.configuration)


class _EntryUnconfirmed(Exception):
    def __init__(self, issue):
        self.issue = issue


class LocalWork:
    """Inject the actual S3 journal owner and separate execution grant issuer."""

    def __init__(self, journal, account, journal_context, authority: Authority, scratch):
        self.journal = journal
        self._account = canonical(account)
        self.context = journal_context
        self.authority = authority
        self.scratch = scratch

    @property
    def account(self):
        return json.loads(self._account)

    def _id(self, intent, role):
        return identity_for(self.account, intent.invocation, role)

    def _get_head(self):
        value = self.journal.head(self.account, self.context)
        return value.value if value.state == "completed" else None

    def _read(self, head, intent, phase):
        return reopen_event(head, self.journal, self.context, self._id(intent, phase + ".tx"),
                            self._id(intent, phase), "s7.work." + phase)

    def recover(self, intent):
        head = self._get_head()
        if head is None:
            return WorkObservation("unknown", intent, issue="journal_head_unavailable")
        planned, intent_receipt = self._read(head, intent, "intent")
        entered, entry_receipt = self._read(head, intent, "entry")
        result, result_receipt = self._read(head, intent, "result")
        if planned is None and entered is None and result is None:
            return WorkObservation("no_intent_observed", intent)

        previous = None
        evidence = []
        occurrence = self._id(intent, "occurrence")
        for event, receipt, state in (
            (planned, intent_receipt, "intent_observed"),
            (entered, entry_receipt, "entry_observed"),
            (result, result_receipt, "completed"),
        ):
            if event is None:
                if (entered is not None and previous is None) or (result is not None and state != "completed"):
                    return WorkObservation("disputed", intent, issue="work_history_incomplete")
                return WorkObservation(previous, intent, occurrence if previous == "entry_observed" else None,
                                       issue="result_unavailable", evidence=tuple(evidence))
            if (event["binding"] != intent.binding or event["occurrence"] != occurrence
                    or event["claim"] != planned["claim"]):
                return WorkObservation("disputed", intent, issue="work_binding_mismatch")
            if receipt.state != "committed":
                resolution = "disputed" if receipt.state in {"disputed", "conflict"} else "unknown"
                return WorkObservation(resolution, intent, issue="work_receipt_unestablished")
            evidence.append(receipt.receipt_bytes)
            previous = state
        return WorkObservation("completed", intent, occurrence, result["result"].encode("utf-8"),
                               evidence=tuple(evidence))

    def _append(self, head, intent, phase, event):
        prepared = prepare_event(head, self._id(intent, phase + ".tx"), self._id(intent, phase),
                                 "s7.work." + phase, {**event, "previous_revision": head.revision})
        return record(prepared, self.journal, self.context)

    def issue(self, intent, pairs, grant):
        pairs = tuple(pairs)
        if (panel_pin(pairs), candidate_digest(), candidate_configuration()) != (
            intent.input_pin, intent.candidate, intent.configuration,
        ):
            return WorkObservation("disputed", intent, issue="prepared_binding_changed")
        try:
            self.authority.check(grant, intent.binding)
        except ExecutionError as exc:
            return WorkObservation("denied", intent, issue=exc.code)
        head = self._get_head()
        if head is None:
            return WorkObservation("unknown", intent, issue="journal_head_unavailable")
        existing, _ = self._read(head, intent, "intent")
        if existing is not None:
            return self.recover(intent)
        # A fresh claim makes concurrent issuers conflict at the stable S3 transaction key.
        event = {"binding": intent.binding, "claim": uuid4().hex, "occurrence": self._id(intent, "occurrence")}
        planned = self._append(head, intent, "intent", event)
        if planned.state != "committed":
            return WorkObservation(planned.state, intent, issue=planned.issue)
        occurrence = event["occurrence"]
        evidence = [planned.receipt_bytes]

        def enter():
            boundary = self._get_head()
            if boundary is None:
                raise _EntryUnconfirmed("journal_head_unavailable")
            entered = self._append(boundary, intent, "entry", event)
            if entered.state != "committed":
                raise _EntryUnconfirmed(entered.issue)
            evidence.append(entered.receipt_bytes)

        try:
            self.authority.check(grant, intent.binding)
            result = json.dumps(evaluate_panel(pairs, self.scratch, _enter=enter), sort_keys=True,
                                separators=(",", ":"), allow_nan=False).encode("utf-8")
        except _EntryUnconfirmed as exc:
            return WorkObservation("unknown", intent, issue=exc.issue, evidence=tuple(evidence))
        except (ExecutionError, OSError, ValueError) as exc:
            return WorkObservation("entry_observed" if len(evidence) == 2 else "intent_observed",
                                   intent, occurrence if len(evidence) == 2 else None,
                                   issue=type(exc).__name__, evidence=tuple(evidence))
        result_head = self._get_head()
        if result_head is None:
            return WorkObservation("unknown", intent, occurrence, result, "journal_head_unavailable")
        saved = self._append(result_head, intent, "result", {**event, "result": result.decode("utf-8")})
        if saved.state != "committed":
            return WorkObservation(saved.state, intent, occurrence, result, saved.issue, tuple(evidence))
        return self.recover(intent)
