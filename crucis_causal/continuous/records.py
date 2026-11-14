"""RC1 closed records over unchanged S1-S4 carriers (DLV-08/09/10).

Only the three explicitly versioned scalar sidecars override existing shapes.
Shared records and default categorical decoding retain their original behavior.
"""
import copy
from fractions import Fraction
from functools import lru_cache
import json
from math import gcd
from pathlib import Path
import re

from jsonschema import Draft202012Validator

from crucis_causal.execution import api, codec, stage_records as base
from crucis_causal.execution.model import ExecutionError, canonical, walk
from crucis_causal.execution.schema import object_schema

ROLES = ('X', 'M', 'Y', 'Z', 'W')
COLUMNS = ('V1', 'V2', 'V3', 'V4', 'V5')
QUANTUM = Fraction(1, 2**40)
PARSE_BOUND = Fraction(1, 2**42)


@lru_cache(maxsize=1)
def catalog():
    return json.loads(Path(__file__).with_name('catalog.json').read_bytes())


def selected(shape):
    c = catalog()
    if shape in c['records']: return copy.deepcopy(c['records'][shape]['contract'])
    if shape in c['sidecar_versions']:
        return {**base.selected(shape), 'version': c['sidecar_versions'][shape]}
    return base.selected(shape)


def _type(text):
    array = re.fullmatch(r'(.+)\[(\d+)\.\.(\d+)\]', text)
    if array:
        item, low, high = array.groups()
        return {'type': 'array', 'items': _type(item), 'minItems': int(low), 'maxItems': int(high)}
    if text.startswith('Literal<'): return {'const': text[8:-1]}
    if text.startswith('Enum<'): return {'enum': text[5:-1].split('|')}
    if text.startswith('O<'):
        variants = copy.deepcopy(base._catalog()['observation_forms'])
        variants['known']['value'] = text[2:-1]
        return {'oneOf': [object_schema({k: {'const': v} if k == 'state' else _type(v)
            for k,v in fields.items()}) for fields in variants.values()]}
    if text.startswith('Ref<'): return base._ref(text[4:-1].split('|'))
    if text == 'ArtifactRef': return base._ref(['s1.artifact_snapshot'])
    if text == 'Ref': return base._ref()
    if text == 'Code': return {'$ref': '#/$defs/StageCode'}
    if text == 'SHA256': return {'$ref': '#/$defs/HexDigest'}
    return {'$ref': '#/$defs/' + text}


def _fields(fields):
    return object_schema({key: _type(value) for key,value in fields.items()})


@lru_cache(maxsize=1)
def definitions():
    c = catalog(); defs = copy.deepcopy(base._definitions())
    # New BlobPin digests are raw hex. Existing sidecar DocumentBytes continues
    # using the unchanged S3 Digest object through its own SHA256 definition.
    defs['HexDigest'] = {'type':'string','pattern':r'^[0-9a-f]{64}(?![\s\S])'}
    nat = {'type': 'string', 'pattern': r'^(0|[1-9][0-9]*)(?![\s\S])', 'maxLength': 16}
    defs.update(NatText=nat, RowIndex=nat, RowCount=nat,
        CellIndex={'type': 'string', 'pattern': r'^(0|-?[1-9][0-9]*)(?![\s\S])', 'maxLength': 17})
    for name in ('FixedRoles', 'FixedColumns', 'FixedStages', 'FixedAssumptions'):
        defs[name] = {'const': c['aliases'][name]}
    defs['PrefixBits'] = {'enum': ['64', '128', '256']}
    defs['CellRow'] = {'type': 'array', 'minItems': 6, 'maxItems': 6,
        'prefixItems': [_type('PrefixBits')] + [_type('CellIndex') for _ in range(5)], 'items': False}
    for name, fields in c['nested_closed_objects'].items(): defs[name] = _fields(fields)
    for name, variants in c['closed_variants'].items():
        defs[name] = {'oneOf': [_fields(fields) for fields in variants.values()]}
    for name, spec in c['records'].items():
        defs[name] = _fields(spec['fields'])
        defs[name]['properties']['contract'] = {'const': selected(name)}
    defs['RealDomain'] = object_schema({'variables': base._ref(['s1.domain']),
        'variable_map': base._ref(['s1.mapping']), 'coordinates': _type('ArtifactRef')})
    for name in ('Plan', 'LaunchSchedule', 'AnalyticRecord'):
        defs[name] = copy.deepcopy(base._definitions()[name])
        defs[name]['properties']['contract'] = {'const': selected(name)}
        if name != 'AnalyticRecord':
            defs[name]['properties']['domain'] = _type('RealDomain')
        else:
            props = defs[name]['properties']
            props['cause_values'] = _type('ExactRational[2..2]')
            props['outcome_event'] = object_schema({'operator': {'const': 'gt'},
                'variable': _type('ScopedKey'), 'threshold': _type('ExactRational')})
            props['coordinate_basis'] = _type('ArtifactRef')
            defs[name]['required'].append('coordinate_basis')
            props['intervention'] = {'oneOf': [object_schema({'kind': {'const': 'remaining_mechanisms_natural'}}),
                object_schema({'kind': {'const': 'all_other_endogenous_clamped'},
                    'clamps': {'type': 'array', 'maxItems': 64, 'items': object_schema({
                        'variable': _type('ScopedKey'), 'value': _type('ExactRational')})}})]}
    return defs


