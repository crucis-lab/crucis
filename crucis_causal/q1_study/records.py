"""Closed study payloads on existing S1/S2/S3 carriers (ST00)."""
from copy import deepcopy
from functools import lru_cache
import re

from crucis_causal.execution import proof_records as core
from crucis_causal.execution.model import ExecutionError, canonical

VERSION = '1.0.0'
PURPOSE = 'Enum<controlled_fixture|raw_intake|main_study>'
PRODUCTS = ('copilot_stock', 'copilot_delivery', 'matmcd_azure', 'pc', 'ges',
            'fci', 'gies', 'causaliq', 'pywhy', 'vashishtha', 'acdb', 'archive')
SHAPES = {
    'Slot': {'key': 'ScopedKey', 'subject': 'Ref<s2.case_slot>', 'unit': 'ScopedKey',
             'view': 'ScopedKey', 'control': 'O<ScopedKey>', 'source': 'BoundBlob'},
    'Observation': {'state': 'Enum<planned|held|realized>', 'key': 'ScopedKey',
                    'material': 'O<BoundBlob>', 'evidence': 'Ref[0..64]', 'reason': 'Code'},
}
BODIES = {
    'StudyLaneSpec': {'purpose': PURPOSE, 'lane': 'Enum<core|harder|frontier|measured|fixed>',
        'frame': 'Ref<s2.selection_rule>', 'slots': 'Slot[1..512]',
        'products': 'ScopedKey[1..12]', 'assignment': 'Ref<s2.randomization_spec>',
        'query': 'BoundBlob', 'replacement': 'Literal<none>',
        'dispatch_authority': 'Literal<not_conferred>'},
    'MaterialSpec': {'purpose': PURPOSE, 'origin': 'BoundBlob', 'member': 'ScopedKey',
        'rows': 'PositiveIntText', 'columns': 'ScopedKey[1..50]', 'projection': 'BoundBlob',
        'license': 'BoundBlob', 'actual': 'O<BoundBlob>',
        'numerical_policy': 'Enum<core_interval|conventional_binary64|measured>'},
    'RealizationAccount': {'purpose': PURPOSE, 'lane': 'BoundArtifact<StudyLaneSpec>',
        'members': 'Observation[1..512]', 'assignment': 'Ref<s2.randomization_spec>'},
    'ReferenceBasis': {'question': 'Ref<s2.requirement>',
        'level': 'Enum<full_direct|observed_ancestral|measurement|selected_law|temporal|equilibrium|named_network>',
        'model_class': 'ScopedKey', 'assumptions': 'ScopedKey[0..64]',
        'derivation': 'BoundBlob', 'countermodels': 'BoundBlob[0..16]',
        'positive': 'ScopedKey[0..4096]', 'negative': 'ScopedKey[0..4096]',
        'unknown': 'ScopedKey[0..4096]', 'available_information': 'BoundBlob',
        'cutoff': 'Ref<s3.frontier>'},
    'QualifiedCase': {'purpose': PURPOSE, 'lane': 'BoundArtifact<StudyLaneSpec>',
        'slot': 'ScopedKey', 'material': 'BoundArtifact<MaterialSpec>',
        'reference': 'BoundArtifact<ReferenceBasis>', 'product': 'ScopedKey',
        'qualification': 'Ref<s3.assessment>[1..64]',
        'dispatch_authority': 'Literal<not_conferred>'},
    'MeasurementBinding': {'output': 'Ref<s1.output>', 'question': 'Ref<s2.requirement>',
        'execution': 'Ref<s3.attempt>', 'reference': 'BoundArtifact<ReferenceBasis>',
        'criterion': 'ScopedKey', 'scope': 'BoundBlob', 'closure': 'Ref<s3.assessment>[1..64]'},
}


def selected(shape):
    if shape not in BODIES:
        raise ExecutionError('study.unknown_shape')
    return {'name': 'crucis.q1_study.' + re.sub(r'(?<!^)(?=[A-Z])', '_', shape).lower(),
            'version': VERSION}


