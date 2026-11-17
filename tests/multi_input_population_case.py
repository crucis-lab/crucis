"""Six public fixture occurrences, actual publication/math, simulated release timing.

Neither fixed seed repetition nor simulated qualification is scientific sampling.
The cold-process tests separately establish actual elapsed-time evidence.
"""
from copy import deepcopy
from functools import lru_cache
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from pathlib import Path
from multi_input_release_case import MixedReleased
from multi_input_case import sample,capture,material_spec,uid,number,verification_source
from continuous_release_case import assessment,frontier,raw_capture,dependencies
from continuous_population_case import population
from crucis_causal.continuous import recipes,records,multi_input_records as wire,material_admission as material,population_admission as pop
from crucis_causal.q1_pilot import multi_input_population as q1
from crucis_causal.execution import proof_records as core
from crucis_causal.execution.model import qualified,reference,canonical,Builder,unknown
import declared_stage_case as old
from crucis_causal.connections.model import contract

_TEMP=[]


def simulated_effect(f,r,evidence):
    builder=Builder('MI controlled history; not an observed native effect')
    effect=builder.add('effect_observation',{'command':r.lookup_issue.value.token.command,
        'boundary':'not_applicable','acceptance':unknown(),'evidence':list(evidence),
        'frontier':f.frontier,'transmission':{'binding':'unresolved','target_type':'s3.transmission',
            'reason':'s3.not_applicable','evidence':[],'source_labels':[]}})
    view=f.add(old.frame3(builder,f.projection(builder,[effect]),dependencies(f,builder._records)))
    return qualified(effect,view.package_id)


