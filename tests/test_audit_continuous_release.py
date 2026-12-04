"""RC5 final B0 absence-to-reference-to-S4 integration; controlled output only."""
import unittest

from continuous_stage_case import build
from continuous_scope_case import capture
from continuous_reference_case import references
from declared_absence_case import AbsenceFixture
from declared_assessment_case import Fixture
import declared_stage_case as old
from crucis_causal.execution.model import Builder,contract,index,unknown,qualified
from crucis_causal.measurement import declared_assessment as a


class ContinuousRelease(unittest.TestCase):
    def test_qualified_b0_absence_reaches_shared_s4_with_indeterminate_warrant(self):
        x=build('B1')
        b=Builder('CF05 prior independent B0 scope audience')
        audience=b.add('audience',{'purpose':contract('s3.private_fixture'),'recipients':index([x.bridge]),
            'disclosure_policy':x.policy,'authority':unknown()})
        root=b.add('projection_view',{'view_role':'audience_projection','audience':audience,
            'projection_contract':contract('crucis.fixture.premeasurement_audience'),
            'members':index([audience]),'claims':index(),'limits':index()})
        view=old.frame3(b,root,(x.initial,));x.all_views[view.package_id]=view
        x.scope_audience=qualified(audience,view.package_id)
        absence=AbsenceFixture(case_value=x)
        native=Fixture(case_value=absence.x,initial_ingress=False,scope_capture=capture,matrix=[[0]*5 for _ in range(5)])
        basis,body,basis_context=absence.qualified_basis()
        self.assertEqual(body['admitted_premises'],[])
        self.assertIs(a._basis(basis,basis_context).received,False)
        # Admit fresh meaning assessments at the same selected cutoff as the
        # qualified evidence basis. Preserve the earlier assessment records.
        native.frontier=basis_context.frontier
        native.qualifications=native.qualify(('direct_positive','closed_negative'))
        native.meanings=a.MeaningRegistry()
        native.meanings.register(a.MeaningProfile(native.profile,native.decoder,native.pin,
            native.qualifier,tuple(native.qualifications)))
        refs=references(native,'B0',basis=basis)
        supplied=dict(source=basis_context.source,
            implementations=(native.pin.reference,basis_context.source['implementation']),
            frontier=basis_context.frontier,checks=(*native.context().checks,*basis_context.checks))
        interpreted=native.interpret(**supplied);self.assertFalse(interpreted.holds,interpreted.holds)
        interpretation=native.record_interpretation(interpreted,edit=lambda value:value.update(
            source=basis_context.source,implementations=list(supplied['implementations'])))
        context=native.context(references=refs.registry,reference_policy=refs.context.reference_policy,
            **supplied)
        self.assertIs(a._basis(basis,context).received,False)
        result=a.Adjudicator().assess(interpretation,refs.truth,refs.warrant,basis,a.RULE,context)
        self.assertFalse(result.holds,result.holds)
        self.assertEqual([(r['native'],r['warrant']) for r in result.rows],
            [('no','indeterminate'),('no','indeterminate')])
        from crucis_causal.execution.stage_records import exact
        self.assertTrue(all(exact(r['unwarranted_negative']['value']['lower'])==1
            and exact(r['unwarranted_negative']['value']['upper'])==1 for r in result.rows))


if __name__=='__main__':unittest.main()
