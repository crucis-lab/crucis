"""Finite-range summaries of already qualified measurements, not new scoring."""
from fractions import Fraction
from .contracts import require


def _range(value):
    if value is None:
        return Fraction(0), Fraction(1)
    require(type(value) in (tuple, list) and len(value) == 2 and
            all(type(x) in (int, Fraction) for x in value), 'exact_range')
    a, b = map(Fraction, value)
    require(0 <= a <= b <= 1, 'range01')
    return a, b


def paired_ranges(control, test):
    """One opportunity's nested response slots; unknown is [0,1], never zero."""
    require(type(control) in (list, tuple) and type(test) in (list, tuple) and
            len(control) == len(test) and 1 <= len(control) <= 8, 'paired_slots')
    pairs = [(_range(a), _range(b)) for a, b in zip(control, test)]
    n = len(pairs)
    return {'lower': sum((b[0] - a[1] for a, b in pairs), Fraction()) / n,
            'upper': sum((b[1] - a[0] for a, b in pairs), Fraction()) / n,
            'response_slots': n, 'independent_SCM_count_inferred': False,
            'sampling_coverage': None, 'scope': 'one_opportunity_finite_response_slots'}


def menu_range(values, *, declared_menu):
    require(type(values) is dict and type(declared_menu) in (list, tuple) and
            1 <= len(declared_menu) <= 16 and len(set(declared_menu)) == len(declared_menu)
            and set(values) == set(declared_menu), 'menu_coverage')
    ranges = [_range(values[k]) for k in declared_menu]
    return {'lower': max(r[0] for r in ranges), 'upper': max(r[1] for r in ranges),
            'scope': 'evaluator_only_per_instance_fixed_menu',
            'deployable_router': False, 'global_optimum': False,
            'unresolved_menu_entries': sum(values[k] is None for k in declared_menu)}


def component_judgments(universe, native, truth, warrant):
    """Reuse Q01 separately; supplied labels are not automatically qualified."""
    from crucis_causal.measurement.judgment import judgment
    return {'truth':judgment(universe,native,truth), 'warrant':judgment(universe,native,warrant),
            'scope':'supplied_component_dispositions', 'final_graph_effect_established':False}


def record_calculation(coordinator, goal, invocation_id, view):
    """Use the real S4 coordinator/journal, retaining held/unknown dispositions."""
    from crucis_causal.measurement.work import Coordinator
    require(isinstance(coordinator,Coordinator), 'actual_s4_coordinator_required')
    work = coordinator.execute(goal,invocation_id,view)
    # Admission, hold and recording semantics are owned by S4, not duplicated.
    disposition = coordinator.record(work)
    return work, disposition
