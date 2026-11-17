"""CF05 A1 -> selection/L -> B1 -> A2, no future-digest backlink."""
from copy import deepcopy

from continuous_case import documents
from continuous_release_case import assessment,frontier
import declared_stage_case as old
from crucis_causal.execution import codec,stage_records as base
from crucis_causal.execution.model import identity,known,unknown,not_applicable,scope,index,qualified,reference
from crucis_causal.experiments.model import source as s2source,contract as c2
from crucis_causal.continuous import records,supply,packages


def population(r):
    f=r.f;records=f.records;docs=deepcopy(f.docs);heads=[]
    released_count=len(r.emissions)
    for intent,certificate in zip(r.intents,r.certificates):
        p=records.artifact(certificate,'ProducerCertificate',f.read())
        obs=deepcopy(docs['GenerationObservation']);obs.update(id=identity(),intent=intent,
            producer_run=p['producer_run'],frontier=f.frontier,predecessors=[],partial_artifacts=[],
            result={'kind':'publication_observed','expected_package':{'package_id':r.material.package_id,
                'format':r.material.format,'sha256':r.material.digest['value'],'bytes':str(len(r.material.source_bytes))},
                'receipt':r.receipt,'checks':records.artifact(r.emissions[0],'InputEmission',f.read())['publication_checks']},
            basis=[r.receipt])
        heads.append(f.capture('GenerationObservation',obs))
    f.frontier=frontier(f,[*r.emissions,*heads,*r.intents])
    hold_checks=[assessment(f,supply.HELD,[slot],at=f.frontier) for slot in f.slots[released_count:]]
    rows=[{'case_slot':slot,'intent':{'state':'known','value':intent,'basis':[head]},
        'observation_heads':[head],'resolution':{'kind':'released','emission':emission}}
        for slot,intent,head,emission in zip(f.slots,r.intents,heads,r.emissions)]
    rows.extend({'case_slot':slot,'intent':{'state':'unknown','reason':'fixture_not_assigned','basis':[]},
        'observation_heads':[],'resolution':{'kind':'held','reason':'fixture_not_realized','basis':[check]}}
        for slot,check in zip(f.slots[released_count:],hold_checks))
    closure=assessment(f,supply.CLOSURE,[f.frame,f.frontier,f.audience,*f.slots,*r.intents,*heads,*r.emissions],at=f.frontier)
    a=deepcopy(docs['InputSupplyAccount']);a.update(id=identity(),intended_frame=f.frame,frontier=f.frontier,
        audience=f.audience,rows=rows,ledger_closure={'state':'known','value':closure,'basis':[closure]})
    a1=f.capture('InputSupplyAccount',a)
    # S2 L refers to the captured selection basis; it does not need later S3
    # checks or B1. The source capture's opaque artifact format stays intact.
    av=f.views[a1['package_id']]
    # S2's reader supports S1/S2 metadata; keep the supplied closure to that
    # boundary. The cohort layer separately reads the S3 assessment references.
    views=tuple(v for v in f.views.values() if v.format['name'] in ('s1.connection_package','s2.experiment_package'))
    writer,ctx=old.s2writer(views)
    with ctx.records.begin(ctx.author,ctx.clock) as tx:
        selection=tx.add('selection_rule',{'rule':c2('crucis.continuous.released_from_closed_account'),
            'population':f.population,'inputs':[a1],'parameters':[],'randomization':not_applicable(),
            'stopping':not_applicable(),'source':s2source(ctx.author)})
        collection=reference(identity(),'s2.collection_release')
        members=[tx.add('membership',{'collection':collection,'case':case,'selection_slot':known(slot),
            'role':'s2.released','basis':[a1],'source':s2source(ctx.author)}) for slot,case in zip(f.slots,r.cases)]
        tx.add('collection_release',{'collection_key':{'namespace':'test_fixture','key':'CF05.closed'},
            'previous':not_applicable(),'membership':index(members),'selection':known(selection),
            'ordering':'ordered','multiplicity':'explicit_slots','scope':scope(f.frame),
            'exposure':index([],'not_examined'),'source':s2source(ctx.author)},collection['target'])
        tx.commit()
    cv=f.add(codec.parse_snapshot(writer.view().source_bytes,old.L))
    for v in writer.base._views.values():f.add(codec.parse_snapshot(v.source_bytes,old.L))
    collection=qualified(collection,cv.package_id);selection=qualified(selection,cv.package_id)
    freeze=assessment(f,supply.FREEZE,[a1,collection,selection,f.case_scope,f.population])
    b=deepcopy(docs['CohortBinding']);b.update(id=identity(),intended_frame=f.frame,selection_basis=a1,
        collection=collection,release_selection=selection,target_requirement=f.case_scope,
        analysis_population=f.population,claim_scope='development_input',frontier=f.frontier,freeze_checks=[freeze])
    binding=f.capture('CohortBinding',b)
    a2=deepcopy(a);a2.update(id=identity(),predecessors=[a1],cohort_binding={'state':'known','value':binding,'basis':[freeze]})
    a2=f.capture('InputSupplyAccount',a2)
    return a1,binding,a2,a,b
