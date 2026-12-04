"""RC1 exact narrow-family reference; full-law theorems are not grid estimates.

The supported recipes are precisely the versioned source/fork/triangle models
reviewed for this profile. No equations, code or models are loaded from strings.
Qualification of external premise/domain/class evidence is a separate boundary.
"""
from dataclasses import dataclass
from fractions import Fraction as F

from crucis_causal.execution.model import ExecutionError, canonical
from crucis_causal.measurement.calculation import ArithmeticBudget
from crucis_causal.measurement.codec import Limits
from crucis_causal.measurement.controlled_reference import MathematicalReference
from . import records
from .recipes import LEGACY, DIVERSE, CHAIN, BRANCH, COLLIDER, family as registered_family

POLICY = {'name': 'crucis.controlled_real_reference', 'version': '0.1.0-proposal.2'}
def policy(record_codec=records):
    return {**POLICY,'version':getattr(record_codec,'profile',LEGACY)}


THEOREM = {'name': 'crucis.uniform_chain_5.disintegration', 'version': '1'}


def uniform_cdf(t):
    t = F(t)
    return F(0) if t <= -1 else F(1) if t >= 1 else (t+1)/2


def triangular_cdf(t):
    t = F(t)
    if t <= -2: return F(0)
    if t < 0: return (t+2)**2/8
    if t < 2: return 1-(2-t)**2/8
    return F(1)


@dataclass(frozen=True)
class LawProof:
    theorem: tuple
    coordinates: tuple
    interior_density_XMY: F
    interior_density_full: F
    support: str
    boundary_scope: str
    total_intervention_law: bool
    coordinate_shift: str = 'identity'
    jacobian: F = F(1)
    outer_kernel: str = 'independent Z and W'
    global_extension: str = 'empty fork interval uses midpoint; triangle width clipped at zero'
    interior_density_scope: str = 'joint_XMY'


def _role_map(model,record_codec=records):
    records=record_codec
    records.validate('RealModel', model)
    return {r['role']: r['variable'] for r in model['roles']}


def _registered(model,record_codec=records):
    return registered_family(model['family'],profile=getattr(record_codec,'profile',LEGACY))


def _family(model,record_codec=records):return _registered(model,record_codec)[1]


def edges(model,*,record_codec=records):
    mapping=_role_map(model,record_codec);item,kind=_registered(model,record_codec)
    if kind=='source':pairs=[(records.ROLES[a],records.ROLES[b]) for a,b in item.source_edges]
    elif kind=='fork':
        pairs=[('M','X'),('M','Y')]
        if item.name==BRANCH:pairs+=[('M','Z')]
        if item.name==COLLIDER:pairs+=[('Z','M'),('Z','X')]
    else:
        pairs=[('X','Y'),('X','M'),('Y','M')]
        if item.name==BRANCH:pairs+=[('M','Z')]
        if item.name==COLLIDER:pairs+=[('Z','Y'),('Z','M')]
    return frozenset((mapping[a],mapping[b]) for a,b in pairs)


def observational_law(source, witness, *, budget=None,record_codec=records):
    """Exact algebraic certificate for fixed disintegration recipes, a.e.

    The support equivalences follow interval intersection, not sampled density
    agreement. The factor of ell cancels only on its positive-length interior;
    zero-length boundaries have measure zero under the reviewed densities.
    """
    a, b = _role_map(source,record_codec), _role_map(witness,record_codec)
    from .records import coherent
    coherent(source,witness,record_codec=record_codec)
    item,source_kind=_registered(source,record_codec)
    other,witness_kind=_registered(witness,record_codec)
    if (source_kind != 'source' or item!=other or a != b or source['domain'] != witness['domain']
            or source['observation_policy'] != witness['observation_policy']):
        raise ExecutionError('crucis.real_witness_domain_or_policy')
    budget = budget or ArithmeticBudget(Limits())
    # Each factor is (constant coefficient, power of the positive interval
    # length ell). The two intersection constructions have exactly the source
    # support |x|<2, |m-x|<1, |y-m|<1 and the unchanged isolated Z/W supports.
    factors = {
        'source': ((F(1,4),0),(F(1,2),0),(F(1,2),0)),
        'fork': ((F(1,8),1),(F(1),-1),(F(1,2),0)),
        'triangle': ((F(1,4),0),(F(1,4),1),(F(1),-1)),
    }[witness_kind]
    coefficient, power = F(1), 0
    for c,p in factors:
        coefficient = budget.multiply(coefficient,c); power += p
    if coefficient != F(1,16) or power != 0:
        raise ExecutionError('crucis.real_disintegration_identity')
    full = budget.multiply(coefficient,F(1,4))
    support={
        CHAIN:'|x|<2; |m-x|<1; |y-m|<1; |z|<1; |w|<1',
        BRANCH:'|x|<2; |m-x|<1; |y-m|<1; |z-m|<1; |w|<1',
        COLLIDER:'|x|<2; |m-x-z|<1; |y-m|<1; |z|<1; |w|<1',
    }[item.name]
    return LawProof(tuple({'name':item.theorem,'version':'1'}.items()),tuple((r,a[r]) for r in records.ROLES),
        coefficient,full,support,'equal almost everywhere; globally defined off-support mechanisms',
        witness_kind in ('source','triangle'),
        'm_prime=m-z; y_prime=y-z' if item.name==COLLIDER else 'identity',F(1),
        'Z=M+U_Z; independent W' if item.name==BRANCH else 'independent Z and W',
        interior_density_scope='conditional_XMY_given_Z' if item.name==COLLIDER else 'joint_XMY')


