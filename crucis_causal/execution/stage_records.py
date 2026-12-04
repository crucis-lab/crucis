"""Closed declared-evidence payloads over existing S1-S4 references (DLV-08/09/10).

This codec establishes syntax and local invariants, never scientific eligibility,
native effects or live authority. All dependency bytes are supplied explicitly.
"""
import copy
from fractions import Fraction
from functools import lru_cache
import json
from math import gcd
from pathlib import Path
import re

from jsonschema import Draft202012Validator

from . import api, codec
from .model import ExecutionError, canonical, walk
from .schema import _schema, object_schema, validate_value

VERSION = '0.1.0-design.2'
SCOPE_VERSION = '0.1.0-design.3'
SCOPE_PAYLOADS = frozenset(('Interpretation', 'Warrant', 'Adjudication', 'SlotAccount'))
PENDING_SCOPE_PROJECTION = frozenset()


@lru_cache(maxsize=1)
def _catalog():
    return json.loads(Path(__file__).with_name('stage_document.catalog.json').read_bytes())


def selected(shape):
    c = _catalog()
    name = {**c['payload_names'], **c['artifact_contracts']}.get(shape)
    if name is None:
        raise ExecutionError('crucis.stage_shape_not_registered')
    return {'name': name, 'version': SCOPE_VERSION if shape in SCOPE_PAYLOADS else VERSION}


def _split(text):
    depth, start, parts = 0, 0, []
    for i, char in enumerate(text):
        if char == '<': depth += 1
        elif char == '>': depth -= 1
        elif char == '|' and depth == 0:
            parts.append(text[start:i]); start = i + 1
    return parts + [text[start:]]


def _ref(kinds=None):
    return object_schema({'binding': {'const': 'external'}, 'package_id': {'$ref': '#/$defs/ID'},
        'target': {'$ref': '#/$defs/ID'}, 'target_type': {'enum': kinds} if kinds else
        {'type': 'string', 'pattern': r'^s[1-4]\.[a-z][a-z0-9_]*$'}})


def _expression(text):
    array = re.fullmatch(r'(.+)\[(\d+)\.\.(\d+)\]', text)
    if array:
        item, low, high = array.groups()
        return {'type': 'array', 'items': _expression(item), 'minItems': int(low), 'maxItems': int(high)}
    if text == 'ArtifactRef': return _ref(['s1.artifact_snapshot'])
    if text == 'Code': return {'$ref': '#/$defs/StageCode'}
    if text == 'Ref': return _ref()
    if text.startswith('Ref<'): return _ref(text[4:-1].split('|'))
    if text.startswith('TypedRef<'): return _ref(['s3.typed_payload'])
    if text.startswith('O<'):
        variants = copy.deepcopy(_catalog()['observation_forms'])
        variants['known']['value'] = text[2:-1]
        return {'oneOf': [_fields(v, literals={'state'}) for v in variants.values()]}
    if text.startswith('K<'):
        return {'oneOf': [object_schema({'state': {'const': 'known'}, 'value': _expression(text[2:-1]),
                    'basis': _expression('Ref[0..64]')}),
            object_schema({'state': {'const': 'unresolved'}, 'reasons': {'type': 'array', 'items': {'$ref': '#/$defs/Code'}, 'minItems': 1, 'maxItems': 64},
                    'evidence': _expression('Ref[0..64]')}),
            object_schema({'state': {'const': 'not_applicable'}, 'rule': _expression('Contract'),
                    'scope': _expression('Ref[0..64]')})]}
    parts = _split(text)
    if len(parts) > 1: return {'enum': parts}
    if text in ('true', 'false'): return {'const': text == 'true', 'type': 'boolean'}
    if text in ('DocumentDisposition', 'InterventionScope'):
        key, tag = ('document_dispositions', 'disposition') if text == 'DocumentDisposition' else ('intervention_forms', 'kind')
        return {'oneOf': [_fields(v, literals={tag}) for v in _catalog()[key].values()]}
    if text in _catalog()['shapes'] or text in ('Contract', 'Scope', 'Time', 'String', 'Code', 'UUID',
            'SHA256', 'ScopedKey', 'PositiveIntText', 'ExactRational', 'ExactProbability', 'ExactRange01', 'ObservationValue', 'S4Format', 'S4LocalScopeRef'):
        return {'$ref': '#/$defs/' + text}
    return {'const': text}


