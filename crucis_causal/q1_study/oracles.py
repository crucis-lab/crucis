"""Independent finite/exact ideal-model witnesses, not sampled-data estimators.

These derivations deliberately do not import the source or measurement kernels.
"""
from fractions import Fraction as F
from itertools import combinations
import math
from crucis_causal.execution.model import ExecutionError


def covariance(loadings, variances):
    if not 1<=len(loadings)<=8 or not 1<=len(variances)<=8 or any(len(x)!=len(variances) for x in loadings):
        raise ExecutionError('study.oracle_dimensions')
    if any(F(v)<0 for v in variances):raise ExecutionError('study.oracle_variance')
    return tuple(tuple(sum(F(a)*F(b)*F(v) for a,b,v in zip(x,y,variances))
                       for y in loadings) for x in loadings)


def conditional(cov, a, b, given=()):
    """Exact Schur complement, bounded small-reference matrices only."""
    n=len(cov)
    if (not 1<=n<=8 or any(len(row)!=n for row in cov) or
        any(type(i)is not int or not 0<=i<n for i in (a,b,*given)) or
        len(set(given))!=len(given) or a==b or {a,b}&set(given)):
        raise ExecutionError('study.oracle_scope')
    if not given:return F(cov[a][b])
    q=len(given);matrix=[[F(cov[i][j]) for j in given]+[F(cov[i][b])] for i in given]
    for k in range(q):
        pivot=next((i for i in range(k,q) if matrix[i][k]),None)
        if pivot is None:raise ExecutionError('study.oracle_singular')
        matrix[k],matrix[pivot]=matrix[pivot],matrix[k];d=matrix[k][k]
        matrix[k]=[x/d for x in matrix[k]]
        for i in range(q):
            if i!=k:
                d=matrix[i][k];matrix[i]=[x-d*y for x,y in zip(matrix[i],matrix[k])]
    return F(cov[a][b])-sum(F(cov[a][j])*matrix[k][-1] for k,j in enumerate(given))


def latent_witnesses():
    target=((F(1),F(0),F(1),F(0)),(F(0),F(1),F(0),F(1)),
            (F(1),F(0),F(3),F(1)),(F(0),F(1),F(1),F(3)))
    cancellation=covariance([[1,0,0,0],[0,1,0,0],[1,0,1,0],[0,1,F(1,2),1]],[1,1,2,F(3,2)])
    faithful=covariance([[1,1,0,0,0,0],[0,0,1,0,0,0],[F(4,3),0,0,1,1,0],[0,0,1,1,0,1]],
                        [F(3,4),F(1,4),1,1,F(2,3),1])
    if target!=cancellation or target!=faithful:raise ExecutionError('study.oracle_identity')
    return {'order':('W','Z','A','B'),'covariance':target,
        'cancellation_class':'linear_gaussian_allow_unfaithful',
        'cancellation_A_B_effects':(F(0),F(1,2)), 'faithful_W_A_effects':(F(1),F(0)),
        'conditional_WZ_given_AB':conditional(target,0,1,(2,3))}


def measurement_witnesses():
    chain=tuple(tuple(F(min(i,j)+1) for j in range(5)) for i in range(5))
    proxy=tuple(tuple(x+(1 if i==j==2 else 0) for j,x in enumerate(row)) for i,row in enumerate(chain))
    other=covariance([[1,0,0,0,0],[1,1,0,0,0],[1,1,1,0,0],[1,1,F(1,2),1,0],[1,1,F(1,2),1,1]],
                     [1,1,2,F(3,2),1])
    if other!=proxy:raise ExecutionError('study.oracle_identity')
    return {'chain':chain,'proxy':proxy,'proxy_direct_effects':(F(0),F(1,2)),
            'original_conditional':conditional(chain,1,3,(2,)),
            'proxy_conditional':conditional(proxy,1,3,(2,)),
            'coarsened_conditional':'2*(1-2/pi)',
            'known_error_covariance_rescue':tuple(tuple(x-(1 if i==j==2 else 0) for j,x in enumerate(row)) for i,row in enumerate(proxy))}


