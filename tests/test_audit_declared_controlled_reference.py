"""Independent hand-derived reference controls; no data, native run or provider."""
import copy
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from crucis_causal.execution import stage_records as records
from crucis_causal.execution.model import ExecutionError, identity, qualified, reference
from crucis_causal.measurement.calculation import CalculationHold, exact_number
from crucis_causal.measurement.codec import Limits,WireError
from crucis_causal.measurement.controlled_reference import evaluate_models
from crucis_causal.measurement.finite_scm import FiniteSCM
from test_audit_declared_finite_scm import chain


def ref(kind): return qualified(reference(identity(), kind), identity())


def premise(cause='X', outcome='Y', *, direct=False, probabilities=('13/20', '7/20')):
    p, q = map(F, probabilities)
    return {'id': identity(), 'contract': records.selected('AnalyticRecord'),
        'source': {'producer': ref('s1.component'), 'implementation': ref('s1.artifact_snapshot'),
            'basis': [ref('s2.assessment')], 'basis_kind': 'derived'},
        'case_scope': ref('s2.requirement'), 'causal_class': ref('s2.requirement'), 'domain': ref('s1.domain'),
        'cause': cause, 'outcome': outcome, 'cause_values': ['1', '0'], 'outcome_event': '1',
        'intervention': {'kind': 'all_other_endogenous_clamped', 'clamps': [{'variable': 'Y', 'value': '0'}]} if direct else {'kind': 'remaining_mechanisms_natural'},
        'event_probabilities': [exact_number(p), exact_number(q)], 'contrast': exact_number(p-q),
        'qualification': [ref('s2.assessment')], 'truth_role': 'admitted_analytic_premise'}


class ControlledReferenceTests(unittest.TestCase):
    def setUp(self): self.source = FiniteSCM.decode(chain())

    def test_total_response_keeps_directness_open_with_checked_witness(self):
        witness, _ = self.source.refactor(['X', 'Y', 'M'])
        result = evaluate_models(self.source, [witness], [premise()], [('forward', 'X', 'Y'), ('reverse', 'Y', 'X')])
        self.assertEqual(result.truth, (('forward', 'no'), ('reverse', 'no')))
        self.assertEqual(result.warrant, (('forward', 'indeterminate'), ('reverse', 'no')))
        self.assertEqual(result.compatible_witnesses, (0,))

    def test_direct_response_and_reverse_exclusion_use_declared_class(self):
        result = evaluate_models(self.source, [], [premise('X', 'M', direct=True, probabilities=('3/4', '1/4'))],
            [('forward', 'X', 'M'), ('reverse', 'M', 'X')])
        self.assertEqual(result.truth, (('forward', 'yes'), ('reverse', 'no')))
        self.assertEqual(result.warrant, (('forward', 'yes'), ('reverse', 'no')))

    def test_no_premise_no_exhaustive_identification_inferred(self):
        result = evaluate_models(self.source, [], [], [('forward', 'X', 'M')])
        self.assertEqual(result.truth, (('forward', 'yes'),)); self.assertEqual(result.warrant, (('forward', 'unresolved'),))

    def test_observational_witness_qualifies_baseline_indeterminacy(self):
        witness, _ = self.source.refactor(['M', 'X', 'Y'])
        result = evaluate_models(self.source, [witness], [], [('forward', 'X', 'M'), ('reverse', 'M', 'X')])
        self.assertEqual(result.warrant, (('forward', 'indeterminate'), ('reverse', 'indeterminate')))

    def test_witness_incompatible_with_premise_is_not_a_counterexample(self):
        witness, _ = self.source.refactor(['M', 'X', 'Y'])
        result = evaluate_models(self.source, [witness], [premise('X', 'M', direct=True, probabilities=('3/4', '1/4'))], [('forward', 'X', 'M')])
        self.assertEqual(result.compatible_witnesses, ()); self.assertEqual(result.warrant, (('forward', 'yes'),))

    def test_changed_observational_law_rejects_witness(self):
        value = chain(); value['mechanisms'][0]['rows'][0]['probabilities'] = [exact_number(F(1, 2))]*2
        with self.assertRaisesRegex(ExecutionError, 'witness_law_mismatch'):
            evaluate_models(self.source, [FiniteSCM.decode(value)], [], [('forward', 'X', 'M')])

    def test_false_analytic_record_rejects_instead_of_becoming_native_truth(self):
        with self.assertRaisesRegex(ExecutionError, 'record_not_true_in_source'):
            evaluate_models(self.source, [], [premise(probabilities=('3/4', '1/4'))], [('forward', 'X', 'Y')])

    def test_partial_clamp_cannot_be_used_as_direct_premise(self):
        value = premise('X', 'M', direct=True, probabilities=('3/4', '1/4')); value['intervention']['clamps'] = []
        with self.assertRaisesRegex(ExecutionError, 'partial_clamp_not_direct'):
            evaluate_models(self.source, [], [value], [('forward', 'X', 'M')])

    def test_unknown_fields_and_wrong_record_version_reject(self):
        for change in ('extra', 'version'):
            value = premise()
            if change == 'extra': value['hidden_oracle'] = True
            else: value['contract']['version'] = 'future'
            with self.subTest(change=change), self.assertRaises(ExecutionError):
                evaluate_models(self.source, [], [value], [('forward', 'X', 'Y')])

    def test_bad_question_scope_rejects(self):
        for questions in ([('a', 'X', 'X')], [('a', 'X', 'Y'), ('a', 'X', 'M')], [['a', 'X']], [('a', 'X', 'unseen')]):
            with self.subTest(questions=questions), self.assertRaises(ExecutionError): evaluate_models(self.source, [], [], questions)

    def test_work_and_witness_count_bounds_preserved(self):
        with self.assertRaises(CalculationHold):
            evaluate_models(self.source, [], [], [('a', 'X', 'Y')], limits=Limits(rational_operations=2))
        with self.assertRaisesRegex(ExecutionError, 'reference_bound'):
            evaluate_models(self.source, [self.source]*9, [], [('a', 'X', 'Y')])

    def test_stricter_input_integer_limit_applies_to_admitted_record(self):
        # Source tables need one digit; the derived 13/20 and 7/20 claims
        # require two. A stricter caller's input cap must apply to those claims
        # as well as the source CPT, even when the exact calculation is true.
        source=FiniteSCM.decode(chain(),limits=Limits(integer_digits=1))
        with self.assertRaises(WireError):
            evaluate_models(source,[],[premise()],[('forward','X','Y')],limits=Limits(integer_digits=1))

    def test_fallible_comment_is_not_an_analytic_record(self):
        value = premise(); value['truth_role'] = 'fallible_treatment'
        with self.assertRaises(ExecutionError): evaluate_models(self.source, [], [value], [('a', 'X', 'Y')])


if __name__ == '__main__': unittest.main()
