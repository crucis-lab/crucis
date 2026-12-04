"""Fixed intended slots, immutable revisions and explicit coverage gaps."""
from .accounts import key
from .contracts import require

DISPOSITIONS = ('planned', 'held', 'inapplicable', 'complete', 'partial',
                'native_failure', 'auditor_censored', 'unknown_effect')


def population(intended, observed):
    require(type(intended) in (list, tuple) and 1 <= len(intended) <= 512, 'intended_roster')
    require(len(set(intended)) == len(intended), 'duplicate_slot')
    for value in intended: key(value)
    require(type(observed) is dict and set(observed) <= set(intended), 'unassigned_outcome')
    require(all(v in DISPOSITIONS for v in observed.values()), 'outcome_disposition')
    rows = [(k, observed.get(k, 'planned')) for k in intended]
    return {'intended': len(rows), 'rows': rows,
            'counts': {s: sum(v == s for _, v in rows) for s in DISPOSITIONS},
            'replacements': 0, 'frequency_claim': 'withheld'}


def coverage(rows):
    require(type(rows) in (list, tuple) and len(rows) == 8, 'eight_families_required')
    require({r['family'] for r in rows} == {'F%02d' % i for i in range(1, 9)}, 'coverage_roster')
    for row in rows:
        require(set(row) == {'family','state','receipts','gap','next_route'}, 'coverage_fields')
        require(row['state'] in ('supported_at_scope','held','outside'), 'coverage_state')
        require(type(row['receipts']) is list and len(row['receipts']) <= 32, 'coverage_receipts')
        require(type(row['gap']) is str and type(row['next_route']) is str, 'coverage_gap')
        if row['state'] == 'supported_at_scope':
            require(bool(row['receipts']), 'coverage_without_receipt')
        from .contracts import link
        for item in row['receipts']: link(item)
    return {'families': rows, 'scope': 'scoped_receipt_index', 'global_S7_acceptance': False}


def choose(opportunities, predicate, limit):
    """Select in declared order. The owner separately proves rule timing/adoption."""
    require(type(limit) is int and 0 <= limit <= 512 and callable(predicate), 'selection_contract')
    selected = []; dispositions = []; seen = set()
    for opportunity in opportunities:
        require(len(dispositions) < 512, 'selection_limit')
        name = key(opportunity['key']); require(name not in seen, 'duplicate_slot'); seen.add(name)
        decision = predicate(opportunity)
        require(type(decision) is bool, 'selection_decision')
        accepted = decision and len(selected) < limit
        if accepted: selected.append(name)
        dispositions.append((name, 'selected' if accepted else 'predicate_failed' if not decision else 'capacity'))
    return {'selected': selected, 'dispositions': dispositions,
            'scope': 'declared_retrospective_selection_not_population_estimate'}
