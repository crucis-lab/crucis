"""One gate disposition per frozen obligation, including competing successors."""
from dataclasses import replace
import unittest

from crucis_causal.execution.authority import Authority
from crucis_causal.validation.gates import Assessment, assess_gate, selection_binding
from test_audit_validation_oracle import PLAN


class ValidationGates(unittest.TestCase):
    def test_separate_boundary_failure_and_false_alarm_counts(self):
        frontier = "f" * 64
        rows = [
            Assessment("a"*64, PLAN.pin, "k12.failed", frontier, "failed", "unresolved",
                       None, "passed", "failed_plant_recognized"),
            Assessment("b"*64, PLAN.pin, "k10.boundary", frontier, "qualified", "qualified",
                       "inconclusive", "passed", "expected_hold"),
            Assessment("c"*64, PLAN.pin, "k12.balanced", frontier, "qualified", "qualified",
                       "fires", "failed", "false_alarm"),
        ]
        counter = replace(rows[-1], identity="d"*64, verdict=None, obligation="unresolved", reason="wrong_arm")
        held = assess_gate(PLAN, [*rows, counter], frontier)
        row = next(row for row in held.rows if row.key == "k12.balanced")
        self.assertIsNone(row.selected)
        self.assertEqual(row.alternatives, ("c"*64, "d"*64))
        self.assertEqual(held.counts(kind="K12", stratum="negative").alarms, 0)
        self.assertEqual(held.counts(kind="K12", stratum="negative").qualified, 1)
        choices = {"k12.balanced": rows[-1].identity}
        with self.assertRaisesRegex(ValueError, "selection_authority_required"):
            assess_gate(PLAN, rows, frontier, choices=choices)
        authority = Authority()
        grant = authority.issue(selection_binding(PLAN, frontier, choices))
        accepted = assess_gate(PLAN, [*rows, counter, rows[-1]], frontier,
                               choices=choices, authority=authority, grant=grant)
        counts = accepted.counts(kind="K12", stratum="negative")
        self.assertEqual((counts.scheduled, counts.qualified, counts.alarms), (1, 1, 1))
        self.assertEqual(accepted.counts(kind="K10", stratum="boundary").holds, 1)
        self.assertEqual(accepted.counts(kind="K12", stratum="positive").qualified, 0)
        self.assertEqual(accepted.state, "failed")
        self.assertEqual(held.state, "unresolved")
        with self.assertRaisesRegex(ValueError, "frontier_unqualified"):
            assess_gate(PLAN, rows, "e"*64)
