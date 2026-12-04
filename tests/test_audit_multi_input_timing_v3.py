"""FT01–FT03: installed formats, policy, and actual durable phase bounds."""
from copy import deepcopy
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4

from multi_input_case import sample
from crucis_causal.continuous import multi_input_records as w,proof_set_admission as a
from crucis_causal.q1_pilot.multi_input_manifest import limits
from crucis_causal.execution.model import ExecutionError
from crucis_causal.execution.proof_control import ProofSetControl
from crucis_causal.execution.proof_history import lookup
from crucis_causal.execution.qualification_control import QualificationHold

P=w.FREE_THREE_TIMING


class TimingFormats(unittest.TestCase):
    def test_legacy_bytes_match_prerequisite_commit(self):
        # Independently obtained from fdfb259's original codec/helper; these
        # cover syntactic compatibility, not acceptance of scientific evidence.
        from hashlib import sha256
        expected={
            'MaterialAssessment':'433741aa990e1ba52f9d6b60801f2cb547facf7a36925249f3e69239b305908c',
            'MaterialSpec':'6bb059bf964b4a1667b37c4052f5e610eae5a38644b43d8b01071cc1dff2ae42',
            'PopulationAssessment':'40437ffb96461446a79f81bb9b7b83fe73a18e6cb99b1b916613373905143f96',
            'ProofSetSpec':'52ca9d65a35e2b789e812fab085d448e90f13d4c3e89eafbca9108fde997f661',
            'ReadinessAssessment':'810aa15a575d7406d95c1629d33d6e2d6942b7fd7a4d5e4d903020acd06be13e',
            'TrancheSpec':'4fa25dfa983c947c34e1e55a2b1062cee997435d8289f86d1f96151c6ff28c70',
            'VerificationIntent':'fc207e9cd97fc06fa4c533e233bb1a9919bc846c8638be01064cdedc17445020',
            'VerificationObservation':'a236bc6fefb6d9fa1c1e102022e5e0ef944df9949afa734fa363be864e53fa67',
            'WindowManifest':'0cb07c1c3aa11858231c370dd29467c0c4a5905bd8af6ac1e10187917c00ed50'}
        self.assertEqual({s:sha256(w.dumps(s,sample(s))).hexdigest() for s in expected},expected)

    def test_six_roundtrips_without_changing_legacy_defaults(self):
        for name in w.TIMED_RECORDS:
            v=sample(name,profile=P)
            self.assertEqual(w.loads(name,w.dumps(name,v)),v)
            self.assertEqual(w.codec().loads(name,w.codec().dumps(name,v)),v)
            self.assertEqual(v['contract']['version'],'0.1.0-design.3')
            self.assertEqual(w.selected(name)['version'],'0.1.0-design.2')
            bad=deepcopy(v);bad['contract']['version']='0.1.0-design.4'
            with self.assertRaises(ExecutionError):w.validate(name,bad)
            bad=deepcopy(v);bad['extra']='forbidden'
            with self.assertRaises(ExecutionError):w.validate(name,bad)
        self.assertEqual(w.selected('MaterialSpec',profile=P),w.selected('MaterialSpec'))
        with self.assertRaises(ExecutionError):w.selected('V3ProofSetSpec')

    def test_old_s1_label_and_pin_cannot_mask_new_body_contract(self):
        from crucis_causal.connections.model import Builder
        from crucis_causal.connections.evidence import capture_bytes
        from crucis_causal.execution import api,proof_records as core
        from crucis_causal.execution.registry import SuppliedRegistryContext,ExactDriverRegistry,ExactDecisionRegistry,PayloadRegistry
        from crucis_causal.execution.model import qualified
        from declared_stage_case import frame1,L
        b=Builder('Explicit synthetic source')
        implementation=capture_bytes(b,b'fixture identity only',format_contract={'name':'fixture.bytes','version':'1'})
        v=frame1(b,[b.producer,implementation]);producer=qualified(b.producer,v.package_id)
        value=sample('VerificationObservation',profile=P)
        value['source']={'producer':producer,'implementation':qualified(implementation,v.package_id),
            'basis':[producer],'basis_kind':'derived'}
        b2=Builder('Intentionally mislabeled captured carrier')
        ref=capture_bytes(b2,w.dumps('VerificationObservation',value),format_contract=w.selected('VerificationObservation'))
        captured=frame1(b2,[ref],[v]);ref=qualified(ref,captured.package_id)
        registry=SuppliedRegistryContext(ExactDriverRegistry(),ExactDecisionRegistry(),PayloadRegistry())
        read=api.PinnedReadContext((v,captured),api.supplied_read([v.package_id,captured.package_id]),registry,L)
        pin=core.bound_artifact(ref,'VerificationObservation',read,w.codec().formats)
        with self.assertRaisesRegex(ExecutionError,'semantic_format_mismatch'):
            w.resolver(read).artifact(pin,'VerificationObservation')

    def test_exact_installed_selector_and_policy(self):
        for p in ({**P,'extra':'x'},'free',{},True):
            with self.assertRaises(ExecutionError):limits('free_native_qualification',3,profile=p)
        for purpose,n in (('paid_development_sizing',1),('controlled_fixture',3),('free_native_qualification',2)):
            with self.assertRaises(ExecutionError):limits(purpose,n,profile=P)
        old=limits('free_native_qualification',3);new=limits('free_native_qualification',3,profile=P)
        self.assertEqual({k:(old[k],new[k]) for k in old if old[k]!=new[k]},
            {'cold_work_ns':(110000000000,240000000000),'cold_total_ns':(120000000000,270000000000)})
        self.assertEqual(limits('paid_development_sizing',1)['cold_total_ns'],120000000000)
        self.assertNotEqual(a.manifest_check(profile=P),a.MANIFEST_CHECK)
        self.assertEqual(a.manifest_check(),a.MANIFEST_CHECK)

    def test_parent_affinity_and_original_scientific_roles(self):
        fields={'WindowManifest':('proof_set',),'MaterialAssessment':('verification_intent',),
            'VerificationObservation':('intent',),'ReadinessAssessment':('manifest','phase_observation')}
        for name,paths in fields.items():
            for field in paths:
                v=sample(name,profile=P);v[field]['payload_format']['version']=w.VERSION
                with self.assertRaises(ExecutionError):w.validate(name,v)
        v=sample('ProofSetSpec',profile=P)
        self.assertEqual(v['selected'][0]['release_proof']['payload_format'],w.selected('MaterialAssessment'))
        v['selected'][0]['release_proof']['payload_format']['version']=w.TIMING_VERSION
        v['context_digest']=w.context_digest(v)
        with self.assertRaises(ExecutionError):w.validate('ProofSetSpec',v)
        v=sample('VerificationIntent',profile=P);v['purpose']['checks'][0]['material_spec']['payload_format']['version']=w.TIMING_VERSION
        with self.assertRaises(ExecutionError):w.validate('VerificationIntent',v)

    def test_exact_counts_durations_purpose_and_alias_invariants(self):
        for name,field in (('ProofSetSpec','selected'),('VerificationObservation','checks')):
            v=sample(name,profile=P);v[field].pop()
            with self.assertRaises(ExecutionError):w.validate(name,v)
        for pair in (('110000000000','120000000000'),('240000000001','270000000000')):
            v=sample('VerificationIntent',profile=P);v.update(work_ns=pair[0],total_ns=pair[1])
            with self.assertRaises(ExecutionError):w.validate('VerificationIntent',v)
        v=sample('ProofSetSpec',profile=P);v['purpose']='paid_development_sizing';v['context_digest']=w.context_digest(v)
        with self.assertRaises(ExecutionError):w.validate('ProofSetSpec',v)
        v=sample('ProofSetSpec',profile=P);v['context_digest']['value']='0'*64
        with self.assertRaisesRegex(ExecutionError,'context_digest'):w.validate('V3ProofSetSpec',v)
        v=sample('VerificationIntent',profile=P);v['outer_window']['anchor']['epoch']=str(uuid4())
        with self.assertRaisesRegex(ExecutionError,'clock_epoch'):w.validate('V3VerificationIntent',v)


