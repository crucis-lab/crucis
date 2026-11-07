
"""Pure exact decision rules over qualified materialized evidence."""

from dataclasses import dataclass
from fractions import Fraction
from operator import eq, ge, gt, le, lt

from crucis_causal.execution.model import canonical
from crucis_causal.measurement.calculation import CalculationHold
from crucis_causal.measurement.procedure_inputs import exact

from .planning import PreparedAssessment


_COMPARE = {"eq": eq, "ge": ge, "gt": gt, "le": le, "lt": lt}


@dataclass(frozen=True, slots=True)
class NumberEvidence:
    form: str
    lower: Fraction
    upper: Fraction | None

    def __post_init__(self):
        if not isinstance(self.lower, Fraction) or (
                self.upper is not None and (not isinstance(self.upper, Fraction) or self.lower > self.upper)):
            raise ValueError("s5.exact_numeric_evidence")
        if self.form in {"point", "sampling_lower", "sampling_upper"} and self.upper != self.lower:
            raise ValueError("s5.exact_point_required")
        if self.form == "outer_bound" and self.upper is None:
            raise ValueError("s5.closed_enclosure_required")
        if self.form == "count" and (
            self.lower.denominator != 1 or self.lower < 0
            or self.upper is not None and self.upper.denominator != 1
        ):
            raise ValueError("s5.count_domain")

    @classmethod
    def point(cls, value, form="point"):
        return cls(form, value, value)


@dataclass(frozen=True, slots=True)
class ClauseResult:
    state: str
    operands: tuple[str, ...]
    reason: str | None = None


def read_measurement(material, operand):
    """Use supported S4 value forms after the preparation policy qualifies scope."""
    if material.contract["name"] != "s4.result":
        raise ValueError("s5.numeric_source_unsupported")
    outcome = material.value["payload"]["outcome"]
    if outcome["tag"] != "defined":
        raise ValueError("s5.numeric_operand_undefined")
    raw, form = outcome["value"], operand["form"]
    try:
        if form == "outer_bound" and raw.get("value_kind") == "outer_interval":
            return NumberEvidence(form, exact(raw["lower"]), exact(raw["upper"]))
        if form == "point":
            return NumberEvidence.point(exact(raw))
    except CalculationHold as exc:
        raise ValueError("s5.numeric_operand_form") from exc
    raise ValueError("s5.numeric_operand_form")


def comparison(operator, threshold, evidence):
    """Return true, false, or inconclusive for a qualified numerical domain."""
    first, last = evidence.lower, evidence.upper
    if operator == "eq":
        if first == last == threshold:
            return "true"
        if first > threshold or last is not None and last < threshold:
            return "false"
        if evidence.form == "count" and threshold.denominator != 1:
            return "false"
        return "inconclusive"
    compare = _COMPARE[operator]
    increasing = operator in {"gt", "ge"}
    low, high = (first, last) if increasing else (last, first)
    if low is not None and compare(low, threshold):
        return "true"
    if high is not None and not compare(high, threshold):
        return "false"
    return "inconclusive"


def _atomic(clause, item, specs, reader):
    key = clause["operand"]
    if item is None or item.material is None:
        return ClauseResult("unresolved", (key,), item.reason if item else "operand_missing")
    spec = specs[key]
    try:
        value = reader(item.material, spec)
        if not isinstance(value, NumberEvidence) or value.form != spec["form"]:
            raise ValueError("s5.numeric_operand_form")
        truth = comparison(clause["operator"], exact(clause["threshold"]), value)
        return ClauseResult(truth, (key,))
    except (ValueError, CalculationHold):
        return ClauseResult("unresolved", (key,), "numeric_evidence_unavailable")


def _combine(kind, children, partial):
    states = {item.state for item in children}
    keys = tuple(sorted({key for item in children for key in item.operands}))
    decisive = "false" if kind == "and" else "true"
    opposite = "true" if kind == "and" else "false"
    if decisive in states and (partial == "decisive" or "unresolved" not in states):
        return ClauseResult(decisive, keys)
    if states == {opposite}:
        return ClauseResult(opposite, keys)
    if "unresolved" in states:
        return ClauseResult("unresolved", keys, "operand_unresolved")
    return ClauseResult("inconclusive", keys)


def _choose(policy, trace):
    if policy["kind"] == "predicate":
        outcome = trace[policy["root"]].state
        if outcome == "inconclusive":
            return {"state": "inconclusive", "branch": "qualified_domain_inconclusive"}
        if outcome == "unresolved":
            return {"state": "held", "reason": trace[policy["root"]].reason}
        return {"state": {"true": "met", "false": "missed"}[outcome]}
    positive, negative = (trace[policy[key]].state for key in ("positive", "negative"))
    if positive == negative == "true":
        return {"state": "held", "reason": "decision_branch_overlap"}
    if "unresolved" in (positive, negative):
        return {"state": "held", "reason": "decision_branch_unresolved"}
    if (positive, negative) == ("true", "false"):
        return {"state": "met"}
    if (positive, negative) == ("false", "true"):
        return {"state": "missed"}
    return {"state": "inconclusive", "branch": "decision_branch_unsettled"}


def evaluate(prepared, evidence_reader=read_measurement):
    """Return canonical decision-draft bytes; no effects or evidence fetch."""
    if not isinstance(prepared, PreparedAssessment) or prepared.state != "ready":
        return canonical({"state": "held", "reason": "ready_assessment_required", "trace": []})
    rule = prepared.rule.value["payload"]
    clauses = {row["key"]: row for row in rule["clauses"]}
    operands = {row["key"]: row for row in rule["operands"]}
    evidence = {row.key: row for row in prepared.selection}
    trace = {}
    visits = 0

    def visit(key):
        nonlocal visits
        visits += 1
        if visits > prepared.limits.decision_visits:
            raise ValueError("s5.decision_visit_limit")
        if key not in trace:
            clause = clauses[key]
            trace[key] = (_atomic(clause, evidence.get(clause["operand"]), operands, evidence_reader)
                          if clause["kind"] == "compare" else
                          _combine(clause["kind"], tuple(visit(child) for child in clause["children"]),
                                   rule["partial"]))
        return trace[key]

    policy = rule["decision_policy"]
    try:
        for role in ("root",) if policy["kind"] == "predicate" else ("positive", "negative"):
            visit(policy[role])
    except ValueError as exc:
        if str(exc) != "s5.decision_visit_limit":
            raise
        return canonical({"state": "held", "reason": "decision_visit_limit", "trace": []})
    outcome = _choose(policy, trace)
    outcome["trace"] = [
        {"key": key, "state": result.state, "operands": list(result.operands),
         **({"reason": result.reason} if result.reason is not None else {})}
        for key, result in sorted(trace.items())
    ]
    return canonical(outcome)
