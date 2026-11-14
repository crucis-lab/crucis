"""RC1 exact independent geometry and fixed whole-law reference controls."""
import copy
from fractions import Fraction as F
import unittest

from continuous_case import model,premise,number
from crucis_causal.continuous.reference import evaluate_models,observational_law,probabilities,triangular_cdf
from crucis_causal.execution.model import ExecutionError
from crucis_causal.measurement.calculation import CalculationHold
from crucis_causal.measurement.codec import Limits


def clipped_square_cdf(threshold):
    """Independent rational half-plane clipping and shoelace area."""
    polygon=[(F(-1),F(-1)),(F(1),F(-1)),(F(1),F(1)),(F(-1),F(1))]
    kept=[]
    for a,b in zip(polygon,polygon[1:]+polygon[:1]):
        left=a[0]+a[1]<=threshold;right=b[0]+b[1]<=threshold
        if left:kept.append(a)
        if left!=right:
            ratio=(threshold-a[0]-a[1])/((b[0]+b[1])-(a[0]+a[1]))
            kept.append((a[0]+ratio*(b[0]-a[0]),a[1]+ratio*(b[1]-a[1])))
    if not kept:return F(0)
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(kept,kept[1:]+kept[:1])))/8


class ContinuousReference(unittest.TestCase):
    def test_49_exact_cdf_checks_against_independent_geometry(self):
        for i in range(49):
            t=F(-3)+F(i,8)
            self.assertEqual(triangular_cdf(t),clipped_square_cdf(t))

    def test_source_and_incompatible_witness_response_values(self):
        direct,total=premise(True),premise(False)
        self.assertEqual(probabilities(model(),direct),(F(3,4),F(1,4)))
        self.assertEqual(probabilities(model(),total),(F(23,32),F(9,32)))
        self.assertEqual(probabilities(model('triangle'),direct),(F(2,3),F(1,3)))
        self.assertEqual(probabilities(model('fork'),total),(F(1,2),F(1,2)))
        self.assertEqual(probabilities(model('triangle'),total),probabilities(model(),total))

    def test_fixed_whole_law_proofs_are_not_density_grid_equality(self):
        for family in ('fork','triangle'):
            proof=observational_law(model(),model(family))
            self.assertEqual(proof.interior_density_XMY,F(1,16))
            self.assertEqual(proof.interior_density_full,F(1,64))
            self.assertIn('almost everywhere',proof.boundary_scope)
            self.assertEqual(proof.total_intervention_law,family=='triangle')

    def test_baseline_direct_and_total_response_scopes(self):
        questions=[('forward','V1','V2'),('reverse','V2','V1')]
        baseline=evaluate_models(model(),[model('fork')],[],questions)
        self.assertEqual(baseline.warrant,(('forward','indeterminate'),('reverse','indeterminate')))
        direct=evaluate_models(model(),[model('fork'),model('triangle')],[premise(True)],questions)
        self.assertEqual(direct.warrant,(('forward','yes'),('reverse','no')))
        self.assertEqual(direct.compatible_witnesses,())
        harm=evaluate_models(model(),[model('triangle'),model('fork')],[premise()],
            [('forward','V1','V3'),('reverse','V3','V1')])
        self.assertEqual(harm.truth,(('forward','no'),('reverse','no')))
        self.assertEqual(harm.warrant,(('forward','indeterminate'),('reverse','no')))
        self.assertEqual(harm.compatible_witnesses,(0,))

    def test_unproved_isolation_is_not_a_denial(self):
        result=evaluate_models(model(),[model('fork'),model('triangle')],[],[('isolated','V4','V5')])
        self.assertEqual(result.truth,(('isolated','no'),))
        self.assertEqual(result.warrant,(('isolated','unresolved'),))

    def test_wrong_threshold_dose_clamp_and_domain_hold(self):
        edits=[lambda r:r['outcome_event'].update(threshold=number('1/2')),
            lambda r:r.update(cause_values=[number(1),number(-1)]),
            lambda r:r['intervention']['clamps'].pop(),
            lambda r:r['intervention']['clamps'][0].update(value=number(1))]
        for edit in edits:
            r=premise(True);edit(r)
            with self.assertRaises(ExecutionError):evaluate_models(model(),[],[r],[('q','V1','V2')])
        witness=model('fork');witness['roles'][0]['variable']='Other'
        with self.assertRaises(ExecutionError):observational_law(model(),witness)

    def test_false_premise_unknown_family_and_resource_exhaustion(self):
        r=premise(True);r['event_probabilities']=[number('2/3'),number('1/3')];r['contrast']=number('1/3')
        with self.assertRaises(ExecutionError):evaluate_models(model(),[],[r],[('q','V1','V2')])
        bad=model();bad['family']='unqualified'
        with self.assertRaises(ExecutionError):evaluate_models(bad,[],[],[('q','V1','V2')])
        with self.assertRaises(CalculationHold):
            evaluate_models(model(),[],[premise(True)],[('q','V1','V2')],limits=Limits(rational_operations=1))


if __name__=='__main__':unittest.main()
