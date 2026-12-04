"""Actual S4 direct work -> recorded S5 predicate -> S6 verdict presentation."""
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from hashlib import sha256
import json
from continuous_stage_case import build
from continuous_scope_case import capture
from continuous_reference_case import references
from declared_assessment_case import Fixture
from crucis_causal.continuous import recipes,records
from crucis_causal.validation import direct_claim_route as route,direct_claim_oracle as oracle
from crucis_causal.execution import api
from crucis_causal.execution.model import Builder,canonical,qualified
from crucis_causal.execution.coordinator import typed_document
from crucis_causal.finding import planning
from test_audit_finding_planning import case,view,REQUEST
from test_audit_finding_wire import payload,dep,external,pin,contract,rational

C=records.for_profile(recipes.DIVERSE)


@lru_cache(maxsize=16)
def direct(family,condition):
    matrix=[[0]*5 for _ in range(5)];matrix[1 if condition=='B1' else 2][0]=1
    f=Fixture(case_value=build(condition,record_codec=C,family=family),matrix=matrix,scope_capture=capture)
    refs=references(f,condition);interpreted=f.interpret()
    if interpreted.holds:raise AssertionError(interpreted.holds)
    ir=f.record_interpretation(interpreted);context=f.context(references=refs.registry,reference_policy=refs.context.reference_policy)
    work=route.evaluate(occurrence=context.occurrence,interpretation=ir,truth=refs.truth,warrant=refs.warrant,basis=refs.basis,context=context)
    causal=C.artifact(f.x.scalar_profile.class_definition,'RealClass',f.x.read())
    source_model=C.artifact(causal['source_model'],'RealModel',f.x.read())
    premise=C.artifact(f.x.document['condition_document']['record'],'AnalyticRecord',f.x.read())
    qualification=oracle.qualify_inputs(family=family,condition=condition,model=source_model,model_ref=causal['source_model'],causal_class=causal,premise=premise)
    if qualification.truth_profile!='qualified' or qualification.premise!='qualified':raise AssertionError(qualification)
    expected=oracle.expect(family=family,condition=condition,native='yes',construction=qualification.truth_profile)
    return SimpleNamespace(f=f,refs=refs,interpretation=ir,context=context,work=work,expected=expected,qualification=qualification,
        causal_class=causal,source_model=source_model,premise=premise)


def finding_plan(value):
    f=value.f;work=value.work;raw_result=route.result_bytes(work)
    b=Builder('MI actual S4 direct-claim work capture; no generic-result substitution')
    result_ref,storage=typed_document(b,{'name':'crucis.direct_claim_path.work','version':'1'},json.loads(raw_result))
    f.add(storage);v=f.add(__import__('declared_stage_case').frame3(b,f.projection(b,[result_ref]),tuple(f.x.all_views.values())))
    result_ref=qualified(result_ref,v.package_id)
    p,supplied,_=case();p['snapshot_id']='intent.direct.'+work.occurrence
    # Replace the operand with actual S3 captured S4 work. The old generic S4
    # fixture result is neither read as an operand nor relabeled computed.
    p['dependencies']=[];supplied={}
    for j,(pid,source) in enumerate(f.x.all_views.items()):
        if pid not in supplied:
            p['dependencies'].append(dep('direct'+str(j),pid,source.format,source.source_bytes));supplied[pid]=source.source_bytes
    dk=next(d['key'] for d in p['dependencies'] if d['package_id']==v.package_id)
    def native_ref(ref):
        key=next(d['key'] for d in p['dependencies'] if d['package_id']==ref['package_id'])
        source=f.x.all_views[ref['package_id']]
        rec=next(r for r in source.records if r['id']==ref['target'])
        return external(key,ref['target'],rec['contract']['name'],rec['contract']['version'])
    p['audience']=native_ref(value.context.audience)
    p['frontier'][0]['position']=p['audience']
    payload(p,'question')['subject']=native_ref(f.output)
    payload(p,'basis')['entries'][0]['evidence']['reference']=p['audience']
    evidence=external(dk,result_ref['target'],'s3.typed_payload','0.1.0-proposal.3')
    payload(p,'basis')['entries'][1]['evidence']={'state':'selected','reference':evidence}
    scope_package=value.f.captured.snapshot
    p['dependencies'].append(dep('actual_scope',scope_package.snapshot_id,scope_package.package['format'],scope_package.source_bytes))
    supplied[scope_package.snapshot_id]=scope_package.source_bytes
    actual_scope=external('actual_scope','scope.direct','s4.scope',scope_package.package['format']['version'])
    question=payload(p,'question');question.update(quantity=contract('crucis.control.direct_unsupported_positive'),scope=actual_scope)
    payload(p,'basis')['selection']=actual_scope
    rule=payload(p,'rule');rule.update(definition=contract('crucis.control.direct_positive_predicate'),target=question['quantity'])
    rule['operands'][0].update(form='outer_bound',evidence_contract=evidence['expected_contract'],quantity=question['quantity'])
    rule['clauses'][0].update(operator='gt',threshold=rational(0,1))
    implementation=Path(route.__file__).read_bytes()
    from crucis_causal.connections.model import Builder as B1
    from crucis_causal.connections.evidence import capture_bytes
    from crucis_causal.connections.codec import dumps
    sb=B1('MI pinned direct S5 reader');artifact=capture_bytes(sb,implementation)
    source=sb.package([artifact]);raw=dumps(source)
    p['dependencies'].append(dep('reader',source['package_id'],source['format'],raw));supplied[source['package_id']]=raw
    rule['implementation']={'ref_kind':'artifact','artifact_record':external('reader',artifact['target'],'s1.artifact_snapshot','0.1.0-proposal.1'),'content_pin':pin(implementation)}
    p['dependencies'].sort(key=lambda d:d['key'])
    def qualify(reader,question,basis,choices):
        chosen=next(item.material for item in choices if item.key=='full-frame')
        if (chosen.package_id,chosen.record_id)!=(v.package_id,result_ref['target']):return False
        body=chosen.value['payload'];content=body['content']
        from crucis_causal.finding.resolution import resolve
        # The selected actual capture is checked through its source reader.
        native=qualified(content['artifact'],chosen.package_id)
        dependency_key=next(d['key'] for d in p['dependencies'] if d['package_id']==native['package_id'])
        artifact=reader.read({'ref_kind':'artifact','artifact_record':external(dependency_key,native['target'],
            's1.artifact_snapshot','0.1.0-proposal.1'),'content_pin':pin(raw_result)})
        return (body['payload_contract']=={'name':'crucis.direct_claim_path.work','version':'1'}
            and artifact.source_bytes==raw_result
            and question.value['payload']['scope']==actual_scope)
    descriptor=planning.RuleDescriptor.bind(rule,implementation,qualify)
    return p,supplied,planning.RuleRegistry([descriptor]),route.finding_evaluator(descriptor,work=work,material_identity=(v.package_id,result_ref['target']))


