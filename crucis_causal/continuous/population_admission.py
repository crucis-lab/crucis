"""Evidence-derived population joins, independent of numerical replay/native work."""
from copy import deepcopy
from dataclasses import dataclass
import json
import weakref

from crucis_causal.execution import api,proof_records as core
from crucis_causal.execution.model import ExecutionError,canonical,digest
from . import multi_input_records as wire,records,recipes,packages,supply
from .material_admission import is_witness

SCALAR=records.for_profile(recipes.DIVERSE)
OBSERVATION_CHECK={'name':'crucis.multi_input.verification_observation_qualification','version':wire.VERSION}
RESTORE_CHECK={'name':'crucis.multi_input.recorded_material_qualification','version':wire.VERSION}
_ISSUED=weakref.WeakSet()
_KEY=object()


def _known(value):
    if value.get('state')!='known':raise ExecutionError('proof.required_evidence_unavailable')
    return value['value']


def _observation(proof,observation,intent,proof_pin):
    if observation['collection']!='closed' or _known(observation['entry'])['state']!='entered':
        raise ExecutionError('proof.release_entry_unestablished')
    settled=_known(observation['worker_settlement'])
    if settled['state']!='settled':raise ExecutionError('proof.release_unsettled')
    if observation['intent']!=proof['verification_intent']:raise ExecutionError('proof.proof_intent_mismatch')
    if intent['purpose']['kind']!='release_check' or intent['purpose']['material_spec']!=proof['material_spec']:
        raise ExecutionError('proof.release_context_mismatch')
    if intent['purpose']['check_key']!=proof['check_key']:raise ExecutionError('proof.release_check_mismatch')
    checks=[c for c in observation['checks'] if c['check_key']==proof['check_key']]
    if len(checks)!=1 or len(observation['checks'])!=1:raise ExecutionError('proof.release_check_set')
    c=checks[0]
    if c['state']!='result_recorded' or _known(c['result'])!=proof_pin or not c['commit_evidence']:
        raise ExecutionError('proof.release_result_unestablished')
    anchor=intent['anchor'];outer=intent['outer_window']
    work_end=min(int(anchor['tick_ns'])+int(intent['work_ns']),int(outer['anchor']['tick_ns'])+int(outer['active_ns']))
    total_end=min(int(anchor['tick_ns'])+int(intent['total_ns']),int(outer['anchor']['tick_ns'])+int(outer['total_ns']))
    for stamp,end in ((_known(c['work_finished']),work_end),(_known(c['durable_result']),work_end),(settled['at'],total_end)):
        if (stamp['domain'],stamp['epoch'])!=(anchor['domain'],anchor['epoch']) or not int(anchor['tick_ns'])<=int(stamp['tick_ns'])<end:
            raise ExecutionError('proof.release_timing_unqualified')
    if not core.all_verified(proof['facets']):raise ExecutionError('proof.material_not_qualified')