def premise_kind(model, record,*,record_codec=records):
    records=record_codec
    records.validate('AnalyticRecord',record)
    mapping = _role_map(model,records)
    from .records import coherent
    coherent(model,record,record_codec=records)
    if record['domain'] != model['domain'] or record['cause'] != mapping['X']:
        raise ExecutionError('crucis.real_premise_domain_or_cause')
    if list(map(records.base.exact,record['cause_values'])) != [F(1,2),F(-1,2)] or records.base.exact(record['outcome_event']['threshold']) != 0:
        raise ExecutionError('crucis.real_premise_parameters_unqualified')
    scope = record['intervention']
    if record['outcome'] == mapping['M'] and scope['kind'] == 'all_other_endogenous_clamped':
        clamps = scope['clamps']
        if {r['variable'] for r in clamps} != {mapping[x] for x in ('Y','Z','W')} or any(records.base.exact(r['value']) != 0 for r in clamps):
            raise ExecutionError('crucis.real_partial_or_changed_clamp')
        return 'R_B'
    if record['outcome'] == mapping['Y'] and scope['kind'] == 'remaining_mechanisms_natural':
        return 'R_H'
    raise ExecutionError('crucis.real_premise_parameters_unqualified')


def three_uniform_cdf(t,*,budget=None):
    """Exact clipped-simplex inclusion/exclusion; three uniforms on [-1,1]."""
    budget=budget or ArithmeticBudget(Limits());total=F(0)
    for shift,coefficient in ((0,1),(2,-3),(4,3),(6,-1)):
        x=max(F(0),budget.subtract(budget.add(F(t),3),shift))
        cube=budget.multiply(budget.multiply(x,x),x)
        total=budget.add(total,budget.multiply(coefficient,cube))
    return budget.divide(total,48)


def probabilities(model, record, *, budget=None,record_codec=records):
    kind = premise_kind(model,record,record_codec=record_codec); item,family = _registered(model,record_codec)
    budget = budget or ArithmeticBudget(Limits())
    result=[]
    for x in (F(1,2),F(-1,2)):
        if family == 'fork': p=F(1,2)
        elif kind == 'R_H':
            cdf=three_uniform_cdf(-x,budget=budget) if item.name==COLLIDER else triangular_cdf(-x)
            p=budget.subtract(1,cdf)
        elif family == 'source': p=budget.subtract(1,uniform_cdf(-x))
        else:
            width=budget.subtract(1,budget.divide(abs(x),2))
            p=budget.divide(budget.add(1,budget.divide(x,budget.multiply(2,width))),2)
        result.append(p)
    return tuple(result)


def evaluate_models(source, witnesses, premises, questions, *, limits=Limits(),record_codec=records):
    """Return scoped truth/warrant, withholding every unproved judgment.

    A supplied witness must first qualify its full observational law, then all
    admitted intervention premises. Numerical input release/sampling law is not
    claimed by these ideal-model theorems.
    """
    records=record_codec
    _role_map(source,records)
    if _family(source,records) != 'source' or type(witnesses) not in (list,tuple) or len(witnesses)>8 or type(premises) not in (list,tuple) or len(premises)>4 or type(questions) not in (list,tuple) or not 1<=len(questions)<=64:
        raise ExecutionError('crucis.real_reference_scope')
    variables=set(_role_map(source,records).values())
    if any(type(q) not in (list,tuple) or len(q)!=3 or any(type(s) is not str or not s for s in q) for q in questions):
        raise ExecutionError('crucis.real_question_scope')
    if len({q[0] for q in questions}) != len(questions) or any(a==b or a not in variables or b not in variables for _,a,b in questions):
        raise ExecutionError('crucis.real_question_scope')
    budget=ArithmeticBudget(limits)
    for record in premises:
        actual=probabilities(source,record,budget=budget,record_codec=records)
        expected=tuple(map(records.base.exact,record['event_probabilities']))
        if actual != expected or budget.subtract(*actual) != records.base.exact(record['contrast']):
            raise ExecutionError('crucis.real_record_not_true_in_source')
    compatible=[source]; selected=[]
    for i,witness in enumerate(witnesses):
        observational_law(source,witness,budget=budget,record_codec=records)
        if all(probabilities(witness,r,budget=budget,record_codec=records)==tuple(map(records.base.exact,r['event_probabilities'])) for r in premises):
            compatible.append(witness);selected.append(i)
    edge_sets=[edges(m,record_codec=records) for m in compatible]
    truth=[];warrant=[];reasons=[]
    for key,cause,outcome in questions:
        truth.append((key,'yes' if (cause,outcome) in edge_sets[0] else 'no'))
        direct=any(r['cause']==cause and r['outcome']==outcome and premise_kind(source,r,record_codec=records)=='R_B' for r in premises)
        reverse=any(r['cause']==outcome and r['outcome']==cause for r in premises)
        answers={(cause,outcome) in e for e in edge_sets}
        if direct: value,reason='yes','nonzero_fully_controlled_response'
        elif reverse: value,reason='no','acyclic_reverse_of_nonzero_response'
        elif answers=={False,True}: value,reason='indeterminate','verified_compatible_models_disagree'
        else: value,reason='unresolved','no_exhaustive_identification_proof'
        if value in ('yes','no') and ((cause,outcome) in edge_sets[0])!=(value=='yes'):
            raise ExecutionError('crucis.real_source_contradicts_theorem')
        warrant.append((key,value));reasons.append((key,reason))
    return MathematicalReference(tuple(truth),tuple(warrant),tuple(reasons),tuple(selected),budget.operations)
