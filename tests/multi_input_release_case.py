"""CF05 one actual local material publication; eight slots share fixed fixture data.

Eight slot identities exercise membership, not eight independent scientific cases.
"""
from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).parent/'audit_fixtures/sc3_runtime'))
import publication_case
import declared_stage_case as old
from continuous_case import documents,uid
from continuous_package_case import Fixture
from continuous_numeric_case import fixture
from crucis_causal.connections.model import Builder as B1,contract as c1,source as source1
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.execution import api,codec,stage_records as base
from crucis_causal.execution.model import Builder,canonical,contract,digest,identity,index,known,unknown,not_applicable,qualified,reference,scope,walk
from crucis_causal.experiments.model import source as source2,contract as c2
from crucis_causal.continuous import records,numeric,bit_source,validation,packages,supply,recipes
from test_audit_execution_wire import implementation


def raw_capture(f,raw,format):
    b=B1('CF05 exact bytes; no native-visible evaluator file')
    r=capture_bytes(b,raw,format_contract=format);v=f.add(old.frame1(b,[r]))
    return qualified(r,v.package_id)


def dependencies(f,value):
    pids={item['package_id'] for _,item,_ in walk(value) if isinstance(item,dict)
        and item.get('binding')=='external' and 'target_type' in item}
    return tuple(f.views[pid] for pid in sorted(pids))


def metadata_capture(f,shape,value):
    records=f.records
    value=deepcopy(value)
    value['source']=records.artifact(f.observation,'ObservationPolicy',f.read())['source']
    records.validate(shape,value)
    b=B1('CF05 independently readable '+shape+' metadata')
    ref=capture_bytes(b,canonical(value),format_contract=records.selected(shape))
    # Opaque semantic references are resolved by each v3 facet. They do not
    # grant access to a seed merely because its public pin is readable. The
    # private material publication below separately closes *all* role packages.
    v=f.add(old.frame1(b,[ref],dependencies(f,value['source'])))
    return qualified(ref,v.package_id)


def frontier(f,members):
    b=Builder('CF05 selected evidence cutoff')
    r=b.add('frontier',{'local_records':index(members),'source_positions':index(),
        'selection_rule':contract('crucis.fixture_cutoff')})
    root=f.projection(b,[r]);v=f.add(old.frame3(b,root,dependencies(f,b._records)))
    return qualified(r,v.package_id)


def assessment(f,question,subjects,*,at=None):
    b=Builder('CF05 explicit scoped local qualification')
    r=b.add('assessment',{'question':question,'scope':scope(*subjects),'result':known(True),
        'basis':index(subjects),'frontier':at or f.frontier,'procedure':question,'revises':[],'conflicts_with':[]})
    root=f.projection(b,[r]);v=f.add(old.frame3(b,root,dependencies(f,b._records)))
    return qualified(r,v.package_id)