class EvidenceIndex:
    """Exact proof index populated by actual work or separately qualified capture.

    A bare assessment dictionary cannot populate this index. Read capabilities
    and qualified capture provenance remain supplied trusted-host obligations.
    """
    def __init__(self,read_factory):self.read_factory=read_factory;self._entries={}

    def add_actual(self,proof_pin,observation_pin,*,material,qualification):
        if not is_witness(material):raise ExecutionError('proof.actual_material_result_required')
        read=self.read_factory();resolve=wire.resolver(read)
        proof=wire.validate('MaterialAssessment',resolve.artifact(proof_pin,'MaterialAssessment'))
        if proof['material_spec']['content_digest']!=digest(material.spec_bytes) or canonical(proof['facets'])!=material.facets_bytes:
            raise ExecutionError('proof.actual_result_binding_mismatch')
        return self._add(proof_pin,observation_pin,qualification,read)

    def restore(self,proof_pin,observation_pin,*,qualification,accepted_implementation):
        """Recover captured qualified work; never invoke a verifier here."""
        from crucis_causal.execution.registry import _verify_implementation
        _verify_implementation(accepted_implementation)
        read=self.read_factory();resolve=wire.resolver(read)
        proof=wire.validate('MaterialAssessment',resolve.artifact(proof_pin,'MaterialAssessment'))
        if proof['source']['implementation']!=accepted_implementation.reference:
            raise ExecutionError('proof.recorded_implementation_mismatch')
        packages.positive(qualification,RESTORE_CHECK,[proof_pin['artifact'],observation_pin['artifact'],
            accepted_implementation.reference],read,frontier=proof['frontier'])
        return self._add(proof_pin,observation_pin,qualification,read,restored=True)

    def _add(self,proof_pin,observation_pin,qualification,read,restored=False):
        resolve=wire.resolver(read)
        p=wire.validate('MaterialAssessment',resolve.artifact(proof_pin,'MaterialAssessment'))
        h=wire.validate('VerificationObservation',resolve.artifact(observation_pin,'VerificationObservation'))
        i=wire.validate('VerificationIntent',resolve.artifact(p['verification_intent'],'VerificationIntent'))
        s=wire.validate('MaterialSpec',resolve.artifact(p['material_spec'],'MaterialSpec'))
        _observation(p,h,i,proof_pin)
        if (h['audience'],h['frontier'])!=(p['audience'],p['frontier']):raise ExecutionError('proof.release_context_mismatch')
        if not restored:
            packages.positive(qualification,OBSERVATION_CHECK,[proof_pin['artifact'],observation_pin['artifact'],
                p['verification_intent']['artifact']],read,frontier=h['frontier'])
        key=canonical(s['emission']['artifact'])
        entry={'proof':proof_pin,'observation':observation_pin,'spec':p['material_spec'],
            'qualification':qualification,'restored':restored,'data_sha256':s['data']['content_digest']['value'],
            'scope':s['scope'],'input_key':s['input_key']}
        if key in self._entries and self._entries[key]!=entry:raise ExecutionError('proof.competing_material_heads')
        self._entries[key]=deepcopy(entry)
        return deepcopy(entry)

    def qualify(self,emission):
        key=canonical(emission)
        if key not in self._entries:raise ExecutionError('proof.material_evidence_unavailable')
        e=self._entries[key];read=self.read_factory();resolve=wire.resolver(read)
        # Recheck captured identities/access, not arithmetic or another effect.
        p=resolve.artifact(e['proof'],'MaterialAssessment');h=resolve.artifact(e['observation'],'VerificationObservation')
        if p['material_spec']!=e['spec'] or p['verification_intent']!=h['intent']:
            raise ExecutionError('proof.material_evidence_changed')
        return e['data_sha256'],e['scope']

    def entry(self,emission):
        self.qualify(emission);return deepcopy(self._entries[canonical(emission)])


class PopulationDraft:
    __slots__=('payload_bytes','scope','__weakref__')
    def __init__(self,key,payload,scope):
        if key is not _KEY:raise ExecutionError('proof.installed_population_required')
        object.__setattr__(self,'payload_bytes',canonical(payload));object.__setattr__(self,'scope',scope);_ISSUED.add(self)
    def __setattr__(self,*args):raise AttributeError('immutable population evidence')
    @property
    def payload(self):return json.loads(self.payload_bytes)
    @property
    def ready(self):return self in _ISSUED and core.all_verified(self.payload['facets'])


def is_population(value):return isinstance(value,PopulationDraft) and value in _ISSUED


