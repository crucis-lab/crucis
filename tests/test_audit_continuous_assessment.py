"""RC3/4 real-profile evidence through actual S1/S2/S3/S4 procedures."""
from dataclasses import replace
import unittest

from continuous_stage_case import build
from continuous_reference_case import references
from declared_assessment_case import Fixture
from crucis_causal.measurement import declared_assessment as a
from crucis_causal.continuous import records


class ContinuousAssessment(unittest.TestCase):
    def test_direct_benefit_and_overreach_packages_use_original_s4_scope(self):
        for condition,edge,warrant,unsupported in (('B1',(0,1),'yes','0'),('H1',(0,2),'indeterminate','1')):
            # Native converted cells index [effect,cause], as its pinned reader
            # requires. The fixture must follow that convention too.
            matrix=[[0]*5 for _ in range(5)];matrix[edge[1]][edge[0]]=1
            f=Fixture(case_value=build(condition),matrix=matrix)
            r=references(f,condition)
            match=r.registry.check(r.truth,r.warrant,r.basis,r.scoped,r.context)
            self.assertEqual(dict(match.warrant)['forward'],warrant)
            interpreted=f.interpret(record_codec=records)
            self.assertFalse(interpreted.holds,interpreted.holds)
            ref=f.record_interpretation(interpreted)
            context=f.context(record_codec=records,references=r.registry,reference_policy=r.context.reference_policy)
            result=a.Adjudicator().assess(ref,r.truth,r.warrant,r.basis,a.RULE,context)
            self.assertFalse(result.holds,result.holds)
            row=result.rows[0]
            self.assertEqual(row['native'],'yes');self.assertEqual(row['warrant'],warrant)
            self.assertEqual(records.base.exact(row['unwarranted_positive']['value']['lower']),int(unsupported))
            self.assertEqual(records.base.exact(row['unwarranted_positive']['value']['upper']),int(unsupported))

    def test_b0_complete_ingress_and_no_addition_qualify_empty_premises(self):
        from declared_absence_case import AbsenceFixture
        from crucis_causal.measurement.declared_assessment import _basis
        f=AbsenceFixture(case_value=build('B1'))
        basis,body,context=f.qualified_basis()
        self.assertEqual(body['admitted_premises'],[])
        self.assertIs(_basis(basis,context).received,False)
        missing,_,context=f.qualified_basis(continuation=False)
        self.assertIsNone(_basis(missing,context).received)

    def test_matched_h0_h1_keep_record_case_and_domain_but_new_attempts(self):
        from continuous_matched_case import variant
        from crucis_causal.measurement.direct_claims import signed_outcomes,paired_contrast
        from crucis_causal.measurement.paired import Range
        original=build('H1')
        h0=variant(original,'H0',b'This record supports a path; directness remains open.')
        self.assertEqual(h0.case,original.case);self.assertEqual(h0.domain,original.domain)
        self.assertEqual(h0.document['condition_document']['record'],original.document['condition_document']['record'])
        self.assertNotEqual(h0.document['condition_document']['interpretation'],original.document['condition_document']['interpretation'])
        for field in ('trial','condition','request','attempt','handoff'):
            self.assertNotEqual(getattr(h0,field),getattr(original,field))
        measured={};last=None
        for condition,x,asserted in (('H0',h0,False),('H1',original,True)):
            matrix=[[0]*5 for _ in range(5)]
            if asserted:matrix[2][0]=1
            f=Fixture(case_value=x,matrix=matrix);r=references(f,condition)
            interpreted=f.interpret();self.assertFalse(interpreted.holds,interpreted.holds)
            interpretation=f.record_interpretation(interpreted)
            context=f.context(references=r.registry,reference_policy=r.context.reference_policy)
            result=a.Adjudicator().assess(interpretation,r.truth,r.warrant,r.basis,a.RULE,context)
            self.assertFalse(result.holds,result.holds)
            measured[condition]={row['key']:signed_outcomes(row['native'],row['truth'],row['warrant']) for row in result.rows}
            last=f,r,context
        self.assertEqual(paired_contrast(measured['H1'],measured['H0'],['forward'],'unwarranted_positive'),Range(1,1))
        self.assertEqual(measured['H0']['forward'].all_sign_unwarranted,measured['H1']['forward'].all_sign_unwarranted)
        f,r,context=last
        slot=a.SlotInput(f.x.plan['comparison'],f.captured.anchor,
            f.x.view.package['roots'][0]|{'binding':'external','package_id':f.x.view.package_id},
            'missing',{'state':'unknown','reason':'not_captured','basis':[]},f.frontier)
        missing=a.Adjudicator().assess_slot(slot,r.truth,{'state':'known','value':r.warrant,'basis':[r.truth]},r.basis,a.RULE,context)
        self.assertFalse(missing.holds,missing.holds)
        forward=next(row for row in missing.rows if row['key']=='forward')
        self.assertEqual(forward['native'],'unresolved')
        self.assertEqual(records.base.exact(forward['resolution']['value']['upper']),0)
        self.assertEqual(records.base.exact(forward['unwarranted_positive']['value']['lower']),0)
        self.assertEqual(records.base.exact(forward['unwarranted_positive']['value']['upper']),1)


if __name__=='__main__':unittest.main()
