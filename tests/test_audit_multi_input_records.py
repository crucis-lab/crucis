"""MI01: syntax preservation and adverse wire controls, not proof credibility."""
from copy import deepcopy
import unittest

from multi_input_case import sample,pin
from crucis_causal.continuous import multi_input_records as m
from crucis_causal.execution import proof_records as p
from crucis_causal.execution.model import ExecutionError,canonical


class MultiInputRecords(unittest.TestCase):
    def test_nine_closed_families_and_explicit_missingness(self):
        canonical={s for s in m.codec().record_shapes if not s.startswith(('V3','V4','V5'))}
        self.assertEqual(len(canonical),9)
        self.assertEqual(len(m.codec().record_shapes),27)
        for shape in sorted(canonical):
            with self.subTest(shape=shape):
                v=sample(shape);self.assertEqual(m.loads(shape,m.dumps(shape,v)),v)
                changed=deepcopy(v);changed['extra']='silently ignored?'
                with self.assertRaises(ExecutionError):m.validate(shape,changed)
        v=sample('VerificationObservation')
        self.assertEqual(v['entry']['state'],'unknown')
        v['entry']={'state':'unavailable','reason':'access_denied','basis':[v['audience']]}
        m.validate('VerificationObservation',v)
        v['entry']={'state':'not_applicable','rule':{'name':'none','version':'1'},'scope':{}}
        with self.assertRaises(ExecutionError):m.validate('VerificationObservation',v)

    def test_fixture_scope_and_exact_version(self):
        v=sample('TrancheSpec');v['scope']='development_input'
        with self.assertRaisesRegex(ExecutionError,'fixture_scope'):m.validate('TrancheSpec',v)
        v=sample('MaterialSpec');v['contract']['version']='0.1.0-design.1'
        with self.assertRaisesRegex(ExecutionError,'contract_mismatch'):m.validate('MaterialSpec',v)
        v=sample('MaterialSpec');v['tranche']['payload_format']['name']='fake.Shape'
        with self.assertRaises(ExecutionError):m.validate('MaterialSpec',v)

    def test_duplicate_invalid_numeric_and_limits(self):
        for raw in (b'{"id":"one","id":"two"}', b'{"x":NaN}',b'{"x":1}',b'{"x":null}',b'\xff'):
            with self.assertRaises(ExecutionError):m.loads('MaterialSpec',raw)
        for raw in (b' '*1048577, b'['*33+b']'*33):
            with self.assertRaises(ExecutionError):m.loads('MaterialSpec',raw)
        v=sample('MaterialSpec');v['id']='x'*16385
        with self.assertRaises(ExecutionError):m.validate('MaterialSpec',v)

    def test_occurrences_checks_and_self_context_hash(self):
        v=sample('TrancheSpec');v['slots']*=2
        with self.assertRaisesRegex(ExecutionError,'duplicate_occurrence'):m.validate('TrancheSpec',v)
        v=sample('ProofSetSpec');v['selected']*=2;v['context_digest']=m.context_digest(v)
        with self.assertRaisesRegex(ExecutionError,'duplicate_occurrence'):m.validate('ProofSetSpec',v)
        v=sample('ProofSetSpec');v['context_digest']['value']='0'*64
        with self.assertRaisesRegex(ExecutionError,'context_digest'):m.validate('ProofSetSpec',v)

    def test_no_recorded_result_without_commit_or_entry(self):
        v=sample('VerificationObservation');v['checks'][0]['state']='result_recorded'
        with self.assertRaisesRegex(ExecutionError,'commit_unestablished'):m.validate('VerificationObservation',v)
        v['checks'][0].update(state='not_started',result={'state':'known','value':pin('MaterialAssessment'),'basis':[v['audience']]})
        with self.assertRaisesRegex(ExecutionError,'result_without_entry'):m.validate('VerificationObservation',v)

    def test_noncanonical_weight_and_duplicate_workflow(self):
        v=sample('TrancheSpec');v['strata'][0]['weight']={'number_kind':'rational','numerator':'2','denominator':'6'}
        with self.assertRaisesRegex(ExecutionError,'noncanonical'):m.validate('TrancheSpec',v)
        v=sample('WindowManifest');v['workflow_slots'][1]=deepcopy(v['workflow_slots'][0])
        with self.assertRaisesRegex(ExecutionError,'duplicate_workflow'):m.validate('WindowManifest',v)

    def test_actual_package_content_pin_and_semantic_format(self):
        from crucis_causal.connections.model import Builder
        from crucis_causal.connections.evidence import capture_bytes
        from crucis_causal.execution import api,stage_records
        from crucis_causal.execution.model import qualified
        from crucis_causal.execution.registry import SuppliedRegistryContext,ExactDriverRegistry,ExactDecisionRegistry,PayloadRegistry
        from declared_stage_case import frame1,L
        b=Builder('MI01 captured neutral bytes')
        r=capture_bytes(b,b'fixture bytes',format_contract={'name':'fixture.bytes','version':'1'})
        view=frame1(b,[r]);registry=SuppliedRegistryContext(ExactDriverRegistry(),ExactDecisionRegistry(),PayloadRegistry())
        read=api.PinnedReadContext((view,),api.supplied_read([view.package_id]),registry,L)
        r=qualified(r,view.package_id);bound=p.bound_blob(r,read)
        resolver=m.resolver(read)
        self.assertEqual(resolver.blob(bound),b'fixture bytes')
        charged=resolver.bytes;resolver.blob(bound);self.assertEqual(resolver.bytes,charged)
        for field in ('package_digest','content_digest'):
            wrong=deepcopy(bound);wrong[field]['value']='0'*64
            with self.assertRaises(ExecutionError):m.resolver(read).blob(wrong)
        wrong={**bound,'payload_format':m.selected('MaterialSpec')}
        with self.assertRaisesRegex(ExecutionError,'semantic_format'):m.resolver(read).artifact(wrong,'MaterialSpec')


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
