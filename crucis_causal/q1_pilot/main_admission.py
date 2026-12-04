"""Main-purpose joins and actual material prerequisites, without dispatch.

DLV-08/09/10. Generic S3 still owns authority, clocks, physical effects and
durable publication. A MainPreparation never substitutes for those gates.
"""
from copy import deepcopy
import json
import weakref

from crucis_causal.continuous import packages
from crucis_causal.execution import proof_records as core
from crucis_causal.execution.model import ExecutionError, canonical, digest, qualified
from . import main_records as wire, query_policy, multi_input_population

ASSIGNMENT = {'name': 'crucis.q1.main_assignment_before_exposure', 'version': wire.VERSION}
FREEZE = {'name': 'crucis.q1.main_freeze_qualification', 'version': wire.VERSION}
_KEY = object()
_ISSUED = weakref.WeakSet()


def _require(ok, code):
    if not ok: raise ExecutionError('main.' + code)


def _value(v):
    _require(v['state'] == 'known', 'required_evidence_unavailable')
    return v['value']


def study(study_pin, resolve):
    spec = wire.validate('MainStudySpec', resolve.artifact(study_pin, 'MainStudySpec'))
    frame, pid = resolve.record(spec['frame'], 's2.selection_rule')
    _require(len(frame['payload']['inputs']) == len(spec['slots']) and
             {canonical(qualified(r, pid)) for r in frame['payload']['inputs']} ==
             {canonical(s['case_slot']) for s in spec['slots']}, 'selection_rule_membership')
    models = {}
    for s in spec['strata']:
        model = wire.SCALAR.loads('RealModel', resolve.artifact(s['source_model'], 'RealModel'))
        _require(model['family'] == s['family'], 'source_family_mismatch')
        models[s['key']] = (s, model)
    for s in spec['slots']:
        g = wire.SCALAR.loads('GenerationSpec', resolve.artifact(s['generation_spec'], 'GenerationSpec'))
        declaration, model = models[s['stratum_key']]
        _require(g['source_model'] == declaration['source_model']['artifact'], 'generation_source_mismatch')
        class_pin = core.bound_artifact(g['reference_class'], 'RealClass', resolve.read, wire.codec().formats)
        causal_class = wire.SCALAR.loads('RealClass', resolve.artifact(class_pin, 'RealClass'))
        _require(causal_class['source_model'] == g['source_model'] and causal_class['coordinates'] == g['coordinates']
                 and model['observation_policy'] == g['observation_policy'], 'reference_source_mismatch')
        _require(g['input_shape']['rows'] == '1000', 'input_shape')
    _require(resolve.blob(spec['query_policy']) == query_policy.base_query('5').encode('utf-8'), 'query_binding')
    return spec


def supply(study_pin, supply_pin, resolve, *, spec=None):
    spec = spec or study(study_pin, resolve)
    account = wire.validate('MainSupplyAccount', resolve.artifact(supply_pin, 'MainSupplyAccount'))
    _require(account['study'] == study_pin and account['audience'] == spec['audience'], 'account_binding')
    _require({m['input_key'] for m in account['members']} == {s['input_key'] for s in spec['slots']}, 'intended_frame_coverage')
    return spec, account


def occurrence(spec, study_pin, member, resolve):
    """Identity and prospectivity joins only; does not replay numerical cells."""
    _require(member['state'] == 'realized', 'input_not_realized')
    slot = next((s for s in spec['slots'] if s['input_key'] == member['input_key']), None)
    _require(slot is not None, 'input_not_planned')
    intent_pin = _value(member['intent']); emission_pin = _value(member['emission'])
    i = wire.SCALAR.loads('RealizationIntent', resolve.artifact(intent_pin, 'RealizationIntent'))
    e = wire.SCALAR.loads('InputEmission', resolve.artifact(emission_pin, 'InputEmission'))
    _require((i['intended_frame'], i['case_slot'], i['generation_spec']) ==
             (spec['frame'], slot['case_slot'], slot['generation_spec']['artifact']), 'intent_binding')
    _require(e['intent'] == intent_pin['artifact'] and e['case_revision'] == _value(member['case_revision'])
             and e['audience'] == spec['audience'], 'emission_binding')
    # Inspect seed metadata, not secret material. Numerical verification below
    # uses the separately authorized caller's read context and existing checker.
    seed_pin = core.bound_artifact(i['seed_binding'], 'SeedBinding', resolve.read, wire.codec().formats)
    seed = wire.SCALAR.loads('SeedBinding', resolve.artifact(seed_pin, 'SeedBinding'))
    _require(seed['assignment_rule'] == spec['generation_assignment']
             and study_pin['artifact'] in seed['assignment_basis'], 'fresh_assignment_binding')
    _require(seed['material']['sha256'] not in packages.FIXTURE_SEEDS, 'fixture_seed')
    order = _value(member['workflow_order'])
    _require(order['specification'] == spec['workflow_order_assignment'], 'order_assignment_binding')
    return slot, i, e


class Material:
    """Unserializable installed-verifier witness, not user-supplied pass bits."""
    __slots__ = ('study_bytes', 'member_bytes', 'emission_bytes', 'data_sha256', '__weakref__')
    def __init__(self, key, study_pin, member, emission, data_sha256):
        _require(key is _KEY, 'installed_verifier_required')
        for name, value in [('study_bytes', canonical(study_pin)), ('member_bytes', canonical(member)),
                            ('emission_bytes', canonical(emission)), ('data_sha256', data_sha256)]:
            object.__setattr__(self, name, value)
        _ISSUED.add(self)
    def __setattr__(self, *args): raise AttributeError('immutable main material witness')


