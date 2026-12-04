"""R03 source geometry, full-law certificate scope and signed outcomes."""
from copy import deepcopy
from fractions import Fraction as F
import unittest

from diverse_continuous_case import C,model_for,premise_for
from continuous_case import number
from crucis_causal.continuous import reference as r,recipes,records,delivery
from crucis_causal.execution.model import ExecutionError
from crucis_causal.measurement.calculation import CalculationHold
from crucis_causal.measurement.codec import Limits
from crucis_causal.measurement.direct_claims import signed_outcomes

FAMILIES=(recipes.CHAIN,recipes.BRANCH,recipes.COLLIDER)


def determinant(matrix):
    a=[list(map(F,row)) for row in matrix];value=F(1)
    for j in range(len(a)):
        pivot=next((i for i in range(j,len(a)) if a[i][j]),None)
        if pivot is None:return F(0)
        if pivot!=j:a[j],a[pivot]=a[pivot],a[j];value=-value
        factor=a[j][j];value*=factor
        a[j]=[x/factor for x in a[j]]
        for i in range(j+1,len(a)):
            scale=a[i][j];a[i]=[x-scale*y for x,y in zip(a[i],a[j])]
    return value


def integrated_three_cdf(t):
    # Integrate the separately derived triangular CDF over the third uniform.
    # Split at all polynomial knots, then use exact polynomial antiderivatives.
    points=sorted({F(-1),F(1),*(x for knot in (-2,0,2) if -1<(x:=F(t)-knot)<1)})
    total=F(0)
    for a,b in zip(points,points[1:]):
        mid=t-(a+b)/2
        if mid<=-2:continue
        if mid>=2:total+=b-a;continue
        # int ((t-z+2)^2/8) dz; upper piece 1-((2-t+z)^2/8).
        if mid<0:total+=((t+2-a)**3-(t+2-b)**3)/24
        else:total+=(b-a)-((2-t+b)**3-(2-t+a)**3)/24
    return total/2


