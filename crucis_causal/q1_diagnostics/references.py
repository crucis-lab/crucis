"""Structural wiring, numeric mapping and qualified reference boundaries."""
from copy import deepcopy
from itertools import combinations
import numpy as np
from .contracts import domain, require
from .sources import validate


def wiring(spec):
    spec = validate(spec)
    edges = [(p,n['variable']) for n in spec['nodes'] for p in n['parents']]
    return {'domain':spec['domain'],'directed_wiring':edges,
            'scope':'declared_equation_inputs', 'causal_activity_established':False,
            'identification_established':False,'finite_noise_law_established':False}


def check_graph(spec, graph, names):
    source = wiring(spec); domain(names)
    require(type(graph) in (list,tuple) and len(graph) == len(names)
            and all(type(row) in (list,tuple) and len(row) == len(names) for row in graph), 'reference_graph_shape')
    require(set(names) == set(source['domain']), 'reference_domain')
    require(all(type(x) is int and x in (0,1) for row in graph for x in row), 'reference_graph_values')
    actual = {(names[i],names[j]) for i,row in enumerate(graph) for j,x in enumerate(row) if x}
    require(actual == set(source['directed_wiring']), 'reference_wiring_mismatch')
    return {'wiring_matches':True,'scientific_applicability_established':False}


def mapping(raw, observed, receipt):
    """Check an actual affine/view computation, not causal invariance by checksum."""
    a,b = receipt['input_domain'],receipt['output_domain']; domain(a);domain(b)
    require(set(a) == set(b) and len(a) == len(b), 'mapping_domain')
    require(isinstance(raw,np.ndarray) and isinstance(observed,np.ndarray)
            and raw.ndim == 2 and raw.shape == observed.shape and raw.shape[1] == len(a), 'mapping_shape')
    scale = np.asarray(receipt['scale']); shift = np.asarray(receipt['shift'])
    require(scale.shape == shift.shape == (len(a),) and np.isfinite(scale).all()
            and np.isfinite(shift).all() and (scale > 0).all(), 'mapping_parameters')
    expected = (raw[:,[a.index(v) for v in b]]-shift)/scale
    require(np.array_equal(expected,observed), 'mapping_computation_mismatch')
    return {'numeric_mapping_checked':True,'reference_applicability_established':False}


def adjacency_labels(spec, names):
    source = wiring(spec); domain(names); require(set(names) == set(source['domain']), 'reference_domain')
    pairs = {frozenset(edge) for edge in source['directed_wiring']}
    return {tuple(pair): ('declared_present' if frozenset(pair) in pairs else 'declared_absent')
            for pair in combinations(names,2)}


def applicability(*, subject, reference_subject, question, reference_question, checks):
    """Explicit checks are observations, never permission or generic trust."""
    require(subject == reference_subject and question == reference_question, 'reference_subject_or_question')
    required = {'source_identity','domain_mapping','semantic_target','causal_activity','numerical_observation'}
    require(type(checks) is dict and set(checks) == required, 'reference_check_roster')
    require(set(checks.values()) <= {'passed','failed','unknown','restricted'}, 'reference_check_state')
    return {'state':'qualified_at_supplied_scope' if all(v == 'passed' for v in checks.values()) else 'held',
            'checks':deepcopy(checks), 'scope':'supplied_qualification_observations',
            'independent_proof_or_authority_conferred':False}
