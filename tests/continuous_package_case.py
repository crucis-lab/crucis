"""CF05 actual S1/S2/S3 captures; all data identities remain test_fixture."""
from copy import deepcopy
from types import SimpleNamespace

import declared_stage_case as old
from continuous_case import documents,model,premise
from test_audit_continuous_coordinates import parts
from crucis_causal.connections.model import Builder as B1,contract as c1
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.execution import api,codec,stage_records as base
from crucis_causal.execution.model import Builder,canonical,contract,index,known,unknown,not_applicable,scope,qualified
from crucis_causal.execution.registry import SuppliedRegistryContext,ExactDriverRegistry,ExactDecisionRegistry,PayloadRegistry
from crucis_causal.execution.coordinator import typed_document
from crucis_causal.experiments.model import contract as c2,source as s2source
from crucis_causal.continuous import records,coordinates,recipes


class Fixture:
    def __init__(self,*,record_codec=records,family=recipes.CHAIN,total_slots=10):
        self.records=records=record_codec;self.family=family
        self.docs=documents()
        self.model_value=model;self.premise_value=premise
        if record_codec is not globals()['records']:
            from diverse_continuous_case import documents_for,model_for,premise_for
            self.docs=documents_for(family)
            self.model_value=lambda kind:model_for(self.family,kind)
            self.premise_value=lambda direct:premise_for(self.family,direct)
        d,co,o,m,_,res=parts();
        co['contract']=records.selected('CoordinateBasis');o['contract']=records.selected('ObservationPolicy')
        self.views=dict(res._views);self.domain=d
        self.registry=SuppliedRegistryContext(ExactDriverRegistry(),ExactDecisionRegistry(),PayloadRegistry())
        base.install(self.registry.payloads);records.install(self.registry.payloads)
        qb=B1('CF05 direct question identities, not inferred graph endpoints')
        self.questions=[]
        for a,b in (('V1','V2'),('V2','V1')):
            self.questions.append(qb.add('proposition',{'predicate':c1('direct_cause'),
                'arguments':[{'role':'s1.cause','value':{'domain':d['variables'],'key':a}},
                    {'role':'s1.effect','value':{'domain':d['variables'],'key':b}}],
                'conditioning':[],'scope':scope(d['variables'])}))
        qv=self.add(old.frame1(qb,self.questions,tuple(self.views.values())))
        self.questions=[qualified(q,qv.package_id) for q in self.questions]
        self.bridge=qualified(qb.producer,qv.package_id)
        # S2 requirements and all intended slots precede source/coordinate bytes.
        writer,ctx=old.s2writer(tuple(self.views.values()))
        with ctx.records.begin(ctx.author,ctx.clock) as tx:
            reqs=[tx.add('requirement',{'predicate':c2('crucis.fixture.'+key),'subjects':[d['variables']],
                'parameters':[],'scope':scope(d['variables']),'source':s2source(ctx.author)}) for key in ('case','broad_real_class')]
            population=tx.add('parameter_set',{'schema':c2('crucis.fixture_population'),
                'bindings':[],'source':s2source(ctx.author)})
            slots=[tx.add('case_slot',{'requirement':reqs[0],'sources':[],'domain_requirements':[],
                'resolution_rule':c2('crucis.fixture_explicit'),'parameters':[],'scope':scope(d['variables']),
                'source':s2source(ctx.author)}) for _ in range(total_slots)]
            frame=tx.add('selection_rule',{'rule':c2('crucis.continuous.fixed_input_frame'),
                'population':population,'inputs':slots,'parameters':[],'randomization':not_applicable(),
                'stopping':not_applicable(),'source':s2source(ctx.author)})
            tx.commit()
        v=codec.parse_snapshot(writer.view().source_bytes,old.L)
        for dv in writer.base._views.values():self.add(codec.parse_snapshot(dv.source_bytes,old.L))
        self.add(v);self.case_scope,self.class_requirement=[qualified(r,v.package_id) for r in reqs]
        self.slots=[qualified(r,v.package_id) for r in slots];self.frame=qualified(frame,v.package_id)
        self.population=qualified(population,v.package_id)
        docs=deepcopy(self.docs);o.update(domain=d['variables'],case_scope=self.case_scope)
        self.observation=self.capture('ObservationPolicy',o)
        self.models={}
        for family in ('source','fork','triangle'):
            mm=self.model_value(family);mm.update(domain=d['variables'],observation_policy=self.observation)
            self.models[family]=self.capture('RealModel',mm)
        writer,ctx=old.s2writer(tuple(self.views.values()))
        required=[d['variables'],d['variable_map'],self.case_scope,self.observation,self.models['source']]
        with ctx.records.begin(ctx.author,ctx.clock) as tx:
            q=tx.add('assessment',{'claim':coordinates.COORDINATE_CHECK,'subjects':required,'inputs':required,
                'procedure':ctx.author,'scope':scope(*required),'result':'pass','diagnostics':[],
                'parameters':[],'source':s2source(ctx.author)})
            tx.commit()
        qv=codec.parse_snapshot(writer.view().source_bytes,old.L)
        for dv in writer.base._views.values():self.add(codec.parse_snapshot(dv.source_bytes,old.L))
        self.add(qv);self.qualification=qualified(q,qv.package_id)
        co.update(case_scope=self.case_scope,observation_policy=self.observation,qualification=[self.qualification])
        self.coordinate=self.capture('CoordinateBasis',co);d['coordinates']=self.coordinate
        c=docs['RealClass'];c.update(domain=d['variables'],case_scope=self.case_scope,class_requirement=self.class_requirement,
            coordinates=self.coordinate,observation_policy=self.observation,source_model=self.models['source'])
        self.class_definition=self.capture('RealClass',c)
        self.premises={}
        for direct in (False,True):
            p=self.premise_value(direct);p.update(domain=d['variables'],case_scope=self.case_scope,causal_class=self.class_requirement,
                coordinate_basis=self.coordinate,qualification=[self.qualification])
            self.premises['B' if direct else 'H']=self.capture('AnalyticRecord',p)
        b=Builder('CF05 explicit audience and cutoff; no live authority')
        self.audience=b.add('audience',{'purpose':contract('crucis.test_fixture'),'recipients':index(),
            'disclosure_policy':{'binding':'unresolved','target_type':'s1.policy','reason':'s3.not_observed','evidence':[],'source_labels':[]},
            'authority':unknown()})
        self.frontier=b.add('frontier',{'local_records':index(),'source_positions':index(),
            'selection_rule':contract('crucis.fixture_cutoff')})
        root=self.projection(b,[self.frontier]);v=self.add(old.frame3(b,root,tuple(self.views.values())))
        self.audience=qualified(self.audience,v.package_id);self.frontier=qualified(self.frontier,v.package_id)

    def add(self,view):self.views[view.package_id]=view;return view

    def read(self):return api.PinnedReadContext(tuple(self.views.values()),api.supplied_read(self.views),self.registry,old.L)

    def capture(self,shape,value):
        records=self.records
        value=deepcopy(value)
        domain_view=self.views[self.domain['variables']['package_id']]
        domain_record=next(r for r in domain_view.records if r['id']==self.domain['variables']['target'])
        producer=domain_record['producer'];component=next(r for r in domain_view.records if r['id']==producer['target'])
        value['source']={'producer':qualified(producer,domain_view.package_id),
            'implementation':qualified(component['payload']['implementation']['value']['artifact'],domain_view.package_id),
            'basis':[self.domain['variables']],'basis_kind':'derived'}
        records.validate(shape,value)
        b=B1('CF05 captured '+shape+'; no native/study claim')
        ref=capture_bytes(b,canonical(value),format_contract=records.selected(shape))
        v=self.add(old.frame1(b,[ref],tuple(self.views.values())))
        return qualified(ref,v.package_id)

    def projection(self,b,members):
        return b.add('projection_view',{'view_role':'audience_projection','audience':self.audience,
            'projection_contract':contract('crucis.fixture'),'members':index(members),'claims':index(),'limits':index()})

    def typed(self,shape,value):
        records=self.records
        records.validate(shape,value)
        b=Builder('CF05 typed '+shape);ref,storage=typed_document(b,records.selected(shape),value);self.add(storage)
        v=self.add(old.frame3(b,self.projection(b,[ref]),tuple(self.views.values())))
        return qualified(ref,v.package_id)
