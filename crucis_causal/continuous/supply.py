"""RC4 closed intended-frame accounting; immutable membership is not truth."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction

from crucis_causal.execution.model import ExecutionError,canonical,qualified
from . import records,packages

FRAME={'name':'crucis.continuous.fixed_input_frame','version':'0.1.0-proposal.1'}
CLOSURE={'name':'crucis.continuous.input_ledger_closure','version':'0.1.0-proposal.2'}
FREEZE={'name':'crucis.continuous.closed_cohort_freeze','version':'0.1.0-proposal.2'}
HELD={'name':'crucis.continuous.slot_held','version':'0.1.0-proposal.2'}


def reported_validator_dispute(basis,read,*,record_codec=records):
    """First qualified dispute family: contradictory reports for one certificate.

    This establishes a reported conflict, not which validator is correct.
    Arbitrary pairs of artifacts and unknown-only reports cannot manufacture it.
    Other dispute mechanisms remain representable but unqualified here.
    """
    records=record_codec
    receipts=[records.artifact(ref,'ValidationReceipt',read) for ref in basis]
    if len({canonical(v['certificate']) for v in receipts})!=1:
        raise ExecutionError('crucis.real_dispute_target_mismatch')
    if len({canonical((v['frontier'],v['audience'])) for v in receipts})!=1:
        raise ExecutionError('crucis.real_dispute_cutoff_or_audience_mismatch')
    from .validation import FACETS
    if not any({v[f]['verdict'] for v in receipts}>={'verified','rejected'} for f in FACETS):
        raise ExecutionError('crucis.real_reported_dispute_unestablished')


@dataclass(frozen=True)
class SupplyView:
    account: dict
    counts: tuple
    released: tuple
    held: tuple
    closed: bool

    @property
    def supply(self):
        return (Fraction(len(self.released),sum(v for _,v in self.counts))
            if self.closed and all(k in ('released','held') for k,_ in self.counts) else None)


def inspect(account_ref,read,*,qualify_emission,record_codec=records):
    records=record_codec
    a=records.artifact(account_ref,'InputSupplyAccount',read)
    frame,pid=packages.record(a['intended_frame'],read);p=frame['payload']
    if frame['record_type']!='s2.selection_rule' or p['rule']!=FRAME:
        raise ExecutionError('crucis.real_intended_frame_policy')
    slots=[qualified(r,pid) for r in p['inputs']]
    if len(set(map(canonical,slots)))!=len(slots) or any(r['target_type']!='s2.case_slot' for r in slots):
        raise ExecutionError('crucis.real_intended_frame_slots')
    if [r['case_slot'] for r in a['rows']]!=slots:raise ExecutionError('crucis.real_supply_frame_coverage')
    if a['cohort_binding']['state']=='known':
        binding=records.artifact(a['cohort_binding']['value'],'CohortBinding',read)
        if binding['intended_frame']!=a['intended_frame']:
            raise ExecutionError('crucis.real_supply_cohort_frame')
        pending=[(r,False) for r in a['predecessors']];seen=set();active={canonical(account_ref)};found=False
        while pending:
            ref,finished=pending.pop();key=canonical(ref)
            if finished:
                active.remove(key);seen.add(key);continue
            if key in seen:continue
            if key in active:raise ExecutionError('crucis.real_supply_history_cycle')
            if len(seen)+len(active)>=4096:raise ExecutionError('crucis.real_supply_history_limit')
            active.add(key);pending.append((ref,True))
            previous=records.artifact(ref,'InputSupplyAccount',read)
            if previous['intended_frame']!=a['intended_frame']:raise ExecutionError('crucis.real_supply_history_frame')
            if ref==binding['selection_basis']:found=True
            pending.extend((r,False) for r in previous['predecessors'])
        if not found:raise ExecutionError('crucis.real_supply_cohort_antecedent_missing')
    released=[];held=[];counts=Counter();closure_subjects=[a['intended_frame'],a['frontier'],a['audience'],*slots]
    for row in a['rows']:
        state=row['resolution'];kind=state['kind'];counts[kind]+=1
        observed_heads=[]
        for head in row['observation_heads']:
            observation=records.artifact(head,'GenerationObservation',read)
            if row['intent']['state']!='known' or observation['intent']!=row['intent']['value']:
                raise ExecutionError('crucis.real_supply_observation_intent')
            closure_subjects.append(head)
            observed_heads.append(observation)
        if row['intent']['state']=='known':
            intent=records.artifact(row['intent']['value'],'RealizationIntent',read)
            if intent['case_slot']!=row['case_slot'] or intent['intended_frame']!=a['intended_frame']:
                raise ExecutionError('crucis.real_supply_intent_slot')
            closure_subjects.append(row['intent']['value'])
        if kind=='released':
            emission=records.artifact(state['emission'],'InputEmission',read)
            if row['intent']['state']!='known' or emission['intent']!=row['intent']['value']:
                raise ExecutionError('crucis.real_supply_emission_intent')
            qualify_emission(state['emission'])
            released.append((row['case_slot'],emission['case_revision'],state['emission']))
            closure_subjects.append(state['emission'])
        elif kind=='held':
            if any(o['result']['kind']!='held' for o in observed_heads):
                raise ExecutionError('crucis.real_hold_has_open_or_competing_history')
            subjects=[row['case_slot'],*row['observation_heads']]
            if row['intent']['state']=='known':subjects.append(row['intent']['value'])
            for ref in state['basis']:
                packages.positive(ref,HELD,subjects,read,frontier=a['frontier'])
            held.append(row['case_slot'])
        elif kind=='disputed':reported_validator_dispute(state['basis'],read,record_codec=records)
    closed=False
    if a['ledger_closure']['state']=='known':
        packages.positive(a['ledger_closure']['value'],CLOSURE,closure_subjects,read,frontier=a['frontier'])
        closed=True
    return SupplyView(a,tuple(sorted(counts.items())),tuple(released),tuple(held),closed)


def verify_cohort(binding_ref,read,*,qualify_emission,benchmark_policy=None,scope=None,record_codec=records):
    records=record_codec
    b=records.artifact(binding_ref,'CohortBinding',read)
    selected_scope=b['claim_scope'] if scope is None else scope
    if selected_scope not in ('test_fixture',b['claim_scope']):
        raise ExecutionError('crucis.real_cohort_qualification_scope')
    def scoped_qualification(ref):
        emission=records.artifact(ref,'InputEmission',read)
        result=qualify_emission(ref)
        if result!=(emission['data']['sha256'],selected_scope):
            raise ExecutionError('crucis.real_cohort_emission_scope')
        return result
    a=inspect(b['selection_basis'],read,qualify_emission=scoped_qualification,record_codec=records)
    if not a.closed or any(kind not in ('released','held') for kind,_ in a.counts):
        raise ExecutionError('crucis.real_supply_freeze_unresolved')
    if b['intended_frame']!=a.account['intended_frame'] or b['frontier']!=a.account['frontier']:
        raise ExecutionError('crucis.real_cohort_selection_binding')
    collection,pid=packages.record(b['collection'],read);p=collection['payload']
    if (collection['record_type']!='s2.collection_release' or p['membership']['extent']!='complete_for_scope'
            or p['membership']['gaps'] or p['selection']['state']!='known'
            or qualified(p['selection']['value'],pid)!=b['release_selection']):
        raise ExecutionError('crucis.real_collection_coverage')
    actual=[]
    resolver=records.base.resolver_for(read)
    for ref in p['membership']['members']:
        member,mpid=resolver.record(ref,pid);m=member['payload']
        if (member['record_type']!='s2.membership' or qualified(m['collection'],mpid)!=b['collection']
                or m['selection_slot']['state']!='known'):
            raise ExecutionError('crucis.real_collection_member_binding')
        actual.append((qualified(m['selection_slot']['value'],mpid),qualified(m['case'],mpid)))
    if actual!=[(slot,case) for slot,case,_ in a.released]:
        raise ExecutionError('crucis.real_collection_membership_mismatch')
    selection,spid=packages.record(b['release_selection'],read)
    if (selection['record_type']!='s2.selection_rule'
            or [qualified(r,spid) for r in selection['payload']['inputs']]!=[b['selection_basis']]):
        raise ExecutionError('crucis.real_collection_selection_basis')
    for ref in b['freeze_checks']:
        packages.positive(ref,FREEZE,[b['selection_basis'],b['collection'],b['release_selection'],b['target_requirement'],b['analysis_population']],read)
    if b['claim_scope']=='released_benchmark':
        if benchmark_policy is None or benchmark_policy(b,read) is not True:
            raise ExecutionError('crucis.real_benchmark_population_policy_unqualified')
    return a


def coverage(frozen_released,assessable):
    if type(frozen_released) is not int or type(assessable) is not int or not 0<=assessable<=frozen_released or frozen_released==0:
        raise ExecutionError('crucis.real_comparison_coverage')
    return Fraction(assessable,frozen_released)
