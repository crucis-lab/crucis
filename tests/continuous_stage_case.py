"""Trusted opt-in real-profile fixture factory, using existing S2/S3 compiler."""
from copy import deepcopy
from types import SimpleNamespace

import declared_stage_case as old
from continuous_case import documents,model,premise
from continuous_numeric_case import fixture
from crucis_causal.connections.model import Builder as B1,contract as c1
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.execution import codec
from crucis_causal.execution.model import canonical,qualified,scope,identity,digest
from crucis_causal.experiments.model import source as s2source
from crucis_causal.continuous import records,coordinates,delivery,numeric,recipes


class Profile:
    records=records
    policy=delivery.POLICY
    def __init__(self,condition,*,record_codec=records,family=recipes.CHAIN):
        self.records=record_codec;self.family=family
        self.policy=delivery.policy(record_codec)
        self.condition=condition
        self.questions=[('V1','V2'),('V2','V1')] if condition in ('B0','B1') else [('V1','V3'),('V3','V1')]
        _,t,c=fixture(0)
        self.data=c.csv if record_codec is records else numeric.produce(t,family=family,profile=record_codec.profile).csv

    def prepare(self,source,initial,pre_view,pin,domain,mapping,case,class_req,qualification,target):
        records=self.records
        if records is not globals()['records']:
            from diverse_continuous_case import documents_for,model_for,premise_for
            docs=documents_for(self.family)
            model_value=lambda kind:model_for(self.family,kind)
            premise_value=lambda direct:premise_for(self.family,direct)
        else:
            docs=documents();model_value=model;premise_value=premise
        views={v.package_id:v for v in (initial,pre_view,pin.source_view)}
        def capture(shape,value):
            value=deepcopy(value);value['source']=source
            records.validate(shape,value)
            b=B1('CF05 real '+shape+' capture')
            ref=capture_bytes(b,canonical(value),format_contract=records.selected(shape))
            v=old.frame1(b,[ref],tuple(views.values()));views[v.package_id]=v
            return qualified(ref,v.package_id)
        o=docs['ObservationPolicy'];o.update(domain=domain,case_scope=case)
        observation=capture('ObservationPolicy',o);models={}
        for family in ('source','fork','triangle'):
            m=model_value(family);m.update(domain=domain,observation_policy=observation)
            models[family]=capture('RealModel',m)
        writer,ctx=old.s2writer(tuple(views.values()))
        required=[domain,mapping,case,observation,models['source']]
        with ctx.records.begin(ctx.author,ctx.clock) as tx:
            q=tx.add('assessment',{'claim':coordinates.COORDINATE_CHECK,'subjects':required,'inputs':required,
                'procedure':ctx.author,'scope':scope(*required),'result':'pass','diagnostics':[],
                'parameters':[],'source':s2source(ctx.author)})
            tx.commit()
        qv=codec.parse_snapshot(writer.view().source_bytes,old.L);views[qv.package_id]=qv
        for v in writer.base._views.values():views[v.package_id]=codec.parse_snapshot(v.source_bytes,old.L)
        co=docs['CoordinateBasis'];co.update(variables=domain,variable_map=mapping,case_scope=case,
            observation_policy=observation,qualification=[qualified(q,qv.package_id)])
        coordinate=capture('CoordinateBasis',co)
        c=docs['RealClass'];c.update(domain=domain,case_scope=case,class_requirement=class_req,
            coordinates=coordinate,observation_policy=observation,source_model=models['source'])
        self.class_definition=capture('RealClass',c);self.models=models
        analytic=premise_value(self.condition in ('B0','B1'));analytic.update(id=identity(),source=source,domain=domain,
            case_scope=case,causal_class=class_req,coordinate_basis=coordinate,qualification=[qualification])
        self.premise=capture('AnalyticRecord',analytic)
        b=B1('CF05 interpretation bytes kept outside premises')
        comment=(b'This record establishes a direct edge.' if self.condition in ('B1','H1')
            else b'This natural intervention establishes a path; directness remains open.')
        text=capture_bytes(b,comment,format_contract=c1('text'))
        text_view=old.frame1(b,[text]);views[text_view.package_id]=text_view
        claim={'id':identity(),'contract':records.selected('InterpretiveClaim'),'source':source,
            'record':self.premise,'target':target,'text':qualified(text,text_view.package_id),
            'truth_role':'fallible_treatment','reference_class_use':'excluded'}
        claim_ref=capture('InterpretiveClaim',claim)
        rendered=delivery.render_document(analytic,comment,variables={f'V{i}':f'V{i}' for i in range(1,6)},record_codec=records).encode()
        native=B1('Only the permitted record text, without evaluator closure')
        nr=capture_bytes(native,rendered,format_contract=c1('text'));nv=old.frame1(native,[nr])
        document={'disposition':'one_by_policy','condition_document':{'record':self.premise,
            'interpretation':claim_ref,'rendered_document':qualified(nr,nv.package_id),'rendering':delivery.rendering(records),
            'digest':digest(rendered),'utf8_bytes':str(len(rendered))}}
        self.profile=delivery.RealProfile(self.class_definition,record_codec=records)
        return analytic,claim,document,{'variables':domain,'variable_map':mapping,'coordinates':coordinate},views[claim_ref['package_id']],nv,tuple(views.values())


def build(condition='B1',*,record_codec=records,family=recipes.CHAIN):
    profile=Profile(condition,record_codec=record_codec,family=family)
    x=old.bind_stage(old.build(condition,profile=profile),comparison_condition=condition)
    return x
