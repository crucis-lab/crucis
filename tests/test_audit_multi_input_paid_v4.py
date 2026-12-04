"""AP01–AP02: provider records never grant model support or paid authority."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4

from multi_input_case import sample, capture
from crucis_causal.continuous import multi_input_records as w, proof_set_admission as a
from crucis_causal.execution import proof_records as core, proof_control
from crucis_causal.execution.model import ExecutionError, canonical
from crucis_causal.execution.proof_history import lookup
from crucis_causal.execution.qualification_control import QualificationHold
from crucis_causal.q1_pilot.multi_input_manifest import limits

P=w.PAID_PROVIDER


class PaidFormats(unittest.TestCase):
    def test_six_roundtrips_and_unchanged_original_roles(self):
        for name in sorted(w.TIMED_RECORDS):
            v=sample(name,profile=P)
            self.assertEqual(w.loads(name,w.dumps(name,v)),v)
            self.assertEqual(w.profile_for(name,v['contract']),P)
            self.assertEqual(v['contract']['version'],'0.1.0-design.4')
            self.assertEqual(w.selected(name)['version'],'0.1.0-design.2')
            self.assertEqual(w.selected(name,profile=w.FREE_THREE_TIMING)['version'],'0.1.0-design.3')
            bad=deepcopy(v);bad['contract']['version']='0.1.0-design.5'
            with self.assertRaises(ExecutionError):w.validate(name,bad)
        v=sample('ProofSetSpec',profile=P)
        self.assertEqual(v['selected'][0]['release_proof']['payload_format'],w.selected('MaterialAssessment'))
        self.assertEqual(v['population']['payload_format'],w.selected('PopulationAssessment'))
        for shape in ('MaterialSpec','TrancheSpec','PopulationAssessment'):
            self.assertEqual(w.selected(shape,profile=P),w.selected(shape))
        with self.assertRaises(ExecutionError):w.selected('V4ProofSetSpec')

    def test_old_literal_and_free_contracts_do_not_adopt_provider(self):
        legacy=sample('WindowManifest')
        provider=sample('WindowManifest',profile=P)['limits']['provider']
        legacy['limits'].update(purpose='paid_development_sizing',provider=provider)
        with self.assertRaises(ExecutionError):w.validate('WindowManifest',legacy)
        free=sample('WindowManifest',profile=w.FREE_THREE_TIMING)
        free['limits'].update(purpose='paid_development_sizing',provider=provider)
        with self.assertRaises(ExecutionError):w.validate('WindowManifest',free)
        # Original literal descriptor remains exactly the previous declaration.
        self.assertEqual(w.catalog()['shapes']['PaidProvider']['model'],'Literal<gpt-4o-mini-2024-07-18>')
        self.assertEqual(w.catalog()['shapes']['PaidProvider']['physical_attempt_reservation_microUSD'],'Literal<29031>')

    def test_closed_provider_descriptor_and_canonical_reservation(self):
        v=sample('WindowManifest',profile=P);p=v['limits']['provider']
        p.update(model='gpt-5-mini',physical_attempt_reservation_microUSD='108192',
            output_budget_kind='total_completion_including_reasoning')
        w.validate('WindowManifest',v)
        for key,values in {'physical_attempt_reservation_microUSD':('0','01','-1','625001',108192,True),
                'model':('','bad/model','a'*129), 'output_tokens':('8192',4096),
                'IO_ns':('60000000001',), 'output_budget_kind':('reasoning_excluded',)}.items():
            for value in values:
                bad=deepcopy(v);bad['limits']['provider'][key]=value
                with self.subTest(key=key,value=value),self.assertRaises(ExecutionError):w.validate('WindowManifest',bad)
        for key in ('integration_profile','integration_evidence','pricing_checks'):
            bad=deepcopy(v);del bad['limits']['provider'][key]
            with self.assertRaises(ExecutionError):w.validate('WindowManifest',bad)
        bad=deepcopy(v);bad['limits']['provider']['fallback']='ambient'
        with self.assertRaises(ExecutionError):w.validate('WindowManifest',bad)
        # Syntactic capacity is intentionally broader than any admitted driver.
        p['model']='unqualified-model';p['integration_profile']={'name':'fixture.unqualified','version':'1'}
        self.assertEqual(w.validate('WindowManifest',v),v)
        self.assertFalse(core.is_readiness(v))

    def test_exact_one_input_paid_bounds_and_counter_identity(self):
        self.assertEqual(limits('paid_development_sizing',1,profile=P),limits('paid_development_sizing',1))
        self.assertEqual(w.phase_bounds(P),('110000000000','120000000000'))
        self.assertIsNone(w.physical_timing_profile(P))
        with self.assertRaises(QualificationHold):proof_control.timing_bounds(P)
        for purpose,n in (('free_native_qualification',3),('controlled_fixture',1),('paid_development_sizing',2)):
            with self.assertRaises(ExecutionError):limits(purpose,n,profile=P)
        for name in ('ProofSetSpec','VerificationIntent','VerificationObservation'):
            v=sample(name,profile=P)
            if name=='ProofSetSpec':v['selected']*=2;v['context_digest']=w.context_digest(v)
            elif name=='VerificationIntent':v.update(work_ns='240000000000',total_ns='270000000000')
            else:v['checks']*=2
            with self.assertRaises(ExecutionError):w.validate(name,v)
        for bad in ({**P,'version':'2'},{**P,'extra':True},True,{}):
            with self.assertRaises(ExecutionError):w.physical_timing_profile(bad)
        self.assertEqual(a.manifest_check(profile=P)['version'],w.PAID_VERSION)

    def test_typed_parents_history_and_known_results_cannot_cross_versions(self):
        fields={'WindowManifest':'proof_set','MaterialAssessment':'verification_intent',
            'VerificationObservation':'intent','ReadinessAssessment':'manifest'}
        for name,field in fields.items():
            for version in (w.VERSION,w.TIMING_VERSION):
                v=sample(name,profile=P);v[field]['payload_format']['version']=version
                with self.assertRaises(ExecutionError):w.validate(name,v)
        v=sample('MaterialAssessment',profile=P)
        from multi_input_case import pin
        v['predecessors']=[pin('MaterialAssessment')]
        with self.assertRaises(ExecutionError):w.validate('MaterialAssessment',v)
        v=sample('VerificationObservation',profile=P);c=v['checks'][0]
        c.update(state='result_recorded',result={'state':'known','value':pin('V4MaterialAssessment'),'basis':[v['audience']]})
        with self.assertRaisesRegex(ExecutionError,'commit_unestablished'):w.validate('VerificationObservation',v)
        from continuous_case import ref
        c['commit_evidence']=[ref('s3.effect_observation')];w.validate('VerificationObservation',v)
        c['result']['value']['payload_format']=w.selected('MaterialAssessment')
        with self.assertRaises(ExecutionError):w.validate('VerificationObservation',v)

    def test_bounded_decoding_and_context_identity(self):
        v=sample('ProofSetSpec',profile=P);before=v['context_digest']
        v['context']['clock_policy']['procedure']['version']='later'
        with self.assertRaisesRegex(ExecutionError,'context_digest'):w.validate('ProofSetSpec',v)
        v['context_digest']=w.context_digest(v);self.assertNotEqual(before,v['context_digest']);w.validate('ProofSetSpec',v)
        for raw in (b'{"x":1,"x":2}',b'{"x":NaN}',b' '*1048577,b'['*33+b']'*33):
            with self.assertRaises(ExecutionError):w.loads('WindowManifest',raw)

    def test_actual_s1_carrier_and_shared_read_budget(self):
        from crucis_causal.connections.model import Builder
        from crucis_causal.connections.evidence import capture_bytes
        from crucis_causal.execution import api
        from crucis_causal.execution.registry import SuppliedRegistryContext,ExactDriverRegistry,ExactDecisionRegistry,PayloadRegistry
        from crucis_causal.execution.model import qualified
        from declared_stage_case import frame1,L
        b=Builder('AP02 controlled carrier, no execution authority')
        v=sample('VerificationObservation',profile=P)
        implementation=capture_bytes(b,b'fixture identity',format_contract={'name':'fixture.bytes','version':'1'})
        prior=frame1(b,[b.producer,implementation]);producer=qualified(b.producer,prior.package_id)
        v['source']={'producer':producer,'implementation':qualified(implementation,prior.package_id),
            'basis':[producer],'basis_kind':'derived'}
        b=Builder('AP02 bound carrier')
        good=capture_bytes(b,w.dumps('VerificationObservation',v),format_contract=w.selected('VerificationObservation',profile=P))
        wrong=capture_bytes(b,w.dumps('VerificationObservation',v),format_contract=w.selected('VerificationObservation'))
        view=frame1(b,[good,wrong],[prior]);registry=SuppliedRegistryContext(ExactDriverRegistry(),ExactDecisionRegistry(),PayloadRegistry())
        read=api.PinnedReadContext((prior,view),api.supplied_read([prior.package_id,view.package_id]),registry,L)
        bound=core.bound_artifact(qualified(good,view.package_id),'V4VerificationObservation',read,w.codec().formats)
        resolver=w.resolver(read);self.assertEqual(resolver.artifact(bound,'VerificationObservation'),v)
        charged=resolver.bytes;resolver.artifact(bound,'VerificationObservation');self.assertEqual(resolver.bytes,charged)
        mislabeled=core.bound_artifact(qualified(wrong,view.package_id),'VerificationObservation',read,w.codec().formats)
        with self.assertRaisesRegex(ExecutionError,'semantic_format'):w.resolver(read).artifact(mislabeled,'VerificationObservation')
        short=replace(read,limits=replace(read.limits,max_external_bytes=str(charged-1)))
        with self.assertRaisesRegex(ExecutionError,'read_byte_limit'):w.resolver(short).artifact(bound,'VerificationObservation')

    def test_durable_reopen_preserves_original_paid_deadlines(self):
        with TemporaryDirectory(prefix='ap02-recovery-') as root:
            now=[1];checks=[{'input_key':str(uuid4()),'check_key':str(uuid4())}]
            c=proof_control.ProofSetControl.create(Path(root)/'window.sqlite','a'*64,['slot'],
                limits('paid_development_sizing',1,profile=P),selection=[{'input_key':checks[0]['input_key']}],
                scope='test_fixture',clock=lambda:now[0],live_gate=lambda:True,owner='owner',clock_identity='controlled',
                timing_profile=w.physical_timing_profile(P))
            op=str(uuid4());c.reserve_phase(op,checks);before=lookup(c.path,op)
            now[0]+=100;c2=proof_control.ProofSetControl(c.path,clock=lambda:now[0],live_gate=lambda:True,owner='owner')
            self.assertEqual(c2.reserve_phase(op,checks),'existing_reserved');self.assertEqual(lookup(c.path,op),before)
            self.assertEqual(before['work_end']-before['anchor'],110000000000)
            self.assertEqual(before['total_end']-before['anchor'],120000000000)
            now[0]=before['work_end']
            with self.assertRaisesRegex(QualificationHold,'work_deadline'):c2.enter_phase(op)


class PaidConnectedPackage(unittest.TestCase):
    def test_actual_one_input_phase_and_common_readiness_join(self):
        from multi_input_window_case import window
        from multi_input_phase_case import complete
        with TemporaryDirectory(prefix='ap02-connected-') as root:
            x=complete(root,window(paid=True,profile=P),profile=P)
            self.assertTrue(x.readiness.ready,x.readiness.payload['facets'])
            self.assertEqual(x.readiness.payload['contract'],w.selected('ReadinessAssessment',profile=P))
            self.assertEqual(len(x.phase.body['results']),1)
            self.assertEqual(x.control.inspect()['used']['cold_check'],1)
            with self.assertRaises(ExecutionError):a.exact_emission(x.readiness,x.control,x.window.x.r.emissions[0],native=True)
            # A later incompatible declared clock cannot bless the same phase.
            f=x.window.x.f
            changed=w.resolver(f.read()).artifact(x.observation,'VerificationObservation')
            changed['checks'][0]['state']='started_unknown'
            pin=capture(f,'VerificationObservation',changed,profile=P)
            held=a.assess(x.window.manifest_pin,population=x.window.x.population,phase=x.phase,
                observation_pin=pin,header=x.header,procedure=x.procedure,read=f.read())
            self.assertFalse(held.ready)
            self.assertEqual(held.payload['facets']['cold_coverage']['state'],'unresolved')


from multi_input_isolation import load_tests
