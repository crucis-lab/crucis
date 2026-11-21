"""Resolve actual S2 membership and preserve all intended views (ST02)."""
from copy import deepcopy
from crucis_causal.execution.model import ExecutionError, canonical, qualified
from . import records


def lane(pin, resolve):
    spec = records.validate('StudyLaneSpec', resolve.artifact(pin, 'StudyLaneSpec'))
    frame, pid = resolve.record(spec['frame'], 's2.selection_rule')
    actual = [canonical(qualified(r, pid)) for r in frame['payload']['inputs']]
    expected = [canonical(s['subject']) for s in spec['slots']]
    if len(actual) != len(expected) or sorted(actual) != sorted(expected):
        raise ExecutionError('study.frame_membership')
    resolve.blob(spec['query'])
    for s in spec['slots']: resolve.blob(s['source'])
    return spec


def supply(spec, account):
    from crucis_causal.execution.model import digest
    spec = records.validate('StudyLaneSpec', spec)
    account = records.validate('RealizationAccount', account)
    if (account['purpose'] != spec['purpose'] or account['audience'] != spec['audience'] or
        account['assignment'] != spec['assignment'] or
        account['lane']['content_digest'] != digest(canonical(spec)) or
        {m['key'] for m in account['members']} != {s['key'] for s in spec['slots']}):
        raise ExecutionError('study.supply_membership')
    return account


def transition(previous_pin, before, after):
    from crucis_causal.execution.model import digest
    a = records.validate('RealizationAccount', before)
    b = records.validate('RealizationAccount', after)
    if (previous_pin['content_digest'] != digest(canonical(a)) or previous_pin not in b['predecessors']
        or a['id'] == b['id'] or not b['change_basis'] or a['lane'] != b['lane'] or
        a['purpose'] != b['purpose'] or a['assignment'] != b['assignment'] or a['audience'] != b['audience']):
        raise ExecutionError('study.history_scope')
    old = {m['key']: m for m in a['members']}; new = {m['key']: m for m in b['members']}
    if old.keys() != new.keys(): raise ExecutionError('study.history_population')
    for key, row in old.items():
        if row['state'] == 'realized' and new[key] != row: raise ExecutionError('study.history_realized')
        if row['state'] == 'held' and new[key]['state'] == 'planned': raise ExecutionError('study.history_erased')
        if row['material']['state'] == 'known' and row['material'] != new[key]['material']:
            raise ExecutionError('study.history_material')
    return deepcopy(b)
