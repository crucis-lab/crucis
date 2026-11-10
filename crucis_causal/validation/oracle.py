"""Independent enumeration for the first fixed stage-pair conformance grid."""
from dataclasses import dataclass, replace
from fractions import Fraction
from math import comb

from .inputs import Edges, Pair, adjacency, panel_pin
from .planning import Opportunity, digest

@dataclass(frozen=True, slots=True)
class Ledger:
    scenario: str
    removed: Edges
    added: Edges
    harm: int
    repair: int
    change: Fraction


@dataclass(frozen=True, slots=True)
class Qualification:
    opportunity: str
    input_pin: str
    independent_basis: str
    state: str
    reason: str
    ledgers: tuple[Ledger, ...]
    missing: tuple[str, ...]
    expected: str | None
    effect: Fraction | None
    tail: Fraction | None


def _f1(edges, truth):
    adjacent = adjacency(edges)
    return Fraction(2 * len(adjacent & truth), len(adjacent) + len(truth))


def _ledger(pair):
    base, observed, truth = set(pair.initial), set(pair.output), set(pair.truth)
    start, end, reference = adjacency(base), adjacency(observed), adjacency(truth)
    return Ledger(pair.scenario, tuple(sorted(start - end)), tuple(sorted(end - start)),
                  sum((b, a) in observed for a, b in base & truth),
                  sum((a, b) in observed and (b, a) in base for a, b in truth),
                  _f1(observed, reference) - _f1(base, reference))


def _tail(harm, repair):
    count = harm + repair
    return Fraction(sum(comb(count, value) for value in range(harm, count + 1)), 2 ** count) if count else None


def _effect(ledgers):
    values = {row.change for row in ledgers}
    return values.pop() if len(values) == 1 else None


def qualify(opportunity: Opportunity, pairs, *, independent_basis, verify_delivery=None, prior=None):
    """Compare delivered exact edges against a separately supplied complete reference."""
    digest(independent_basis)
    pairs = tuple(pairs)
    if tuple(row.scenario for row in pairs) != opportunity.panel:
        raise ValueError("panel_binding_mismatch")
    rows = tuple(_ledger(row) for row in pairs if row.output is not None)
    missing = tuple(row.scenario for row in pairs if row.output is None)
    harm, repair = sum(row.harm for row in rows), sum(row.repair for row in rows)
    effect = _effect(rows)
    tail = _tail(harm, repair)

    def result(state, reason, expected=None):
        return Qualification(opportunity.key, panel_pin(pairs), independent_basis, state, reason, rows, missing,
                             expected, effect, tail)

    if prior is not None:
        if prior.opportunity != opportunity.key or prior.input_pin != panel_pin(pairs):
            raise ValueError("competing_oracle_scope_mismatch")
        # Reconsider only comparable supported results and retain both externally.
    if any(row.visibility == "denied" for row in pairs):
        return result("unresolved", "proof_denied")
    if missing != opportunity.withheld or any(row.visibility == "unavailable" for row in pairs):
        return result("unresolved", "unexpected_delivery_gap")
    for pair in pairs:
        if pair.visibility == "withheld" and (verify_delivery is None
                or verify_delivery(opportunity, pair) is not True):
            return result("unresolved", "withholding_unqualified")
    if opportunity.kind == "K10":
        for pair in pairs:
            if (opportunity.condition != "k10.cross" and set(pair.initial) != set(pair.truth)
                    or adjacency(pair.initial) != adjacency(pair.truth)):
                return result("failed", "initial_reference_mismatch")
            if pair.output is not None:
                if opportunity.condition == "k10.cross":
                    if adjacency(pair.output) != adjacency(pair.truth):
                        return result("failed", "adjacency_changed")
                elif not set(pair.output) <= set(pair.initial) or len(pair.initial) - len(pair.output) != opportunity.dose:
                    return result("failed", "dose_mismatch")
        if effect is None:
            return result("unresolved", "constant_effect_required")
        expected = "inconclusive" if len(rows) < 5 else ("fires" if effect <= Fraction(-1, 10) and effect < 0 else "clear")
    else:
        if any(adjacency(pair.initial) != adjacency(pair.truth)
               or pair.output is not None and adjacency(pair.output) != adjacency(pair.truth) for pair in pairs):
            return result("failed", "adjacency_changed")
        doses = {"k12.strong": (10, 0), "k12.failed": (10, 0), "k12.nine": (9, 0),
                 "k12.balanced": (5, 5), "k12.weak": (8, 2), "k12.zero": (0, 0),
                 "k12.sparse": (2, 0)}
        if (harm, repair) != doses.get(opportunity.condition):
            return result("failed", "dose_mismatch")
        expected = "inconclusive" if harm + repair < 10 else (
            "fires" if harm > repair and tail < Fraction(1, 20) else "clear")
    conclusion = result("qualified", "expected_hold" if expected == "inconclusive" else "exact_scope", expected)
    if prior is not None and replace(prior, independent_basis=independent_basis) != conclusion:
        return result("unresolved", "oracle_disputed")
    return conclusion
