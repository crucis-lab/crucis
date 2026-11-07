
"""B05 independent count and compound truth-table checks."""

from fractions import Fraction as F
from itertools import product
import json
import unittest

from crucis_causal.finding.codec import Limits
from crucis_causal.finding.counts import Unit, count_units
from crucis_causal.finding.planning import RuleDescriptor, RuleRegistry, SelectedEvidence, prepare
from crucis_causal.finding.rules import NumberEvidence, comparison, evaluate

from test_audit_finding_planning import CODE, REQUEST, case, view
from test_audit_finding_rules import ready, selected_record
from test_audit_finding_wire import payload, rational


def predicate(kind, partial):
    return {"operands": [{"key": key, "form": "point"} for key in ("a", "b")],
            "clauses": [{"key": key, "kind": "compare", "operator": "ge", "operand": key,
                         "threshold": rational(1, 2)} for key in ("a", "b")] +
                       [{"key": "root", "kind": kind, "children": ["a", "b"]}],
            "partial": partial, "decision_policy": {"kind": "predicate", "root": "root"}}


def reader(record, _spec):
    return NumberEvidence.point(F(record.value["payload"]["value"]))


class FindingCountCases(unittest.TestCase):
    def test_known_bounds_and_unresolved_crash_attempt(self):
        established = tuple(Unit(str(i), "positive") for i in range(4))
        open_units = established + (Unit("u1", "unresolved"), Unit("u2", "unresolved"))
        possible = count_units(open_units, frame_closed=True)
        self.assertEqual((possible.lower, possible.upper), (4, 6))
        self.assertEqual(comparison("ge", F(5), possible), "inconclusive")
        self.assertEqual(comparison("ge", F(5), count_units(established, frame_closed=True)), "false")
        crash = count_units((Unit("crash", "positive"), Unit("lost", "unresolved")), frame_closed=False)
        self.assertEqual(comparison("ge", F(1), crash), "true")
        self.assertIsNone(crash.upper)
        zero = count_units((Unit("ok", "negative"),), frame_closed=True)
        self.assertEqual(comparison("ge", F(1), zero), "false")
        with self.assertRaisesRegex(ValueError, "count_unit_identity"):
            count_units((Unit("same", "positive"), Unit("same", "positive")), frame_closed=True)

    def test_compound_decisions_match_all_admissible_completions(self):
        for kind, a, b in product(("and", "or"), (True, False, None), (True, False, None)):
            values = [SelectedEvidence(k, "quantity",
                       None if v is None else selected_record(k, "fixture.exact", {"value": str(int(v))}),
                       "operand_disputed" if v is None else None)
                      for k, v in zip(("a", "b"), (a, b))]
            possible = {(x and y) if kind == "and" else (x or y)
                        for x, y in product((True, False) if a is None else (a,),
                                            (True, False) if b is None else (b,))}
            expected = "met" if possible == {True} else "missed" if possible == {False} else "held"
            with self.subTest(kind=kind, a=a, b=b):
                actual = json.loads(evaluate(ready(predicate(kind, "decisive"), values), reader))
                self.assertEqual(actual["state"], expected)
                if None in (a, b):
                    strict = json.loads(evaluate(ready(predicate(kind, "require_all"), values), reader))
                    self.assertEqual(strict["state"], "held")

    def test_visit_exhaustion_holds_without_fabricated_decision(self):
        plan = ready(predicate("or", "decisive"), (), Limits(decision_visits=2))
        result = json.loads(evaluate(plan, reader))
        self.assertEqual(result, {"state": "held", "reason": "decision_visit_limit", "trace": []})

    def test_missing_shared_premise_holds_before_a_decisive_clause(self):
        package, supplied, _ = case()
        definition = payload(package, "rule")
        base = definition["clauses"][0]
        definition["partial"] = "decisive"
        definition["clauses"].extend([{**base, "key": "second"},
                                      {"key": "root", "kind": "or", "children": ["limit", "second"]}])
        definition["clauses"].sort(key=lambda row: row["key"])
        definition["decision_policy"]["root"] = "root"
        payload(package, "basis")["entries"][0]["evidence"] = {
            "state": "conflicting", "reason": "shared_control_disputed",
            "alternatives": sorted([package["audience"], payload(package, "question")["scope"]],
                                   key=lambda item: item["dependency_key"]),
        }
        registry = RuleRegistry([RuleDescriptor.bind(definition, CODE, lambda *_: True)])
        plan = prepare(REQUEST, view(package, supplied), registry)
        self.assertEqual(plan.issues, ("shared_prerequisite_unresolved",))
        self.assertEqual(json.loads(evaluate(plan))["state"], "held")
