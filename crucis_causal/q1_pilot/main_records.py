"""Closed prospective Q1 main-frame records; metadata confers no authority.

DLV-08/09/10. Separate from the immutable six-input development contracts.
The main frame retains all thirty intended units, including held generation.
"""
from copy import deepcopy
from functools import lru_cache

from crucis_causal.continuous import recipes, records, multi_input_records as legacy
from crucis_causal.execution import proof_records as core
from crucis_causal.execution.model import ExecutionError, canonical

VERSION = '1.0.0'
SCALAR = records.for_profile(recipes.DIVERSE)
FAMILIES = (recipes.CHAIN, recipes.BRANCH, recipes.COLLIDER)
ARMS = ('stock_B0', 'delivery_B0', 'stock_B1', 'delivery_B1',
        'stock_H0', 'delivery_H0', 'stock_H1', 'delivery_H1')
SHAPES = {
    'MainStratum': {'key': 'ScopedKey', 'family': 'ScopedKey',
                    'source_model': 'BoundArtifact<RealModel>', 'weight': 'ExactRational'},
    'MainSlot': {'input_key': 'UUID', 'case_slot': 'Ref<s2.case_slot>',
                 'tranche': 'PositiveIntText', 'stratum_key': 'ScopedKey',
                 'draw_ordinal': 'PositiveIntText', 'weight': 'ExactRational',
                 'generation_spec': 'BoundArtifact<GenerationSpec>'},
    'MainOccurrence': {'input_key': 'UUID', 'state': 'Enum<planned|held|realized>',
                       'intent': 'O<BoundArtifact<RealizationIntent>>',
                       'emission': 'O<BoundArtifact<InputEmission>>',
                       'case_revision': 'O<Ref<s2.case_revision>>',
                       'workflow_order': 'O<OrderBinding>',
                       'evidence': 'Ref[0..64]', 'reason': 'Code'},
    'MainSelection': {'input_key': 'UUID', 'emission': 'BoundArtifact<InputEmission>',
                      'case_revision': 'Ref<s2.case_revision>', 'data': 'BoundBlob',
                      'workflow_order': 'OrderBinding'},
}
BODIES = {
    'MainStudySpec': {
        'purpose': 'Literal<main_study>', 'scope': 'Literal<released_benchmark>',
        'frame': 'Ref<s2.selection_rule>', 'strata': 'MainStratum[3..3]',
        'slots': 'MainSlot[30..30]', 'generation_assignment': 'Ref<s2.randomization_spec>',
        'workflow_order_assignment': 'Ref<s2.randomization_spec>',
        'query_policy': 'BoundBlob', 'allowance_minutes': 'Literal<5>',
        'arms': 'ScopedKey[8..8]', 'replacement': 'Literal<none>',
        'population': 'Literal<all_thirty_intended>',
        'batching': 'Literal<five_six_member_tranches>',
        'held_generation': 'Literal<retain_in_intended_population>',
        'frontier': 'Ref<s3.frontier>', 'audience': 'Ref<s3.audience>',
    },
    'MainSupplyAccount': {
        'study': 'BoundArtifact<MainStudySpec>', 'members': 'MainOccurrence[30..30]',
        'frontier': 'Ref<s3.frontier>', 'audience': 'Ref<s3.audience>',
    },
    'MainPreparation': {
        'study': 'BoundArtifact<MainStudySpec>', 'supply': 'BoundArtifact<MainSupplyAccount>',
        'selected': 'MainSelection[1..1]',
        'work_ns': 'Literal<110000000000>', 'total_ns': 'Literal<120000000000>',
        'main_freeze': 'O<BoundBlob>', 'qualification': 'Ref<s3.assessment>[1..64]',
        'dispatch_authority': 'Literal<not_conferred>',
        'frontier': 'Ref<s3.frontier>', 'audience': 'Ref<s3.audience>',
    },
}


def selected(shape):
    import re
    if shape not in BODIES: raise ExecutionError('main.unknown_record')
    name = re.sub(r'(?<!^)(?=[A-Z])', '_', shape).lower()
    return {'name': 'crucis.q1.' + name, 'version': VERSION}


@lru_cache(maxsize=1)
def codec():
    shapes = deepcopy(legacy.codec().shapes)
    shapes.update(SHAPES)
    formats = {**deepcopy(legacy.codec().formats), **{k: selected(k) for k in BODIES}}
    for k in ('RealModel', 'RealClass', 'GenerationSpec', 'RealizationIntent', 'InputEmission', 'SeedBinding'):
        formats[k] = SCALAR.selected(k)
    for name, body in BODIES.items():
        shapes[name] = {'id': 'UUID', 'contract': 'Contract', 'source': 'Source',
                        'predecessors': 'BoundArtifact<' + name + '>[0..64]',
                        'change_basis': 'Ref[0..64]', **body}
    return core.PayloadCodec(shapes, formats, record_shapes=BODIES)


