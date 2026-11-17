"""Fixed Q1 roster/order policy; no randomness, generation or native execution."""
from fractions import Fraction
from math import factorial
from copy import deepcopy

from crucis_causal.continuous import recipes,records,packages,multi_input_records as wire
from crucis_causal.execution.model import ExecutionError,canonical
from crucis_causal.execution import proof_records as core

SCHEDULE=('C0d1','C1d1','C2d1','C2d2','C1d2','C0d2')
FAMILIES=(recipes.CHAIN,recipes.BRANCH,recipes.COLLIDER,recipes.COLLIDER,recipes.BRANCH,recipes.CHAIN)
ARMS=('stock_B0','delivery_B0','stock_B1','delivery_B1','stock_H0','delivery_H0','stock_H1','delivery_H1')
ORDER_QUALIFICATION={'name':'crucis.multi_input.order_assignment_qualification','version':wire.VERSION}
FREEZE_QUALIFICATION={'name':'crucis.multi_input.assignment_freeze','version':wire.VERSION}
LIMIT=(2**256//factorial(8))*factorial(8)
SCALAR=records.for_profile(recipes.DIVERSE)


class OrderEvidenceIndex:
    """Qualify captured order words once; population joins do not read seeds."""
    def __init__(self,read_factory):self.read_factory=read_factory;self._qualified={}
    def verify(self,binding,case_slot):
        wire.codec().validate('OrderBinding',binding)
        read=self.read_factory();raw=wire.resolver(read).blob(binding['material'])
        rank,order=order_from_word(raw)
        if (binding['rank'].get('state')!='known' or binding['rank']['value']!=str(rank)
                or binding['arm_order'].get('state')!='known' or tuple(binding['arm_order']['value'])!=order):
            raise ExecutionError('proof.order_capture_mismatch')
        for q in binding['assessments']:
            packages.positive(q,ORDER_QUALIFICATION,[case_slot,binding['specification'],
                binding['material']['artifact'],binding['capture']],read)
        self._qualified[canonical((binding,case_slot))]=True
    def qualify(self,binding,case_slot):
        if canonical((binding,case_slot)) not in self._qualified:raise ExecutionError('proof.order_evidence_unavailable')


def order_from_word(raw):
    if type(raw) is not bytes or len(raw)!=32:raise ExecutionError('proof.order_word_size')
    n=int.from_bytes(raw,'big')
    if n>=LIMIT:raise ExecutionError('proof.order_tail')
    rank=n%factorial(8);remaining=list(ARMS);permutation=[];value=rank
    for size in range(8,0,-1):
        q,value=divmod(value,factorial(size-1));permutation.append(remaining.pop(q))
    return rank,tuple(permutation)


class Q1PopulationPolicy:
    """Installed Python policy. Wire declarations never retrieve this class."""
    def __init__(self,orders=None):
        if orders is not None and not isinstance(orders,OrderEvidenceIndex):raise ExecutionError('proof.installed_order_index_required')
        self.orders=orders
    def validate_sources(self,t,read):
        if len(t['slots'])!=6 or len(t['strata'])!=3:raise ExecutionError('proof.roster_count_mismatch')
        resolver=wire.resolver(read);models={}
        for s in t['strata']:
            model=SCALAR.loads('RealModel',resolver.artifact(s['source_model'],'RealModel'))
            if s['key'] in models or records.base.exact(s['weight'])!=Fraction(1,3):raise ExecutionError('proof.roster_weight_mismatch')
            models[s['key']]=model['family']
        if set(models.values())!={recipes.CHAIN,recipes.BRANCH,recipes.COLLIDER}:raise ExecutionError('proof.roster_source_mismatch')
        for slot,family,draw in zip(t['slots'],FAMILIES,(1,1,1,2,2,2)):
            if slot['stratum_key'] not in models:raise ExecutionError('proof.roster_stratum_mismatch')
            g=SCALAR.loads('GenerationSpec',resolver.artifact(slot['generation_spec'],'GenerationSpec'))
            stratum=next(s for s in t['strata'] if s['key']==slot['stratum_key'])
            if (models[slot['stratum_key']]!=family or int(slot['draw_ordinal'])!=draw
                    or records.base.exact(slot['within_stratum_weight'])!=Fraction(1,2)
                    or g['source_model']!=stratum['source_model']['artifact']):
                raise ExecutionError('proof.roster_source_or_draw_mismatch')

    def validate_assignments(self,t,members,read,freeze_checks):
        subjects=[t['frame'],*[m['case_slot'] for m in members]]
        captures=[]
        for member in members:
            if member['workflow_order']['state']!='known':raise ExecutionError('proof.order_unavailable')
            order=member['workflow_order']['value']
            wire.codec().validate('OrderBinding',order)
            if self.orders is None:raise ExecutionError('proof.order_evidence_unavailable')
            self.orders.qualify(order,member['case_slot'])
            if order['specification']!=t['workflow_order_assignment']:raise ExecutionError('proof.order_spec_mismatch')
            if order['rank']['state']!='known' or order['arm_order']['state']!='known':raise ExecutionError('proof.order_unavailable')
            rank=int(order['rank']['value']);arm_order=order['arm_order']['value']
            if not 0<=rank<factorial(8) or len(set(arm_order))!=8 or set(arm_order)!=set(ARMS):raise ExecutionError('proof.order_mismatch')
            # The exact raw-word calculation is qualified separately, at capture.
            expected=order_from_word(rank.to_bytes(32,'big'))[1]
            if tuple(arm_order)!=expected:raise ExecutionError('proof.order_rank_mismatch')
            for q in order['assessments']:
                packages.positive(q,ORDER_QUALIFICATION,[member['case_slot'],order['specification'],
                    order['material']['artifact'],order['capture']],read)
            captures.append(order['capture'])
            subjects.extend((order['capture'],order['material']['artifact']))
            if member['intent']['state']!='known':raise ExecutionError('proof.assignment_intent_unavailable')
            intent=SCALAR.loads('RealizationIntent',wire.resolver(read).artifact(member['intent']['value'],'RealizationIntent'))
            seed=SCALAR.artifact(intent['seed_binding'],'SeedBinding',read)
            if seed['assignment_rule']!=t['generation_assignment']:raise ExecutionError('proof.assignment_rule_mismatch')
            subjects.append(intent['seed_binding'])
        if len(set(map(canonical,captures)))!=6:raise ExecutionError('proof.order_capture_mismatch')
        if not freeze_checks:raise ExecutionError('proof.assignment_freeze_unavailable')
        for q in freeze_checks:packages.positive(q,FREEZE_QUALIFICATION,subjects,read)
