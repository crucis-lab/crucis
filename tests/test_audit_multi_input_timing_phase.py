"""FT02/03/05: actual three-input child, captures, affinity and held joins.

Synthetic published materials never become native-study acceptance. This suite
uses the existing MI fixture account, with unchanged derivation/check ceilings.
"""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4

from multi_input_phase_case import complete
from multi_input_case import capture
from continuous_release_case import raw_capture,assessment
from crucis_causal.connections.model import contract
from crucis_causal.continuous import multi_input_records as w,proof_set_admission as a
from crucis_causal.execution import proof_records as core
from crucis_causal.execution.model import ExecutionError,canonical
from crucis_causal.q1_pilot import multi_input_manifest as policy

P=w.FREE_THREE_TIMING


class ActualFreeThree(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=TemporaryDirectory(prefix='mi-ft-phase-')
        cls.x=complete(Path(cls.temp.name),profile=P)

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def hold(self,*,manifest=None,observation=None):
        x=self.x;f=x.window.x.f
        return a.assess(manifest or x.window.manifest_pin,population=x.window.x.population,phase=x.phase,
            observation_pin=observation or x.observation,header=x.header,procedure=x.procedure,
            read=f.read(),manifest_validator=policy.qualify)

    def test_actual_pinned_verifier_formatter_and_all_ten_facets(self):
        x=self.x;self.assertTrue(x.readiness.ready,x.readiness.payload['facets'])
        self.assertEqual(len(x.readiness.payload['facets']),10)
        r=x.phase.body['receipt'];anchor=int(r['anchor_ns'])
        self.assertEqual((int(r['work_end_ns'])-anchor,int(r['total_end_ns'])-anchor),(240000000000,270000000000))
        self.assertEqual(len(x.phase.body['results']),3)
        for item in x.phase.body['results']:
            self.assertTrue(core.all_verified(item['facets']))
            self.assertEqual(item['result']['payload_format'],w.selected('MaterialAssessment',profile=P))
        x.control.install_readiness(x.readiness)
        with self.assertRaises(ExecutionError):a.exact_emission(x.readiness,x.control,x.window.x.r.emissions[0],native=True)

    def test_mixed_closure_charges_one_reader_and_retains_legacy_release(self):
        x=self.x;f=x.window.x.f;r=w.resolver(f.read())
        out=r.closure(x.observation,'VerificationObservation')
        self.assertEqual(out['contract'],w.selected('VerificationObservation',profile=P))
        self.assertGreater(len(r.logical_ids),6)
        release=w.resolver(f.read()).artifact(x.window.x.proofs[0],'MaterialAssessment')
        self.assertIn((w.selected('MaterialAssessment')['name'],release['id']),r.logical_ids)
        before=(r.bytes,len(r.packages),len(r.contents))
        r.closure(x.observation,'VerificationObservation')
        self.assertEqual((r.bytes,len(r.packages),len(r.contents)),before)
        self.assertEqual(r.bytes,sum(map(len,r.packages.values()))+sum(map(len,r.contents.values())))

    def test_one_budget_cannot_be_reset_by_format_dispatch(self):
        x=self.x;f=x.window.x.f;r=w.resolver(f.read())
        r.artifact(x.window.proof_set_pin,'ProofSetSpec');used=r.bytes
        # Leave exactly zero bytes for the next distinct captured result.
        r.read=replace(r.read,limits=replace(r.read.limits,max_external_bytes=str(used)))
        with self.assertRaises(ExecutionError):r.artifact(x.observation,'VerificationObservation')
        self.assertEqual(r.bytes,used)

    def test_wrong_digest_missing_original_and_denied_access_reject(self):
        x=self.x;f=x.window.x.f
        pin=deepcopy(x.observation);pin['content_digest']['value']='0'*64
        with self.assertRaises(ExecutionError):w.resolver(f.read()).closure(pin,'VerificationObservation')
        read=f.read();missing=x.window.selected[0]['release_proof']['artifact']['package_id']
        with self.assertRaises(ExecutionError):
            w.resolver(replace(read,views=tuple(v for v in read.views if v.package_id!=missing))).closure(x.observation,'VerificationObservation')
        from crucis_causal.execution import api
        denied=replace(read,access=api.supplied_read(tuple(v.package_id for v in read.views if v.package_id!=missing)))
        with self.assertRaises(ExecutionError):
            w.resolver(denied).closure(x.observation,'VerificationObservation')

    def test_claimed_format_disagreement_and_logical_conflict_reject(self):
        x=self.x;f=x.window.x.f
        changed=deepcopy(x.observation);changed['payload_format']=w.selected('VerificationObservation')
        with self.assertRaises(ExecutionError):w.resolver(f.read()).artifact(changed,'VerificationObservation')
        value=w.resolver(f.read()).artifact(x.observation,'VerificationObservation');value['collection']='open'
        other=capture(f,'VerificationObservation',value,profile=P);r=w.resolver(f.read())
        r.artifact(x.observation,'VerificationObservation')
        with self.assertRaisesRegex(ExecutionError,'logical_identity_conflict'):r.artifact(other,'VerificationObservation')
        # Both the S1 label and supplied pin lie consistently about the body.
        # Raw body dispatch must not let that turn a new carrier into old2.
        value['id']=str(uuid4())
        ref=raw_capture(f,w.dumps('VerificationObservation',value),w.selected('VerificationObservation'))
        mislabeled=core.bound_artifact(ref,'VerificationObservation',f.read(),w.codec().formats)
        with self.assertRaisesRegex(ExecutionError,'semantic_format_mismatch'):
            w.resolver(f.read()).artifact(mislabeled,'VerificationObservation')

    def test_assessment_reads_original_store_without_opening_a_write_port(self):
        from unittest.mock import patch
        from crucis_causal.execution.proof_control import ProofSetControl
        with patch.object(ProofSetControl,'_db',side_effect=AssertionError('assessment requested write access')):
            ready=self.hold()
        self.assertTrue(ready.ready,ready.payload['facets'])

    def test_equal_or_late_capture_and_unresolved_settlement_hold(self):
        x=self.x;f=x.window.x.f
        for kind in ('equality','late','unknown','disputed'):
            h=w.resolver(f.read()).artifact(x.observation,'VerificationObservation');h['id']=str(uuid4())
            if kind in ('equality','late'):
                h['checks'][0]['durable_result']['value']['tick_ns']=str(int(x.phase.body['receipt']['work_end_ns'])+(kind=='late'))
            elif kind=='unknown':h['checks'][1]['state']='started_unknown'
            else:h['worker_settlement']['value']['state']='disputed'
            hp=capture(f,'VerificationObservation',h,profile=P)
            held=self.hold(observation=hp);self.assertFalse(held.ready)
            facet='timeliness' if kind in ('equality','late') else 'cold_coverage' if kind=='unknown' else 'settlement'
            self.assertEqual(held.payload['facets'][facet]['state'],'unresolved')

    def test_legacy_qualification_cannot_substitute_and_limits_cannot_extend(self):
        x=self.x;f=x.window.x.f
        m=deepcopy(x.window.manifest);m['id']=str(uuid4())
        m['prerequisites']['mechanical']=[assessment(f,a.MANIFEST_CHECK,
            [m['proof_set']['artifact'],m['environment']['worker']['artifact']])]
        mp=capture(f,'WindowManifest',m,profile=P)
        held=self.hold(manifest=mp)
        self.assertFalse(held.ready)
        self.assertEqual(held.payload['facets']['prerequisite_context']['state'],'unresolved')
        m=deepcopy(x.window.manifest)
        next(c for c in m['limits']['counters'] if c['key']=='cold_total_ns')['maximum']='270000000001'
        with self.assertRaisesRegex(ExecutionError,'expanded_counter'):policy.qualify(m,f.read())

    def test_recovery_uses_original_capture_without_replay_or_relaunch(self):
        from unittest.mock import patch
        from crucis_causal.continuous import checker,bit_source,proof_verifier
        from crucis_causal.execution import proof_process
        from crucis_causal.execution.model import digest
        from crucis_causal.execution.qualification_control import QualificationHold
        x=self.x;f=x.window.x.f;program=proof_process.install_program(Path(proof_verifier.__file__),scope='test_fixture')
        with patch.object(checker,'check',side_effect=AssertionError('recovery numerical replay')),patch.object(
                bit_source,'derive',side_effect=AssertionError('recovery derivation')):
            recovered=x.coordinator.restore(x.phase.body['operation_id'],root=Path(self.temp.name)/'retained',program=program,
                qualify_capture=lambda binding:digest(canonical(binding)),
                read_result=lambda pin,raw:w.resolver(f.read()).artifact(pin,'MaterialAssessment'))
        self.assertEqual(recovered.body,x.phase.body)
        def forbidden(*args):raise AssertionError('duplicate operation reached callback')
        with self.assertRaisesRegex(QualificationHold,'reconcile_only'):
            x.coordinator.run(x.phase.body['operation_id'],x.coordinator.lookup(x.phase.body['operation_id'])['body'],
                program=program,root=Path(self.temp.name)/'duplicate',prepare_sources=forbidden,
                capture_result=forbidden,validate_result=forbidden)


from multi_input_isolation import load_tests
