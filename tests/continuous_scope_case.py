"""Original S4 scope wire over domain/questions in distinct supplied packages."""
from hashlib import sha256
from dataclasses import replace
from types import SimpleNamespace

import declared_stage_case as old
from crucis_causal.execution import api,stage_records as records
from crucis_causal.execution.model import canonical,identity,qualified
from crucis_causal.connections.model import Builder
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.measurement.codec import dumps,inspect,FORMAT,VERSION
from crucis_causal.measurement.declared_scope import CAPTURE_FORMAT,CROSSWALK,QUANTITY,ScopeContext


def capture(x):
    selected=(x.domain['variables'],*x.questions,x.bridge,x.plan['recipients']['audience'])
    pids=sorted({r['package_id'] for r in selected})
    keys={pid:'source.'+str(i) for i,pid in enumerate(pids)}
    def external(ref):
        view=x.all_views[ref['package_id']]
        record=next(r for r in view.records if r['id']==ref['target'])
        return {'ref_kind':'external','dependency_key':keys[view.package_id],
            'target_id':ref['target'],'expected_contract':record['contract']}
    def local(key,kind):return {'ref_kind':'local','target_id':key,'expected_contract':{'name':kind,'version':VERSION}}
    crosswalk={'contract':CROSSWALK,'domain':external(x.domain['variables']),
        'questions':[{'key':key,'question':external(q)} for key,q in zip(('forward','reverse'),x.questions)],
        'primary_keys':['forward'],'diagnostic_keys':['reverse']}
    def record(key,kind,payload):return {'id':key,'kind':kind,'contract':{'name':kind,'version':VERSION},'payload':payload}
    package={'format':{'name':FORMAT,'version':VERSION},'snapshot_id':'snapshot.continuous.scope.'+identity(),
        'account_id':'account.continuous.scope','audience':external(x.plan['recipients']['audience']),
        'dependencies':[{'key':keys[pid],'package_id':pid,'format':x.all_views[pid].format,
            'pin':{'algorithm':'sha256','digest':sha256(x.all_views[pid].source_bytes).hexdigest(),
                'length':str(len(x.all_views[pid].source_bytes)),'extent':{'extent_kind':'whole'}}} for pid in pids],
        'frontier':[{'key':'predeclared-domain','position':crosswalk['domain']}],
        'roots':[local('account','s4.account')],'records':[
            record('account','s4.account',{'observer':external(x.bridge),'sources':[local('source','s4.source')]}),
            record('source','s4.source',{'subject':'crucis.declared_direct_scope','attribution':external(x.bridge),
                'extent':'complete','observations':sorted([crosswalk['domain'],*[q['question'] for q in crosswalk['questions']]],key=canonical),
                'basis':[],'verbatim':canonical(crosswalk).decode()}),
            record('scope.direct','s4.scope',{'subject':local('source','s4.source'),'scope_kind':'judgment',
                'quantity':QUANTITY,'units':{'name':'crucis.question','version':records.SCOPE_VERSION},
                'universe':['forward','reverse'],'mask':['forward'],'basis':[local('source','s4.source')]})]}
    package['records'].sort(key=lambda r:r['id']);package['dependencies'].sort(key=lambda d:d['key'])
    raw=dumps(package);snapshot=inspect(raw)
    b=Builder('CF05 exact premeasurement S4 scope capture')
    r=capture_bytes(b,raw,format_contract=CAPTURE_FORMAT);view=old.frame1(b,[r])
    anchor={'snapshot':qualified(r,view.package_id),'format':{'name':FORMAT,'version':VERSION},'record':local('scope.direct','s4.scope')}
    resolver=records.resolver_for(x.read())
    selected_views={v.package_id:v for ref in selected for v in resolver.closure(ref['package_id'])}
    views=(*selected_views.values(),view)
    read=replace(x.read(),views=views,access=api.supplied_read(v.package_id for v in views))
    context=ScopeContext(read,api.supplied_read([v.package_id for v in views]+[snapshot.snapshot_id]),{})
    return SimpleNamespace(anchor=anchor,context=context,snapshot=snapshot,raw=raw,artifact_view=view,crosswalk=crosswalk)