@lru_cache(maxsize=1)
def codec():
    shapes = deepcopy(SHAPES)
    formats = {name: selected(name) for name in BODIES}
    for name, body in BODIES.items():
        shapes[name] = {'id': 'UUID', 'contract': 'Contract', 'source': 'Source',
            'predecessors': 'BoundArtifact<' + name + '>[0..64]', 'change_basis': 'Ref[0..64]',
            'audience': 'Ref<s3.audience>', **body}
    return core.PayloadCodec(shapes, formats, record_shapes=BODIES)


def _unique(values):
    if len({canonical(v) for v in values}) != len(values):
        raise ExecutionError('study.duplicate_identity')


def validate(shape, value):
    v = codec().validate(shape, value)
    if shape in BODIES:
        _unique(v['predecessors']); _unique(v['change_basis'])
    if shape == 'StudyLaneSpec':
        _unique([s['key'] for s in v['slots']]); _unique([s['subject'] for s in v['slots']])
        _unique(v['products'])
        if not set(v['products']) <= set(PRODUCTS): raise ExecutionError('study.product')
        expected = {'core': 30, 'harder': 18, 'frontier': 24, 'measured': 7, 'fixed': 10}
        if v['purpose'] != 'controlled_fixture' and len(v['slots']) != expected[v['lane']]:
            raise ExecutionError('study.frame_size')
        by_key = {s['key']: s for s in v['slots']}
        for s in v['slots']:
            c = s['control']
            if c['state'] == 'known':
                if c['value'] not in by_key or c['value'] == s['key'] or by_key[c['value']]['unit'] != s['unit']:
                    raise ExecutionError('study.control_scope')
                chain = {s['key']}; key = c['value']
                while True:
                    if key in chain: raise ExecutionError('study.control_cycle')
                    chain.add(key); p = by_key[key]['control']
                    if p['state'] != 'known': break
                    key = p['value']
    if shape == 'MaterialSpec':
        _unique(v['columns'])
        if int(v['rows']) > 2000: raise ExecutionError('study.material_rows')
    if shape == 'RealizationAccount':
        _unique([m['key'] for m in v['members']])
        for m in v['members']:
            if ((m['state'] == 'realized') != (m['material']['state'] == 'known') or
                (m['state'] != 'planned' and not m['evidence']) or
                (m['state'] == 'planned' and m['evidence'])):
                raise ExecutionError('study.supply_state')
    if shape == 'ReferenceBasis':
        all_keys = v['positive'] + v['negative'] + v['unknown']; _unique(all_keys)
    if shape == 'QualifiedCase' and v['product'] not in PRODUCTS:
        raise ExecutionError('study.product')
    return v


def loads(shape, raw): return validate(shape, codec().loads(shape, raw))
def dumps(shape, value): return codec().dumps(shape, validate(shape, value))


def schema():
    definitions = core.definitions(codec().shapes, codec().formats)
    for name in BODIES:
        definitions[name]['properties']['contract'] = {'const': selected(name)}
    return {'$schema': 'https://json-schema.org/draft/2020-12/schema', '$defs': definitions,
            'oneOf': [{'$ref': '#/$defs/' + name} for name in BODIES]}


class Resolver(core.BoundResolver):
    def record(self, ref, kind):
        r, pid = core.stage.resolver_for(self.read).record(ref, ref['package_id'])
        for view in core.stage.resolver_for(self.read).closure(pid):
            self._charge(view.package_id, view.source_bytes, self.packages)
        if r['record_type'] != kind: raise ExecutionError('study.reference_role')
        return r, pid


def resolver(read): return Resolver(read, codec())


def install(payloads):
    for name in BODIES:
        if payloads.supports(selected(name)): raise ExecutionError('study.duplicate_codec')
    for name in BODIES: payloads.register(selected(name), lambda v, n=name: validate(n, v))
