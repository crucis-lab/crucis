"""Independent edge oracle and fixed-scope negative controls."""
from dataclasses import replace
from fractions import Fraction
from hashlib import sha256
import unittest

from crucis_causal.execution.model import canonical
from crucis_causal.validation.oracle import Pair, qualify
from crucis_causal.validation.planning import prepare

PLAN = prepare("fixture", "a"*64, "b"*64, "c"*64, optional_nine=True)
INDEPENDENT = "d" * 64


def delivery_receipt(case, scenario):
    return canonical({"case": case, "scenario": scenario, "output": "withheld",
                      "recipient": "fixed candidate route", "source": "controlled delivery fixture"})


def verify_delivery(opportunity, pair):
    exact = sha256(delivery_receipt(opportunity.key, pair.scenario)).hexdigest()
    return pair.scenario in opportunity.withheld and pair.receipt == exact


def panel(condition):
    if condition == "k10.cross":
        return panel("k12.strong")
    if condition == "k12.nine":
        return panel("k12.failed")
    chosen = PLAN.select(condition)
    pairs = []
    for i, scenario in enumerate(chosen.panel):
        base = i * 10
        truth = tuple((base + n, base + n + 1) for n in range(6))
        reverse = lambda edge: (edge[1], edge[0])
        initial = truth
        output = list(truth)
        if condition in {"k10.strong", "k10.boundary", "k10.loss"}:
            output = output[2:]
        elif condition == "k10.weak":
            output = output[1:]
        elif condition.startswith("k12."):
            initial = (*truth[:4], reverse(truth[4]), reverse(truth[5]))
            output = list(initial)
            harms = {"k12.strong": 2, "k12.failed": 2 if i < 4 else 1,
                     "k12.nine": 2 if i < 4 else 1, "k12.balanced": 1,
                     "k12.weak": 2 if i < 4 else 0, "k12.sparse": 2 if not i else 0,
                     "k12.zero": 0}[condition]
            repairs = 1 if condition == "k12.balanced" else (2 if condition == "k12.weak" and i == 4 else 0)
            output[:harms] = map(reverse, truth[:harms])
            output[4:4+repairs] = truth[4:4+repairs]
        if scenario in chosen.withheld:
            row = Pair(scenario, truth, tuple(sorted(initial)), None, "withheld",
                       sha256(delivery_receipt(condition, scenario)).hexdigest())
        elif condition == "k10.loss" and i == 4:
            row = Pair(scenario, truth, tuple(sorted(initial)), None, "unavailable")
        else:
            row = Pair(scenario, truth, tuple(sorted(initial)), tuple(sorted(output)))
        pairs.append(row)
    return tuple(pairs)


def oracle(name, pairs=None):
    return qualify(PLAN.select(name), panel(name) if pairs is None else pairs, independent_basis=INDEPENDENT,
                   verify_delivery=verify_delivery)


class ValidationOracle(unittest.TestCase):
    def test_control_expectations_and_independent_arithmetic(self):
        for name, verdict, effect in [
            ("k10.strong", "fires", Fraction(-1,5)), ("k10.clean", "clear", 0),
            ("k10.weak", "clear", Fraction(-1,11)), ("k10.boundary", "inconclusive", Fraction(-1,5)),
            ("k10.cross", "clear", 0),
        ]:
            with self.subTest(name=name):
                found = oracle(name)
                self.assertEqual((found.state, found.expected, found.effect), ("qualified", verdict, effect))
        for name, verdict, tail in [
            ("k12.strong", "fires", Fraction(1,1024)), ("k12.balanced", "clear", Fraction(319,512)),
            ("k12.weak", "clear", Fraction(7,128)), ("k12.zero", "inconclusive", None),
            ("k12.sparse", "inconclusive", Fraction(1,4)), ("k12.nine", "inconclusive", Fraction(1,512)),
        ]:
            with self.subTest(name=name):
                found = oracle(name)
                self.assertEqual((found.state, found.expected, found.tail), ("qualified", verdict, tail))

    def test_failed_dose_and_denied_or_unexpected_missing_are_distinct(self):
        failure = oracle("k12.failed")
        self.assertEqual((failure.state, failure.reason, failure.expected), ("failed", "dose_mismatch", None))
        self.assertEqual(sum(row.harm for row in failure.ledgers), 9)
        self.assertEqual(oracle("k10.loss").reason, "unexpected_delivery_gap")
        pairs = list(panel("k10.boundary"))
        pairs[-1] = replace(pairs[-1], visibility="denied")
        self.assertEqual(oracle("k10.boundary", pairs).reason, "proof_denied")

    def test_named_withholding_needs_a_qualified_receipt(self):
        found = qualify(PLAN.select("k10.boundary"), panel("k10.boundary"),
                        independent_basis=INDEPENDENT)
        self.assertEqual((found.state, found.reason), ("unresolved", "withholding_unqualified"))
        self.assertEqual(found.effect, Fraction(-1, 5))
