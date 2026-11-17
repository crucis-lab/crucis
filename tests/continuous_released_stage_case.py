"""CF05 actual emitted case/domain carried into a fresh S2/S3 workflow fixture."""
from copy import deepcopy

import declared_stage_case as old
from continuous_stage_case import Profile
from crucis_causal.connections.model import Builder,contract as c1
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.execution import stage_records as base
from crucis_causal.execution.model import Builder as B3,identity,canonical,qualified,digest,contract,index,unknown
from crucis_causal.continuous import records,delivery


class ReleasedProfile(Profile):
    def __init__(self,released,condition):
        super().__init__(condition,record_codec=released.records,family=released.family)
        self.released=released
        self.provided_domain=deepcopy(released.f.domain)
        self.provided_case=released.cases[0]
        self.provided_data=released.data
        resolver=base.resolver_for(released.f.read())
        roots=[self.provided_case,self.provided_data,released.f.coordinate,
            released.f.class_definition,*released.f.models.values(),*released.f.premises.values()]
        selected={v.package_id:v for ref in roots for v in resolver.closure(ref['package_id'])}
        self.provided_views=tuple(selected.values())

    def prepare(self,source,initial,pre_view,pin,domain,mapping,case,class_req,qualification,target):
        records=self.records
        r=self.released;f=r.f
        self.class_definition=f.class_definition;self.models=f.models
        analytic=records.artifact(f.premises['B' if self.condition in ('B0','B1') else 'H'],'AnalyticRecord',f.read())
        analytic.update(id=identity(),source=source)
        views={v.package_id:v for v in self.provided_views}
        views.update({v.package_id:v for v in (initial,pre_view,pin.source_view)})
        def capture(shape,value):
            records.validate(shape,value)
            b=Builder('CF05 emitted-case '+shape)
            ref=capture_bytes(b,canonical(value),format_contract=records.selected(shape))
            pids={v['package_id'] for v in value['source'].values() if isinstance(v,dict) and v.get('binding')=='external'}
            pids.update(v['package_id'] for v in value['source']['basis'])
            view=old.frame1(b,[ref],tuple(views[pid] for pid in pids));views[view.package_id]=view
            return qualified(ref,view.package_id)
        self.premise=capture('AnalyticRecord',analytic)
        comment=b'This direct-response record supports a direct edge.' if self.condition=='B1' else b'The natural response supports a path; directness remains open.'
        b=Builder('CF05 explicit fallible treatment bytes')
        text=capture_bytes(b,comment,format_contract=c1('text'));tv=old.frame1(b,[text]);views[tv.package_id]=tv
        claim={'id':identity(),'contract':base.selected('InterpretiveClaim'),'source':source,'record':self.premise,
            'target':target,'text':qualified(text,tv.package_id),'truth_role':'fallible_treatment','reference_class_use':'excluded'}
        cr=capture('InterpretiveClaim',claim)
        raw=delivery.render_document(analytic,comment,variables={f'V{i}':f'V{i}' for i in range(1,6)},record_codec=records).encode()
        b=Builder('Only permitted native-facing document bytes')
        doc=capture_bytes(b,raw,format_contract=c1('text'));dv=old.frame1(b,[doc])
        document={'disposition':'one_by_policy','condition_document':{'record':self.premise,'interpretation':cr,
            'rendered_document':qualified(doc,dv.package_id),'rendering':delivery.rendering(records),'digest':digest(raw),'utf8_bytes':str(len(raw))}}
        self.profile=delivery.RealProfile(self.class_definition,record_codec=records)
        return analytic,claim,document,self.provided_domain,views[cr['package_id']],dv,tuple(views.values())


def build(released,condition='B1',*,cohort=None):
    profile=ReleasedProfile(released,condition)
    x=old.build(condition,profile=profile)
    x.comparison_lineage=[x.case,released.emissions[0],*([cohort] if cohort is not None else [])]
    # A scope's audience is prior small metadata, not the package containing the
    # entire later execution/publication history. Preserve its own identity and
    # explicitly declare lineage dependencies in the later comparison carrier.
    b=B3('CF05 independent premeasurement audience')
    audience=b.add('audience',{'purpose':contract('s3.private_fixture'),'recipients':index([x.bridge]),
        'disclosure_policy':x.policy,'authority':unknown()})
    root=b.add('projection_view',{'view_role':'audience_projection','audience':audience,
        'projection_contract':contract('crucis.fixture.premeasurement_audience'),
        'members':index([audience]),'claims':index(),'limits':index()})
    view=old.frame3(b,root,(x.initial,));x.all_views[view.package_id]=view
    x.scope_audience=qualified(audience,view.package_id)
    x.all_views.update(released.f.views)
    return old.bind_stage(x,comparison_condition=condition)
