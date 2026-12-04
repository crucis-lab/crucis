"""Scoped measurement, finding and presentation comparisons."""
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite

from crucis_causal.reporting.rendering import check_fidelity
from crucis_causal.reporting.resolution import ResolutionError as ReportingError

from .planning import TRANSITION, digest


@dataclass(frozen=True, slots=True)
class Comparison:
    boundary: str
    state: str
    reason: str
    observed: str | None = None
    expected: str | None = None
    occurrence: str | None = None


@dataclass(frozen=True, slots=True)
class Comparisons:
    measurement: Comparison
    decision: Comparison
    first_discrepancy: str | None


def _numeric_match(value, expected, tolerance=Fraction(0)):
    return (type(value) in {int, float} and isfinite(value)
            and abs(Fraction(value) - expected) <= tolerance)


def compare(plan, qualification, work, *, consumed_premises=None):
    row = plan.select(qualification.opportunity)
    if (work.intent.plan_pin, work.intent.opportunity, work.intent.input_pin) != (
        plan.pin, row.key, qualification.input_pin,
    ):
        raise ValueError("comparison_binding_mismatch")
    occurrence = work.occurrence

    def unresolved(reason):
        return Comparisons(Comparison("measurement", "unresolved", reason, occurrence=occurrence),
                           Comparison("decision", "unresolved", reason, occurrence=occurrence), None)

    if qualification.state != "qualified":
        if qualification.state == "failed":
            return Comparisons(Comparison("measurement", "out_of_scope", qualification.reason),
                               Comparison("decision", "out_of_scope", qualification.reason), "construction")
        return unresolved(qualification.reason)
    if work.state != "completed" or occurrence is None or not work.evidence or work.findings is None:
        return unresolved("actual_work_unestablished")
    observed = work.findings.get(row.kind)
    if not isinstance(observed, dict):
        return unresolved("verdict_unavailable")

    no_flips = row.kind == "K12" and qualification.tail is None
    if not no_flips and (observed.get("stage"), observed.get("judged_on")) != (TRANSITION, "real"):
        return Comparisons(Comparison("measurement", "unresolved", "selection_mismatch", occurrence=occurrence),
                           Comparison("decision", "unresolved", "selection_mismatch", occurrence=occurrence),
                           "selection")
    effect = observed.get("effect")
    if row.kind == "K10":
        match = isinstance(effect, dict) and type(effect.get("units")) is int and (
            effect["units"] == len(qualification.ledgers)
            and all(_numeric_match(effect.get(name), qualification.effect, Fraction(1, 10**12))
                    for name in ("point", "lo", "hi")))
    elif no_flips:
        match = effect is None and observed.get("reason") == "no direction flips on true adjacencies"
    else:
        counts = {"right_to_wrong": sum(item.harm for item in qualification.ledgers),
                  "wrong_to_right": sum(item.repair for item in qualification.ledgers)}
        counts["units"] = counts["right_to_wrong"] + counts["wrong_to_right"]
        counts["net"] = counts["right_to_wrong"] - counts["wrong_to_right"]
        match = isinstance(effect, dict) and all(type(effect.get(name)) is int and effect[name] == n
            for name, n in counts.items()) and _numeric_match(effect.get("sign_p"), qualification.tail)
    measured = Comparison("measurement", "passed" if match else "failed",
                          "exact_scope" if match else "quantity_mismatch", occurrence=occurrence)
    verdict = observed.get("verdict")
    if verdict not in {"fires", "clear", "inconclusive", "not_checkable", "not_run"}:
        decision = Comparison("decision", "unresolved", "verdict_unavailable", occurrence=occurrence)
    else:
        agreement = verdict == qualification.expected
        reason = qualification.reason if agreement else "verdict_mismatch"
        decision = Comparison("decision", "passed" if agreement else "failed", reason,
                              verdict, qualification.expected, occurrence)
    first = "measurement" if not match else None
    if decision.state == "failed" and consumed_premises is not None:
        if consumed_premises.occurrence != occurrence or consumed_premises.input_pin != work.intent.input_pin:
            raise ValueError("premise_binding_mismatch")
        if match and consumed_premises.exact_basis:
            first = "decision"
    return Comparisons(measured, decision, first)


@dataclass(frozen=True, slots=True)
class Consumption:
    occurrence: str
    input_pin: str
    receipt_pin: str
    exact_basis: bool

    def __post_init__(self):
        digest(self.input_pin)
        digest(self.receipt_pin)
        if not self.occurrence or type(self.exact_basis) is not bool:
            raise ValueError("consumption_receipt_required")


def compare_reporting(account, artifact, mapping):
    """Delegate the controlled-representation check to the pinned S6 reader."""
    try:
        check_fidelity(account, artifact, mapping)
    except ReportingError as exc:
        if exc.code in {"s6.artifact_fidelity_mismatch", "s6.realization_fidelity_mismatch",
                        "s6.render_coverage_mismatch"}:
            return Comparison("reporting", "failed", exc.code)
        return Comparison("reporting", "unresolved", exc.code)
    return Comparison("reporting", "passed", "fidelity")