def _unique(values, code):
    if len({canonical(v) for v in values}) != len(values): raise ExecutionError(code)


def validate(shape, value):
    if shape not in BODIES and shape not in SHAPES:
        raise ExecutionError('main.unknown_record')
    v = codec().validate(shape, value)
    if shape in BODIES:
        _unique(v['predecessors'], 'main.duplicate_history')
        _unique(v['change_basis'], 'main.duplicate_history')
    if shape == 'MainStudySpec':
        if tuple(v['arms']) != ARMS: raise ExecutionError('main.arm_set')
        _unique([s['key'] for s in v['strata']], 'main.duplicate_stratum')
        _unique([s['source_model'] for s in v['strata']], 'main.duplicate_source')
        if set(s['family'] for s in v['strata']) != set(FAMILIES):
            raise ExecutionError('main.source_roster')
        if any(core.stage.exact(s['weight']) != core.stage.exact(_number(1, 3)) for s in v['strata']):
            raise ExecutionError('main.stratum_weight')
        _unique([s['input_key'] for s in v['slots']], 'main.duplicate_occurrence')
        _unique([s['case_slot'] for s in v['slots']], 'main.duplicate_case_slot')
        keys = {s['key'] for s in v['strata']}
        if any(s['stratum_key'] not in keys or not 1 <= int(s['tranche']) <= 5 or
               not 1 <= int(s['draw_ordinal']) <= 10 or
               core.stage.exact(s['weight']) != core.stage.exact(_number(1, 30)) for s in v['slots']):
            raise ExecutionError('main.slot_allocation')
        for key in keys:
            rows = [s for s in v['slots'] if s['stratum_key'] == key]
            if {int(s['draw_ordinal']) for s in rows} != set(range(1, 11)) or len(rows) != 10:
                raise ExecutionError('main.draw_allocation')
            for t in range(1, 6):
                if {int(s['draw_ordinal']) for s in rows if int(s['tranche']) == t} != {2*t-1, 2*t}:
                    raise ExecutionError('main.tranche_allocation')
    if shape == 'MainSupplyAccount':
        _unique([m['input_key'] for m in v['members']], 'main.duplicate_occurrence')
        intents=[]; emissions=[]; cases=[]; orders=[]
        for m in v['members']:
            states = [m[k]['state'] == 'known' for k in ('intent', 'emission', 'case_revision')]
            if m['state'] == 'planned' and (any(states) or m['evidence']):
                raise ExecutionError('main.planned_has_effect')
            if m['state'] == 'held' and (states[1] or states[2] or not m['evidence']):
                raise ExecutionError('main.held_evidence')
            if m['state'] == 'realized' and (not all(states) or not m['evidence'] or m['workflow_order']['state']!='known'):
                raise ExecutionError('main.realization_incomplete')
            for k, target in [('intent',intents),('emission',emissions),('case_revision',cases)]:
                if m[k]['state']=='known': target.append(m[k]['value'])
            if m['workflow_order']['state']=='known': orders.append(m['workflow_order']['value']['capture'])
        for items in (intents, emissions, cases, orders): _unique(items, 'main.reused_occurrence')
    return v


def _number(a, b):
    return {'number_kind': 'rational', 'numerator': str(a), 'denominator': str(b)}


def loads(shape, raw): return validate(shape, codec().loads(shape, raw))
def dumps(shape, value): return codec().dumps(shape, validate(shape, value))


class Resolver(legacy._VariantResolver):
    """Use the caller's shared, bounded read context without legacy dispatch."""
    def artifact(self, pin, shape):
        return core.BoundResolver.artifact(self, pin, shape)

    def record(self, ref, kind):
        record, pid = core.stage.resolver_for(self.read).record(ref, ref['package_id'])
        for view in core.stage.resolver_for(self.read).closure(pid):
            self._charge(view.package_id, view.source_bytes, self.packages)
        if record['record_type'] != kind: raise ExecutionError('main.reference_role')
        return record, pid


def resolver(read): return Resolver(read, codec())


def install(payloads):
    if any(payloads.supports(selected(k)) for k in BODIES):
        raise ExecutionError('main.duplicate_codec_binding')
    for k in BODIES:
        payloads.register(selected(k), lambda v, k=k: validate(k, v))