def _fields(shape, literals=frozenset()):
    return object_schema({k: {'const': v} if k in literals else _expression(v) for k, v in shape.items()})


@lru_cache(maxsize=1)
def _definitions():
    defs = copy.deepcopy(_schema()['$defs'])
    defs['Ref'] = _ref()
    defs['UUID'] = copy.deepcopy(defs['ID'])
    defs['String'] = {'type': 'string', 'pattern': r'^[^\u0000]*$', 'maxLength': 1048576}
    defs['ScopedKey'] = {**defs['String'], 'minLength': 1}
    # Local observation reason codes do not redefine the existing S3 Code used
    # inside owned Time/K(T) forms, whose qualified codes retain their grammar.
    defs['StageCode'] = {'type': 'string', 'pattern': r'^[a-z][a-z0-9_]{0,63}(?![\s\S])'}
    defs['PositiveIntText'] = {'type': 'string', 'pattern': r'^[1-9][0-9]*(?![\s\S])', 'maxLength': 64}
    defs['SHA256'] = copy.deepcopy(defs['Digest'])
    integer = {'type': 'string', 'pattern': r'^(0|-?[1-9][0-9]*)(?![\s\S])', 'maxLength': 257}
    positive = {'type': 'string', 'pattern': r'^[1-9][0-9]*(?![\s\S])', 'maxLength': 256}
    defs['ExactRational'] = {'oneOf': [object_schema({'number_kind': {'const': 'int'}, 'text': integer}),
        object_schema({'number_kind': {'const': 'rational'}, 'numerator': integer, 'denominator': positive})]}
    defs['ExactProbability'] = {'$ref': '#/$defs/ExactRational'}
    defs['ExactRange01'] = object_schema({'lower': _expression('ExactRational'), 'upper': _expression('ExactRational')})
    defs['ObservationValue'] = {'enum': sorted({x for values in _catalog()['facet_result_enums'].values() for x in values})}
    defs['S4Format'] = {'const': {'name': 's4.measurement_package', 'version': '0.1.0-proposal.1'}}
    defs['S4LocalScopeRef'] = object_schema({'ref_kind': {'const': 'local'},
        'target_id': {'type': 'string', 'pattern': r'^[a-z][a-z0-9._-]{0,127}(?![\s\S])'},
        'expected_contract': {'const': {'name': 's4.scope', 'version': '0.1.0-proposal.1'}}})
    defs.update({name: _fields(shape) for name, shape in _catalog()['shapes'].items()})
    pending, kept = list(_catalog()['shapes']), {}
    while pending:
        name = pending.pop()
        if name in kept: continue
        kept[name] = defs[name]
        for _, item, _ in walk(defs[name]):
            if isinstance(item, dict) and isinstance(item.get('$ref'), str) and item['$ref'].startswith('#/$defs/'):
                pending.append(item['$ref'][8:])
    return kept


@lru_cache(maxsize=64)
def _validator(shape):
    if shape not in _catalog()['shapes']:
        raise ExecutionError('crucis.unknown_stage_shape')
    return Draft202012Validator({'$defs': _definitions(), '$ref': '#/$defs/' + shape})


def exact(value):
    if value['number_kind'] == 'int': return Fraction(int(value['text']))
    return Fraction(int(value['numerator']), int(value['denominator']))


def _unique(items, code):
    if len({canonical(x) for x in items}) != len(items): raise ExecutionError(code)