class MixedReleased:
    def __init__(self,root,*,loss=None,record_codec=records,family=recipes.CHAIN,count=6,total_slots=6):
        self.records=record_codec;self.family=family
        self.f=f=Fixture(record_codec=record_codec,family=family,total_slots=total_slots);self.env=env=publication_case.Environment(root)
        f.capture=lambda shape,value:metadata_capture(f,shape,value)
        permitted,public_audience=env.target();f.add(permitted)
        for v in env.context.read.views:f.add(v)
        f.audience=public_audience
        records=self.records
        docs=deepcopy(f.docs);pin,t,c=fixture(0)
        if records is not globals()['records']:c=numeric.produce(t,family=family,profile=records.profile)
        self.candidate=c
        self.data=raw_capture(f,c.csv,c1('csv'));self.tape=raw_capture(f,t,c1('octets'))
        _,impl,environment=bit_source.evidence()
        impl_ref=raw_capture(f,impl,c1('octets'));environment_ref=raw_capture(f,environment,c1('json'))
        seed=raw_capture(f,bytes(32),c1('octets'))
        self.seed=seed
        # S2 source metadata depends only on the prior S1/S2 source/coordinate
        # closure and raw data; later S3 publications do not enter that writer.
        prior={pid:v for pid,v in f.views.items() if v.format['name'] in ('s1.connection_package','s2.experiment_package')}
        writer,ctx=old.s2writer(tuple(prior.values()))
        with ctx.records.begin(ctx.author,ctx.clock) as tx:
            random=tx.add('randomization_spec',{'role':'s2.fixture_seed','procedure':c2('crucis.public_fixed_fixture'),
                'parameters':[],'coupling':not_applicable(),'source':source2(ctx.author)});tx.commit()
        rv=f.add(codec.parse_snapshot(writer.view().source_bytes,old.L))
        for v in writer.base._views.values():f.add(codec.parse_snapshot(v.source_bytes,old.L))
        random=qualified(random,rv.package_id)
        g=docs['GenerationSpec'];g.update(case_scope=f.case_scope,source_model=f.models['source'],
            reference_class=f.class_definition,coordinates=f.coordinate,observation_policy=f.observation)
        g['bit_source'].update(implementation=impl_ref,environment=environment_ref)
        all_views=f.views;f.views={pid:v for pid,v in all_views.items() if v.format['name'] in ('s1.connection_package','s2.experiment_package')}
        self.spec=f.capture('GenerationSpec',g);source_views=dict(f.views)
        f.views={**all_views,**f.views}
        b=docs['SeedBinding'];b.update(assignment_rule=random,audience=f.audience,
            assignment_basis=[f.qualification],material={'artifact':seed,**numeric.pin(bytes(32))})
        seed_binding=f.capture('SeedBinding',b)
        self.checker=implementation(Path(packages.__file__).with_name('checker.py').read_bytes());f.add(self.checker.source_view)
        cb=B1('CF05 explicitly pinned numeric checker component')
        component=cb.add('component',{'name':'Controlled independent numeric checker','role':'s1.observer',
            'version':known('v3'),'implementation':known({'artifact':self.checker.reference,'selector':not_applicable()}),
            'configuration':unknown(),'source':source1('intrinsic')})
        cv=f.add(old.frame1(cb,[component],(self.checker.source_view,)))
        component=qualified(component,cv.package_id)
        f.frontier=frontier(f,[component,self.checker.reference,f.qualification])
        checker_qualification=assessment(f,packages.CHECKER_QUALIFICATION,[component,self.checker.reference])
        self.intents=[];self.certificates=[];self.validations=[]
        self.specs=[];self.seeds=[];self.datas=[];self.candidates=[]
        from diverse_continuous_case import model_for,documents_for
        from crucis_causal.continuous import coordinates
        from crucis_causal.q1_pilot.multi_input_population import FAMILIES
        sources={}
        for kind in (recipes.CHAIN,recipes.BRANCH,recipes.COLLIDER):
            mv=model_for(kind);mv.update(domain=f.domain['variables'],observation_policy=f.observation)
            mr=f.capture('RealModel',mv)
            prior={pid:v for pid,v in f.views.items() if v.format['name'] in ('s1.connection_package','s2.experiment_package')}
            writer,ctx=old.s2writer(tuple(prior.values()))
            required=[f.domain['variables'],f.domain['variable_map'],f.case_scope,f.observation,mr]
            with ctx.records.begin(ctx.author,ctx.clock) as tx:
                cq=tx.add('assessment',{'claim':coordinates.COORDINATE_CHECK,'subjects':required,'inputs':required,
                    'procedure':ctx.author,'scope':scope(*required),'result':'pass','diagnostics':[],
                    'parameters':[],'source':source2(ctx.author)});tx.commit()
            vv=f.add(codec.parse_snapshot(writer.view().source_bytes,old.L))
            for dv in writer.base._views.values():f.add(codec.parse_snapshot(dv.source_bytes,old.L))
            cq=qualified(cq,vv.package_id)
            co=records.artifact(f.coordinate,'CoordinateBasis',f.read());co.update(id=identity(),qualification=[cq])
            cr=f.capture('CoordinateBasis',co)
            cl=deepcopy(documents_for(kind)['RealClass']);cl.update(id=identity(),domain=f.domain['variables'],case_scope=f.case_scope,
                class_requirement=f.class_requirement,coordinates=cr,observation_policy=f.observation,source_model=mr)
            clr=f.capture('RealClass',cl)
            gg=deepcopy(g);gg.update(id=identity(),source_model=mr,coordinates=cr,reference_class=clr)
            gr=f.capture('GenerationSpec',gg);sources[kind]=gr
        self.sources=sources
        for j in range(count):
            self.spec=sources[FAMILIES[j]]
            _,t,_=fixture(0 if j<3 else 0xdeadbeaf)
            c=numeric.produce(t,family=FAMILIES[j],profile=records.profile)
            self.data=raw_capture(f,c.csv,c1('csv'));self.tape=raw_capture(f,t,c1('octets'))
            seed=raw_capture(f,(0 if j<3 else 0xdeadbeaf).to_bytes(32,'big'),c1('octets'))
            bb=deepcopy(b);bb.update(id=identity(),material={'artifact':seed,**numeric.pin((0 if j<3 else 0xdeadbeaf).to_bytes(32,'big'))})
            seed_binding=f.capture('SeedBinding',bb)
            self.specs.append(self.spec);self.seeds.append(seed);self.datas.append(self.data);self.candidates.append(c)
            i=deepcopy(docs['RealizationIntent']);i.update(id=identity(),intended_frame=f.frame,case_slot=f.slots[j],
                generation_spec=self.spec,seed_binding=seed_binding)
            ir=f.capture('RealizationIntent',i);self.intents.append(ir)
            h=deepcopy(docs['CellTable']);h.update(id=identity(),intent=ir,producer_run=identity(),rows=[list(r) for r in c.rows])
            hr=f.capture('CellTable',h);hbytes=base.artifact(hr,f.read())
            p=deepcopy(docs['ProducerCertificate']);p.update(id=identity(),intent=ir,producer_run=h['producer_run'],generation_spec=self.spec,
                data={'artifact':self.data,**numeric.pin(c.csv)},tape={'artifact':self.tape,**numeric.pin(t)},
                cell_table={'artifact':hr,**numeric.pin(hbytes)},evidence=[checker_qualification])
            pr=f.capture('ProducerCertificate',p);self.certificates.append(pr)
            result,_,_,_=packages.assess_captured(pr,f.read(),record_codec=records)
            if not result.all_verified:raise AssertionError(result)
            verification_frontier=frontier(f,[pr,hr,self.data,self.tape,self.spec,ir,seed_binding,
                records.artifact(self.spec,'GenerationSpec',f.read())['source_model'],
                records.artifact(self.spec,'GenerationSpec',f.read())['coordinates'],f.observation,checker_qualification,component,self.checker.reference])
            vr=deepcopy(docs['ValidationReceipt']);vr.update(id=identity(),certificate=pr,checker=component,
                checker_implementation=self.checker.reference,checker_qualification=[checker_qualification],
                frontier=verification_frontier,audience=f.audience)
            for facet in validation.FACETS:vr[facet]={'verdict':'verified','reason':'fixture_all_cells_checked','basis':[pr,hr,checker_qualification]}
            self.validations.append(f.capture('ValidationReceipt',vr))
        # Case revisions exist after bytes, without requiring future emissions.
        writer,ctx=old.s2writer(tuple(v for v in f.views.values() if v.format['name'] in ('s1.connection_package','s2.experiment_package')))
        with ctx.records.begin(ctx.author,ctx.clock) as tx:
            src=[tx.add('source_definition',{'source_kind':c2('crucis.controlled_fixture_input'),
                'domain':known(f.domain['variables']),'evidence':index([self.datas[k],self.specs[k]]),'access':unknown(),
                'population':f.population,'assumptions':[f.class_requirement],'lineage':[],'source':source2(ctx.author)}) for k in range(count)]
            cases=[tx.add('case_revision',{'case_key':{'namespace':'test_fixture','key':'CF02-slot-'+str(j)},
                'prior':not_applicable(),'origin_time':unknown(),'aliases':[],'scope':scope(f.domain['variables']),
                'domains':index([f.domain['variables']]),'evidence':index([self.datas[j]]),'definitions':[src[j]],
                'relations':[],'exposure':index([],'not_examined'),'limitations':[],'source':source2(ctx.author)}) for j in range(count)]
            tx.commit()
        cv=f.add(codec.parse_snapshot(writer.view().source_bytes,old.L))
        for v in writer.base._views.values():f.add(codec.parse_snapshot(v.source_bytes,old.L))
        self.cases=[qualified(r,cv.package_id) for r in cases]
        self.scientific_views=tuple(v for v in f.views.values() if v.format['name'] in ('s1.connection_package','s2.experiment_package'))
        b=Builder('CF05 complete material J before publication, excluding E')
        members=[*self.certificates,*self.validations,*self.cases,self.data]
        self.material=f.add(old.frame3(b,f.projection(b,members),tuple(f.views.values())))
        env.include(*f.views.values())
        frozen=env.freeze(self.material,f.audience)
        if frozen.state!='completed':raise AssertionError(frozen.issues)
        self.draft=frozen.value;self.request=env.publish_request(self.draft)
        self.plan=env.plan(self.request)
        if self.plan.state!='completed':raise AssertionError(self.plan.issues)
        self.publication_id=next(p['value']['value'] for p in self.request.parameters if p['key']=='publication_id')
        self.group,self.transmission=identity(),identity()
        if loss:
            def fail(label):
                if label==loss:raise OSError('CF05 controlled publication interruption')
            env.store_fault=fail
        admitted=env.admit(self.plan.value,group=self.group)
        if admitted.state!='completed':raise AssertionError(admitted.issues)
        self.out=env.issue(admitted.value,transmission=self.transmission)
        self.emissions=[]
        if self.out.state=='completed':self.finish()

    def finish(self):
        records=self.records
        f,env=self.f,self.env
        found=env.run(env.lookup_request(self.plan.value.command,self.draft,self.publication_id))
        if found.state!='completed':raise AssertionError(found)
        for v in env.context.read.views:f.add(v)
        for v in found.records.dependencies:f.add(v)
        receipts=[qualified(reference(r['id'],'s3.publication_receipt'),v.package_id)
            for v in found.records.dependencies for r in v.records if r['record_type']=='s3.publication_receipt'
            and r['payload']['subject_package']==self.material.package_id
            and any(root['id'] in {q['target'] for q in v.package['roots']}
                and root['record_type']=='s3.projection_view'
                and root['payload']['projection_contract']==contract('s3.publication_commit_receipt') for root in v.records)]
        if len(set(map(canonical,receipts)))!=1:raise AssertionError('one actual publication receipt required')
        self.receipt=receipts[0]
        f.frontier=frontier(f,[self.receipt,*self.certificates,*self.validations,*self.cases])
        check=assessment(f,packages.PUBLICATION_CHECK,[*self.certificates,*self.validations,*self.cases,self.receipt])
        self.lookup_issue=found
        self.commit=packages.commit_observation(found,f.read(),env.store.artifacts.read(self.material.digest))
        self.lookup=self.commit.lookup
        docs=deepcopy(f.docs)
        for ir,pr,vr,case,data,candidate in zip(self.intents,self.certificates,self.validations,self.cases,self.datas,self.candidates):
            e=deepcopy(docs['InputEmission']);e.update(id=identity(),intent=ir,case_revision=case,certificate=pr,validation=vr,
                data={'artifact':data,**numeric.pin(candidate.csv)},
                material_package={'package_id':self.material.package_id,'format':self.material.format,**numeric.pin(self.material.source_bytes)},
                publication_receipt=self.receipt,publication_checks=[check],frontier=f.frontier,audience=f.audience)
            self.emissions.append(f.capture('InputEmission',e))

    def qualify(self,ref):
        return packages.verify_emission(ref,self.f.read(),commit=self.commit,accepted_checker=self.checker,scope='test_fixture',record_codec=self.records)
