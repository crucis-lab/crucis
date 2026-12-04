"""Acceptance and recovery tests for the fixed conformance roster."""
from dataclasses import replace
import unittest

from crucis_causal.validation.planning import admit_prepared, exposure_status, prepare


class ValidationPlanning(unittest.TestCase):
    def test_fixed_roster_is_frozen_independently_of_later_evidence(self):
        plan = prepare("review", "a" * 64, "b" * 64, "c" * 64, optional_nine=True)
        self.assertEqual(len(plan.opportunities), 13)
        self.assertEqual(plan.select("k12.strong").counterpart, "k12.balanced")
        self.assertEqual(plan.select("k10.boundary").withheld, ("scenario.5",))
        self.assertFalse(plan.select("k12.nine").required)
        self.assertEqual(plan.select("k12.nine").realization_source, "k12.failed")
        self.assertEqual(exposure_status(freeze_order=1, exposure_order=None), "unresolved")
        self.assertEqual(exposure_status(freeze_order=3, exposure_order=2), "post_exposure")
        self.assertEqual(exposure_status(freeze_order=2, exposure_order=3), "prospective_order_only")
        self.assertIs(admit_prepared(plan, expected_pin=plan.pin, candidate=plan.candidate,
                                     configuration=plan.configuration), plan)
        with self.assertRaisesRegex(ValueError, "prepared_binding_changed"):
            admit_prepared(replace(plan, freeze_receipt="d"*64), expected_pin=plan.pin,
                           candidate=plan.candidate, configuration=plan.configuration)
        with self.assertRaisesRegex(ValueError, "unscheduled"):
            plan.select("report.copy")
