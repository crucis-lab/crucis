"""Actual captured S4 scopes and real-class reference bindings; synthetic outputs."""
from pathlib import Path
from types import SimpleNamespace

import declared_stage_case as old
from crucis_causal.connections.model import Builder as B1
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.execution import codec,stage_records as base
from crucis_causal.execution.model import canonical,qualified,scope,known,identity
from crucis_causal.experiments.model import source as s2source,contract as c2
from crucis_causal.measurement import declared_assessment as assessment
from crucis_causal.measurement.declared_scope import read_scope
from crucis_causal.continuous import records,reference,reference_policy
from test_audit_execution_wire import implementation


def references(f,condition,*,basis=None):
    x=f.x;profile=x.scalar_profile;basis=basis or f.basis
    records=profile.records
    checker_pin=implementation(Path(reference_policy.__file__).read_bytes());f.add(checker_pin.source_view)
    def capture(shape,value):
        records.validate(shape,value)
        b=B1('CF05 qualified reference '+shape)
        r=capture_bytes(b,canonical(value),format_contract=records.selected(shape))
        from crucis_causal.execution.model import walk
        pids={item['package_id'] for _,item,_ in walk(value['source'])
            if isinstance(item,dict) and item.get('binding')=='external'}
        v=f.add(old.frame1(b,[r],tuple(x.all_views[pid] for pid in pids)))
        return qualified(r,v.package_id)
    # A new reference definition consumes its domain/source closure, not every
    # unrelated publication and execution snapshot retained by the observer.
    resolver=base.resolver_for(x.read())
    supplied={v.package_id:v for ref in (x.domain['variables'],profile.models['source'])
        for v in resolver.closure(ref['package_id'])}
    writer,ctx=old.s2writer(tuple(supplied.values()))
    with ctx.records.begin(ctx.author,ctx.clock) as tx:
        coverage=tx.add('coverage_spec',{'domain':known(x.domain['variables']),'predicate':c2('crucis.direct_cause'),
            'parameters':[],'extent':'complete_for_scope','omission':c2('s2.asserted_absence'),
            'scope':scope(x.domain['variables']),'source':s2source(ctx.author)})
        truth=tx.add('reference_definition',{'reference_kind':reference_policy.truth_source(records),
            'assertions':known(profile.models['source']),'domain':known(x.domain['variables']),
            'applicability':[],'coverage':coverage,'tier':known('T1'),'parameters':[],'source':s2source(ctx.author)})
        tx.commit()
    v=f.add(codec.parse_snapshot(writer.view().source_bytes,old.L))
    for dv in writer.base._views.values():f.add(codec.parse_snapshot(dv.source_bytes,old.L))
    truth=qualified(truth,v.package_id)
    evidence=base.typed(basis,'EvidenceBasis',x.read());premises=evidence['admitted_premises']
    dispositions=('indeterminate','indeterminate') if condition=='B0' else ('yes','no') if condition=='B1' else ('indeterminate','no')
    proofs=[]
    for key,disposition in zip(('forward','reverse'),dispositions):
        if disposition=='indeterminate':
            proof={'kind':'compatible_models_disagree','models':[profile.models['source'],profile.models['fork' if condition=='B0' else 'triangle']]}
        else:proof={'kind':'nonzero_full_clamp' if disposition=='yes' else 'acyclic_reverse_response','premise':premises[0]}
        proofs.append(capture('RealProof',{'id':identity(),'contract':records.selected('RealProof'),'source':x.source,
            'class_definition':profile.class_definition,'question_key':key,'premises':premises,'proof':proof}))
    w={'id':identity(),'contract':base.selected('Warrant'),'source':x.source,'question_scope':f.captured.anchor,
        'model_class':profile.class_definition,'basis':basis,'reference_policy':reference.policy(records),'checker':checker_pin.reference,
        'rows':[{'key':key,'disposition':value,'proof_or_witnesses':[proof],
            'reason':{'state':'known','value':'fixed_real_reference','basis':[proof]}}
            for key,value,proof in zip(('forward','reverse'),dispositions,proofs)],
        'coverage':'complete_for_scope','checks':[x.handoff]}
    warrant=f.typed('Warrant',w)
    registry=assessment.ReferenceRegistry();registry.register(reference.policy(records),checker_pin,
        reference_policy.ControlledRealChecker(profile.class_definition,record_codec=records))
    context=f.context(record_codec=records,references=registry,reference_policy=reference.policy(records))
    scoped=read_scope(f.captured.anchor,context.scopes,expected_domain=x.domain['variables'],
        expected_questions=x.questions,expected_primary=x.questions[:1],expected_audience=context.audience)
    return SimpleNamespace(truth=truth,warrant=warrant,basis=basis,registry=registry,context=context,scoped=scoped,
        warrant_value=w,checker_pin=checker_pin)
