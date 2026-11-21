"""Prospective main gate controls; no main samples, seeds or Native entry."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from continuous_case import uid, ref, number, source, unknown, known
from multi_input_case import blob
from crucis_causal.execution.model import ExecutionError, digest, canonical
from crucis_causal.q1_pilot import main_records as w, main_admission as a, query_policy
from crucis_causal.continuous import multi_input_records as legacy
from crucis_causal.execution import proof_records as core


def head(shape):
    return {'id':uid(shape), 'contract':w.selected(shape), 'source':source(),
            'predecessors':[], 'change_basis':[]}


def pin(shape, name=None):
    return {**blob(name or shape), 'payload_format':w.selected(shape) if shape in w.BODIES else w.SCALAR.selected(shape)}


def planned():
    strata=[{'key':'C'+str(j),'family':family,'source_model':pin('RealModel',family),'weight':number('1/3')}
            for j,family in enumerate(w.FAMILIES)]
    slots=[]
    for t in range(1,6):
        for j in range(3):
            for d in (2*t-1,2*t):
                name='main-'+str(t)+'-'+str(j)+'-'+str(d)
                slots.append({'input_key':uid(name),'case_slot':ref('s2.case_slot',name), 'tranche':str(t),
                    'stratum_key':strata[j]['key'],'draw_ordinal':str(d),'weight':number('1/30'),
                    'generation_spec':pin('GenerationSpec','spec-'+str(j))})
    return {**head('MainStudySpec'),'purpose':'main_study','scope':'released_benchmark',
        'frame':ref('s2.selection_rule','new-main-frame'),'strata':strata,'slots':slots,
        'generation_assignment':ref('s2.randomization_spec','new-main-assignment'),
        'workflow_order_assignment':ref('s2.randomization_spec','new-main-order'),
        'query_policy':blob('common-five-minute-query'),'allowance_minutes':'5','arms':list(w.ARMS),
        'replacement':'none','population':'all_thirty_intended','batching':'five_six_member_tranches',
        'held_generation':'retain_in_intended_population','frontier':ref('s3.frontier'), 'audience':ref('s3.audience')}


def account(spec=None):
    spec=spec or planned()
    return {**head('MainSupplyAccount'),'study':pin('MainStudySpec'),
        'members':[{'input_key':s['input_key'],'state':'planned','intent':unknown(),'emission':unknown(),
                    'case_revision':unknown(),'workflow_order':unknown(),'evidence':[],'reason':'not_started'} for s in spec['slots']],
        'frontier':spec['frontier'],'audience':spec['audience']}


class MainWire(unittest.TestCase):
    def test_thirty_balanced_draws_are_not_a_legacy_six_frame(self):
        v=planned();self.assertEqual(w.loads('MainStudySpec',w.dumps('MainStudySpec',v)),v)
        self.assertEqual(sum(s['tranche']=='1' for s in v['slots']),6)
        with self.assertRaises(ExecutionError):legacy.validate('TrancheSpec',v)
    def test_closed_fields_versions_and_missingness(self):
        for change in (lambda x:x.update(extra=True),lambda x:x['contract'].update(version='2'),
                       lambda x:x.update(scope='development_input'),lambda x:x.update(purpose='paid_development_sizing')):
            v=planned();change(v)
            with self.assertRaises(ExecutionError):w.validate('MainStudySpec',v)
        with self.assertRaises(ExecutionError):w.loads('MainStudySpec',b'{"id":1,"id":2}')
    def test_no_shortened_frame_or_repeated_units(self):
        for field, action in [('slots',lambda x:x.pop()),('slots',lambda x:x.__setitem__(1,deepcopy(x[0]))),
                              ('strata',lambda x:x.pop())]:
            v=planned();action(v[field])
            with self.assertRaises(ExecutionError):w.validate('MainStudySpec',v)
    def test_exact_source_allocation_weight_and_query_quantity(self):
        for change in (lambda x:x['slots'][0].update(weight=number('1/29')),
                       lambda x:x['slots'][0].update(tranche='5'),lambda x:x['slots'][0].update(draw_ordinal='10'),
                       lambda x:x['strata'][0].update(family=w.FAMILIES[1]),
                       lambda x:x['strata'][0].update(weight=number('1/2')),
                       lambda x:x.update(allowance_minutes='10'),lambda x:x['arms'].reverse()):
            v=planned();change(v)
            with self.assertRaises(ExecutionError):w.validate('MainStudySpec',v)
    def test_whole_supply_contains_planned_and_held(self):
        v=account();v['members'][0].update(state='held',evidence=[ref('s3.effect_observation')],reason='generation_held')
        self.assertEqual(len(w.validate('MainSupplyAccount',v)['members']),30)
        for change in (lambda x:x['members'].pop(),lambda x:x['members'][0].update(evidence=[]),
                       lambda x:x['members'][0].update(emission=known(pin('InputEmission')))):
            bad=deepcopy(v);change(bad)
            with self.assertRaises(ExecutionError):w.validate('MainSupplyAccount',bad)
    def test_realized_requires_all_identity_and_evidence_fields(self):
        v=account();v['members'][0].update(state='realized')
        with self.assertRaises(ExecutionError):w.validate('MainSupplyAccount',v)
    def test_history_keeps_denominator_and_intent(self):
        old=account();new=deepcopy(old);previous=pin('MainSupplyAccount')
        previous['content_digest']=digest(canonical(old));new['id']=uid('new-account')
        new['predecessors']=[previous];new['change_basis']=[ref('s3.effect_observation')]
        new['members'][0].update(state='held',intent=known(pin('RealizationIntent')),evidence=[ref('s3.effect_observation')],reason='held')
        self.assertEqual(len(a.transition(previous,old,new)['members']),30)
        latest=pin('MainSupplyAccount');latest['content_digest']=digest(canonical(new))
        current=deepcopy(new);current['id']=uid('third-account');current['predecessors']=[latest];current['members'][0]['intent']=unknown()
        with self.assertRaises(ExecutionError):a.transition(latest,new,current)
    def test_history_cannot_erase_hold_or_change_study(self):
        old=account();old['members'][0].update(state='held',evidence=[ref('s3.effect_observation')],reason='held')
        current=account();p=pin('MainSupplyAccount');p['content_digest']=digest(canonical(old));current['id']=uid('new-account');current['predecessors']=[p];current['change_basis']=[ref('s3.effect_observation')]
        with self.assertRaises(ExecutionError):a.transition(p,old,current)
        current=deepcopy(old);current['id']=uid('new-account');current['study']=pin('MainStudySpec','other');current['predecessors']=[p];current['change_basis']=[ref('s3.effect_observation')]
        with self.assertRaises(ExecutionError):a.transition(p,old,current)
    def test_wire_cannot_mint_an_actual_material_witness(self):
        with self.assertRaises(ExecutionError):a.Material(None,{}, {}, {},'0'*64)
    def test_history_pin_and_record_identity_cannot_be_reused(self):
        old=account();new=deepcopy(old);p=pin('MainSupplyAccount');p['content_digest']=digest(canonical(old))
        new['predecessors']=[p];new['change_basis']=[ref('s3.effect_observation')]
        with self.assertRaisesRegex(ExecutionError,'history_record_identity'):a.transition(p,old,new)
        new['id']=uid('next-account');p['content_digest']=digest(b'other')
        with self.assertRaisesRegex(ExecutionError,'history_pin'):a.transition(p,old,new)


class MainJoins(unittest.TestCase):
    """Explicit resolver/verification boundary doubles; not scientific material."""
    def setUp(self):
        self.spec=planned();self.acc=account(self.spec);self.sp=pin('MainStudySpec');self.ap=pin('MainSupplyAccount')
        self.resolve=SimpleNamespace(read=object())
        def artifact(p,shape):
            if shape=='MainStudySpec':return self.spec
            if shape=='MainSupplyAccount':return self.acc
            raise AssertionError(shape)
        self.resolve.artifact=artifact
    def test_wrong_or_incomplete_supply_join(self):
        with patch.object(a,'study',return_value=self.spec):
            self.assertEqual(len(a.supply(self.sp,self.ap,self.resolve)[1]['members']),30)
            self.acc['members'][0]['input_key']=uid('not-in-frame')
            with self.assertRaises(ExecutionError):a.supply(self.sp,self.ap,self.resolve)
    def test_material_cannot_enter_checker_before_freshness_joins(self):
        with patch.object(w,'resolver',return_value=self.resolve), patch.object(a,'study',return_value=self.spec), \
             patch.object(a.packages,'verify_emission_detailed') as numerical:
            with self.assertRaises(ExecutionError):
                a.verify_material(self.sp,self.ap,self.spec['slots'][0]['input_key'],read=object(),
                    commit=object(),accepted_checker=object(),assignment_checks=[],orders=None)
            numerical.assert_not_called()
    def test_no_main_preparation_without_full_freeze(self):
        with patch.object(w,'resolver',return_value=self.resolve),patch.object(a,'study',return_value=self.spec):
            with self.assertRaises(ExecutionError):
                a.prepare(self.sp,self.ap,self.spec['slots'][0]['input_key'],read=object(),materials=[],
                    header=head('MainPreparation'),main_freeze=unknown(),freeze_checks=[])
    def test_a_plain_dictionary_is_not_a_verifier_result(self):
        self.resolve.blob=lambda p:b'freeze'
        with patch.object(w,'resolver',return_value=self.resolve),patch.object(a,'study',return_value=self.spec), \
             patch.object(a.packages,'positive',return_value=True):
            with self.assertRaises(ExecutionError):
                a.prepare(self.sp,self.ap,self.spec['slots'][0]['input_key'],read=object(),materials=[{'passed':True}],
                    header=head('MainPreparation'),main_freeze=known(blob('freeze')),freeze_checks=[ref('s3.assessment')])


    def test_no_release_with_fewer_than_six_actual_materials(self):
        self.resolve.blob=lambda p:b'freeze'
        with patch.object(w,'resolver',return_value=self.resolve),patch.object(a,'study',return_value=self.spec), \
             patch.object(a.packages,'positive',return_value=True):
            with self.assertRaisesRegex(ExecutionError,'six_member_release_held'):
                a.prepare(self.sp,self.ap,self.spec['slots'][0]['input_key'],read=object(),materials=[],
                    header=head('MainPreparation'),main_freeze=known(blob('freeze')),freeze_checks=[ref('s3.assessment')])

    def test_complete_six_member_verifier_boundary_and_stale_witness(self):
        # Explicit checker/order/receipt boundary doubles. This is a wiring
        # control, not a real main emission or scientific verification receipt.
        from crucis_causal.q1_pilot.multi_input_population import OrderEvidenceIndex
        orders=OrderEvidenceIndex(lambda:None);orders.qualify=lambda *args:None
        data=b'controlled data';data_pin=blob('data');data_pin['content_digest']=digest(data)
        self.resolve.blob=lambda p:data if p['artifact']==data_pin['artifact'] else b'freeze'
        for j, m in enumerate(self.acc['members'][:6]):
            order={'specification':self.spec['workflow_order_assignment'],'material':blob('order'+str(j)),
                'capture':ref('s3.effect_observation','capture'+str(j)),'rank':known('0'),
                'arm_order':known(list(w.ARMS)),'assessments':[ref('s3.assessment')]}
            m.update(state='realized',intent=known(pin('RealizationIntent','intent'+str(j))),
                emission=known(pin('InputEmission','emission'+str(j))),case_revision=known(ref('s2.case_revision','case'+str(j))),
                workflow_order=known(order),evidence=[ref('s3.effect_observation')],reason='controlled')
        def occurrence(spec, study_pin, member, resolve):
            slot=next(s for s in spec['slots'] if s['input_key']==member['input_key'])
            return slot,{'seed_binding':ref('s1.artifact_snapshot','seed')}, {
                'data':{'artifact':data_pin['artifact'],'sha256':digest(data)['value'],'bytes':str(len(data))},
                'case_revision':member['case_revision']['value']}
        actual=SimpleNamespace(scope='released_benchmark',material=SimpleNamespace(all_verified=True),data_sha256=digest(data)['value'])
        with patch.object(w,'resolver',return_value=self.resolve),patch.object(a,'study',return_value=self.spec), \
             patch.object(a,'occurrence',side_effect=occurrence),patch.object(a.packages,'positive',return_value=True), \
             patch.object(a.packages,'verify_emission_detailed',return_value=actual) as checker, \
             patch.object(core,'bound_blob',return_value=data_pin):
            witnesses=[a.verify_material(self.sp,self.ap,m['input_key'],read=object(),commit=object(),
                accepted_checker=object(),assignment_checks=[ref('s3.assessment')],orders=orders) for m in self.acc['members'][:6]]
            self.assertEqual(checker.call_count,6)
            self.assertTrue(all(c.kwargs['scope']=='released_benchmark' and c.kwargs['record_codec'] is w.SCALAR for c in checker.call_args_list))
            result=a.prepare(self.sp,self.ap,self.spec['slots'][0]['input_key'],read=object(),materials=witnesses,
                header=head('MainPreparation'),main_freeze=known(blob('freeze')),freeze_checks=[ref('s3.assessment')])
            self.assertEqual(result['dispatch_authority'],'not_conferred');self.assertEqual(len(result['selected']),1)
            self.assertEqual(len(self.acc['members']),30)
            with self.assertRaises(AttributeError):witnesses[0].data_sha256='0'*64
            self.acc['members'][0]['reason']='later_changed_account'
            with self.assertRaisesRegex(ExecutionError,'material_context_mismatch'):
                a.prepare(self.sp,self.ap,self.spec['slots'][0]['input_key'],read=object(),materials=witnesses,
                    header=head('MainPreparation'),main_freeze=known(blob('freeze')),freeze_checks=[ref('s3.assessment')])


class CapturedMainFrame(unittest.TestCase):
    """Actual S1 snapshots and S2 membership; metadata only, no emitted input."""
    @classmethod
    def setUpClass(cls):
        from continuous_package_case import Fixture
        from continuous_release_case import raw_capture
        from crucis_causal.execution.model import qualified
        from crucis_causal.connections.model import contract
        f=cls.f=Fixture(record_codec=w.SCALAR,total_slots=30)
        v=planned();v['frame']=f.frame;v['audience']=f.audience;v['frontier']=f.frontier
        original=w.SCALAR.artifact(f.models['source'],'RealModel',f.read())
        for j,s in enumerate(v['strata']):
            model=deepcopy(original);model.update(id=uid('captured-model-'+str(j)),family=s['family'])
            mr=f.capture('RealModel',model)
            causal=w.SCALAR.artifact(f.class_definition,'RealClass',f.read())
            causal.update(id=uid('captured-class-'+str(j)),source_model=mr)
            cr=f.capture('RealClass',causal)
            g=deepcopy(f.docs['GenerationSpec']);g.update(id=uid('captured-spec-'+str(j)),case_scope=f.case_scope,
                source_model=mr,reference_class=cr,coordinates=f.coordinate,observation_policy=f.observation)
            g['input_shape']['rows']='1000'
            gr=f.capture('GenerationSpec',g)
            s['source_model']=core.bound_artifact(mr,'RealModel',f.read(),w.codec().formats)
            for slot in v['slots']:
                if slot['stratum_key']==s['key']:
                    slot['generation_spec']=core.bound_artifact(gr,'GenerationSpec',f.read(),w.codec().formats)
        for slot, actual in zip(v['slots'],f.slots):slot['case_slot']=actual
        q=raw_capture(f,query_policy.base_query('5').encode(),contract('utf8'))
        v['query_policy']=core.bound_blob(q,f.read());v['source']=original['source']
        cls.value=w.validate('MainStudySpec',v)
        def capture(value):
            r=raw_capture(f,w.dumps('MainStudySpec',value),w.selected('MainStudySpec'))
            return core.bound_artifact(r,'MainStudySpec',f.read(),w.codec().formats)
        cls.capture=staticmethod(capture);cls.study_pin=capture(v)
    def test_real_source_graph_and_s2_frame_resolve(self):
        r=w.resolver(self.f.read());value=a.study(self.study_pin,r)
        self.assertEqual(len(value['slots']),30);self.assertGreater(r.bytes,0)
        self.assertLess(r.bytes,67108864)
    def test_wrong_s2_membership_is_not_repaired(self):
        v=deepcopy(self.value);v['slots'][0]['case_slot']=ref('s2.case_slot','other')
        p=self.capture(v)
        with self.assertRaisesRegex(ExecutionError,'selection_rule_membership'):a.study(p,w.resolver(self.f.read()))
    def test_duplicate_frame_member_is_not_an_extra_occurrence(self):
        # An S2 resolver-boundary adverse case: equal sets alone can hide an
        # extra occurrence in the selected frame. Preserve exact multiplicity.
        resolve=w.resolver(self.f.read());original=resolve.record
        def duplicate(reference,kind):
            record,pid=original(reference,kind);record=deepcopy(record)
            record['payload']['inputs'].append(deepcopy(record['payload']['inputs'][0]))
            return record,pid
        resolve.record=duplicate
        with self.assertRaisesRegex(ExecutionError,'selection_rule_membership'):a.study(self.study_pin,resolve)
    def test_wrong_source_model_cannot_be_borrowed(self):
        v=deepcopy(self.value);v['slots'][0]['generation_spec']=v['slots'][2]['generation_spec']
        p=self.capture(v)
        with self.assertRaisesRegex(ExecutionError,'generation_source_mismatch'):a.study(p,w.resolver(self.f.read()))
    def test_modified_captured_bytes_are_rejected(self):
        p=deepcopy(self.study_pin);p['content_digest']=digest(b'not the captured spec')
        with self.assertRaises(ExecutionError):a.study(p,w.resolver(self.f.read()))
    def test_caller_read_budget_is_not_widened(self):
        from dataclasses import replace
        context=self.f.read();context=replace(context,limits=replace(context.limits,max_external_bytes='1024'))
        with self.assertRaises(ExecutionError):a.study(self.study_pin,w.resolver(context))


if __name__=='__main__':unittest.main()
