"""Freeze the first offline roster before evaluating a candidate."""
from dataclasses import dataclass
import re

from crucis_causal.execution.model import canonical

from .codec import pin

ROUTE = "s7.route.legacy-k10-k12.real.v1"
TRANSITION = "initial -> final"
CONTROLS = (
    ("k10.strong", "K10", "positive", 2),
    ("k10.clean", "K10", "negative", 0),
    ("k10.weak", "K10", "weak", 1),
    ("k10.boundary", "K10", "boundary", 2),
    ("k10.loss", "K10", "positive", 2),
    ("k10.cross", "K10", "cross_effect", 0),
    ("k12.strong", "K12", "positive", 10),
    ("k12.balanced", "K12", "negative", 10),
    ("k12.weak", "K12", "weak", 10),
    ("k12.zero", "K12", "boundary", 0),
    ("k12.sparse", "K12", "boundary", 2),
    ("k12.failed", "K12", "positive", 10),
)


def key(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9._-]{0,127}", value):
        raise ValueError("invalid_key")
    return value


def digest(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value):
        raise ValueError("digest_required")
    return value


@dataclass(frozen=True, slots=True)
class Opportunity:
    key: str
    kind: str
    role: str
    dose: int
    panel: tuple[str, ...]
    condition: str
    required: bool
    withheld: tuple[str, ...] = ()
    counterpart: str | None = None
    realization_source: str | None = None

    def __post_init__(self):
        for item in (self.key, self.role, self.condition, *self.panel):
            key(item)
        if self.counterpart is not None:
            key(self.counterpart)
        if self.realization_source is not None:
            key(self.realization_source)
        if self.kind not in {"K10", "K12"} or type(self.dose) is not int or not 0 <= self.dose <= 10:
            raise ValueError("invalid_control")
        if type(self.panel) is not tuple or len(self.panel) != 5 or len(set(self.panel)) != 5:
            raise ValueError("five_distinct_scenarios_required")
        if (type(self.required) is not bool or type(self.withheld) is not tuple
                or len(set(self.withheld)) != len(self.withheld) or not set(self.withheld) <= set(self.panel)):
            raise ValueError("invalid_obligation")

    def binding(self):
        return {
            "key": self.key, "kind": self.kind, "role": self.role, "dose": str(self.dose),
            "panel": list(self.panel), "condition": self.condition, "required": self.required,
            "withheld": list(self.withheld),
            **({"counterpart": self.counterpart} if self.counterpart else {}),
            **({"realization_source": self.realization_source} if self.realization_source else {}),
        }


@dataclass(frozen=True, slots=True)
class Plan:
    study: str
    candidate: str
    configuration: str
    freeze_receipt: str
    opportunities: tuple[Opportunity, ...]

    def __post_init__(self):
        key(self.study)
        for value in (self.candidate, self.configuration, self.freeze_receipt):
            digest(value)
        if type(self.opportunities) is not tuple or any(not isinstance(row, Opportunity) for row in self.opportunities):
            raise ValueError("immutable_roster_required")
        rows = {row.key: row for row in self.opportunities}
        if not rows or tuple(rows) != tuple(sorted(rows)) or len(rows) != len(self.opportunities):
            raise ValueError("closed_sorted_roster_required")
        for row in self.opportunities:
            for related in (row.counterpart, row.realization_source):
                if related is not None and (related not in rows or rows[related].panel != row.panel):
                    raise ValueError("unmatched_roster_binding")

    @property
    def pin(self):
        return pin(canonical({
            "study": self.study, "candidate": self.candidate, "configuration": self.configuration,
            "freeze_receipt": self.freeze_receipt, "route": ROUTE, "transition": TRANSITION,
            "policy": "s7.policy.fixed-grid.v1",
            "thresholds": {"k10_pairs": "5", "k10_point": "-0.10", "k10_upper": "0",
                           "k12_flips": "10", "k12_p": "0.05", "bootstrap_seed": "20261014",
                           "bootstrap_draws": "2000", "k10_fixture_tolerance": "1e-12"},
            "opportunities": [row.binding() for row in self.opportunities],
        }))["value"]

    def select(self, opportunity):
        for row in self.opportunities:
            if row.key == opportunity:
                return row
        raise ValueError("unscheduled_opportunity")


def prepare(study, candidate, configuration, freeze_receipt, *, optional_nine=False):
    """Prepare a fixed open fixture roster. A receipt pin is a binding, not chronology proof."""
    panel = tuple(f"scenario.{index}" for index in range(1, 6))
    rows = [
        Opportunity(name, kind, role, dose, panel, name, True,
                    (panel[-1],) if name == "k10.boundary" else panel[1:] if name == "k12.sparse" else (),
                    {"K10": "k10.clean", "K12": "k12.balanced"}[kind]
                    if role in {"positive", "weak"} else None,
                    "k12.strong" if name == "k10.cross" else None)
        for name, kind, role, dose in CONTROLS
    ]
    if optional_nine:
        rows.append(Opportunity("k12.nine", "K12", "boundary", 9, panel, "k12.nine",
                                False, realization_source="k12.failed"))
    return Plan(study, candidate, configuration, freeze_receipt,
                tuple(sorted(rows, key=lambda row: row.key)))


def exposure_status(*, freeze_order, exposure_order, post_exposure_amendment=False):
    """Classify order already qualified by the caller's temporal evidence."""
    if freeze_order is None or exposure_order is None:
        return "unresolved"
    if post_exposure_amendment or exposure_order <= freeze_order:
        return "post_exposure"
    return "prospective_order_only"


def admit_prepared(plan, *, expected_pin, candidate, configuration):
    if (plan.pin, plan.candidate, plan.configuration) != (expected_pin, candidate, configuration):
        raise ValueError("prepared_binding_changed")
    return plan