@lru_cache(maxsize=1)
def fixture():
    temp=TemporaryDirectory(prefix='mi-six-fixed-fixtures-');_TEMP.append(temp)
    r=MixedReleased(temp.name,record_codec=records.for_profile(recipes.DIVERSE));f=r.f
    a1,binding,a2,_,_=population(r)
    specs=[material_spec(r,j) for j in range(6)]
    t=wire.resolver(f.read()).artifact(specs[0]['tranche'],'TrancheSpec')
    t['strata']=[];t['slots']=[]
    for k,family in enumerate((recipes.CHAIN,recipes.BRANCH,recipes.COLLIDER)):
        g=r.records.artifact(r.sources[family],'GenerationSpec',f.read())
        t['strata'].append({'key':'C'+str(k),'source_model':core.bound_artifact(g['source_model'],'RealModel',f.read(),wire.codec().formats),'weight':number('1/3')})
    for j,s in enumerate(specs):
        family=q1.FAMILIES[j];k=(recipes.CHAIN,recipes.BRANCH,recipes.COLLIDER).index(family)
        t['slots'].append({'input_key':s['input_key'],'case_slot':f.slots[j],'stratum_key':'C'+str(k),
            'draw_ordinal':'1' if j<3 else '2','within_stratum_weight':number('1/2'),
            'generation_spec':core.bound_artifact(r.specs[j],'GenerationSpec',f.read(),wire.codec().formats)})
    tranche=capture(f,'TrancheSpec',t)
    for s in specs:s['tranche']=tranche
    spec_pins=[capture(f,'MaterialSpec',s) for s in specs]
    # Explicit controlled-history qualifications. These do not qualify a live
    # process; production uses original captured release/clock evidence instead.
    observations=[qualified(reference(rec['id'],'s3.effect_observation'),v.package_id)
        for v in f.views.values() for rec in v.records if rec['record_type']=='s3.effect_observation']
    effect=simulated_effect(f,r,[spec_pins[0]['artifact']])
    owner_receipts=[qualified(reference(rec['id'],'s3.owner_receipt'),v.package_id)
        for v in f.views.values() for rec in v.records if rec['record_type']=='s3.owner_receipt']
    index=pop.EvidenceIndex(f.read);proofs=[];histories=[]
    for j,s in enumerate(specs):
        i=sample('VerificationIntent','release'+str(j));i['source']=s['source']
        i['purpose']={'kind':'release_check','material_spec':spec_pins[j],
            'generation_operation':r.lookup_issue.value.token.command,'check_key':uid('release-check'+str(j))}
        ip=capture(f,'VerificationIntent',i)
        w=material.InstalledMaterialVerifier(f.read,r.commit,r.checker).verify(s)
        if not w.verified:raise AssertionError(w.facets)
        p=sample('MaterialAssessment','P'+str(j));header={k:p[k] for k in ('id','contract','source','predecessors','change_basis','conflicts_with')};header['source']=verification_source(f,s)
        p=material.assessment(w,header,spec_pin=spec_pins[j],intent_pin=ip,check_key=i['purpose']['check_key'],
            procedure=s['verification_policy']['implementation'],frontier=s['frontier'],audience=s['audience'])
        pp=capture(f,'MaterialAssessment',p);proofs.append(pp)
        at=deepcopy(i['anchor']);at['evidence']=[effect];at['tick_ns']='1'
        known=lambda v:{'state':'known','value':v,'basis':[effect]}
        h=sample('VerificationObservation','H'+str(j));h.update(source=s['source'],intent=ip,frontier=s['frontier'],audience=s['audience'],collection='closed',
            entry=known({'state':'entered','at':at,'evidence':[effect]}),worker_settlement=known({'state':'settled','at':at,'evidence':[effect]}),
            checks=[{'check_key':i['purpose']['check_key'],'input_key':s['input_key'],'state':'result_recorded','result':known(pp),
                'work_finished':known(at),'durable_result':known(at),'commit_evidence':[effect],'basis':[effect]}])
        hp=capture(f,'VerificationObservation',h);histories.append(hp)
        qualification=assessment(f,pop.OBSERVATION_CHECK,[pp['artifact'],hp['artifact'],ip['artifact']],at=s['frontier'])
        index.add_actual(pp,hp,material=w,qualification=qualification)
    account=core.bound_artifact(a2,'InputSupplyAccount',f.read(),wire.codec().formats)
    cohort={'state':'known','value':core.bound_artifact(binding,'CohortBinding',f.read(),wire.codec().formats),'basis':[binding]}
    orders=[];oi=q1.OrderEvidenceIndex(f.read);freeze_subjects=[t['frame'],*f.slots]
    for j,s in enumerate(specs):
        raw=j.to_bytes(32,'big');ar=raw_capture(f,raw,contract('octets'))
        # Distinct actual storage observation identities are used as capture
        # bindings; their simulated assignment qualification is explicit here.
        effect=simulated_effect(f,r,[ar])
        q=assessment(f,q1.ORDER_QUALIFICATION,[f.slots[j],t['workflow_order_assignment'],ar,effect])
        rank,order=q1.order_from_word(raw)
        order_value={'specification':t['workflow_order_assignment'],'material':core.bound_blob(ar,f.read()),'capture':effect,
            'rank':{'state':'known','value':str(rank),'basis':[q]},'arm_order':{'state':'known','value':list(order),'basis':[q]},'assessments':[q]}
        oi.verify(order_value,f.slots[j])
        orders.append({'input_key':s['input_key'],'binding':{'state':'known','value':order_value,'basis':[q]}})
        ir=r.records.artifact(r.intents[j],'RealizationIntent',f.read())
        freeze_subjects.extend((effect,ar,ir['seed_binding']))
    freeze=assessment(f,q1.FREEZE_QUALIFICATION,freeze_subjects)
    procedure=core.bound_blob(raw_capture(f,Path(pop.__file__).read_bytes(),contract('source_text')),f.read())
    h=sample('PopulationAssessment','population');header={k:h[k] for k in ('id','contract','source','predecessors','change_basis','conflicts_with')}
    header['source']=verification_source(f,{'verification_policy':{'implementation':procedure},'emission':specs[0]['emission']})
    def assess(evidence=index,assigned=orders,tranche_pin=tranche,cohort_value=cohort):
        return pop.assess_population(tranche_pin,account,cohort_value,evidence=evidence,policy=q1.Q1PopulationPolicy(oi),
            header=header,procedure=procedure,read=f.read(),orders=assigned,freeze_checks=[freeze]).value
    result=assess()
    return SimpleNamespace(temp=temp,r=r,f=f,specs=specs,spec_pins=spec_pins,tranche=tranche,
        proofs=proofs,histories=histories,index=index,orders=orders,order_index=oi,freeze=freeze,
        account=account,cohort=cohort,population=result,assess=assess)
