"""QDA-02 explicit equation interpreter; no study RNG or source-distribution claim."""
from copy import deepcopy
import csv
import io
import math
import numpy as np

from crucis_causal.execution.model import canonical, digest
from .contracts import domain, fields, require

FAMILIES = ('lg', 'anm', 'hetero', 'wild', 'mixed', 'gauntlet')
KINDS = ('linear', 'mlp', 'piecewise', 'sigmoid', 'quadratic', 'absolute', 'fourier')


def number(x):
    try: finite = type(x) in (int,float) and math.isfinite(x)
    except OverflowError: finite = False
    require(finite, 'source_number')
    return x


def vector(value, n):
    require(type(value) is list and len(value) == n, 'source_vector')
    for x in value: number(x)


def function(value, parents):
    fields(value, ('kind', 'parameters'))
    require(value['kind'] in KINDS, 'mechanism_kind')
    p = value['parameters']; n = len(parents)
    if value['kind'] == 'mlp':
        fields(p, ('weights', 'biases', 'output', 'offset'))
        require(type(p['weights']) is list and 1 <= len(p['weights']) <= 32, 'hidden_units')
        h = len(p['weights'])
        for row in p['weights']: vector(row, n)
        vector(p['biases'], h); vector(p['output'], h); number(p['offset'])
    else:
        extra = {'linear': (), 'piecewise': ('knot','left','right'), 'sigmoid': ('rate',),
                 'quadratic': (), 'absolute': (), 'fourier': ('frequencies','phases','amplitudes')}[value['kind']]
        fields(p, ('weights','offset', *extra)); vector(p['weights'], n); number(p['offset'])
        for name in extra:
            if value['kind'] != 'fourier': number(p[name])
        if value['kind'] == 'fourier':
            require(type(p['frequencies']) is list and 1 <= len(p['frequencies']) <= 32, 'fourier_terms')
            k = len(p['frequencies'])
            for name in extra: vector(p[name], k)
    return value


def validate(spec):
    fields(spec, ('format','family','domain','order','nodes','numerical_policy','provenance'))
    require(spec['format'] == {'name':'crucis.qda.source','version':'1.0.0'}, 'source_version')
    require(len(canonical(spec)) <= 131072 and spec['family'] in FAMILIES, 'source_profile')
    domain(spec['domain'])
    require(type(spec['order']) is list and len(spec['order']) == len(spec['domain'])
            and set(spec['order']) == set(spec['domain']), 'source_order')
    require(spec['numerical_policy'] == 'conventional_binary64', 'numerical_policy')
    require(spec['provenance'] in ('explicit_recreation','controlled_fixture','qualified_external'), 'source_provenance')
    require(type(spec['nodes']) is list and len(spec['nodes']) == len(spec['domain']), 'source_nodes')
    seen = set()
    for name, node in zip(spec['order'], spec['nodes']):
        fields(node, ('variable','parents','mean','scale','noise'))
        require(node['variable'] == name and type(node['parents']) is list
                and len(set(node['parents'])) == len(node['parents']) and set(node['parents']) <= seen, 'source_parent_order')
        function(node['mean'], node['parents'])
        fields(node['scale'], ('kind','parameters'))
        if node['scale']['kind'] == 'constant':
            fields(node['scale']['parameters'], ('value',))
            require(number(node['scale']['parameters']['value']) > 0, 'noise_scale')
        elif node['scale']['kind'] == 'softplus':
            function(node['scale']['parameters'], node['parents'])
        else: require(False, 'scale_kind')
        require(node['noise'] in ('gaussian','student_t3_unit_variance'), 'noise_declaration')
        mean,scale_kind = node['mean']['kind'],node['scale']['kind']
        if not node['parents']:
            require(mean == 'linear' and scale_kind == 'constant' and node['noise'] == 'gaussian', 'root_profile')
        else:
            allowed = {'lg':('linear',), 'anm':('mlp',), 'hetero':('mlp',),
                'mixed':('linear','mlp'), 'wild':('linear','mlp','quadratic','absolute','fourier'),
                'gauntlet':('piecewise','sigmoid','quadratic','absolute','fourier')}[spec['family']]
            require(mean in allowed, 'family_mechanism_mismatch')
            if spec['family'] in ('lg','anm'): require(scale_kind == 'constant', 'family_scale_mismatch')
            if spec['family'] == 'hetero': require(scale_kind == 'softplus', 'family_scale_mismatch')
            if scale_kind == 'softplus':
                require(mean == 'mlp' if spec['family'] != 'gauntlet' else mean == 'sigmoid', 'family_scale_mismatch')
            if node['noise'] != 'gaussian':
                require(spec['family'] == 'wild' and mean == 'linear' and scale_kind == 'constant', 'family_noise_mismatch')
        seen.add(name)
    return deepcopy(spec)


def _function(value, parents):
    p = value['parameters']; kind = value['kind']
    if kind == 'mlp':
        return np.tanh(parents @ np.array(p['weights']).T + np.array(p['biases'])) @ np.array(p['output']) + p['offset']
    z = parents @ np.array(p['weights'], dtype=float)
    if kind == 'linear': result = z
    elif kind == 'quadratic': result = z*z
    elif kind == 'absolute': result = np.abs(z)
    elif kind == 'sigmoid': result = np.tanh(p['rate'] * z)
    elif kind == 'piecewise':
        shifted = z - p['knot']; result = np.where(shifted < 0, p['left']*shifted, p['right']*shifted)
    else:
        result = np.cos(z[:,None] * np.array(p['frequencies']) + np.array(p['phases'])) @ np.array(p['amplitudes'])
    return result + p['offset']