def render_finding(output):
    from s6_wire_examples import Case
    from test_audit_reporting_selection import bind
    from test_audit_reporting_rendering import record,resolved
    from crucis_causal.reporting.rendering import plan_render,render,check_fidelity
    from crucis_causal.reporting.selection import check_lineage
    from crucis_causal.reporting import codec as report
    value=output.view;supplied=dict(value.supplied);supplied[value.snapshot.snapshot_id]=value.snapshot.source_bytes
    reader=value.reader();aud=reader.read(value.snapshot.package['audience'])
    assessment=reader.read(output.assessment)
    question=reader.read(assessment.value['payload']['question'],assessment.package_id)
    decision=reader.read(assessment.value['payload']['decision']['decision'],assessment.package_id)
    case=Case('direct.verdict.'+decision.record_id)
    case.audience=bind(case,'custody',supplied[aud.package_id],aud.record_id)
    case.origin=case.audience;case.position=case.audience
    case.records['frontier']['payload']['entries'][0]['position']=case.position
    case.records['disclosure']['payload'].update(audience=case.audience,basis=[case.origin])
    question_ref=bind(case,'question',supplied[question.package_id],question.record_id)
    ar=bind(case,'finding',value.snapshot.source_bytes,assessment.record_id)
    dr=bind(case,'finding',value.snapshot.source_bytes,decision.record_id)
    case.records['scope']['payload']['subjects']=[question_ref]
    claim=case.claim('claim.direct','verdict',decision.value['payload']['outcome']['state'],{'assessment':ar,'decision':dr})
    view,selection=case.view({'direct':claim});snapshot=case.snapshot(selection=selection)
    context=resolved(snapshot.package,supplied)
    check_lineage(context.reader(),view,claim,lambda _r,_v,_c,source,support,_f:
        source.package_id==assessment.package_id and support[0].record_id==decision.record_id)
    package=snapshot.package
    plan=record(package,'render','render_plan',plan_render(context,view,'json'))
    rendering=render(resolved(package,supplied),plan)
    artifact=record(package,'rendered','artifact',{'plan':plan,'media_type':rendering.media_type,'pin':rendering.pin})
    mapping=record(package,'map','presentation_map',{'plan':plan,'artifact':artifact,'realizations':rendering.realizations})
    artifact_ref={'ref_kind':'artifact','artifact_record':artifact,'content_pin':rendering.pin}
    artifacts={(snapshot.snapshot_id,'rendered'):rendering.source_bytes}
    check_fidelity(resolved(package,supplied,artifacts),artifact_ref,mapping)
    return package,supplied,artifacts,artifact_ref,mapping