def verify_material(study_pin, supply_pin, input_key, *, read, commit, accepted_checker,
                    assignment_checks, orders):
    """Actual existing independent checker/publication path, plus main joins."""
    resolve = wire.resolver(read)
    spec, account = supply(study_pin, supply_pin, resolve)
    member = next((m for m in account['members'] if m['input_key'] == input_key), None)
    _require(member is not None, 'input_not_planned')
    slot, intent, emission = occurrence(spec, study_pin, member, resolve)
    _require(isinstance(orders, multi_input_population.OrderEvidenceIndex), 'installed_order_index_required')
    order = _value(member['workflow_order']); orders.qualify(order, slot['case_slot'])
    _require(bool(assignment_checks), 'prospectivity_unestablished')
    for check in assignment_checks:
        packages.positive(check, ASSIGNMENT, [study_pin['artifact'], _value(member['intent'])['artifact'],
                          intent['seed_binding'], order['capture'], order['material']['artifact']], read)
    actual = packages.verify_emission_detailed(_value(member['emission'])['artifact'], read,
        commit=commit, accepted_checker=accepted_checker, scope='released_benchmark', record_codec=wire.SCALAR)
    _require(actual.scope == 'released_benchmark' and actual.material.all_verified
             and actual.data_sha256 == emission['data']['sha256'], 'material_unqualified')
    return Material(_KEY, study_pin, member, emission, actual.data_sha256)


def transition(previous_pin, previous, current):
    """Validate an append-only account successor; actual commit remains S3's."""
    before = wire.validate('MainSupplyAccount', previous)
    after = wire.validate('MainSupplyAccount', current)
    _require(previous_pin.get('payload_format') == wire.selected('MainSupplyAccount')
             and previous_pin.get('content_digest') == digest(canonical(before)), 'history_pin')
    _require(before['id'] != after['id'], 'history_record_identity')
    _require(before['study'] == after['study'] and before['audience'] == after['audience'], 'history_scope_change')
    _require(previous_pin in after['predecessors'] and bool(after['change_basis']), 'history_basis')
    old = {m['input_key']: m for m in before['members']}
    new = {m['input_key']: m for m in after['members']}
    _require(old.keys() == new.keys(), 'history_population_change')
    for key, a in old.items():
        b = new[key]
        for field in ('intent', 'emission', 'case_revision', 'workflow_order'):
            if a[field]['state'] == 'known':
                _require(b[field] == a[field], 'history_identity_change')
        _require(a['state'] != 'realized' or b == a, 'realized_history_change')
        _require(a['state'] != 'held' or b['state'] != 'planned', 'held_history_erased')
    return after


def prepare(study_pin, supply_pin, input_key, *, read, materials, header,
            main_freeze, freeze_checks):
    """Prepare ONE input only after its entire six-member tranche qualifies.

    All thirty assigned units remain in supply. Other held tranches never
    disappear or change the target population. Dispatch still requires S3.
    """
    resolve = wire.resolver(read)
    spec, account = supply(study_pin, supply_pin, resolve)
    slots = {s['input_key']: s for s in spec['slots']}
    _require(input_key in slots, 'input_not_planned')
    _require(main_freeze['state'] == 'known' and bool(freeze_checks), 'main_freeze_required')
    freeze = main_freeze['value']; resolve.blob(freeze)
    for check in freeze_checks:
        packages.positive(check, FREEZE, [study_pin['artifact'], freeze['artifact']], read)
    members = {m['input_key']: m for m in account['members']}
    tranche = slots[input_key]['tranche']
    required = {k for k, s in slots.items() if s['tranche'] == tranche}
    observed = {}
    for material in materials:
        _require(isinstance(material, Material) and material in _ISSUED, 'actual_material_required')
        member = json.loads(material.member_bytes); key = member['input_key']
        _require(material.study_bytes == canonical(study_pin) and key in members and
                 material.member_bytes == canonical(members[key]), 'material_context_mismatch')
        _require(key not in observed, 'duplicate_material')
        observed[key] = material
    _require(required <= observed.keys(), 'six_member_release_held')
    for key in required:
        occurrence(spec, study_pin, members[key], resolve)
    selected = observed[input_key]; e = json.loads(selected.emission_bytes)
    _require(e['data']['sha256'] == selected.data_sha256, 'selected_material_mismatch')
    # The same captured-byte resolver checks data identity and charges it once.
    data = {'artifact': e['data']['artifact'],
            **core.bound_blob(e['data']['artifact'], read)}
    _require(digest(resolve.blob(data))['value'] == selected.data_sha256, 'selected_data_changed')
    result = {**deepcopy(header), 'study': study_pin, 'supply': supply_pin,
        'selected': [{'input_key': input_key, 'emission': _value(members[input_key]['emission']),
                      'case_revision': e['case_revision'], 'data': data,
                      'workflow_order': _value(members[input_key]['workflow_order'])}],
        'work_ns': '110000000000', 'total_ns': '120000000000',
        'main_freeze': deepcopy(main_freeze), 'qualification': list(freeze_checks),
        'dispatch_authority': 'not_conferred', 'frontier': account['frontier'], 'audience': account['audience']}
    return wire.validate('MainPreparation', result)