class DurableTiming(unittest.TestCase):
    def control(self,root,profile=None):
        self.now=1000;self.allowed=True
        checks=[{'input_key':str(uuid4()),'check_key':str(uuid4())} for _ in range(3)]
        c=ProofSetControl.create(Path(root)/'window.sqlite','a'*64,['slot'],
            limits('free_native_qualification',3,profile=profile),selection=[{'input_key':x['input_key']} for x in checks],
            scope='test_fixture',clock=lambda:self.now,live_gate=lambda:self.allowed,owner='owner',
            clock_identity='controlled',timing_profile=profile)
        return c,checks

    def test_original_anchor_bounds_and_single_reservation_survive_reopen(self):
        for profile,pair in ((None,(110,120)),(P,(240,270))):
            with TemporaryDirectory() as root:
                c,checks=self.control(root,profile);op=str(uuid4());self.now+=200
                c.reserve_phase(op,checks);snap=lookup(c.path,op)
                self.assertEqual((snap['work_end']-snap['anchor'],snap['total_end']-snap['anchor']),tuple(x*10**9 for x in pair))
                self.now+=50;c2=ProofSetControl(c.path,clock=lambda:self.now,live_gate=lambda:True,owner='owner')
                self.assertEqual(c2.reserve_phase(op,checks),'existing_reserved')
                self.assertEqual(lookup(c.path,op),snap)
                self.assertEqual(c2.inspect()['used']['cold_phase'],1)
                with self.assertRaises(QualificationHold):c2.reserve_phase(str(uuid4()),checks)

    def test_equality_owner_loss_and_full_allowance_do_not_get_more_time(self):
        with TemporaryDirectory() as root:
            c,checks=self.control(root,P);op=str(uuid4());c.reserve_phase(op,checks)
            self.now=lookup(c.path,op)['work_end']
            with self.assertRaisesRegex(QualificationHold,'work_deadline'):c.enter_phase(op)
        with TemporaryDirectory() as root:
            c,checks=self.control(root,P);self.allowed=False
            with self.assertRaises(QualificationHold):c.reserve_phase(str(uuid4()),checks)
        with TemporaryDirectory() as root:
            c,checks=self.control(root,P);self.now+=5100*10**9-269*10**9
            with self.assertRaisesRegex(QualificationHold,'full_phase_allowance'):c.reserve_phase(str(uuid4()),checks)

    def test_no_unbounded_or_paid_profile_in_control_store(self):
        for p,caps in (({**P,'version':'2'},limits('free_native_qualification',3)),
                (P,limits('paid_development_sizing',1)),(P,limits('free_native_qualification',3))):
            with TemporaryDirectory() as root:
                with self.assertRaises((ExecutionError,QualificationHold)):
                    ProofSetControl.create(Path(root)/'window.sqlite','a'*64,['slot'],caps,
                        selection=[{'input_key':str(uuid4())} for _ in range(3)],scope='test_fixture',
                        clock=lambda:1000,live_gate=lambda:True,owner='owner',clock_identity='controlled',timing_profile=p)
                self.assertFalse((Path(root)/'window.sqlite').exists())


