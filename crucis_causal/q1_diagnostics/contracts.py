"""QDA-00/01: bounded exact-content links over existing captured S1 artifacts."""
from copy import deepcopy
import re
from uuid import UUID

from crucis_causal.execution import api, codec, stage_records
from crucis_causal.execution.model import ExecutionError, canonical, digest

VERSION = '1.0.0'
MAX_BYTES = 131072
ROLES = frozenset(('input', 'domain_map', 'native_state', 'prior_information',
    'query', 'source_closure', 'environment', 'provider_profile', 'rng_evidence',
    'context_files'))
BOUNDARIES = {'E1': 'copilot_judge_request', 'E2': 'copilot_pre_filter'}


def require(ok, reason):
    if not ok:
        raise ExecutionError('qda.' + reason)


def fields(value, names):
    require(type(value) is dict and set(value) == set(names), 'fields')


def domain(value):
    require(type(value) is list and 2 <= len(value) <= 20 and
            all(type(x) is str and 0 < len(x) <= 64 and x.isascii() and
                re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', x) for x in value), 'domain')
    require(len({x.lower() for x in value}) == len(value), 'domain_collision')
    return value


def link(value):
    fields(value, ('artifact', 'digest'))
    ref = value['artifact']
    fields(ref, ('binding', 'package_id', 'target', 'target_type'))
    require(ref['binding'] == 'external' and ref['target_type'] == 's1.artifact_snapshot', 'artifact_type')
    for key in ('package_id', 'target'):
        try:
            require(type(ref[key]) is str and str(UUID(ref[key])) == ref[key], 'artifact_id')
        except (ValueError, AttributeError, TypeError) as exc:
            raise ExecutionError('qda.artifact_id') from exc
    d = value['digest']
    fields(d, ('algorithm', 'value', 'byte_length', 'scope'))
    require(d['algorithm'] == 'sha256' and type(d['value']) is str and
            re.fullmatch('[0-9a-f]{64}', d['value']) is not None and
            type(d['byte_length']) is str and
            re.fullmatch('0|[1-9][0-9]*', d['byte_length']) is not None and
            len(d['byte_length']) <= 8 and int(d['byte_length']) <= 16777216 and
            d['scope'] == {'kind': 'full_content'}, 'digest')
    return deepcopy(value)


def captured_link(artifact, raw):
    require(type(raw) is bytes, 'bytes_required')
    return link({'artifact': artifact, 'digest': digest(raw)})


def read_captured(value, context):
    """Use actual S3 access/closure and S1 digest checks; never open a locator."""
    value = link(value)
    return stage_records.artifact(value['artifact'], context, value['digest'])


def envelope(value, name):
    require(value.get('format') == {'name': 'crucis.qda.' + name, 'version': VERSION}, 'format_version')
    require(len(canonical(value)) <= MAX_BYTES, 'byte_limit')


def prefix(value):
    fields(value, ('format', 'question', 'boundary', 'domain', 'components'))
    envelope(value, 'prefix')
    require(type(value['question']) is str and value['question'] in BOUNDARIES and value['boundary'] == BOUNDARIES[value['question']], 'boundary')
    domain(value['domain'])
    roles = ROLES | ({'post_bootstrap_graph', 'bootstrap_evidence'} if value['question'] == 'E1' else set())
    fields(value['components'], roles)
    for item in value['components'].values():
        link(item)
    return deepcopy(value)


def check_prefix_bytes(value, read):
    """Integrity/availability only: not a Native checkpoint or isolation proof."""
    value = prefix(value)
    seen = {}; total = 0
    for item in value['components'].values():
        key = canonical(item)
        if key not in seen:
            require(total + int(item['digest']['byte_length']) <= 67108864, 'prefix_read_budget')
            raw = read(item)
            require(type(raw) is bytes and digest(raw) == item['digest'], 'prefix_content_mismatch')
            total += len(raw)
            require(total <= 67108864, 'prefix_read_budget')
            seen[key] = True
    return {'scope': 'captured_content_integrity_only', 'distinct_blobs': len(seen),
            'bytes': total, 'native_restoration_established': False,
            'prefix_digest': digest(canonical(value))}


def loads(raw):
    require(type(raw) is bytes and len(raw) <= MAX_BYTES, 'byte_limit')
    value = codec.loads(raw, api.Limits())
    require(type(value) is dict, 'object_required')
    require(type(value.get('format')) is dict, 'format_version')
    if value.get('format', {}).get('name') == 'crucis.qda.prefix':
        return prefix(value)
    from .packets import validate
    return validate(value)
