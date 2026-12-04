"""QDA-01: bounded evidence inventories and immutable later accounts on S1/S3."""
from copy import deepcopy
import re
from uuid import UUID

from crucis_causal.execution import codec
from crucis_causal.execution.model import canonical, digest
from .contracts import fields, link, read_captured, require

STATES = frozenset(('known', 'unknown', 'restricted', 'unreported',
                    'conflicting', 'not_applicable'))
QUESTIONS = ('E1', 'E2', 'E3', 'E4')


def key(value):
    require(type(value) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', value), 'key')
    return value


def typed_ref(value, kind):
    fields(value, ('binding', 'package_id', 'target', 'target_type'))
    require(value['binding'] == 'external' and value['target_type'] == kind, 'reference_type')
    for name in ('package_id', 'target'):
        try:
            require(type(value[name]) is str and str(UUID(value[name])) == value[name], 'reference_id')
        except (ValueError, TypeError, AttributeError):
            require(False, 'reference_id')
    return deepcopy(value)


def resolve_ref(value, kind, read):
    typed_ref(value, kind)
    record, pid = codec.Resolver(read.views, limits=read.limits).record(value, value['package_id'])
    require(read.access.permits(pid) and record['record_type'] == kind, 'reference_access_or_kind')
    return record


def evidence(value):
    fields(value, ('state', 'observations', 'reason'))
    require(value['state'] in STATES and type(value['observations']) is list
            and len(value['observations']) <= 16, 'evidence_state')
    key(value['reason'])
    for item in value['observations']:
        link(item)
    n = len(value['observations'])
    require(n == 1 if value['state'] == 'known' else n >= 2 if value['state'] == 'conflicting' else n == 0,
            'evidence_cardinality')
    require(len({canonical(x) for x in value['observations']}) == n, 'duplicate_observation')
    return deepcopy(value)


def opportunity(value):
    fields(value, ('format', 'key', 'study', 'unit', 'case', 'product', 'question',
                   'cutoff', 'audience', 'input', 'reference', 'prefix', 'eligibility',
                   'qualifications', 'predecessor'))
    require(value['format'] == {'name': 'crucis.qda.opportunity', 'version': '1.0.0'}, 'opportunity_version')
    require(len(canonical(value)) <= 131072, 'byte_limit')
    for name in ('key', 'study', 'unit', 'case', 'product'):
        key(value[name])
    require(value['question'] in QUESTIONS, 'question')
    typed_ref(value['cutoff'], 's3.frontier'); typed_ref(value['audience'], 's3.audience')
    for name in ('input', 'reference', 'prefix'):
        evidence(value[name])
    require(value['eligibility'] in ('eligible', 'held', 'inapplicable'), 'eligibility')
    require(type(value['qualifications']) is list and len(value['qualifications']) <= 32, 'qualifications')
    for ref in value['qualifications']:
        typed_ref(ref, 's3.assessment')
    if value['eligibility'] == 'eligible':
        require(value['qualifications'] and all(value[k]['state'] == 'known' for k in ('input','reference','prefix')),
                'eligible_without_evidence')
    if value['predecessor'] is not None:
        link(value['predecessor'])
    return deepcopy(value)


def inspect(value, read):
    """Resolve real closure/access; evidence availability is not eligibility proof."""
    value = opportunity(value)
    resolve_ref(value['cutoff'], 's3.frontier', read)
    resolve_ref(value['audience'], 's3.audience', read)
    for ref in value['qualifications']:
        resolve_ref(ref, 's3.assessment', read)
    rows = {}
    for role in ('input', 'reference', 'prefix'):
        item = value[role]
        if item['state'] in ('known', 'conflicting'):
            rows[role] = {'state': item['state'], 'bytes': [len(read_captured(p, read)) for p in item['observations']]}
        else:
            rows[role] = {'state': item['state'], 'bytes': []}
    return {'key': value['key'], 'roles': rows, 'scope': 'bound_evidence_availability',
            'scientific_eligibility_established': False, 'dispatch_authorized': False}


def inventory(values):
    """One row per opportunity revision; revisions never add independent units."""
    rows = []; seen = set(); units = set()
    for raw in values:
        require(len(rows) < 512, 'inventory_limit')
        value = opportunity(raw)
        require(value['key'] not in seen, 'duplicate_opportunity')
        seen.add(value['key']); units.add((value['study'], value['unit']))
        rows.append(value)
    return {'opportunities': rows, 'declared_units': sorted(units),
            'independence_established': False, 'scope': 'declared_identity_inventory'}


def revised(old, new):
    old, new = opportunity(old), opportunity(new)
    require(old['key'] != new['key'] and new['predecessor'] is not None, 'revision_identity')
    require(all(old[k] == new[k] for k in ('study','unit','case','product','question')), 'revision_subject_changed')
    require(old['cutoff'] != new['cutoff'], 'revision_needs_new_cutoff')
    return {'same_scientific_unit': True, 'old_cutoff_preserved': old['cutoff'], 'new_cutoff': new['cutoff']}


def retain(value, store):
    """Content-addressed local retention using the existing S3 ArtifactStore.

    This is not audience publication, an account commit, or a latest pointer.
    """
    from crucis_causal.execution.store import ArtifactStore
    require(isinstance(store, ArtifactStore), 'actual_s3_store_required')
    raw = canonical(value)
    require(len(raw) <= 16777216, 'account_byte_limit')
    result = store.stage(raw)
    require(result == digest(raw), 'retention_digest')
    return result