class TimingProcess(unittest.TestCase):
    def test_actual_timeout_reaps_at_original_new_profile_deadline(self):
        from crucis_causal.execution import proof_process as p
        with TemporaryDirectory(prefix='mi-ft-timeout-') as root:
            path=Path(root)/'child.py'
            path.write_text('import sys,time\nsys.stdin.buffer.readline()\nsys.stdout.buffer.write(b"ready\\n");sys.stdout.buffer.flush()\ntime.sleep(30)\n',encoding='utf8')
            program=p.install_program(path,scope='test_fixture');driver=p.OwnedProofProcess();op=str(uuid4());now=[1]
            def response(line):
                self.assertEqual(line,b'ready');now[0]=240000000000
                return p.ProtocolReply()
            evidence=driver.run(program,b'{}',operation_id=op,anchor_ns=0,work_end_ns=240000000000,
                total_end_ns=270000000000,live_gate=lambda:True,clock=lambda:now[0],on_line=response,timing_profile=P)
            self.assertTrue(evidence.receipt['entered'])
            self.assertEqual(evidence.receipt['reason'],'work_deadline')
            self.assertEqual(evidence.receipt['settlement'],'settled')
            self.assertEqual(driver.inspect_owned(op),'unavailable')
            with self.assertRaises(QualificationHold):p.qualify(evidence,program=program,descriptor=b'{}',operation_id=op)
            with self.assertRaisesRegex(QualificationHold,'reconcile_only'):
                driver.run(program,b'{}',operation_id=op,anchor_ns=0,work_end_ns=240000000000,
                    total_end_ns=270000000000,live_gate=lambda:True,clock=lambda:1,timing_profile=P)

    def test_legacy_maxima_and_unknown_creation_remain_distinct(self):
        from unittest.mock import patch
        from crucis_causal.execution import proof_process as p
        with TemporaryDirectory(prefix='mi-ft-unknown-') as root:
            path=Path(root)/'child.py';path.write_text('pass',encoding='utf8')
            program=p.install_program(path,scope='test_fixture')
            with patch.object(p.subprocess,'Popen',side_effect=OSError('controlled missing creation ACK')) as create:
                with self.assertRaisesRegex(QualificationHold,'original_process_deadlines'):
                    p.OwnedProofProcess().run(program,b'{}',operation_id=str(uuid4()),anchor_ns=0,
                        work_end_ns=240000000000,total_end_ns=270000000000,live_gate=lambda:True,clock=lambda:1)
                self.assertEqual(create.call_count,0)
                evidence=p.OwnedProofProcess().run(program,b'{}',operation_id=str(uuid4()),anchor_ns=0,
                    work_end_ns=240000000000,total_end_ns=270000000000,live_gate=lambda:True,clock=lambda:1,timing_profile=P)
                self.assertEqual(create.call_count,1)
            self.assertEqual(evidence.receipt['entered'],'unknown')
            self.assertEqual(evidence.receipt['settlement'],'unknown')


from multi_input_isolation import load_tests
