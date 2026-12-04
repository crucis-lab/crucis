"""Actual S3 guarded dispatch -> S1 capture -> S4 operational readback.

The public receiver is prescribed, not a causal-discovery system or a paid run.
Source-specific Native qualification uses a separate explicit source receipt.
"""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
import unittest

from crucis_causal.connections.model import Builder as S1Builder
from crucis_causal.connections.validation import content_bytes
from crucis_causal.execution import api
from crucis_causal.execution.model import canonical,digest,identity,qualified,reference
from crucis_causal.measurement import Coordinator,Registry
from crucis_causal.measurement.evidence import materialize_recorded
from crucis_causal.q1_diagnostics.boundaries import Component
from crucis_causal.q1_diagnostics.runner import Mechanics
from crucis_causal.q1_diagnostics import probe
from test_audit_q1_diagnostics_build import RuntimeFixture
from test_audit_execution_wire import implementation

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests/audit_fixtures/sc3_runtime'))
import dispatch_case as native


def run_connected(root, *, component=None, request=None, response=None, extra_sources=()):
    root=Path(root);root.mkdir(exist_ok=True)
    data=native.input_case.SOURCE
    component=component or Component('controlled_nomination','E2',digest(b'explicit prescribed receiver'),
        lambda state,packet:{'input_digest':digest(data),'prompt':packet},lambda raw:json.loads(raw))
    request=request or component.request({},'controlled qualification')
    response=response or b'{"algorithm_candidates":{"PC":{},"GES":{}}}'
    f=RuntimeFixture(root,component=component,request=request,response=response)
    old=native.pin()
    source_files=[*sorted((ROOT/'crucis_causal/q1_diagnostics').glob('*.py')),Path(__file__),ROOT/'tests/test_audit_q1_diagnostics_build.py',*map(Path,extra_sources)]
    pin=implementation(canonical({'base_S3':old.content_digest,'component_sources':{
        p.name:sha256(p.read_bytes()).hexdigest() for p in source_files}}))
    class Bound(native.Mechanics):
        inner=None
        def prepare(self,binding,inputs,context):
            super().prepare(binding,inputs,context)
            return self.inner.prepare(binding,inputs,context)
        def invoke(self,call):return self.inner.invoke(call)
    with patch.object(native,'pin',lambda:pin):
        env=native.Environment(root/'s3',SimpleNamespace(epoch='0'),scientific_path='local',
            native_operations=(native.OPS[0],),mechanics_factory=Bound)
    subject={role['role'].removeprefix('s3.role.'):role['members']['members'][0]
        for role in env.launch_roles if role['role'] in ('s3.role.request','s3.role.attempt','s3.role.scientific_binding')}
    env.mechanics.inner=Mechanics(f.runner,prepare_arguments=lambda *a:{'component_binding':f.binding},subject=subject)
    outcome=env.run(env.launch(mode='local'))
    if outcome.state != 'completed':raise AssertionError(outcome.issues)
    captures=[]
    for view in outcome.records.dependencies:
        for record in view.records:
            if record['record_type'] != 's1.artifact_snapshot':continue
            try:
                raw=content_bytes(record['payload']['content']);value=json.loads(raw)
            except (ValueError,TypeError,KeyError):continue
            if type(value) is dict and value.get('format',{}).get('name') == 'crucis.qda.outcome':
                captures.append((qualified(reference(record['id'],'s1.artifact_snapshot'),view.package_id),raw))
    unique={canonical(r):(r,raw) for r,raw in captures}
    if len(unique) != 1:raise AssertionError('exact component capture required')
    capture,raw=next(iter(unique.values()))
    audience_view=next(v for v in env.context.read.views if any(r['record_type']=='s3.audience' for r in v.records))
    audience_record=next(r for r in audience_view.records if r['record_type']=='s3.audience')
    audience=qualified(reference(audience_record['id'],'s3.audience'),audience_view.package_id)
    builder=S1Builder('QDA operational readback implementation')
    snapshot='qda.probe.'+identity()
    access=api.supplied_read([snapshot,builder.package_id,*[v.package_id for v in env.context.read.views]])
    prepared=probe.prepare(native_capture={'artifact':capture,'digest':digest(raw)},audience=audience,
        read=env.context.read,source_builder=builder,snapshot_id=snapshot,account_id='qda.component',inner_access=access)
    service=Coordinator(env.journal,env.account,env.jctx,[prepared.evaluator])
    work=service.execute(prepared.goal,'qda-readback',prepared.view)
    if work.state != 'completed':raise AssertionError(work.issues)
    recorded=service.record(work)
    if recorded.state != 'committed':raise AssertionError(recorded.issue)
    material=materialize_recorded(prepared.goal,prepared.view,Registry([prepared.evaluator.descriptor]),service,
        'qda-readback',work.basis_digest,'qda.recorded.'+identity())
    result=material.view.reader().read({'ref_kind':'local','target_id':material.results[0],
        'expected_contract':{'name':'s4.result','version':'0.1.0-proposal.1'}})
    return {'source_pin':pin.content_digest,'request_counter':f.counter.snapshot(),'component_capture':capture,
            'operational_count':result.value['payload']['outcome'],'S4_recorded':material.snapshot.source_bytes,
            'Native_or_model_scientific_run':False,'real_provider_requests':0,
            'S3_result':outcome.state,'financial_cover':f.ledger.inspect()['new_cover'],
            'full_workflow_result_established':False,'f':f,'env':env,'work':work,'service':service,'material':material}


class ConnectedCases(unittest.TestCase):
    def test_actual_S3_capture_and_S4_operational_question_share_the_same_body(self):
        with tempfile.TemporaryDirectory() as root:
            result=run_connected(root)
            self.assertEqual(result['operational_count']['value']['text'],'2')
            self.assertEqual(result['financial_cover'],0)
            self.assertEqual(sum(n for _,kind,n,_ in result['request_counter'] if kind == 'requests'),1)
            self.assertFalse(result['full_workflow_result_established'])
            self.assertEqual(result['f'].runner.recover()['state'],'retained_result')
            from crucis_causal.q1_diagnostics.reporting import lineage
            material=result['material'];records=json.loads(material.snapshot.source_bytes)['records']
            roles={}
            for role,kind in (('calculation','s4.calculation'),('result','s4.result')):
                row=next(r for r in records if r['kind'] == kind)
                roles[role]={'reference':{'ref_kind':'local','target_id':row['id'],'expected_contract':row['contract']},'anchor':None}
            result_row=next(r for r in records if r['kind'] == 's4.result')
            roles['scope']={'reference':result_row['payload']['scope'],'anchor':None}
            binding_record=material.view.reader().read(result_row['payload']['binding'])
            question_ref=binding_record.value['payload']['question']
            roles['question']={'reference':{**result_row['payload']['binding'],
                'target_id':question_ref['target_id'],'expected_contract':question_ref['expected_contract']},'anchor':None}
            resolved=lineage(measurement=material.view,references=roles)
            self.assertEqual(resolved['state'],'typed_roles_resolved');self.assertFalse(resolved['semantic_closure_established'])
            roles['question']=roles['calculation']
            from crucis_causal.execution.model import ExecutionError
            with self.assertRaises(ExecutionError):lineage(measurement=material.view,references=roles)
