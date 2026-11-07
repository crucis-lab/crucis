
"""B04 exact numeric decision and qualified input boundaries."""

from dataclasses import replace
from fractions import Fraction as F
import json
import unittest

from crucis_causal.execution.model import canonical
from crucis_causal.finding.planning import PreparedAssessment, SelectedEvidence
from crucis_causal.finding.rules import NumberEvidence, comparison, evaluate, read_measurement
from crucis_causal.finding.codec import Limits
from crucis_causal.measurement.resolution import ResolvedRecord

from test_audit_finding_wire import contract, rational


def selected_record(ident, kind, payload):
    return ResolvedRecord("fixture", "a" * 64, ident, canonical(contract(kind)),
                          canonical({"id": ident, "kind": kind, "payload": payload}))


def rule(form="point", op="ge", threshold=(1, 10)):
    return {
        "operands": [{"key": "x", "form": form}],
        "clauses": [{"key": "test", "kind": "compare", "operand": "x", "operator": op,
                     "threshold": rational(*threshold)}],
        "partial": "require_all", "decision_policy": {"kind": "predicate", "root": "test"},
    }


def ready(declaration, selection, limits=Limits()):
    return PreparedAssessment("ready", None, selected_record("rule", "s5.rule", declaration),
                              None, None, tuple(selection), "b" * 64, (), limits)


def result(value):
    return selected_record("result", "s4.result", {"outcome": {"tag": "defined", "value": value}})


def enclosure(a, b):
    return {"value_kind": "outer_interval", "lower": rational(*a), "upper": rational(*b)}


def one(form, value, op="ge"):
    return json.loads(evaluate(ready(rule(form, op), [SelectedEvidence("x", "quantity", result(value))])))


class FindingNumericCases(unittest.TestCase):
    def test_exact_point_equality_and_display_rounding(self):
        self.assertEqual(one("point", rational(1, 10))["state"], "met")
        self.assertEqual(one("point", rational(1, 10), "gt")["state"], "missed")
        below = F(249, 2500)
        self.assertEqual(f"{float(below):.2f}", "0.10")
        self.assertEqual(one("point", rational(249, 2500))["state"], "missed")

    def test_bound_endpoint_equality_and_independent_finite_oracle(self):
        domains = ((F(1, 10), F(4, 25)), (F(1, 25), F(9, 100)),
                   (F(1, 25), F(1, 10)), (F(2, 25), F(4, 25)), (F(1, 10), F(1, 10)))
        for low, high in domains:
            for name, oracle in (("ge", lambda x: x >= F(1, 10)),
                                 ("gt", lambda x: x > F(1, 10))):
                with self.subTest(low=low, high=high, op=name):
                    possibilities = {oracle(x) for x in (low, (low + high) / 2, high)}
                    expected = ("true" if possibilities == {True}
                                else "false" if possibilities == {False} else "inconclusive")
                    self.assertEqual(comparison(name, F(1, 10), NumberEvidence("outer_bound", low, high)),
                                     expected)
        held = one("point", enclosure((2, 25), (4, 25)))
        self.assertEqual(held["state"], "held")
        decision = one("outer_bound", enclosure((2, 25), (4, 25)))
        self.assertEqual(decision["state"], "inconclusive")

    def test_explicit_sampling_branches_and_missing_interval(self):
        declaration = {
            "operands": [{"key": "hi", "form": "sampling_upper"}, {"key": "lo", "form": "sampling_lower"}],
            "clauses": [{"key": "miss", "kind": "compare", "operand": "hi", "operator": "lt",
                         "threshold": rational(1, 10)},
                        {"key": "positive", "kind": "compare", "operand": "lo", "operator": "ge",
                         "threshold": rational(1, 10)}],
            "decision_policy": {"kind": "branches", "positive": "positive", "negative": "miss",
                                "overlap": "disputed", "uncovered": "inconclusive"},
            "partial": "require_all",
        }
        def reader(material, spec):
            number = material.value["payload"]["text"]
            return NumberEvidence.point(F(number), spec["form"])

        for lo, hi, expected in ((".04", ".20", "inconclusive"), (".10", ".20", "met"),
                                 (".04", ".09", "missed"), (".04", ".10", "inconclusive")):
            items = [SelectedEvidence(k, "interval", selected_record(k, "fixture.endpoint", {"text": text}))
                     for k, text in (("lo", lo), ("hi", hi))]
            plan = ready(declaration, items)
            self.assertEqual(json.loads(evaluate(plan, reader))["state"], expected)
            self.assertEqual(json.loads(evaluate(replace(plan, selection=()), reader))["state"], "held")
        self.assertEqual(one("point", rational(3, 25))["state"], "met")

    def test_unqualified_forms_and_bounded_visits(self):
        with self.assertRaisesRegex(ValueError, "numeric_operand_form"):
            read_measurement(result(rational(1, 10)), {"form": "sampling_lower"})
        with self.assertRaisesRegex(ValueError, "closed_enclosure_required"):
            NumberEvidence("outer_bound", F(0), None)
        plan = ready(rule(), [], Limits(decision_visits=1))
        self.assertEqual(json.loads(evaluate(plan))["state"], "held")