@lru_cache(maxsize=32)
def _validator(shape):
    if shape not in catalog()['records'] and shape not in ('Plan', 'LaunchSchedule', 'AnalyticRecord'):
        raise ExecutionError('crucis.real_shape_not_registered')
    return Draft202012Validator({'$defs': definitions(), '$ref': '#/$defs/' + shape})


def _unique(values, code):
    if len({canonical(v) for v in values}) != len(values): raise ExecutionError(code)


def _invariants(shape, value):
    for _, item, _ in walk(value):
        if not isinstance(item, dict): continue
        if item.get('number_kind') in ('int', 'rational'):
            texts = [item['text']] if item['number_kind'] == 'int' else [item['numerator'], item['denominator']]
            if any(len(s.removeprefix('-')) > 256 for s in texts):
                raise ExecutionError('crucis.exact_arithmetic_limit')
            if item['number_kind'] == 'rational' and gcd(abs(int(item['numerator'])), int(item['denominator'])) != 1:
                raise ExecutionError('crucis.noncanonical_rational')
        if item.get('state') in ('known', 'unavailable') and 'basis' in item:
            _unique(item['basis'], 'crucis.real_duplicate_basis')
        if set(item) == {'verdict', 'reason', 'basis'}:
            _unique(item['basis'], 'crucis.real_duplicate_basis')
            if item['verdict'] in ('verified', 'rejected') and not item['basis']:
                raise ExecutionError('crucis.real_facet_basis_required')
    if shape == 'ObservationPolicy':
        if base.exact(value['quantizer']['quantum']) != QUANTUM or base.exact(value['native_parser_check']['max_abs_error']) != PARSE_BOUND:
            raise ExecutionError('crucis.real_observation_profile')
    if shape == 'CoordinateBasis':
        keys = [r['variable'] for r in value['rows']]
        _unique(keys, 'crucis.real_duplicate_coordinate')
    if shape == 'RealModel':
        if {r['role'] for r in value['roles']} != set(ROLES) or len({r['variable'] for r in value['roles']}) != 5:
            raise ExecutionError('crucis.real_role_bijection')
    if shape == 'CellTable':
        if any(abs(int(k)) > 2**42 for row in value['rows'] for k in row[1:]):
            raise ExecutionError('crucis.real_cell_index_bound')
    if shape == 'GenerationObservation' and value['result']['kind'] == 'held':
        result = value['result']
        if int(result['completed_rows']) > 1000: raise ExecutionError('crucis.real_progress_bound')
        if result['blocked_row']['state'] == 'known' and int(result['blocked_row']['value']) > 999:
            raise ExecutionError('crucis.real_row_bound')
        if result['reason'] == 'precision_cap':
            if (result['blocked_row']['state'] != 'known' or result['prefix_bits'] != {
                    **result['prefix_bits'], 'state': 'known', 'value': '256'}
                    or int(result['completed_rows']) != int(result['blocked_row']['value'])):
                raise ExecutionError('crucis.real_precision_hold_progress')
    if shape == 'InputSupplyAccount':
        _unique([r['case_slot'] for r in value['rows']], 'crucis.real_duplicate_supply_slot')
    for key in ('predecessors', 'qualification', 'change_basis', 'freeze_checks', 'publication_checks'):
        if key in value: _unique(value[key], 'crucis.real_duplicate_reference')
    if shape == 'AnalyticRecord':
        if value['cause'] == value['outcome'] or value['outcome_event']['variable'] != value['outcome']:
            raise ExecutionError('crucis.real_intervention_target')
        doses = list(map(base.exact, value['cause_values']))
        p,q = map(base.exact, value['event_probabilities'])
        if doses[0] == doses[1] or not 0 <= p <= 1 or not 0 <= q <= 1 or p-q != base.exact(value['contrast']) or p == q:
            raise ExecutionError('crucis.real_exact_response')
        clamps = value['intervention'].get('clamps', [])
        keys = [r['variable'] for r in clamps]
        if len(set(keys)) != len(keys) or set(keys) & {value['cause'], value['outcome']}:
            raise ExecutionError('crucis.real_clamp_domain')


