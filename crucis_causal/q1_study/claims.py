"""Study claim scopes and dependent correction accounting, on existing S5."""
from dataclasses import dataclass
from fractions import Fraction
import math
from crucis_causal.execution.model import ExecutionError
from crucis_causal.finding.rules import NumberEvidence,comparison
from crucis_causal.validation.direct_claim_route import evaluate as evaluate_direct

PRIMARY=('stock_benefit','delivery_benefit','stock_overreach_harm','delivery_overreach_harm')
SECONDARY=('matmcd_benefit','matmcd_overreach_harm')
LOG_160_UPPER=Fraction(5075173816,1000000000)


def uncertainty(*,n,lower,upper,assumptions_qualified,primary=True):
    """Existing declared Hoeffding family: ranges of paired outcomes in [-1,1]."""
    if (type(n)is not int or not 1<=n<=1000000 or
        any(isinstance(x,bool) or not isinstance(x,(int,Fraction)) for x in (lower,upper)) or
        not -1<=lower<=upper<=1):raise ExecutionError('study.uncertainty_scope')
    if assumptions_qualified is not True or primary is not True:
        return {'scope':'finite_cohort_descriptive','lower':lower,'upper':upper,'sampling_coverage':None}
    # ln(160) has an independently checked rational upper bound. Round the
    # square root upward by integer arithmetic, never inward via display floats.
    squared=2*LOG_160_UPPER/n;den=10**12
    scaled=-(-(squared.numerator*den*den)//squared.denominator)
    numerator=math.isqrt(scaled)
    if numerator*numerator<scaled:numerator+=1
    width=Fraction(numerator,den)
    return {'scope':'conditional_four_primary_simultaneous','lower':max(-1,lower-width),
            'upper':min(1,upper+width),'halfwidth':width,'sampling_coverage':'.95',
            'assumptions':'independent assigned units; bounded contrasts; declared fixed mechanism mixture'}


def decision(operator,threshold,lower,upper):
    """Exact S5 predicate only after external evidence/scope qualification."""
    return comparison(operator,Fraction(threshold),NumberEvidence('outer_bound',Fraction(lower),Fraction(upper)))


def affected(dependencies,changed):
    """Transitive invalidation and positive unchanged-dependency justification."""
    if not set(changed)<=set(dependencies):raise ExecutionError('study.unknown_changed_dependency')
    for key,deps in dependencies.items():
        if not set(deps)<=set(dependencies):raise ExecutionError('study.unresolved_dependency')
    from graphlib import TopologicalSorter,CycleError
    try:order=tuple(TopologicalSorter(dependencies).static_order())
    except CycleError as e:raise ExecutionError('study.dependency_cycle') from e
    invalid=set(changed)
    for key in order:
        if set(dependencies[key])&invalid:invalid.add(key)
    return {'reopen':tuple(sorted(invalid)),
            'unaffected':tuple((key,tuple(dependencies[key])) for key in sorted(set(dependencies)-invalid))}
