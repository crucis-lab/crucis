"""Select already realized occurrences. No seed assignment or generator entry."""
from crucis_causal.continuous import multi_input_records as wire,material_admission
from crucis_causal.execution.model import ExecutionError,canonical


def prepare(population_pin,selected_keys,read,*,purpose):
    r=wire.resolver(read);c=wire.validate('PopulationAssessment',r.artifact(population_pin,'PopulationAssessment'))
    if purpose not in ('controlled_fixture','free_native_qualification','paid_development_sizing'):
        raise ExecutionError('proof.purpose_unregistered')
    n=1 if purpose=='paid_development_sizing' else 3
    if len(selected_keys)!=n or len(set(selected_keys))!=n:raise ExecutionError('proof.selected_count')
    t=wire.validate('TrancheSpec',r.artifact(c['tranche'],'TrancheSpec'))
    if purpose=='free_native_qualification' and list(selected_keys)!=[s['input_key'] for s in t['slots'][:3]]:
        raise ExecutionError('proof.free_first_draw_selection')
    selected=[]
    for key in selected_keys:
        members=[m for m in c['members'] if m['input_key']==key]
        if len(members)!=1:raise ExecutionError('proof.occurrence_not_in_population')
        m=members[0]
        if any(m[k]['state']!='known' for k in ('intent','emission','case_revision','material_proof','verification_observation')):
            raise ExecutionError('proof.occurrence_evidence_unavailable')
        p=wire.validate('MaterialAssessment',r.artifact(m['material_proof']['value'],'MaterialAssessment'))
        s=material_admission.validate_material_spec(r.artifact(p['material_spec'],'MaterialSpec'),read)
        if (s['tranche']!=c['tranche'] or s['input_key']!=key or s['intent']!=m['intent']['value']
                or s['emission']!=m['emission']['value'] or s['case_revision']!=m['case_revision']['value']):
            raise ExecutionError('proof.population_material_join')
        selected.append({'input_key':key,'material_spec':p['material_spec'],'release_proof':m['material_proof']['value'],'data':s['data']})
    return tuple(selected)
