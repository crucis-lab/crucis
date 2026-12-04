"""Fresh S2/S1/S3 workflow occurrences over one unchanged controlled source case."""
import copy
from dataclasses import replace
from types import SimpleNamespace

import declared_stage_case as case
from test_audit_declared_trial import DeclaredTrialTests
from crucis_causal.connections.api import RouteSpec
from crucis_causal.connections.model import Builder as B1,contract as c1
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.connections.services import RecordBuffer,IdentityService,ContractRegistry
from crucis_causal.execution import api,codec,stage_records as base
from crucis_causal.execution.registry import SuppliedRegistryContext,ExactDriverRegistry,ExactDecisionRegistry,PayloadRegistry
from crucis_causal.execution.model import canonical,identity,qualified,known,scope,reference,digest
from crucis_causal.experiments import api as a2,core
from crucis_causal.experiments.model import contract as c2,source as source2
from crucis_causal.experiments.operations import assessment
from crucis_causal.experiments.declared_trial import prepare
from crucis_causal.experiments.resolver import parse_snapshot as parse2,ReadAccess
from crucis_causal.experiments.services import ProjectionRegistry
from crucis_causal.experiments.handoff import compiler_context,freeze_s1,install_projection
from crucis_causal.experiments.completion import install as install_completion
from crucis_causal.execution.scientific_channels import CHANNEL_PARAMETERS
from crucis_causal.continuous import records,delivery