def assess_population(tranche_pin,account_pin,cohort,*,evidence,policy,header,procedure,read,orders=(),freeze_checks=()):
    if not isinstance(evidence,EvidenceIndex):raise ExecutionError('proof.installed_evidence_index_required')
    resolve=wire.resolver(read);t=wire.validate('TrancheSpec',resolve.artifact(tranche_pin,'TrancheSpec'))
    from pathlib import Path
    if resolve.blob(procedure)!=Path(__file__).read_bytes() or header['source']['implementation']!=procedure['artifact']:
        raise ExecutionError('proof.population_procedure_mismatch')
    a=SCALAR.loads('InputSupplyAccount',resolve.artifact(account_pin,'InputSupplyAccount'))
    basis=[tranche_pin['artifact'],account_pin['artifact']]
    names=('frame_coverage','occurrence_joins','source_allocation','ledger_closure','cohort_membership','material_coverage','study_policy')
    facets={n:core.facet('unresolved','required_evidence_unestablished',basis) for n in names}
    slots=t['slots'];actual=[r['case_slot'] for r in a['rows']];planned=[r['case_slot'] for r in slots]
    facets['frame_coverage']=core.facet('verified' if a['intended_frame']==t['frame'] and actual==planned else 'rejected','exact_intended_rows',basis)
    members=[]
    joins=True
    order_map={o['input_key']:o['binding'] for o in orders}
    for slot in slots:
        rows=[r for r in a['rows'] if r['case_slot']==slot['case_slot']]
        row=rows[0] if len(rows)==1 else None
        unknown=lambda:{'state':'unknown','reason':'not_established','basis':[]}
        member={'input_key':slot['input_key'],'case_slot':slot['case_slot'],
            'intent':unknown(),'emission':unknown(),'case_revision':unknown(),
            'material_proof':unknown(),'verification_observation':unknown(),'workflow_order':order_map.get(slot['input_key'],unknown())}
        if row and row['intent']['state']=='known':
            ir=row['intent']['value'];member['intent']={'state':'known','value':core.bound_artifact(ir,'RealizationIntent',read,wire.codec().formats),'basis':basis}
            intent=SCALAR.artifact(ir,'RealizationIntent',read)
            if intent['generation_spec']!=slot['generation_spec']['artifact']:joins=False
        if row and row['resolution']['kind']=='released':
            er=row['resolution']['emission'];em=SCALAR.artifact(er,'InputEmission',read)
            member['emission']={'state':'known','value':core.bound_artifact(er,'InputEmission',read,wire.codec().formats),'basis':basis}
            member['case_revision']={'state':'known','value':em['case_revision'],'basis':basis}
            try:
                e=evidence.entry(er)
                if e['input_key']!=slot['input_key']:raise ExecutionError('proof.material_occurrence_mismatch')
                material=wire.validate('MaterialSpec',resolve.artifact(e['spec'],'MaterialSpec'))
                if material['tranche']!=tranche_pin or material['intent']['artifact']!=row['intent'].get('value') or material['emission']['artifact']!=er:
                    joins=False;raise ExecutionError('proof.population_material_join_mismatch')
                member['material_proof']={'state':'known','value':e['proof'],'basis':basis}
                member['verification_observation']={'state':'known','value':e['observation'],'basis':basis}
            except ExecutionError:pass
        members.append(member)
    try:
        view=supply.inspect(account_pin['artifact'],read,qualify_emission=evidence.qualify,record_codec=SCALAR)
        facets['occurrence_joins']=core.facet('verified','actual_supply_joins',basis)
        if not joins:facets['occurrence_joins']=core.facet('rejected','planned_occurrence_join_mismatch',basis)
        facets['ledger_closure']=core.facet('verified' if view.closed else 'unresolved','original_ledger_closure',basis)
        if cohort['state']=='known':
            supply.verify_cohort(cohort['value']['artifact'],read,qualify_emission=evidence.qualify,scope=t['scope'],record_codec=SCALAR)
            facets['cohort_membership']=core.facet('verified','actual_cohort_joins',basis)
    except ExecutionError as exc:
        if 'mismatch' in exc.code or 'coverage' in exc.code:
            facets['occurrence_joins']=core.facet('rejected','supply_binding_rejected',basis)
    complete=(len(members)==6 and all(m['material_proof']['state']=='known' and m['verification_observation']['state']=='known' for m in members))
    facets['material_coverage']=core.facet('verified' if complete else 'unresolved','all_six_material_proofs',basis)
    try:
        policy.validate_sources(t,read)
        facets['source_allocation']=core.facet('verified','actual_source_allocation',basis)
        policy.validate_assignments(t,members,read,freeze_checks)
        facets['study_policy']=core.facet('verified' if complete else 'unresolved','fixed_release_conditional_allocation',basis)
    except ExecutionError as exc:
        target='study_policy' if 'assignment' in exc.code or 'order' in exc.code or 'freeze' in exc.code else 'source_allocation'
        facets[target]=core.facet('rejected' if 'mismatch' in exc.code or 'tail' in exc.code else 'unresolved','profile_requirement_unestablished',basis)
    payload={**deepcopy(header),'tranche':tranche_pin,'supply_account':account_pin,'cohort':cohort,
        'members':members,'facets':facets,'procedure':procedure,'frontier':a['frontier'],'audience':a['audience']}
    payload=wire.validate('PopulationAssessment',payload)
    return api.CallResult('completed',PopulationDraft(_KEY,payload,t['scope']))
