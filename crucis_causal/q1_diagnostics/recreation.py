"""Explicit proposed six-family recreation, never an exact Heuresis release.

Streams are supplied by their owner. This module allocates no seeds, reads no
store, grants no admission, and performs no publication or Native/model run.
"""
import numpy as np
from . import sources
from .contracts import require
from crucis_causal.execution.model import canonical, digest

PROFILE = 'crucis.six_mechanism_recreation/1.0.0-proposed'
MENU = {'lg':('linear',), 'anm':('mlp',), 'hetero':('hetero_mlp',),
        'mixed':('linear','mlp','hetero_mlp'),
        'wild':('linear','mlp','hetero_mlp','absolute','quadratic','fourier','linear_t3'),
        'gauntlet':('piecewise','sigmoid','hetero_sigmoid','quadratic','absolute','fourier')}


def specification():
    return {'profile':PROFILE,'status':'implemented_candidate_not_scientifically_adopted',
        'graph':'ER over a uniform causal order; each possible forward edge has probability 2/(d-1)',
        'within_family_mixture':'uniform over the listed node menu, independently by nonroot node',
        'node_menu':MENU,'linear_weights':'independent signs times Uniform[0.5,2]',
        'scalar_weights':'unit-normalized standard Normal vector',
        'MLP':'10 tanh units; input Normal SD 1/sqrt(parent count), bias Uniform[-1,1], output Normal SD 1/sqrt(10)',
        'piecewise':'knot Uniform[-1,1], independent signed slopes Uniform[0.5,2]',
        'sigmoid_rate':'Uniform[0.5,2]',
        'fourier':'10 cosines, frequencies Uniform[0.5,2], phases Uniform[-pi,pi], Normal amplitudes SD 1/sqrt(10)',
        'base_noise_scale':'Uniform[0.5,2] for linear nodes; Uniform[0.5,1.5] otherwise',
        'hetero_scale':'softplus of a separately drawn mean-type function plus 0.2',
        'noise':'independent supplied-generator Normal or Student t3 divided by sqrt(3)',
        'roots':'zero mean, Normal noise with declared positive scale',
        'observation':'raw binary64 retained; optional per-column sample standardization and independent column permutation',
        'uncovered':'exact first-party law; ideal PRNG law; general causal activity proof; latent/cyclic/time-series sources',
        'dispatch_authorized':False}


def _function(kind, n, rng):
    if kind == 'mlp':
        return {'kind':'mlp','parameters':{'weights':rng.normal(0,1/np.sqrt(n),size=(10,n)).tolist(),
            'biases':rng.uniform(-1,1,size=10).tolist(),'output':rng.normal(0,1/np.sqrt(10),size=10).tolist(),'offset':0.}}
    if kind == 'linear': weights = (rng.choice([-1.,1.],size=n)*rng.uniform(.5,2,size=n)).tolist()
    else:
        w=rng.normal(size=n); norm=float(np.linalg.norm(w));require(norm > 0,'zero_scalar_weight_draw')
        weights=(w/norm).tolist()
    p={'weights':weights,'offset':0.}
    if kind == 'piecewise':
        p.update(knot=float(rng.uniform(-1,1)),left=float(rng.choice([-1,1])*rng.uniform(.5,2)),right=float(rng.choice([-1,1])*rng.uniform(.5,2)))
    if kind == 'sigmoid':p['rate']=float(rng.uniform(.5,2))
    if kind == 'fourier':
        p.update(frequencies=rng.uniform(.5,2,size=10).tolist(),phases=rng.uniform(-np.pi,np.pi,size=10).tolist(),
                 amplitudes=rng.normal(0,1/np.sqrt(10),size=10).tolist())
    return {'kind':kind,'parameters':p}


def model(family, stream, *, purpose, variables=10):
    require(family in sources.FAMILIES and isinstance(stream,np.random.Generator)
            and type(variables) is int and 3 <= variables <= 20,'recreation_profile')
    require(purpose in ('controlled_fixture','diagnostic_addendum') and
            (purpose == 'controlled_fixture' or variables == 10),'recreation_purpose')
    names=['X%d'%i for i in range(variables)];order=[names[i] for i in stream.permutation(variables)]
    nodes=[]
    for i,name in enumerate(order):
        parents=[p for p in order[:i] if stream.random() < 2/(variables-1)]
        kind=str(stream.choice(MENU[family])) if parents else 'linear'
        mean_kind='mlp' if kind == 'hetero_mlp' else 'sigmoid' if kind == 'hetero_sigmoid' else 'linear' if kind == 'linear_t3' else kind
        mean=_function(mean_kind,len(parents),stream) if parents else {'kind':'linear','parameters':{'weights':[],'offset':0.}}
        hi=2 if mean_kind == 'linear' else 1.5
        scale={'kind':'constant','parameters':{'value':float(stream.uniform(.5,hi))}}
        if kind in ('hetero_mlp','hetero_sigmoid'):
            scale={'kind':'softplus','parameters':_function('mlp' if kind == 'hetero_mlp' else 'linear',len(parents),stream)}
        nodes.append({'variable':name,'parents':parents,'mean':mean,'scale':scale,
                      'noise':'student_t3_unit_variance' if kind == 'linear_t3' else 'gaussian'})
    return sources.validate({'format':{'name':'crucis.qda.source','version':'1.0.0'},'family':family,'domain':names,
        'order':order,'nodes':nodes,'numerical_policy':'conventional_binary64',
        'provenance':'controlled_fixture' if purpose == 'controlled_fixture' else 'explicit_recreation'})


def realize(spec, stream, *, purpose, rows=600, standardize=True, permute=True):
    spec=sources.validate(spec)
    require(isinstance(stream,np.random.Generator) and type(rows) is int and 3 <= rows <= 600
            and type(standardize) is bool and type(permute) is bool,'recreation_realization')
    require(purpose in ('controlled_fixture','diagnostic_addendum') and
            (spec['provenance'] == 'controlled_fixture' and rows <= 24 if purpose == 'controlled_fixture'
             else spec['provenance'] == 'explicit_recreation' and rows == 600 and len(spec['domain']) == 10), 'recreation_purpose')
    noise=np.empty((rows,len(spec['domain'])),dtype=float)
    for node in spec['nodes']:
        j=spec['domain'].index(node['variable'])
        noise[:,j]=stream.normal(size=rows) if node['noise'] == 'gaussian' else stream.standard_t(3,size=rows)/np.sqrt(3)
    raw=sources.evaluate(spec,noise)
    order=[spec['domain'][i] for i in stream.permutation(len(spec['domain']))] if permute else spec['domain'].copy()
    csv,mapping=sources.observe(raw,spec['domain'],order,standardize=standardize)
    return {'raw_values':raw,'noise':noise,'candidate_csv':csv,'mapping':mapping,
            'source_digest':digest(canonical(spec)),'profile':PROFILE,'purpose':purpose,'numpy':np.__version__,
            'bit_generator':type(stream.bit_generator).__name__, 'seed_assignment_inferred':False,
            'scientific_admission_established':False,'ideal_distribution_certificate':False}