def _local_invariants(shape, value):
    if 'contract' in value and value['contract'] != selected(shape):
        raise ExecutionError('crucis.stage_contract_version')
    for _, item, _ in walk(value):
        if not isinstance(item, dict): continue
        if 'target_type' in item and 'binding' in item:
            if item['binding'] != 'external': raise ExecutionError('crucis.qualified_reference_required')
        if item.get('state') in ('known', 'unavailable') and 'basis' in item:
            _unique(item['basis'], 'crucis.duplicate_deciding_basis')
        if item.get('number_kind') in ('int', 'rational'):
            n = exact(item)
            texts = [item['text']] if item['number_kind'] == 'int' else [item['numerator'], item['denominator']]
            if any(len(s.removeprefix('-')) > 256 for s in texts):
                raise ExecutionError('crucis.exact_arithmetic_limit')
            if item['number_kind'] == 'rational' and gcd(abs(int(item['numerator'])), int(item['denominator'])) != 1:
                raise ExecutionError('crucis.noncanonical_rational')
        if set(item) == {'lower', 'upper'}:
            if not 0 <= exact(item['lower']) <= exact(item['upper']) <= 1:
                raise ExecutionError('crucis.range_outside_unit_domain')
    for name in ('rows',):
        if name in value:
            keys = [r['key'] for r in value[name]]
            if len(keys) != len(set(keys)): raise ExecutionError('crucis.duplicate_question_key')
    if shape == 'Comparison':
        for k in ('questions', 'primary_questions', 'diagnostic_questions', 'planned_arms'):
            _unique(value[k], 'crucis.duplicate_comparison_member')
        primary = {canonical(r) for r in value['primary_questions']}
        diagnostic = {canonical(r) for r in value['diagnostic_questions']}
        if primary & diagnostic or primary | diagnostic != {canonical(r) for r in value['questions']}:
            raise ExecutionError('crucis.question_mask_partition')
    if shape == 'AnalyticRecord':
        if value['cause'] == value['outcome'] or len(set(value['cause_values'])) != 2:
            raise ExecutionError('crucis.invalid_intervention_target')
        p, q = map(exact, value['event_probabilities'])
        if not (0 <= p <= 1 and 0 <= q <= 1) or p - q != exact(value['contrast']) or p == q:
            raise ExecutionError('crucis.invalid_exact_response')
        clamps = value['intervention'].get('clamps', [])
        keys = [c['variable'] for c in clamps]
        if len(keys) != len(set(keys)) or set(keys) & {value['cause'], value['outcome']}:
            raise ExecutionError('crucis.invalid_clamp_domain')
    if shape == 'DeliveryObservation' and value['result']['state'] == 'known':
        if value['result']['value'] not in _catalog()['facet_result_enums'][value['facet']]:
            raise ExecutionError('crucis.observation_facet_mismatch')
    if shape == 'SlotAccount':
        if value['product']['state'] != 'known' and any(value[k]['state'] == 'known' for k in ('interpretation', 'adjudication')):
            raise ExecutionError('crucis.missing_product_conditional_record')
        if value['interpretation']['state'] != 'known' and value['adjudication']['state'] == 'known':
            raise ExecutionError('crucis.missing_interpretation_adjudication')
    for nested in ('Source', 'Scientific', 'Native', 'StageExpectation', 'DocumentBytes', 'Domain', 'Recipients',
                   'Window', 'Policies', 'Selection', 'ScheduleBounds'):
        names = {'Source': 'source', 'Scientific': 'scientific', 'Native': 'native', 'StageExpectation': 'stage',
                 'Domain': 'domain', 'Recipients': 'recipients', 'Window': 'window', 'Policies': 'policies',
                 'Selection': 'selection', 'ScheduleBounds': 'bounds'}
        field = names.get(nested)
        if field and isinstance(value.get(field), dict) and set(value[field]) == set(_catalog()['shapes'][nested]):
            _local_invariants(nested, value[field])


