"""Observed S6 replay using real S4 and S5 local journal work."""
import unittest

from crucis_causal.finding.work import Coordinator as FindingCoordinator
from crucis_causal.measurement.work import Coordinator as MeasurementCoordinator
from crucis_causal.reporting.replay import (
    DECISION, MEASUREMENT, ReplayObservation, compare_replay, execute_replay, prepare_replay,
)
from crucis_causal.reporting.resolution import ResolutionError
from test_audit_finding_integration import qualified_plan
from test_audit_finding_planning import REQUEST, view as finding_view
from test_audit_finding_wire import rational
from test_audit_measurement_reproduction import evaluator_for, replay_case, run
from test_audit_measurement_work import PLAN, work_fixture


class ReportingReplay(unittest.TestCase):
    def test_exact_s5_trace_from_distinct_recorded_invocations(self):
        package, supplied, registry, evaluator = qualified_plan(rational(3, 25), name="replay")
        view = finding_view(package, supplied)
        with work_fixture() as (_, journal, account, context):
            a = FindingCoordinator(journal, account, context, [evaluator])
            b = FindingCoordinator(journal, account, context, [evaluator])
            original = a.execute(REQUEST, "original", view)
            self.assertEqual(a.record(original).state, "committed")
            params = {"comparison": "exact_trace", "roles": ["operands", "outcome", "trace"]}
            plan = prepare_replay(DECISION, REQUEST, view, registry, params, "original", original.basis_digest)
            observation = execute_replay(plan, "replay", b)
            self.assertEqual(observation.state, "committed")
            comparison = compare_replay(plan, observation, a, b)
            self.assertEqual(comparison.state, "passed", comparison.reason)
            self.assertNotEqual(comparison.original, comparison.replay)
            self.assertEqual(len(comparison.observation_pins), 2)
            with self.assertRaisesRegex(ResolutionError, "separate_replay"):
                execute_replay(plan, "original", b)
            unfinished = ReplayObservation("unknown", "missing", original.basis_digest)
            self.assertEqual(compare_replay(plan, unfinished, a, b).state, "held")

    def test_s4_exact_selected_roles_and_changed_basis(self):
        view, registry, _, _ = replay_case()
        with work_fixture() as (_, journal, account, context):
            a = MeasurementCoordinator(journal, account, context, [evaluator_for(registry)])
            b = MeasurementCoordinator(journal, account, context, [evaluator_for(registry, alternate=True)])
            original = run(a, "original", view)
            params = {"comparison": "s4_exact", "boundary": "selected_roles", "output": "covered",
                      "diagnostics": [], "compare_undefined": False}
            plan = prepare_replay(MEASUREMENT, PLAN, view, registry, params, "original", original.basis_digest)
            observed = execute_replay(plan, "replay", b)
            self.assertEqual(observed.state, "committed")
            result = compare_replay(plan, observed, a, b)
            self.assertEqual(result.state, "passed", result.reason)
            with self.assertRaisesRegex(ResolutionError, "basis_mismatch"):
                prepare_replay(MEASUREMENT, PLAN, view, registry, params, "original", "0" * 64)
            with self.assertRaisesRegex(ResolutionError, "comparator_unqualified"):
                prepare_replay(MEASUREMENT, PLAN, view, registry, {**params, "boundary": "score_only"},
                               "original", original.basis_digest)
