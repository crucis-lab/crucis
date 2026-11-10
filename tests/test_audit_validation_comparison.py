"""Independent comparison across the fixed grid and S6 controls."""
from dataclasses import replace
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from crucis_causal.reporting import codec
from crucis_causal.validation.comparison import compare, compare_reporting
from crucis_causal.validation.oracle import qualify
from crucis_causal.validation.work import WorkObservation, evaluate_panel, prepare_work
from test_audit_reporting_rendering import rendered_fixture, resolved
from test_audit_reporting_wire import payload
from test_audit_validation_oracle import panel, INDEPENDENT, verify_delivery
from test_audit_validation_work import work_plan


class ValidationComparison(unittest.TestCase):
    def test_fixed_candidate_grid(self):
        plan = work_plan()
        parent = os.environ.get("CRUCIS_TEST_TEMP")
        with TemporaryDirectory(dir=parent) as root:
            for row in plan.opportunities:
                pairs = panel(row.key)
                expected = qualify(row, pairs, independent_basis=INDEPENDENT, verify_delivery=verify_delivery)
                intent = prepare_work(plan, row.key, pairs, "grid")
                found = evaluate_panel(pairs, Path(root))
                report = WorkObservation("completed", intent, "grid-occurrence",
                                         json.dumps(found).encode(), evidence=(b"test observation",))
                compared = compare(plan, expected, report)
                if row.key == "k12.failed":
                    self.assertEqual(compared.first_discrepancy, "construction")
                elif row.key == "k10.loss":
                    self.assertEqual(compared.decision.state, "unresolved")
                else:
                    self.assertEqual((compared.measurement.state, compared.decision.state),
                                     ("passed", "passed"), (row.key, compared, found[row.kind]))
                if row.key == "k12.balanced":
                    found["K12"]["verdict"] = "fires"
                    alarm = compare(plan, expected, replace(report, result_bytes=json.dumps(found).encode()))
                    self.assertEqual(alarm.decision.state, "failed")
                    self.assertIsNone(alarm.first_discrepancy)

    def test_reporting_variant_can_fail_while_bound_bytes_are_intact(self):
        package, sources, artifacts, _, artifact, mapping = rendered_fixture("json")
        good = compare_reporting(resolved(package, sources, artifacts), artifact, mapping)
        self.assertEqual(good.state, "passed")
        key = package["snapshot_id"], "rendered"
        changed = artifacts[key].replace(b"0.12", b"0.09")
        artifacts[key] = changed
        payload(package, "rendered")["pin"] = artifact["content_pin"] = codec.pin(changed)
        result = compare_reporting(resolved(package, sources, artifacts), artifact, mapping)
        self.assertEqual((result.state, result.reason), ("failed", "s6.artifact_fidelity_mismatch"))
