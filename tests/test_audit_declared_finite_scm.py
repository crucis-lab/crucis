"""Hand-calculated exact model controls, no sampled dataset/native scientific run."""
import copy
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from crucis_causal.execution.model import ExecutionError
from crucis_causal.measurement.calculation import ArithmeticBudget, CalculationHold, exact_number
from crucis_causal.measurement.codec import Limits, WireError
from crucis_causal.measurement.finite_scm import FORMAT, FiniteSCM


def chain():
    def mechanism(key, parents, rows):
        return {'variable': key, 'parents': parents, 'rows': [{'given': given,
            'probabilities': [exact_number(F(v)) for v in probabilities]} for given, probabilities in rows]}
    return {'contract': FORMAT, 'variables': [{'key': k, 'states': ['0', '1']} for k in ('X', 'M', 'Y')],
        'mechanisms': [mechanism('X', [], [([], ['3/5', '2/5'])]),
            mechanism('M', ['X'], [(['0'], ['3/4', '1/4']), (['1'], ['1/4', '3/4'])]),
            mechanism('Y', ['M'], [(['0'], ['4/5', '1/5']), (['1'], ['1/5', '4/5'])])]}


class FiniteModelTests(unittest.TestCase):
    def test_hand_derived_joint_and_total_response(self):
        model = FiniteSCM.decode(chain())
        joint = dict(model.joint())
        self.assertEqual(len(joint), 8); self.assertEqual(sum(joint.values()), 1)
        self.assertEqual(joint[('1', '1', '1')], F(6, 25))
        probabilities, delta = model.contrast('X', 'Y', ['1', '0'], '1')
        self.assertEqual(probabilities, (F(13, 20), F(7, 20))); self.assertEqual(delta, F(3, 10))

    def test_full_clamping_is_different_from_total_response(self):
        model = FiniteSCM.decode(chain())
        self.assertEqual(model.contrast('X', 'Y', ['1', '0'], '1', clamps={'M': '1'}), ((F(4, 5), F(4, 5)), F(0)))
        self.assertEqual(model.contrast('X', 'M', ['1', '0'], '1', clamps={'Y': '0'}), ((F(3, 4), F(1, 4)), F(1, 2)))
        with self.assertRaisesRegex(ExecutionError, 'partial_clamp_not_direct'):
            model.contrast('X', 'Y', ['1', '0'], '1', clamps={})

    def test_same_law_same_total_effect_direct_witness_does_not_replace_source(self):
        source = FiniteSCM.decode(chain()); witness, off_support = source.refactor(['X', 'Y', 'M'])
        self.assertEqual(off_support, 0); self.assertEqual(source.joint(), witness.joint())
        self.assertNotIn(('X', 'Y'), source.active_edges()); self.assertIn(('X', 'Y'), witness.active_edges())
        self.assertEqual(source.contrast('X', 'Y', ['1', '0'], '1'), witness.contrast('X', 'Y', ['1', '0'], '1'))
        self.assertEqual(source.document, chain())

    def test_same_law_reverse_witness_fails_nonzero_direct_record(self):
        source = FiniteSCM.decode(chain()); reverse, _ = source.refactor(['M', 'X', 'Y'])
        self.assertEqual(source.joint(), reverse.joint())
        self.assertEqual(source.contrast('X', 'M', ['1', '0'], '1', clamps={'Y': '0'})[1], F(1, 2))
        self.assertEqual(reverse.contrast('X', 'M', ['1', '0'], '1', clamps={'Y': '0'})[1], 0)

    def test_declared_and_inactive_parents_remain_distinct(self):
        value = chain(); rows = value['mechanisms'][1]['rows']; rows[1]['probabilities'] = copy.deepcopy(rows[0]['probabilities'])
        model = FiniteSCM.decode(value)
        self.assertIn(('X', 'M'), model.declared_edges); self.assertNotIn(('X', 'M'), model.active_edges())
        self.assertEqual(model.document, value)

    def test_off_support_rows_require_explicit_witness_only_policy(self):
        value = chain(); value['mechanisms'][0]['rows'][0]['probabilities'] = [exact_number(F(1)), exact_number(F(0))]
        source = FiniteSCM.decode(value)
        with self.assertRaisesRegex(ExecutionError, 'off_support_witness_unqualified'): source.refactor(['X', 'Y', 'M'])
        witness, missing = source.refactor(['X', 'Y', 'M'], zero_prefix='uniform_witness_only')
        self.assertGreater(missing, 0); self.assertEqual(witness.joint(), source.joint()); self.assertEqual(source.document, value)

    def test_unnormalized_negative_noncanonical_and_missing_rows_reject(self):
        variants = []
        value = chain(); value['mechanisms'][0]['rows'][0]['probabilities'][0] = exact_number(F(1)); variants.append(value)
        value = chain(); value['mechanisms'][0]['rows'][0]['probabilities'][0] = exact_number(F(-1, 5)); variants.append(value)
        value = chain(); value['mechanisms'][0]['rows'][0]['probabilities'][0] = {'number_kind': 'rational', 'numerator': '6', 'denominator': '10'}; variants.append(value)
        value = chain(); value['mechanisms'][1]['rows'].pop(); variants.append(value)
        for value in variants:
            with self.subTest(value=value), self.assertRaises((ExecutionError, WireError, CalculationHold)): FiniteSCM.decode(value)

    def test_duplicate_nodes_parents_and_cycles_reject(self):
        variants = []
        value = chain(); value['variables'].append(value['variables'][0]); variants.append(value)
        value = chain(); value['mechanisms'][1]['parents'] = ['X', 'X']; variants.append(value)
        value = chain(); value['mechanisms'][0]['parents'] = ['Y']; value['mechanisms'][0]['rows'] = [
            {'given': [v], 'probabilities': [exact_number(F(3, 5)), exact_number(F(2, 5))]} for v in ('0', '1')]; variants.append(value)
        for value in variants:
            with self.subTest(value=value), self.assertRaises(ExecutionError): FiniteSCM.decode(value)

    def test_arithmetic_work_limit_is_preserved(self):
        with self.assertRaises(CalculationHold): FiniteSCM.decode(chain(), limits=Limits(rational_operations=2))
        model = FiniteSCM.decode(chain())
        with self.assertRaises(CalculationHold): model.joint(budget=ArithmeticBudget(Limits(rational_operations=2)))

    def test_unknown_field_version_and_out_of_domain_intervention_reject(self):
        value = chain(); value['extra'] = True
        with self.assertRaises(ExecutionError): FiniteSCM.decode(value)
        value = chain(); value['contract'] = {**FORMAT, 'version': 'future'}
        with self.assertRaises(ExecutionError): FiniteSCM.decode(value)
        model = FiniteSCM.decode(chain())
        for intervention in ({'X': 'unseen'}, {'Z': '0'}):
            with self.assertRaises(ExecutionError): model.joint(intervention)


if __name__ == '__main__': unittest.main()