def evaluate(spec, noise):
    """Evaluate explicit supplied innovations; their declared law is NOT verified."""
    spec = validate(spec)
    require(isinstance(noise, np.ndarray) and noise.ndim == 2 and noise.dtype.kind in 'fiu'
            and 1 <= noise.shape[0] <= 600 and noise.shape[1] == len(spec['domain']), 'source_noise_shape')
    z = noise.astype(float, copy=True)
    require(np.isfinite(z).all(), 'source_nonfinite_noise')
    x = np.zeros_like(z); index = {v:i for i,v in enumerate(spec['domain'])}
    with np.errstate(over='raise', invalid='raise', divide='raise'):
        try:
            for node in spec['nodes']:
                j = index[node['variable']]; parents = x[:,[index[v] for v in node['parents']]]
                mean = _function(node['mean'], parents)
                scale = node['scale']
                sigma = scale['parameters']['value'] if scale['kind'] == 'constant' else np.logaddexp(0, _function(scale['parameters'], parents)) + .2
                x[:,j] = mean + sigma * z[:,j]
        except FloatingPointError:
            require(False, 'source_numerical_hold')
    require(np.isfinite(x).all(), 'source_numerical_hold')
    x.flags.writeable = False
    return x


def observe(values, names, order, *, standardize):
    domain(names)
    require(type(order) is list and len(order) == len(names) and set(order) == set(names)
            and type(standardize) is bool, 'observation_map')
    require(isinstance(values,np.ndarray) and values.dtype.kind in 'fiu' and values.ndim == 2 and values.shape[1] == len(names)
            and 1 <= len(values) <= 600 and np.isfinite(values).all(), 'observation_values')
    x = values[:,[names.index(v) for v in order]].copy()
    shift = x.mean(axis=0) if standardize else np.zeros(len(names))
    scale = x.std(axis=0) if standardize else np.ones(len(names))
    require(np.isfinite(shift).all() and np.isfinite(scale).all() and (scale > 0).all(), 'observation_degenerate')
    y = (x-shift)/scale
    require(np.isfinite(y).all(), 'observation_nonfinite')
    text = io.StringIO(newline=''); writer = csv.writer(text,lineterminator='\n')
    writer.writerow(order)
    for row in y: writer.writerow(format(float(v),'.17g') for v in row)
    raw = text.getvalue().encode('utf8'); require(len(raw) <= 1048576, 'CSV_byte_limit')
    return raw, {'input_domain':list(names),'output_domain':list(order),
                 'shift':shift.tolist(),'scale':scale.tolist(),'standardized':standardize,
                 'CSV_digest':digest(raw),'ideal_to_numeric_proof':False}


def fixture(family, *, rows=12):
    """Public fixed control stream; not a draw from a Heuresis family distribution."""
    require(family in FAMILIES and type(rows) is int and 3 <= rows <= 24, 'source_fixture')
    names = ['X%d' % i for i in range(5)]; nodes = []
    kinds = {'lg':['linear'], 'anm':['mlp'], 'hetero':['mlp'],
             'wild':['absolute','fourier','mlp','quadratic','linear'],
             'mixed':['linear','mlp'], 'gauntlet':['piecewise','sigmoid','absolute','fourier']}[family]
    for j,name in enumerate(names):
        parents = names[j-1:j]; kind = kinds[j % len(kinds)] if j else 'linear'
        p = {'weights':[.7]*len(parents), 'offset':0.}
        if kind == 'mlp': p = {'weights':[[.5]*len(parents),[.8]*len(parents)],'biases':[.1,-.2],'output':[.8,.3],'offset':0.}
        if kind == 'piecewise': p.update(knot=.1,left=.4,right=1.2)
        if kind == 'sigmoid': p['rate'] = .8
        if kind == 'fourier': p.update(frequencies=[.7,1.3],phases=[.2,.6],amplitudes=[.8,.3])
        scale = {'kind':'constant','parameters':{'value':.4}}
        if family in ('hetero','wild') and j and kind == 'mlp':
            scale = {'kind':'softplus','parameters':{'kind':'linear','parameters':{'weights':[.2],'offset':-.5}}}
        nodes.append({'variable':name,'parents':parents,'mean':{'kind':kind,'parameters':p},
                      'scale':scale,'noise':'student_t3_unit_variance' if family == 'wild' and j == 4 else 'gaussian'})
    spec = {'format':{'name':'crucis.qda.source','version':'1.0.0'},'family':family,'domain':names,
            'order':names.copy(),'nodes':nodes,'numerical_policy':'conventional_binary64','provenance':'controlled_fixture'}
    # Explicit fixed fixture arrays test wiring/arithmetic, not noise-law sampling.
    noise = np.array([[(i*7+j*11)%19/9-1 for j in range(5)] for i in range(rows)], dtype=float)
    return validate(spec), noise, evaluate(spec,noise)