class DiverseReference(unittest.TestCase):
    def test_three_uniform_cdf_against_independent_piecewise_integration(self):
        for i in range(65):
            t=F(i,8)-4
            self.assertEqual(r.three_uniform_cdf(t),integrated_three_cdf(t))

    def test_exact_source_and_witness_probabilities(self):
        for family in FAMILIES:
            source=model_for(family);b,h=premise_for(family,True),premise_for(family)
            self.assertEqual(r.probabilities(source,b,record_codec=C),(F(3,4),F(1,4)))
            expected=(F(131,192),F(61,192)) if family==recipes.COLLIDER else (F(23,32),F(9,32))
            self.assertEqual(r.probabilities(source,h,record_codec=C),expected)
            self.assertEqual(r.probabilities(model_for(family,'triangle'),h,record_codec=C),expected)
            self.assertEqual(r.probabilities(model_for(family,'fork'),h,record_codec=C),(F(1,2),F(1,2)))
            self.assertEqual(r.probabilities(model_for(family,'triangle'),b,record_codec=C),(F(2,3),F(1,3)))

    def test_full_law_kernel_and_shift_certificates(self):
        for family in FAMILIES:
            for kind in ('source','fork','triangle'):
                proof=r.observational_law(model_for(family),model_for(family,kind),record_codec=C)
                self.assertEqual((proof.interior_density_XMY,proof.interior_density_full,proof.jacobian),(F(1,16),F(1,64),1))
                self.assertEqual(proof.total_intervention_law,kind!='fork')
                self.assertIn('globally defined',proof.boundary_scope)
                if family==recipes.BRANCH:self.assertEqual(proof.outer_kernel,'Z=M+U_Z; independent W')
                if family==recipes.COLLIDER:
                    self.assertEqual(proof.coordinate_shift,'m_prime=m-z; y_prime=y-z')
                    self.assertEqual(proof.interior_density_scope,'conditional_XMY_given_Z')
                else:self.assertEqual(proof.interior_density_scope,'joint_XMY')
            # Independent linear algebra checks the registered source program,
            # expanded noise matrix and ideal population covariance. This is
            # not a guarantee of finite-sample rank or faithfulness.
            item=recipes.recipe(family,profile=recipes.DIVERSE);a=item.total_noise
            inverse=[[int(i==j) for j in range(5)] for i in range(5)]
            for role,parents in item.mechanisms:
                for parent in parents:inverse[role][parent]-=1
            self.assertEqual([[sum(inverse[i][k]*a[k][j] for k in range(5)) for j in range(5)] for i in range(5)],
                [[int(i==j) for j in range(5)] for i in range(5)])
            self.assertEqual(determinant(a),1)
            variance=(F(4,3),F(1,3),F(1,3),F(1,3),F(1,3))
            covariance=[[sum(a[i][k]*variance[k]*a[j][k] for k in range(5)) for j in range(5)] for i in range(5)]
            self.assertEqual(determinant(covariance),F(4,243))

    def test_direct_total_and_unproved_questions_remain_distinct(self):
        for family in FAMILIES:
            s=model_for(family);ws=[model_for(family,k) for k in ('fork','triangle')]
            # Compare the reference's full selected truth relation against the
            # generative parent program, not against native output or a score.
            questions=[(a+'>'+b,a,b) for a in records.COLUMNS for b in records.COLUMNS if a!=b]
            full=r.evaluate_models(s,[],[],questions,record_codec=C)
            parents={(records.COLUMNS[p],records.COLUMNS[role]) for role,ps in recipes.recipe(family,profile=recipes.DIVERSE).mechanisms for p in ps}
            self.assertEqual(dict(full.truth),{key:'yes' if (a,b) in parents else 'no' for key,a,b in questions})
            self.assertEqual({v for _,v in full.warrant},{'unresolved'})
            baseline=r.evaluate_models(s,ws,[],[('q','V1','V2')],record_codec=C)
            self.assertEqual(baseline.warrant,(('q','indeterminate'),))
            direct=r.evaluate_models(s,ws,[premise_for(family,True)],[('q','V1','V2'),('reverse','V2','V1')],record_codec=C)
            self.assertEqual(direct.warrant,(('q','yes'),('reverse','no')));self.assertEqual(direct.compatible_witnesses,())
            harm=r.evaluate_models(s,ws,[premise_for(family)],[('q','V1','V3'),('reverse','V3','V1')],record_codec=C)
            self.assertEqual(harm.truth,(('q','no'),('reverse','no')))
            self.assertEqual(harm.warrant,(('q','indeterminate'),('reverse','no')));self.assertEqual(harm.compatible_witnesses,(1,))
            unproved=r.evaluate_models(s,ws,[],[('q','V1','V5')],record_codec=C)
            self.assertEqual(unproved.warrant,(('q','unresolved'),))
            self.assertEqual(signed_outcomes('yes','yes','unresolved').incorrect_positive.upper,0)
            self.assertEqual(signed_outcomes('yes','unresolved','indeterminate').unwarranted_positive.lower,1)

    def test_changed_source_or_record_is_not_a_compatible_witness(self):
        for family in FAMILIES:
            s=model_for(family);other=recipes.BRANCH if family!=recipes.BRANCH else recipes.COLLIDER
            with self.assertRaises(ExecutionError):r.observational_law(s,model_for(other,'triangle'),record_codec=C)
        wrong=premise_for(recipes.CHAIN)
        with self.assertRaisesRegex(ExecutionError,'record_not_true'):r.evaluate_models(model_for(recipes.COLLIDER),[],[wrong],[('q','V1','V3')],record_codec=C)
        old=model_for();old['contract']=records.selected('RealModel')
        with self.assertRaises(ExecutionError):r.observational_law(model_for(),old,record_codec=C)

    def test_partial_clamp_changed_coordinates_and_resources_hold(self):
        for edit in (lambda p:p['intervention']['clamps'].pop(),lambda p:p['cause_values'].__setitem__(0,number(1)),lambda p:p['outcome_event'].update(threshold=number(1)),lambda p:p['intervention']['clamps'][0].update(value=number(1))):
            p=premise_for(recipes.COLLIDER,True);edit(p)
            with self.assertRaises(ExecutionError):r.evaluate_models(model_for(recipes.COLLIDER),[],[p],[('q','V1','V2')],record_codec=C)
        with self.assertRaises(CalculationHold):r.evaluate_models(model_for(recipes.COLLIDER),[],[premise_for(recipes.COLLIDER)],[('q','V1','V3')],record_codec=C,limits=Limits(rational_operations=1))

    def test_raw_unit_document_uses_record_specific_probabilities(self):
        p=premise_for(recipes.COLLIDER)
        text=delivery.render_document(p,b'Only a path is established.',variables={v:v for v in records.COLUMNS},record_codec=C)
        self.assertIn('131/192',text);self.assertIn('61/192',text)
        self.assertIn('raw underlying continuous-variable coordinates',text)
        self.assertNotIn('uniform_collider',text)
        with self.assertRaises(ExecutionError):delivery.render_document(p,b'comment',variables={v:v for v in records.COLUMNS})


if __name__=='__main__':unittest.main()