def variant(original,condition,comment):
    records=getattr(original,'record_codec',globals()['records'])
    x=copy.copy(original);x.all_views=dict(original.all_views)
    x.registry=SuppliedRegistryContext(ExactDriverRegistry(),ExactDecisionRegistry(),PayloadRegistry())
    base.install(x.registry.payloads);records.install(x.registry.payloads)
    x.read=lambda:api.PinnedReadContext(tuple(x.all_views.values()),api.supplied_read(x.all_views),x.registry,case.L)
    def add(v):x.all_views[v.package_id]=v;return v
    parts=original.document['condition_document'];premise=records.artifact(parts['record'],'AnalyticRecord',x.read())
    claim=base.loads('InterpretiveClaim',base.artifact(parts['interpretation'],x.read()));claim['id']=identity()
    b=B1('CF05 changed interpretation only; admitted premise identity preserved')
    text=capture_bytes(b,comment,format_contract=c1('text'));v=add(case.frame1(b,[text]));claim['text']=qualified(text,v.package_id)
    b=B1('CF05 fallible treatment metadata');cr=capture_bytes(b,canonical(claim),format_contract=base.selected('InterpretiveClaim'))
    cv=add(case.frame1(b,[cr]));cr=qualified(cr,cv.package_id)
    raw=delivery.render_document(premise,comment,variables={f'V{i}':f'V{i}' for i in range(1,6)},record_codec=records).encode()
    b=B1('CF05 native-facing document only');dr=capture_bytes(b,raw,format_contract=c1('text'))
    dv=add(case.frame1(b,[dr]));dr=qualified(dr,dv.package_id)
    x.document={'disposition':'one_by_policy','condition_document':{**parts,'interpretation':cr,'rendered_document':dr,
        'digest':digest(raw),'utf8_bytes':str(len(raw))}}
    x.schedule=copy.deepcopy(original.schedule);x.schedule.update(id=identity(),document=x.document)
    b=B1('CF05 new fixed prelaunch schedule');sr=capture_bytes(b,canonical(x.schedule),format_contract=records.selected('LaunchSchedule'))
    sv=add(case.frame1(b,[sr]));x.schedule_ref=qualified(sr,sv.package_id)
    writer,ctx,spec=DeclaredTrialTests.prepare_spec(SimpleNamespace(x=x),condition)
    for view in (dv,cv,sv):
        writer.base=writer.base.with_view(parse2(view.source_bytes,case.L2))
        writer.access=ReadAccess(frozenset(set(writer.access.packages)|{view.package_id}))
    with ctx.records.begin(ctx.author,ctx.clock) as tx:
        req=tx.add('requirement',{'predicate':c2('s2.supplied_payload'),'subjects':[dr],'parameters':[],
            'scope':scope(dr),'source':source2(ctx.author)})
        param=tx.add('parameter_set',{'schema':CHANNEL_PARAMETERS,'bindings':[{'key':'schedule',
            'role':'crucis.stage_schedule','value':known(x.schedule_ref)}],'source':source2(ctx.author)});tx.commit()
    channels=list(spec.channels)
    channels[1]=replace(channels[1],payload_requirement=known(req))
    channels[2]=replace(channels[2],payload_requirement=known(req),parameters=(param,))
    spec=replace(spec,channels=tuple(channels));prepared=prepare(spec,ctx)
    if prepared.state!='completed':raise AssertionError(prepared.diagnostics)
    draft=prepared.value
    with ctx.records.begin(ctx.author,ctx.clock) as tx:
        check=assessment(tx,case.assess_context(ctx),c2('s2.bind_inputs_sources'),
            (draft.plan,draft.trial,draft.resolution),(dr,),'pass');tx.commit()
    bound=core.bind_run(draft.plan,draft.trial,draft.resolution,(),(check,),case.assess_context(ctx))
    if bound.state!='completed':raise AssertionError(bound.diagnostics)
    rv=add(codec.parse_snapshot(writer.frozen([bound.value.binding]).source_bytes,case.L))
    writer.base=writer.base.with_view(parse2(rv.source_bytes,case.L2));writer.access=ReadAccess(frozenset(set(writer.access.packages)|{rv.package_id}))
    x.run=qualified(bound.value.binding,rv.package_id)
    native=B1('CF05 fresh request occurrence under unchanged case');RecordBuffer(native).ingest(x.initial.records)
    registry=ContractRegistry();registry.register_route(spec.native.operation,'recorded',presentations=(c2('s2.table_input'),c2('crucis.initial_cue')))
    install_completion(registry);projections=ProjectionRegistry()
    compiler=compiler_context(ctx,RecordBuffer(native),IdentityService(),registry,parse2(x.initial.source_bytes,case.L2),projections)
    install_projection(projections,c2('s2.discover_structure'),spec.native.operation,spec.native.response,'recorded',ctx.author)
    occurrence=a2.ProjectionOccurrence(identity(),identity())
    projected=core.project_request(x.run,occurrence,reference(x.native_entry['target'],'s1.component'),
        RouteSpec('recorded',c1('recorded'),spec.native.operation,()),compiler)
    if projected.state!='completed':raise AssertionError(projected.diagnostics)
    pv=add(codec.parse_snapshot(freeze_s1(native.package([projected.value.request]),case.L2).source_bytes,case.L))
    handoff=core.record_handoff(x.run,occurrence,parse2(pv.source_bytes,case.L2),ctx)
    if handoff.state!='completed':raise AssertionError(handoff.diagnostics)
    hv=add(codec.parse_snapshot(writer.frozen([handoff.value]).source_bytes,case.L))
    for view in writer.base._views.values():add(codec.parse_snapshot(view.source_bytes,case.L))
    x.request=qualified(projected.value.request,pv.package_id);x.attempt=qualified(projected.value.attempt,pv.package_id)
    x.handoff=qualified(handoff.value,hv.package_id);x.trial=qualified(draft.trial,rv.package_id)
    x.condition=qualified(draft.condition,rv.package_id);x.information=qualified(draft.information,rv.package_id)
    x.payload_requirement=qualified(req,rv.package_id)
    # The new workflow depends on the shared S1/S2 scientific source, not the
    # old workflow's S3 execution history. Retain that history in `original`;
    # do not smuggle it into every new package or widen S4's depth limit.
    x.all_views={pid:v for pid,v in x.all_views.items() if v.format['name'] in ('s1.connection_package','s2.experiment_package')}
    # Old S1 action/observation captures can themselves depend on old S3
    # execution snapshots. Select a closed source-only subset rather than
    # leaving dangling manifests or rewriting their original dependencies.
    while True:
        unavailable={pid for pid,v in x.all_views.items()
            if any(d['package_id'] not in x.all_views for d in v.package.get('external_packages',[]))}
        if not unavailable:break
        x.all_views={pid:v for pid,v in x.all_views.items() if pid not in unavailable}
    return case.bind_stage(x,comparison_condition=condition)