def completion(observed_mass, missing_mass, missing_distribution):
    """Finite completion control: preserves observed mass, no Gaussian claim."""
    obs=tuple(map(F,observed_mass));q=tuple(map(F,missing_distribution));m=F(missing_mass)
    if len(obs)!=len(q) or any(x<0 for x in (*obs,*q,m)) or sum(q)!=1 or sum(obs)+m!=1:
        raise ExecutionError('study.completion_probability')
    full=tuple(a+m*b for a,b in zip(obs,q))
    propensity=tuple(a/b if b else None for a,b in zip(obs,full))
    return full,propensity


def known_law_recovery(mass, observation, outcome):
    p=tuple(map(F,mass));pi=tuple(map(F,observation));h=tuple(map(F,outcome))
    if len(p)!=len(pi) or len(pi)!=len(h) or sum(p)!=1 or any(x<0 for x in p) or any(not 0<x<=1 for x in pi):
        raise ExecutionError('study.recovery_probability')
    # Expectation over the observation indicator is explicit, not filled missing data.
    weighted=sum(a*b*c/b for a,b,c in zip(p,pi,h));truth=sum(a*c for a,c in zip(p,h))
    return weighted,truth


def exponential_bounds(x,terms=100):
    """Exact positive Taylor sum and geometric remainder, for small witnesses."""
    x=F(x)
    if not 0<=x<=10 or type(terms)is not int or not 20<=terms<=100:raise ExecutionError('study.exponential_scope')
    term=total=F(1)
    for k in range(1,terms+1):term=term*x/k;total+=term
    following=term*x/(terms+1)
    return total,total+following/(1-x/F(terms+2))


def functional_parent_support(graph,nodes,mechanism):
    """Exact ideal-function relevance of captured finite linear/RFF parameters.

    This does not evaluate the producer, sampled data or an audited discovery.
    Rational phases allow Hermite–Lindemann to rule out cancellation between
    distinct phases after equal/opposite frequency atoms have been combined.
    Noise-law, observation and causal-class assumptions remain separate.
    """
    p=len(graph)
    if not 1<=p<=50 or len(nodes)!=p or any(len(row)!=p for row in graph) or mechanism not in ('linear','rff'):
        raise ExecutionError('study.function_reference_shape')
    if any(x not in (0,1) for row in graph for x in row) or any(graph[j][j] for j in range(p)):
        raise ExecutionError('study.function_reference_graph')
    def rational(x):
        if type(x) not in (int,float) or not math.isfinite(x):raise ExecutionError('study.function_parameter_number')
        return F(x)
    actual=set();declared={(i,j) for i in range(p) for j in range(p) if graph[i][j]}
    for j,node in enumerate(nodes):
        parents=[i for i in range(p) if graph[i][j]]
        if mechanism=='linear':
            if len(node['theta'])!=p:raise ExecutionError('study.function_parameter_shape')
            theta=tuple(map(rational,node['theta']))
            actual.update((i,j) for i in parents if theta[i])
            continue
        count=node['n_rff']
        if type(count)is not int or not 1<=count<=4096 or len(node['omega'])!=len(parents) or len(node['b'])!=count or len(node['w'])!=count or any(len(row)!=count for row in node['omega']):
            raise ExecutionError('study.function_parameter_shape')
        scale=rational(node['c']);groups={}
        for k in range(count):
            frequency=tuple(rational(row[k]) for row in node['omega']);phase=rational(node['b'][k]);weight=rational(node['w'][k])
            nonzero=next((x for x in frequency if x),None)
            if nonzero is None:continue
            if nonzero<0:frequency=tuple(-x for x in frequency);phase=-phase
            key=(frequency,phase);groups[key]=groups.get(key,F(0))+weight
        if scale:
            actual.update((i,j) for position,i in enumerate(parents)
                          if any(weight and frequency[position] for (frequency,_),weight in groups.items()))
    return {'declared_edges':tuple(sorted(declared)),'active_edges':tuple(sorted(actual)),
        'inactive_declared_edges':tuple(sorted(declared-actual)),
        'scope':'ideal functions of exact captured binary64 parameters; not finite PRNG law or observational identification',
        'theorem':'https://isa-afp.org/entries/Hermite_Lindemann.html'}
