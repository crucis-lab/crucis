"""Q00/Q01: explicit request binding, never Native state or launch authority."""
from copy import deepcopy
from decimal import Decimal
import json
import re

from crucis_causal.continuous import multi_input_records as wire
from crucis_causal.execution import stage_records as stage
from crucis_causal.execution.model import ExecutionError, digest, qualified
from crucis_causal.experiments.model import contract as c2
from .native_manifest import QUERY

FORMAT = {'name': 'crucis.q1.native_algorithm_allowance_query_policy', 'version': '1.0.0'}
SCHEMA = 'crucis.q1.native_algorithm_allowance_query/v1'
FIELDS = frozenset(('schema', 'native_source_digest', 'base_query', 'allowance_minutes',
                    'unit', 'scope', 'condition', 'query', 'native_selection', 'external_limits'))
MAXIMUM_BYTES = 65536
QUANTITY = re.compile(r'(?:0|[1-9][0-9]*)(?:\.[0-9]{0,5}[1-9])?\Z', re.ASCII)


def require(value, reason):
    if not value:
        raise ExecutionError('proof.query_policy_' + reason)


def base_query(minutes):
    require(type(minutes) is str and len(minutes) <= 16 and QUANTITY.fullmatch(minutes), 'quantity')
    require(Decimal('.000001') <= Decimal(minutes) <= Decimal('1440'), 'quantity')
    return QUERY + '\nFor the causal-discovery algorithm computation, I can wait up to ' + minutes + ' minutes.'


def validate(value):
    require(type(value) is dict and set(value) == FIELDS, 'fields')
    require(value['schema'] == SCHEMA, 'schema')
    require(value['base_query'] == base_query(value['allowance_minutes']) and
            len(value['base_query'].encode('utf8')) <= 4096, 'base')
    require(value['unit'] == 'minutes' and value['scope'] == 'algorithm_computation' and
            value['native_selection'] == 'unforced' and value['external_limits'] == 'separate_window', 'meaning')
    require(value['condition'] in ('B0', 'B1', 'H0', 'H1'), 'condition')
    wire.codec().validate('BoundBlob', value['query'])
    # Reuse the installed digest grammar without inventing a weaker local form.
    wire.codec().validate('BoundBlob', {**value['query'], 'content_digest': value['native_source_digest']})
    return deepcopy(value)


def descriptor(*, minutes, native_source_digest, condition, query):
    return validate({'schema': SCHEMA, 'native_source_digest': native_source_digest,
                     'base_query': base_query(minutes), 'allowance_minutes': minutes,
                     'unit': 'minutes', 'scope': 'algorithm_computation', 'condition': condition,
                     'query': query, 'native_selection': 'unforced', 'external_limits': 'separate_window'})


def _pairs(items):
    value = {}
    for key, item in items:
        require(key not in value, 'duplicate_field')
        value[key] = item
    return value


def loads(raw):
    require(type(raw) is bytes and len(raw) <= MAXIMUM_BYTES, 'byte_limit')
    try:
        value = json.loads(raw.decode('utf8'), object_pairs_hook=_pairs,
                           parse_constant=lambda _: require(False, 'nonfinite'))
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise ExecutionError('proof.query_policy_invalid_json') from exc
    return validate(value)


def _record(ref, resolver):
    """Charge new S2 joins to the same assessment budget used for its blobs."""
    reader = stage.resolver_for(resolver.read)
    record, pid = reader.record(ref, ref['package_id'])
    for view in reader.closure(pid):
        resolver._charge(view.package_id, view.source_bytes, resolver.packages)
    _budget(resolver)
    return record, pid


def _budget(resolver):
    require(len(resolver.packages) <= min(512, int(resolver.read.limits.max_external_packages)), 'package_limit')
    require(resolver.bytes <= min(67108864, int(resolver.read.limits.max_external_bytes)), 'read_byte_limit')


def resolve(policy, *, native_source, condition, information, plan_query, document,
            resolver, profile):
    """Return a verified binding, or None for an ordinary legacy policy.

    A recognized family with a bad version/descriptor is never a legacy fallback.
    Resolution only consumes supplied captured bytes and typed references.
    """
    record, _ = _record(policy['artifact'], resolver)
    require(record['record_type'] == 's1.artifact_snapshot', 'artifact')
    fmt = record['payload']['format']
    value = fmt.get('value') if fmt.get('state') == 'known' else None
    if not isinstance(value, dict) or value.get('name') != FORMAT['name']:
        resolver.blob(policy)
        return None
    require(value == FORMAT, 'version')
    require(profile == wire.PAID_BUDGET, 'profile')
    require(int(policy['content_digest']['byte_length']) <= MAXIMUM_BYTES, 'byte_limit')
    descriptor_value = loads(resolver.blob(policy))
    source = resolver.blob(native_source)
    require(descriptor_value['native_source_digest'] == digest(source), 'native_source')
    require(descriptor_value['condition'] == condition, 'condition')
    expected = descriptor_value['base_query'] + ('' if document is None else '\n' + document.decode('utf8'))
    query = resolver.blob(descriptor_value['query'])
    require(query == expected.encode('utf8') and plan_query == expected, 'query_bytes')
    info, pid = _record(information, resolver)
    require(info['record_type'] == 's2.information_policy', 'information')
    cue = []
    for ref in info['payload']['channels']['members']:
        channel, cpid = _record(qualified(ref, pid), resolver)
        require(channel['record_type'] == 's2.channel_binding', 'channel_type')
        if channel['payload']['information'].get('name') == 'crucis.initial_cue':
            require(channel['payload']['information'] == c2('crucis.initial_cue'), 'cue_contract')
            cue.append((channel['payload'], cpid))
    require(len(cue) == 1, 'cue_cardinality')
    channel, pid = cue[0]
    requirement = channel['payload_requirement']
    require(channel['disposition'] == 'required' and requirement.get('state') == 'known', 'cue_requirement')
    required, pid = _record(qualified(requirement['value'], pid), resolver)
    require(required['record_type'] == 's2.requirement', 'requirement_type')
    body = required['payload']
    require(body['predicate'] == c2('s2.supplied_payload') and
            [qualified(ref, pid) for ref in body['subjects']] == [descriptor_value['query']['artifact']] and
            not body['parameters'], 'query_subject')
    _budget(resolver)
    return descriptor_value
