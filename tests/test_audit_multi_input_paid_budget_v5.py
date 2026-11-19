"""V501/V502: bounded budget syntax is neither readiness nor authority."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4

from multi_input_case import sample,capture,pin
from crucis_causal.continuous import multi_input_records as w,proof_set_admission as a
from crucis_causal.execution import proof_records as core,proof_control
from crucis_causal.execution.model import ExecutionError
from crucis_causal.execution.qualification_control import QualificationHold
from crucis_causal.q1_pilot import multi_input_manifest as policy

P=w.PAID_BUDGET


class BudgetFormats(unittest.TestCase):
    def test_six_exact_roundtrips_preserve_released_records(self):
        for name in sorted(w.TIMED_RECORDS):
            v=sample(name,profile=P)
            self.assertEqual(w.loads(name,w.dumps(name,v)),v)
            self.assertEqual(w.profile_for(name,v['contract']),P)
            self.assertEqual(v['contract']['version'],'0.1.0-design.5')
            bad=deepcopy(v);bad['contract']['version']='0.1.0-design.6'
            with self.assertRaises(ExecutionError):w.validate(name,bad)
        for name in ('MaterialSpec','PopulationAssessment','TrancheSpec'):
            self.assertEqual(w.selected(name,profile=P),w.selected(name))
        v=sample('ProofSetSpec',profile=P)
        self.assertEqual(v['selected'][0]['release_proof']['payload_format'],w.selected('MaterialAssessment'))
        with self.assertRaises(ExecutionError):w.selected('V5ProofSetSpec')

    def test_canonical_budget_bound_and_old_literal_remain_distinct(self):
        v=sample('WindowManifest',profile=P);provider=v['limits']['provider']
        provider.update(output_tokens='25000',physical_attempt_reservation_microUSD='150000')
        self.assertEqual(w.loads('WindowManifest',w.dumps('WindowManifest',v)),v)
        for n in ('1','1000000'):
            provider['output_tokens']=n;w.validate('WindowManifest',v)
        for n in ('0','01','-1','1.0','1e6','1000001',25000,True):
            with self.subTest(n=n):
                provider['output_tokens']=n
                with self.assertRaises(ExecutionError):w.validate('WindowManifest',v)
        provider['output_tokens']='25000'
        provider['physical_attempt_reservation_microUSD']='625001'
        with self.assertRaisesRegex(ExecutionError,'reservation_bound'):w.validate('WindowManifest',v)
        old=sample('WindowManifest',profile=w.PAID_PROVIDER)
        old['limits']['provider']['output_tokens']='25000'
        with self.assertRaises(ExecutionError):w.validate('WindowManifest',old)
        provider.update(physical_attempt_reservation_microUSD='150000',model='unqualified-model')
        self.assertEqual(w.validate('WindowManifest',v),v)
        self.assertFalse(core.is_readiness(v))

    def test_paid_one_and_physical_limits_are_unchanged(self):
        self.assertEqual(w.phase_bounds(P),('110000000000','120000000000'))
        self.assertIsNone(w.physical_timing_profile(P))
        with self.assertRaises(QualificationHold):proof_control.timing_bounds(P)
        self.assertEqual(policy.limits('paid_development_sizing',1,profile=P),policy.limits('paid_development_sizing',1))
        for purpose,n in (('free_native_qualification',3),('controlled_fixture',1),('paid_development_sizing',2)):
            with self.assertRaises(ExecutionError):policy.limits(purpose,n,profile=P)
        self.assertEqual(a.manifest_check(profile=P)['version'],w.PAID_BUDGET_VERSION)

    def test_cross_version_parents_results_history_and_context_reject(self):
        fields={'WindowManifest':'proof_set','MaterialAssessment':'verification_intent',
            'VerificationObservation':'intent','ReadinessAssessment':'manifest'}
        for profile in (None,w.FREE_THREE_TIMING,w.PAID_PROVIDER):
            for name,field in fields.items():
                v=sample(name,profile=P);v[field]['payload_format']['version']=w.profile_version(profile)
                with self.assertRaises(ExecutionError):w.validate(name,v)
            v=sample('MaterialAssessment',profile=P)
            v['predecessors']=[{**pin('MaterialAssessment'),'payload_format':w.selected('MaterialAssessment',profile=profile)}]
            with self.assertRaises(ExecutionError):w.validate('MaterialAssessment',v)
            v=sample('VerificationObservation',profile=P);c=v['checks'][0]
            c.update(state='result_recorded',result={'state':'known','value':pin('V5MaterialAssessment'),'basis':[v['audience']]})
            from continuous_case import ref
            c['commit_evidence']=[ref('s3.effect_observation')]
            w.validate('VerificationObservation',v)
            c['result']['value']['payload_format']=w.selected('MaterialAssessment',profile=profile)
            with self.assertRaises(ExecutionError):w.validate('VerificationObservation',v)
        v=sample('ProofSetSpec',profile=w.PAID_PROVIDER)
        v['contract']=w.selected('ProofSetSpec',profile=P)
        with self.assertRaisesRegex(ExecutionError,'context_digest'):w.validate('ProofSetSpec',v)


class ConnectedBudget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from multi_input_window_case import window
        from multi_input_phase_case import complete
        cls.temp=TemporaryDirectory(prefix='v502-connected-')
        cls.x=complete(Path(cls.temp.name),window(paid=True,profile=P),profile=P)

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def assess(self,observation):
        x=self.x
        return a.assess(x.window.manifest_pin,population=x.window.x.population,phase=x.phase,
            observation_pin=observation,header=x.header,procedure=x.procedure,
            read=x.window.x.f.read(),manifest_validator=policy.qualify)

    def test_actual_one_input_child_and_readiness(self):
        x=self.x
        self.assertTrue(x.readiness.ready,x.readiness.payload['facets'])
        self.assertEqual(len(x.phase.body['results']),1)
        self.assertEqual(x.control.inspect()['used']['cold_check'],1)
        self.assertTrue(core.all_verified(x.phase.body['results'][0]['facets']))
        p=x.window.manifest['limits']['provider']
        self.assertEqual((p['output_tokens'],p['physical_attempt_reservation_microUSD']),('25000','150000'))
        x.control.install_readiness(x.readiness)
        with self.assertRaises(ExecutionError):a.exact_emission(x.readiness,x.control,x.window.x.r.emissions[0],native=True)

    def test_missing_substituted_and_wrong_version_results_cannot_be_ready(self):
        x=self.x;f=x.window.x.f
        for kind in ('missing','substituted','wrong_version','same_version_other_result'):
            h=w.resolver(f.read()).artifact(x.observation,'VerificationObservation');h['id']=str(uuid4())
            if kind=='missing':h['checks'][0]['state']='started_unknown'
            elif kind=='substituted':h['checks'][0]['result']['value']=x.window.selected[0]['release_proof']
            elif kind=='wrong_version':h['checks'][0]['result']['value']['payload_format']=w.selected('MaterialAssessment',profile=w.PAID_PROVIDER)
            else:
                result=w.resolver(f.read()).artifact(h['checks'][0]['result']['value'],'MaterialAssessment')
                result.update(id=str(uuid4()),check_key=str(uuid4()))
                h['checks'][0]['result']['value']=capture(f,'MaterialAssessment',result,profile=P)
            if kind in ('substituted','wrong_version'):
                with self.assertRaises(ExecutionError):capture(f,'VerificationObservation',h,profile=P)
            else:
                held=self.assess(capture(f,'VerificationObservation',h,profile=P))
                self.assertFalse(held.ready)
                self.assertEqual(held.payload['facets']['cold_coverage']['state'],'unresolved')

    def test_late_commit_and_unresolved_settlement_hold(self):
        x=self.x;f=x.window.x.f
        for kind in ('equal','late','settlement'):
            h=w.resolver(f.read()).artifact(x.observation,'VerificationObservation');h['id']=str(uuid4())
            if kind=='settlement':h['worker_settlement']['value']['state']='disputed'
            else:h['checks'][0]['durable_result']['value']['tick_ns']=str(int(x.phase.body['receipt']['work_end_ns'])+(kind=='late'))
            held=self.assess(capture(f,'VerificationObservation',h,profile=P))
            self.assertFalse(held.ready)
            self.assertEqual(held.payload['facets']['settlement' if kind=='settlement' else 'timeliness']['state'],'unresolved')

    def test_bound_closure_uses_one_read_budget_and_detects_substitution(self):
        x=self.x;f=x.window.x.f;r=w.resolver(f.read())
        r.closure(x.observation,'VerificationObservation');used=r.bytes
        r.closure(x.observation,'VerificationObservation');self.assertEqual(r.bytes,used)
        short=replace(f.read(),limits=replace(f.read().limits,max_external_bytes=str(used-1)))
        with self.assertRaises(ExecutionError):w.resolver(short).closure(x.observation,'VerificationObservation')
        changed=deepcopy(x.observation);changed['content_digest']['value']='0'*64
        with self.assertRaises(ExecutionError):w.resolver(f.read()).artifact(changed,'VerificationObservation')

    def test_recovery_preserves_original_phase_without_replay_or_relaunch(self):
        from unittest.mock import patch
        from crucis_causal.continuous import checker,bit_source,proof_verifier
        from crucis_causal.execution import proof_process
        from crucis_causal.execution.model import digest,canonical
        x=self.x;f=x.window.x.f
        program=proof_process.install_program(Path(proof_verifier.__file__),scope='test_fixture')
        with patch.object(checker,'check',side_effect=AssertionError('numerical replay')),patch.object(
                bit_source,'derive',side_effect=AssertionError('new derivation')):
            recovered=x.coordinator.restore(x.phase.body['operation_id'],root=Path(self.temp.name)/'retained',program=program,
                qualify_capture=lambda binding:digest(canonical(binding)),
                read_result=lambda pin,raw:w.resolver(f.read()).artifact(pin,'MaterialAssessment'))
        self.assertEqual(recovered.body,x.phase.body)
        def forbidden(*args):raise AssertionError('duplicate launch callback')
        with self.assertRaisesRegex(QualificationHold,'reconcile_only'):
            x.coordinator.run(x.phase.body['operation_id'],x.coordinator.lookup(x.phase.body['operation_id'])['body'],
                program=program,root=Path(self.temp.name)/'duplicate',prepare_sources=forbidden,
                capture_result=forbidden,validate_result=forbidden)


from multi_input_isolation import load_tests
