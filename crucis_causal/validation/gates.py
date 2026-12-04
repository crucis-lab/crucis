"""Select scoped immutable assessments and account for frozen obligations."""
from dataclasses import dataclass
from fractions import Fraction

from crucis_causal.execution.authority import Authority
from crucis_causal.execution.model import ExecutionError

from .planning import Plan, digest, key

DECISIVE = frozenset({"fires", "clear"})
VERDICTS = DECISIVE | {"inconclusive", "not_checkable", "not_run"}


@dataclass(frozen=True, slots=True)
class Assessment:
    identity: str
    plan_pin: str
    opportunity: str
    cutoff: str
    construction: str
    oracle: str
    verdict: str | None
    obligation: str
    reason: str

    def __post_init__(self):
        for item in (self.identity, self.plan_pin, self.cutoff):
            digest(item)
        key(self.opportunity)
        key(self.reason)
        if self.construction not in {"qualified", "failed", "unresolved"}:
            raise ValueError("invalid_construction")
        if self.oracle not in {"qualified", "unresolved"} or self.verdict not in VERDICTS | {None}:
            raise ValueError("invalid_assessment")
        if self.obligation not in {"passed", "failed", "unresolved"}:
            raise ValueError("invalid_obligation_disposition")


@dataclass(frozen=True, slots=True)
class GateRow:
    key: str
    kind: str
    stratum: str
    required: bool
    selected: Assessment | None
    alternatives: tuple[str, ...] = ()
    independently_qualified: bool = False

    @property
    def state(self):
        return self.selected.obligation if self.selected else "unresolved"


@dataclass(frozen=True, slots=True)
class Count:
    scheduled: int
    qualified: int
    observed: int
    decisive: int
    alarms: int
    clears: int
    holds: int

    @property
    def alarm_fraction(self):
        return Fraction(self.alarms, self.qualified) if self.qualified else None

    @property
    def conditional_alarm_fraction(self):
        return Fraction(self.alarms, self.decisive) if self.decisive else None


@dataclass(frozen=True, slots=True)
class Gate:
    plan_pin: str
    cutoff: str
    state: str
    rows: tuple[GateRow, ...]

    def counts(self, *, kind, stratum):
        rows = tuple(row for row in self.rows if (row.kind, row.stratum) == (kind, stratum))
        qualified = tuple(row for row in rows if row.independently_qualified)
        verdicts = [row.selected.verdict if row.selected else None for row in qualified]
        return Count(len(rows), len(qualified), sum(v is not None for v in verdicts),
                     sum(v in DECISIVE for v in verdicts), verdicts.count("fires"),
                     verdicts.count("clear"), sum(v is not None and v not in DECISIVE for v in verdicts))


def selection_binding(plan, cutoff, choices):
    return {"plan": plan.pin, "frontier": cutoff, "choices": dict(choices)}


def assess_gate(plan: Plan, assessments, cutoff, *, choices=None, precedes=None, authority=None, grant=None):
    """The caller supplies only authorized evidence and an explicit selection decision."""
    digest(cutoff)
    choices = {} if choices is None else dict(choices)
    if choices:
        if not isinstance(authority, Authority):
            raise ValueError("gate_selection_authority_required")
        try:
            authority.check(grant, selection_binding(plan, cutoff, choices))
        except ExecutionError as exc:
            raise ValueError("gate_selection_denied") from exc
    by_key = {row.key: {} for row in plan.opportunities}
    pin = plan.pin
    for item in assessments:
        if not isinstance(item, Assessment) or item.plan_pin != pin or item.opportunity not in by_key:
            raise ValueError("assessment_scope_mismatch")
        if item.cutoff != cutoff and (precedes is None or precedes(item.cutoff, cutoff) is not True):
            raise ValueError("assessment_frontier_unqualified")
        options = by_key[item.opportunity]
        if item.identity in options and options[item.identity] != item:
            raise ValueError("assessment_identity_conflict")
        options[item.identity] = item
    if set(choices) - by_key.keys():
        raise ValueError("unscheduled_selection")
    rows = []
    for opportunity in plan.opportunities:
        options = by_key[opportunity.key]
        selected = None
        if opportunity.key in choices:
            selected = options.get(choices[opportunity.key])
            if selected is None:
                raise ValueError("selected_assessment_unavailable")
        elif len(options) == 1:
            selected = next(iter(options.values()))
        alternatives = tuple(sorted(options)) if len(options) > 1 else ()
        bases = (selected,) if selected else tuple(options.values())
        qualified = bool(bases) and all(item.construction == item.oracle == "qualified" for item in bases)
        rows.append(GateRow(opportunity.key, opportunity.kind, opportunity.role, opportunity.required,
                            selected, alternatives, qualified))
    states = {row.state for row in rows if row.required}
    state = "failed" if "failed" in states else ("passed" if states == {"passed"} else "unresolved")
    return Gate(pin, cutoff, state, tuple(rows))