def validate(shape, value):
    """Validate supplied JSON only. A successful result supplies no read grant."""
    raw = canonical(value)
    if len(raw) > 16777216: raise ExecutionError('crucis.stage_payload_byte_limit')
    # Apply the existing depth/count/scalar, duplicate-key and finite JSON limits.
    copy_value = codec.loads(raw, api.Limits())
    error = next(_validator(shape).iter_errors(copy_value), None)
    if error: raise ExecutionError('crucis.stage_payload_grammar', '/' + '/'.join(map(str, error.absolute_path)))
    codec._semantics({'records': [], 'payload': copy_value})
    _local_invariants(shape, copy_value)
    return copy_value


def loads(shape, raw):
    return validate(shape, codec.loads(raw, api.Limits()))


def install(payloads):
    """Explicit pure decoder registration. Registration does not admit effects."""
    for shape in _catalog()['payload_names']:
        if shape in PENDING_SCOPE_PROJECTION: continue
        payloads.register(selected(shape), lambda value, shape=shape: validate(shape, value))
    extension = {'name': 'crucis.declared_stage_document.admission_critical', 'version': VERSION}
    payloads.register(extension, lambda value: _critical(value))


def _critical(value):
    if not isinstance(value, dict) or set(value) != {'plan', 'stage'}:
        raise ExecutionError('crucis.scientific_critical_extension')
    for ref in value.values():
        validate_value(ref, 'KnownRef(typed_payload)')
        if ref['binding'] != 'external': raise ExecutionError('crucis.qualified_reference_required')
    return copy.deepcopy(value)


def resolver_for(context):
    if not isinstance(context, api.PinnedReadContext) or any(not context.access.permits(v.package_id) for v in context.views):
        raise ExecutionError('s3.read_denied')
    return codec.Resolver(context.views, limits=context.limits)


def typed(ref, shape, context):
    if shape in PENDING_SCOPE_PROJECTION:
        raise ExecutionError('crucis.measurement_scope_projection_pending_review')
    resolver = resolver_for(context)
    record, pid = resolver.record(ref, ref['package_id'])
    resolver.closure(pid)
    if record['record_type'] != 's3.typed_payload' or record['payload']['payload_contract'] != selected(shape):
        raise ExecutionError('crucis.typed_shape_mismatch')
    return validate(shape, resolver.payload(ref, ref['package_id'], context.registry.payloads))


def artifact(ref, context, expected=None):
    """Read inline supplied bytes; no file/URI/locator discovery."""
    from crucis_causal.connections.validation import content_bytes
    resolver = resolver_for(context)
    record, pid = resolver.record(ref, ref['package_id'])
    resolver.closure(pid)
    if record['record_type'] != 's1.artifact_snapshot': raise ExecutionError('crucis.artifact_snapshot_required')
    raw = content_bytes(record['payload']['content'])
    from .model import digest
    if record['payload']['capture_scope'] != {'kind': 'full_content'}:
        raise ExecutionError('crucis.whole_captured_artifact_required')
    # Independently verify captured SHA-256 claims rather than inheriting a
    # self-reported digest or a reachable file location as an integrity proof.
    established = False
    from crucis_causal.connections.model import contract as c1
    for claim in record['payload']['digest_claims']:
        observation, opid = resolver.record(claim, pid)
        proposition, ppid = resolver.record(observation['payload']['proposition'], opid)
        p = proposition['payload']
        args = {a['role']: a['value'] for a in p['arguments']}
        if p['predicate'] != c1('native_property') or args.get('s1.property') != 's1.content_sha256': continue
        subject, spid = resolver.record(observation['payload']['subject'], opid)
        target, tpid = resolver.record(args['s1.subject'], ppid)
        if spid != pid or tpid != pid or subject != record or target != record:
            raise ExecutionError('crucis.artifact_digest_subject_mismatch')
        if observation['payload']['value'] != digest(raw)['value'] or args.get('s1.value') != digest(raw)['value']:
            raise ExecutionError('crucis.artifact_digest_mismatch')
        established = True
    if not established: raise ExecutionError('crucis.artifact_digest_unestablished')
    if expected is not None and digest(raw) != expected: raise ExecutionError('crucis.artifact_digest_mismatch')
    if len(raw) > 16777216: raise ExecutionError('crucis.artifact_byte_limit')
    return raw