def validate(shape, value):
    if shape not in catalog()['records'] and shape not in ('Plan', 'LaunchSchedule', 'AnalyticRecord'):
        return base.validate(shape, value)
    raw = canonical(value)
    cap = 262144 if shape == 'CellTable' else 16777216
    if len(raw) > cap: raise ExecutionError('crucis.real_record_byte_bound')
    parsed = codec.loads(raw, api.Limits())
    error = next(_validator(shape).iter_errors(parsed), None)
    if error: raise ExecutionError('crucis.real_record_grammar', '/' + '/'.join(map(str, error.absolute_path)))
    codec._semantics({'records': [], 'payload': parsed})
    _invariants(shape, parsed)
    return parsed


def loads(shape, raw):
    if type(raw) is not bytes or len(raw) > (262144 if shape == 'CellTable' else 16777216):
        raise ExecutionError('crucis.real_record_byte_bound')
    return validate(shape, codec.loads(raw, api.Limits()))


def install(payloads):
    """Opt in to these versions; default categorical registry is untouched."""
    if any(payloads.supports(selected(shape)) for shape in ('Plan','LaunchSchedule','AnalyticRecord')):
        raise ExecutionError('crucis.real_duplicate_codec_binding')
    for shape in ('Plan', 'LaunchSchedule', 'AnalyticRecord'):
        payloads.register(selected(shape), lambda value, shape=shape: validate(shape, value))


def typed(ref, shape, context):
    if shape not in ('Plan', 'LaunchSchedule', 'AnalyticRecord'): return base.typed(ref, shape, context)
    resolver = base.resolver_for(context)
    record,pid = resolver.record(ref, ref['package_id']); resolver.closure(pid)
    if record['record_type'] != 's3.typed_payload' or record['payload']['payload_contract'] != selected(shape):
        raise ExecutionError('crucis.real_typed_shape')
    return validate(shape, resolver.payload(ref, ref['package_id'], context.registry.payloads))


def artifact(ref, shape, context):
    resolver = base.resolver_for(context)
    record,pid = resolver.record(ref, ref['package_id']); resolver.closure(pid)
    if (record['record_type'] != 's1.artifact_snapshot' or record['payload']['format'].get('state') != 'known'
            or record['payload']['format']['value'] != selected(shape)):
        raise ExecutionError('crucis.real_artifact_format')
    value=loads(shape, base.artifact(ref, context))
    # Provenance is part of this capture's admission. Semantic references (in
    # particular a restricted seed) are resolved by their individual facets;
    # decoding their metadata must not fabricate access or an all-facets pass.
    for _,item,_ in walk(value['source']):
        if isinstance(item,dict) and item.get('binding')=='external' and 'target_type' in item:
            resolver.record(item,item['package_id']);resolver.closure(item['package_id'])
    return value
