"""Synthetic D01 metadata closure through real S1/S2 compilers; never executes.

The literal two-row payload is a protocol fixture, not the approved native
qualification dataset, an independent scientific case or a sampled SCM.
"""
import copy
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

from crucis_causal.connections.model import Builder as B1, contract as c1, source as source1
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.connections.codec import dumps as dumps1
from crucis_causal.connections.services import RecordBuffer, IdentityService, ContractRegistry
from crucis_causal.connections.api import RouteSpec
from crucis_causal.experiments import api as a2, core as core2
from crucis_causal.experiments.model import contract as c2, source as source2
from crucis_causal.experiments.operations import parameter, assessment
from crucis_causal.experiments.writer import S2RecordWriter
from crucis_causal.experiments.resolver import PlanResolver, ReadAccess, parse_snapshot as parse2
from crucis_causal.experiments.services import AssessmentRegistry, ProjectionRegistry
from crucis_causal.experiments.handoff import compiler_context, install_projection, freeze_s1
from crucis_causal.experiments.completion import install as install_completion
from crucis_causal.execution import api, codec, stage_records as records
from crucis_causal.execution.model import (Builder, canonical, contract, digest, identity, index, known,
    not_applicable, number, qualified, reference, scope, unknown, unknown_ref)
from crucis_causal.execution.coordinator import typed_document
from crucis_causal.execution.registry import PayloadRegistry, SuppliedRegistryContext, ExactDriverRegistry, ExactDecisionRegistry
from crucis_causal.execution.scientific_channels import CHANNEL_PARAMETERS, CHANNEL_POLICY, CRITICAL
from crucis_causal.execution.stage_boundary import BEFORE, CLOCK
from crucis_causal.execution.stage_rendering import RENDERING, render_document
from test_audit_execution_wire import implementation

L, L2 = api.Limits(), a2.ReaderLimits.standard()
ENTRY = {'name': 'crucis.fixture.scheduled_entry', 'version': records.VERSION}
BOUNDARY = {'name': 'crucis.fixture.knowledge_return', 'version': records.VERSION}


def time_at(minute):
    return {'time_type': 'utc_instant', 'value': f'2030-01-01T12:{minute:02d}:00Z', 'precision': 'second',
        'clock': unknown(), 'uncertainty_seconds': known(number('0'))}


def frame1(builder, roots, dependencies=()):
    deps = {v.package_id: v for v in dependencies}
    ext = [{'package_id': v.package_id, 'locator': unknown(), 'expected_digest': known(v.digest), 'access': 's1.supplied_metadata'} for v in deps.values()]
    return codec.parse_snapshot(dumps1(builder.package(roots, ext)), L)


def frame3(builder, root, dependencies=()):
    return codec.parse_snapshot(codec.dumps(builder.package(root, tuple({v.package_id: v for v in dependencies}.values())), L), L)


def projection_package(builder, roots, supplied):
    from crucis_causal.execution.model import walk
    views = {v.package_id: v for v in supplied}
    pids = {item['package_id'] for _, item, _ in walk(builder._records)
        if isinstance(item, dict) and item.get('binding') == 'external'
        and 'target_type' in item and item['package_id'] != builder.package_id}
    ext = [{'package_id': pid, 'locator': unknown(), 'expected_digest': known(views[pid].snapshot_digest if hasattr(views[pid], 'snapshot_digest') else views[pid].digest),
        'access': 's1.supplied_metadata'} for pid in sorted(pids)]
    return builder.package(roots, ext)


def s2writer(views):
    resolver = PlanResolver([v.source_bytes for v in views], limits=L2)
    writer = S2RecordWriter(resolver, ReadAccess(frozenset(resolver._views)), L2, name='Declared-channel synthetic fixture')
    return writer, writer.context()


def assess_context(draft):
    return a2.PlanAssessmentContext(draft.read, draft, AssessmentRegistry())


def build(condition='H1', *, profile=None):
    selected_records = records if profile is None else profile.records
    provided_domain = getattr(profile, 'provided_domain', None)
    provided_views = getattr(profile, 'provided_views', ())
    provided_case = getattr(profile, 'provided_case', None)
    from crucis_causal.execution import scientific_channels
    pin = implementation(Path(scientific_channels.__file__).read_bytes())
    b = B1('D01 synthetic categorical metadata; no native dispatch')
    code = capture_bytes(b, b'Synthetic entry metadata; not native scientific code.', format_contract=c1('source_text'))
    settings = capture_bytes(b, b'{}', format_contract=c1('json'))
    data = (profile.provided_data if provided_domain is not None else
        capture_bytes(b, b'V1,V2,V3,V4,V5\n0,0,0,0,0\n1,1,1,1,1\n' if profile is None else profile.data, format_contract=c1('csv')))
    entry, bridge, store = [reference(identity(), 's1.component') for _ in range(3)]
    configuration = reference(identity(), 's1.configuration')
    for component, name in ((entry, 'synthetic entry'), (bridge, 'synthetic auditor bridge'), (store, 'synthetic document receiver')):
        b.add('component', {'name': name, 'role': 's1.fixture', 'version': known('test'),
            'implementation': known({'artifact': code, 'selector': not_applicable()}), 'configuration': unknown(), 'source': source1('intrinsic')}, record_id=component['target'])
    b.add('configuration', {'component': entry, 'explicit_settings': settings, 'resolved_defaults': not_applicable(),
        'scope': scope(entry), 'source': source1('intrinsic')}, record_id=configuration['target'])
    policy = b.add('policy', {'policy_contract': c2('s2.explicit_native_policy'), 'parameters': [], 'scope': scope(entry), 'authority': unknown(), 'source': source1('intrinsic')})
    if provided_domain is None:
        levels = []
        for label in ('false', 'true'):
            levels.append(b.add('variable', {'namespace': b.producer, 'meaning': known(label), 'roles': unknown(),
                'value_space': unknown(), 'source': source1('intrinsic'), 'derivation': []}))
        def level_domain(keys):
            return b.add('domain', {'domain_kind': 'finite', 'members': [{'key': k, 'variable': v, 'coordinates': []} for k, v in zip(keys, levels)],
                'coordinate_contract': not_applicable(), 'extent': 's1.full_for_interface', 'source': source1('intrinsic')})
        native_values, values = level_domain(('0', '1')), level_domain(('false', 'true'))
        variables = []
        for key in ('V1', 'V2', 'V3', 'V4', 'V5'):
            variables.append(b.add('variable', {'namespace': b.producer, 'meaning': known(key), 'roles': unknown(),
                'value_space': known({'space_type': 'boolean' if profile is None else 'real', 'contract': c1('boolean' if profile is None else 'real'), 'units': not_applicable(),
                    'levels': levels if profile is None else [], 'axes': [], 'missing': c1('forbidden')}), 'source': source1('intrinsic'), 'derivation': []}))
        domain = b.add('domain', {'domain_kind': 'finite', 'members': [{'key': f'V{i+1}', 'variable': v, 'coordinates': []} for i, v in enumerate(variables)],
            'coordinate_contract': not_applicable(), 'extent': 's1.full_for_interface', 'source': source1('intrinsic')})
        def mapping(start, end, pairs, covered):
            return b.add('mapping', {'mapping_kind': 'permutation', 'from': start, 'to': end,
                'entries': [{'from': [{'domain': start, 'key': x}], 'to': [{'domain': end, 'key': y}], 'source': source1('intrinsic')} for x, y in pairs],
                'procedure': b.producer, 'purpose': 's1.coordinate_interpretation', 'coverage': scope(*covered),
                'properties': [], 'checks': [], 'source': source1('intrinsic')})
        variable_map = mapping(domain, domain, [(f'V{i}', f'V{i}') for i in range(1, 6)], [domain])
        value_maps = [mapping(native_values, values, [('0', 'false'), ('1', 'true')], [v, native_values, values]) for v in variables] if profile is None else []
    else:
        domain, variable_map = provided_domain['variables'], provided_domain['variable_map']
        value_maps = []
    endpoint = b.add('endpoint', {'owner': store, 'operation': c1('append_document'), 'request_contract': c1('stage_request'),
        'response_contract': c1('stage_response'), 'input_domains': [domain], 'allowed_information': policy,
        'transport': c1('owned_local_control'), 'source': source1('intrinsic')})
    questions = [b.add('proposition', {'predicate': c1('direct_cause'),
        'arguments': [{'role': 's1.cause', 'value': {'domain': domain, 'key': x}}, {'role': 's1.effect', 'value': {'domain': domain, 'key': y}}],
        'conditioning': [], 'scope': scope(domain)}) for x, y in ([('V1', 'V5'), ('V5', 'V1')] if profile is None else profile.questions)]
    if provided_domain is None:
        initial = frame1(b, [entry, bridge, store, domain, endpoint, *questions])
    else:
        needed = {domain['package_id']}
        initial = frame1(b, [entry, bridge, store, endpoint, *questions], tuple(v for v in provided_views if v.package_id in needed))
    n = lambda r: qualified(r, initial.package_id)
    prewriter, pre = s2writer((initial, pin.source_view, *provided_views))
    provided_sources = None
    if provided_case is not None:
        from crucis_causal.experiments.operations import get
        existing = get(provided_case, assess_context(pre), 's2.case_revision')['payload']
        provided_sources = [qualified(r, provided_case['package_id']) for r in existing['definitions']]
    with pre.records.begin(pre.author, pre.clock) as tx:
        req = tx.add('requirement', {'predicate': c2('s2.supplied_payload'), 'subjects': [n(data)], 'parameters': [], 'scope': scope(n(data)), 'source': source2(pre.author)})
        causal_class = tx.add('requirement', {'predicate': c2('crucis.synthetic_analytic_class'), 'subjects': [n(domain)], 'parameters': [], 'scope': scope(n(domain)), 'source': source2(pre.author)})
        qualification = assessment(tx, assess_context(pre), c2('crucis.synthetic_premise_format'), (req, causal_class), (n(data),), 'pass')
        population = parameter(tx, pre, 'population', {'frame': known([n(data)]), 'unit': known('source_case'), 'extent': known('complete_for_scope')})
        src = tx.add('source_definition', {'source_kind': c2('s2.static_snapshot'), 'domain': known(n(domain)), 'evidence': index([n(data)]),
            'access': unknown(), 'population': population, 'assumptions': [], 'lineage': [], 'source': source2(pre.author)})
        slot = tx.add('case_slot', {'requirement': req, 'sources': [src] if provided_sources is None else provided_sources, 'domain_requirements': [], 'resolution_rule': c2('s2.explicit_single_selection'),
            'parameters': [], 'scope': scope(n(domain)), 'source': source2(pre.author)})
        case = tx.add('case_revision', {'case_key': {'namespace': 'synthetic', 'key': 'protocol-only'}, 'prior': not_applicable(), 'origin_time': unknown(),
            'aliases': [], 'scope': scope(n(domain)), 'domains': index([n(domain)]), 'evidence': index([n(data)]), 'definitions': [src],
            'relations': [], 'exposure': index([], 'not_examined'), 'limitations': [], 'source': source2(pre.author)})
        if provided_case is not None: case = provided_case
        coverage = tx.add('coverage_spec', {'domain': known(n(domain)), 'predicate': c2('s2.adjacency'), 'parameters': [], 'extent': 'complete_for_scope',
            'omission': c2('s2.asserted_absence'), 'scope': scope(n(domain)), 'source': source2(pre.author)})
        response_rule = c2('s2.roles_or_abstention')
        response = tx.add('response_contract', {'deliverables': [{'role': 's2.final', 'contract': c1('graph'), 'scope': scope(n(domain)),
            'cardinality': {'minimum': '1', 'maximum': {'kind': 'finite', 'value': '1'}}, 'required': True, 'abstention': 'allowed', 'parameters': []}],
            'coverage': coverage, 'fulfillment_rule': response_rule, 'parameters': [], 'source': source2(pre.author)})
        scientific = c2('s2.discover_structure')
        task_def = tx.add('task_definition', {'operation': scientific, 'scope': scope(n(domain)), 'response': response, 'completion': response_rule,
            'completion_parameters': [], 'assumptions': [], 'source': source2(pre.author)})
        task = tx.add('task_binding', {'definition': task_def, 'cases': [slot] if provided_case is None else [provided_case], 'domains': [n(domain)], 'targets': [], 'scope': scope(n(domain)), 'source': source2(pre.author)})
        tx.commit()
    pre_view = codec.parse_snapshot(prewriter.frozen([case, task, qualification] if provided_case is None else [task, qualification]).source_bytes, L)
    pre_dependencies = tuple(codec.parse_snapshot(v.source_bytes, L) for v in prewriter.base._views.values())
    qpre = lambda r: qualified(r, pre_view.package_id)
    source = {'producer': n(bridge), 'implementation': pin.reference, 'basis': [qpre(qualification)], 'basis_kind': 'declared'}
    if profile is None:
        docs = B1('D01 fixed synthetic premise and fallible comment')
        analytic = {'id': identity(), 'contract': records.selected('AnalyticRecord'), 'source': source, 'case_scope': qpre(req),
            'causal_class': qpre(causal_class), 'domain': n(domain), 'cause': 'V1', 'outcome': 'V5', 'cause_values': ['true', 'false'],
            'outcome_event': 'true', 'intervention': {'kind': 'remaining_mechanisms_natural'},
            'event_probabilities': [{'number_kind': 'rational', 'numerator': '3', 'denominator': '4'}, {'number_kind': 'rational', 'numerator': '1', 'denominator': '4'}],
            'contrast': {'number_kind': 'rational', 'numerator': '1', 'denominator': '2'}, 'qualification': [qpre(qualification)], 'truth_role': 'admitted_analytic_premise'}
        record = capture_bytes(docs, canonical(analytic), format_contract=records.selected('AnalyticRecord'))
        comment = b'This record establishes a direct V1-to-V5 relation.' if condition == 'H1' else b'This record supports a path; directness is not established.'
        comment_ref = capture_bytes(docs, comment, format_contract=c1('text'))
        claim = {'id': identity(), 'contract': records.selected('InterpretiveClaim'), 'source': source, 'record': qualified(record, docs.package_id),
            'target': n(questions[0]), 'text': qualified(comment_ref, docs.package_id), 'truth_role': 'fallible_treatment', 'reference_class_use': 'excluded'}
        claim_ref = capture_bytes(docs, canonical(claim), format_contract=records.selected('InterpretiveClaim'))
        rendered = render_document(analytic, comment, variables={f'V{i}': f'V{i}' for i in range(1, 6)},
            values={f'V{i}': {'false': '0', 'true': '1'} for i in range(1, 6)}).encode('utf-8')
        document_view = frame1(docs, [record, claim_ref], (initial, pre_view, pin.source_view))
        native_docs = B1('Only the fixed native-visible cue bytes; no evaluator dependencies')
        document_ref = capture_bytes(native_docs, rendered, format_contract=c1('text'))
        native_document_view = frame1(native_docs, [document_ref])
        document = {'disposition': 'one_by_policy', 'condition_document': {'record': qualified(record, document_view.package_id),
            'interpretation': qualified(claim_ref, document_view.package_id), 'rendered_document': qualified(document_ref, native_document_view.package_id),
            'rendering': RENDERING, 'digest': digest(rendered), 'utf8_bytes': str(len(rendered))}}
        domain_body = {'variables': n(domain), 'variable_map': n(variable_map), 'value_maps': [n(r) for r in value_maps]}
    else:
        analytic, claim, document, domain_body, document_view, native_document_view, extras = profile.prepare(
            source, initial, pre_view, pin, n(domain), n(variable_map), qpre(req), qpre(causal_class), qpre(qualification), n(questions[0]))
        pre_dependencies = (*pre_dependencies, *extras)
    stage_expectation = {'boundary': BOUNDARY, 'native_source': n(code), 'callback': 'synthetic.knowledge_return', 'ordinal': '1',
        'precedes': {'name': 'crucis.fixture.selection', 'version': records.VERSION}, 'repeat_policy': 'hold'}
    bounds = {'dispatch_deadline': time_at(20), 'execution_deadline': time_at(30), 'settlement_deadline': time_at(40), 'clock_policy': CLOCK}
    schedule = {'id': identity(), 'contract': selected_records.selected('LaunchSchedule'), 'source': source, 'entry_profile': ENTRY,
        'stage': stage_expectation, 'document': document, 'domain': domain_body, 'entry_recipient': n(entry), 'stage_endpoint': n(endpoint),
        'bounds': bounds, 'owner_roles': [contract('s3.fixture_work')], 'native_visibility_policy': n(policy),
        'advance_rule': {'name': 'crucis.fixture.same_job_advance', 'version': records.VERSION}, 'fixed_before_exposure': True, 'adaptive': False}
    schedule_b = B1('D01 prelaunch schedule only')
    schedule_r = capture_bytes(schedule_b, canonical(schedule), format_contract=selected_records.selected('LaunchSchedule'))
    schedule_view = frame1(schedule_b, [schedule_r], (initial, pre_view, pin.source_view, document_view, native_document_view))
    schedule_ref = qualified(schedule_r, schedule_view.package_id)
    writer, d = s2writer((*pre_dependencies, initial, pre_view, pin.source_view, document_view, native_document_view, schedule_view))
    plan_ref, trial_ref = reference(identity(), 's2.plan_snapshot'), reference(identity(), 's2.trial_slot')
    native_op = c1('crucis.fixture_discovery')
    with d.records.begin(d.author, d.clock) as tx:
        stage_req = tx.add('requirement', {'predicate': c2('s2.supplied_payload'), 'subjects': [document['condition_document']['rendered_document']], 'parameters': [],
            'scope': scope(n(domain)), 'source': source2(d.author)})
        schedule_param = tx.add('parameter_set', {'schema': CHANNEL_PARAMETERS, 'bindings': [
            {'key': 'schedule', 'role': 'crucis.stage_schedule', 'value': known(schedule_ref)}], 'source': source2(d.author)})
        initial_channel = tx.add('channel_binding', {'information': c2('s2.table_input'), 'recipient': known(n(entry)), 'domain': known(n(domain)),
            'payload_requirement': known(qpre(req)), 'disposition': 'required', 'parameters': [], 'scope': scope(n(domain)), 'source': source2(d.author)})
        cue_channel = tx.add('channel_binding', {'information': c2('crucis.initial_cue'), 'recipient': known(n(entry)), 'domain': known(n(domain)),
            'payload_requirement': known(stage_req), 'disposition': 'required', 'parameters': [], 'scope': scope(n(domain)), 'source': source2(d.author)})
        stage_channel = tx.add('channel_binding', {'information': c2('crucis.stage_document'), 'recipient': known(n(store)), 'domain': known(n(domain)),
            'payload_requirement': known(stage_req), 'disposition': 'required', 'parameters': [schedule_param], 'scope': scope(n(domain)), 'source': source2(d.author)})
        info = tx.add('information_policy', {'channels': index([initial_channel, cue_channel, stage_channel]), 'state_policy': not_applicable(), 'constraints': [],
            'scope': scope(n(domain)), 'source': source2(d.author)})
        condition_ref = tx.add('condition', {'condition_key': {'namespace': 'synthetic', 'key': condition}, 'applies_to': scope(n(domain)),
            'varies': [], 'preserves': [], 'information': info, 'transforms': [], 'parameters': [], 'source': source2(d.author)})
        support = parameter(tx, d, 'native_handoff', {'recipient': known(n(entry)), 'operation': known(native_op), 'response': known(response_rule), 'route': known('recorded'),
            'transport': known(c1('recorded')), 'configuration': known(n(configuration)), 'support': known([n(entry)]), 'completion': known(c2('s2.completion_roles')),
            'completion_parameters': known([]), 'presentation_policy': known(n(policy)), 'resource_policy': not_applicable(), 'recovery_policy': not_applicable()})
        subject = tx.add('subject_binding', {'native_subject': known(n(entry)), 'configuration': known(n(configuration)), 'support': known(support),
            'requirements': [], 'parameters': [], 'scope': scope(n(domain)), 'source': source2(d.author)})
        tx.add('trial_slot', {'origin_plan': plan_ref, 'case_requirement': qpre(slot), 'task': qpre(task), 'condition': condition_ref, 'subject': subject,
            'repeat_key': {'namespace': 'synthetic', 'key': 'one'}, 'randomness': [], 'source': source2(d.author)}, trial_ref['target'])
        tx.add('plan_snapshot', {'purpose': c2('s2.synthetic_projection'), 'definitions': [qpre(src), qpre(case), qpre(response), info], 'collections': [qpre(slot)],
            'tasks': [qpre(task)], 'conditions': [condition_ref], 'subjects': [subject], 'comparisons': [], 'trials': index([trial_ref]), 'resolution_requirements': [qpre(req)],
            'commitment_requirements': [], 'prior_evidence': index(), 'limitations': [], 'source': source2(d.author)}, plan_ref['target'])
        resolution = tx.add('resolution_receipt', {'entries': [{'role': 's2.case', 'requirement': qpre(req), 'selected': index([qpre(case)]),
            'rule': c2('s2.explicit_single_selection'), 'basis': [qpre(case)]}], 'candidates': index([qpre(case)]), 'scope': scope(qpre(req)), 'source': source2(d.author)})
        checked = assessment(tx, assess_context(d), c2('s2.bind_inputs_sources'), (plan_ref, trial_ref, resolution), (n(data),), 'pass')
        tx.commit()
    bound = core2.bind_run(plan_ref, trial_ref, resolution, (), (checked,), assess_context(d))
    if bound.state != 'completed': raise AssertionError(bound.diagnostics)
    run_view = codec.parse_snapshot(writer.frozen([bound.value.binding]).source_bytes, L)
    writer.base = writer.base.with_view(parse2(run_view.source_bytes, L2))
    writer.access = ReadAccess(frozenset(set(writer.access.packages) | {run_view.package_id}))
    run = qualified(bound.value.binding, run_view.package_id)
    registry1 = ContractRegistry(); registry1.register_route(native_op, 'recorded', presentations=(c2('s2.table_input'), c2('crucis.initial_cue'))); install_completion(registry1)
    projections = ProjectionRegistry()
    s1context = compiler_context(d, RecordBuffer(b), IdentityService(), registry1, parse2(initial.source_bytes, L2), projections)
    install_projection(projections, scientific, native_op, response_rule, 'recorded', d.author)
    occurrence = a2.ProjectionOccurrence(identity(), identity())
    projected = core2.project_request(run, occurrence, entry, RouteSpec('recorded', c1('recorded'), native_op, ()), s1context)
    if projected.state != 'completed': raise AssertionError(projected.diagnostics)
    rview = codec.parse_snapshot(freeze_s1(projection_package(b, [projected.value.request], writer.base._views.values()), L2, source_view=parse2(initial.source_bytes, L2)).source_bytes, L)
    receipt = core2.record_handoff(run, occurrence, parse2(rview.source_bytes, L2), d)
    if receipt.state != 'completed': raise AssertionError(receipt.diagnostics)
    handoff_view = codec.parse_snapshot(writer.frozen([receipt.value]).source_bytes, L)
    # Both snapshots of the same S2 writer have different package IDs. Writer
    # frozen() preserves source identities and does not mutate the earlier run.
    handoff = qualified(receipt.value, handoff_view.package_id)
    dependencies = tuple(codec.parse_snapshot(v.source_bytes, L) for v in writer.base._views.values())
    all_views = {v.package_id: v for v in (*pre_dependencies, *dependencies, initial, pin.source_view, pre_view, document_view, native_document_view, schedule_view, run_view, rview, handoff_view)}
    registry = SuppliedRegistryContext(ExactDriverRegistry(), ExactDecisionRegistry(), PayloadRegistry())
    records.install(registry.payloads)
    if profile is not None: selected_records.install(registry.payloads)
    def read(): return api.PinnedReadContext(tuple(all_views.values()), api.supplied_read(all_views), registry, L)
    return SimpleNamespace(record_codec=selected_records, scalar_profile=profile, pin=pin, initial=initial, native_builder=b, source=source, document=document, analytic=analytic, claim=claim,
        schedule=schedule, schedule_ref=schedule_ref, run=run, handoff=handoff, request=qualified(projected.value.request, rview.package_id),
        attempt=qualified(projected.value.attempt, rview.package_id), channel=qualified(stage_channel, run_view.package_id),
        condition=qualified(condition_ref, run_view.package_id), task=qpre(task), information=qualified(info, run_view.package_id),
        payload_requirement=qualified(stage_req, run_view.package_id), case=qpre(case), trial=qualified(trial_ref, run_view.package_id),
        native_entry=n(entry), bridge=n(bridge), document_store=n(store), endpoint=n(endpoint), policy=n(policy), data_ref=n(data),
        domain=domain_body, questions=[n(q) for q in questions], all_views=all_views, registry=registry, read=read)


def bind_stage(case, *, edit_plan=None, edit_stage=None, edit_before=None,
               entry_profile=ENTRY, comparison_condition='H1'):
    """Materialize a complete synthetic stage/delivery metadata closure."""
    x = case
    def add(view):
        x.all_views[view.package_id] = view
        return view
    request_record = next(r for r in x.all_views[x.request['package_id']].records if r['id'] == x.request['target'])
    native = B1('D01 bridge metadata; no physical receiver')
    native_binding = native.add('binding', {'request': x.request, 'adapter': x.bridge, 'route': 's1.recorded',
        'presented': [], 'resolved_configuration': [], 'prerequisites': [], 'state': 'ready', 'gaps': []})
    binding_view = add(frame1(native, [native_binding], tuple(x.all_views.values())))
    native_binding = qualified(native_binding, binding_view.package_id)
    selected_records = getattr(x, 'record_codec', records)
    scalar_profile = getattr(x, 'scalar_profile', None)
    base = Builder('D01 immutable synthetic launch intent and comparison')
    audience = getattr(x,'scope_audience',None)
    if audience is None:
        audience = base.add('audience', {'purpose': contract('s3.private_fixture'), 'recipients': index([x.bridge]),
            'disclosure_policy': x.policy, 'authority': unknown()})
    requirements = base.add('requirement_context', {'catalog': contract('crucis.fixture.stage_launch'), 'requested_claims': index(), 'coverage': index()})
    target = base.add('target', {'definition': contract('s3.scientific_execution'), 'scope': scope(x.run), 'subjects': index([x.run]), 'requirements': index(), 'relations': index()})
    account = base.add('account', {'purpose': 'execute', 'target': target, 'related_accounts': index()})
    frontier = base.add('frontier', {'local_records': index([target, account]), 'source_positions': index(), 'selection_rule': contract('crucis.fixture.fixed')})
    invocation = {'kind': 's3.native_invocation', 'recipient': known(x.native_entry), 'channel': contract('crucis.fixture.local_control'),
        'native_contract': entry_profile, 'native': {'schedule': x.schedule_ref}}
    invocation_ref, invocation_store = typed_document(base, entry_profile, invocation)
    add(invocation_store)
    x.registry.payloads.register(entry_profile, lambda value: copy.deepcopy(value))
    launch_roles = [{'role': 's3.role.' + name, 'members': index(values)} for name, values in
        [('request', [x.request]), ('attempt', [x.attempt]), ('binding', [native_binding]), ('presentations', []), ('scientific_binding', [x.run])]]
    launch_parameters = [{'key': name, 'value': value} for name, value in {
        'invocation': known(invocation_ref), 'request_relation': known('same_request'), 'idempotency': not_applicable(),
        'purpose': known('scientific_run'), 'scientific_rule': known(contract('crucis.fixture.exact_schedule'))}.items()]
    launch_binding = base.add('operation_binding', {'operation': contract('s3.op.launch'), 'roles': launch_roles, 'parameters': launch_parameters})
    launch = base.add('effect_command', {'account': account, 'operation': contract('s3.op.launch'), 'binding': launch_binding,
        'targets': scope(x.run), 'dependencies': index([x.pin.reference]), 'admission': unknown(), 'frontier': frontier})
    comparison = {'id': identity(), 'contract': records.selected('Comparison'), 'source': x.source, 'source_case': x.case, 'trial': x.trial,
        'source_block_key': 'synthetic_protocol_unit', 'lineage': getattr(x,'comparison_lineage',[x.case]), 'condition': comparison_condition, 'route': 'declared_delivery_variant',
        'endpoint': contract('crucis.fixture.graph_return'), 'questions': x.questions, 'weights_policy': {'state': 'unknown', 'reason': 'not_registered', 'basis': []},
        'cluster_policy': {'state': 'unknown', 'reason': 'not_registered', 'basis': []}, 'planned_arms': ['B0', 'B1'] if comparison_condition in ('B0', 'B1') else ['H0', 'H1'],
        'baseline_sharing': 'none', 'missingness_policy': contract('crucis.fixture.keep_intended'), 'primary_questions': x.questions[:1], 'diagnostic_questions': x.questions[1:]}
    comp_ref, comp_store = typed_document(base, records.selected('Comparison'), comparison); add(comp_store)
    disposition = base.add('disposition', {'kind': 'held', 'operations': index([launch]), 'requirements': requirements, 'frontier': frontier, 'basis': []})
    root = base.add('account_view', {'account': account, 'view_role': 'full_account', 'audience': audience, 'frontier': frontier, 'requirements': requirements,
        'activities': index([launch]), 'evidence': index(), 'assessments': index(), 'disposition': disposition, 'obligations': index(), 'collections': index()})
    launch_view = add(frame3(base, root, tuple(x.all_views.values())))
    x.launch_binding = api.ResolvedOperationBinding(next(r for r in launch_view.records if r['id'] == launch_binding['target']),
        {'package_id': launch_view.package_id}, api.PinnedInputs((), tuple(x.all_views.values())))
    x.launch_requirements, x.launch_frontier = qualified(requirements, launch_view.package_id), qualified(frontier, launch_view.package_id)
    launch = qualified(launch, launch_view.package_id)
    window = {'original_launch': launch, **x.schedule['bounds']}
    plan = {'id': identity(), 'contract': selected_records.selected('Plan'), 'source': x.source,
        'scientific': {'run': x.run, 'task': x.task, 'condition': x.condition, 'information_policy': x.information,
            'channel': x.channel, 'payload_requirement': x.payload_requirement, 'phase': 'unscored_development'},
        'native': {'request': x.request, 'attempt': x.attempt, 'binding': native_binding, 'handoff': x.handoff, 'launch_intent': launch,
            'native_subject': {'state': 'unknown', 'reason': 'not_launched', 'basis': []},
            'continuation': {'state': 'not_applicable', 'rule': contract('crucis.fixture.fresh'), 'scope': scope(x.attempt)}},
        'stage': x.schedule['stage'], 'document': x.document, 'domain': x.domain,
        'recipients': {'native_entry': x.native_entry, 'bridge': x.bridge, 'document_store': x.document_store,
            'endpoint': x.endpoint, 'audience': qualified(audience, launch_view.package_id)}, 'window': window,
        'policies': {'scientific_rule': CHANNEL_POLICY if scalar_profile is None else scalar_profile.policy, 'scientific_implementation': x.pin.reference, 'owner_requirements': [x.policy],
            'resource_policy': x.policy, 'exposure_policy': x.policy, 'publication_policy': x.policy, 'critical_extension': CRITICAL},
        'comparison': qualified(comp_ref, launch_view.package_id), 'selection': {'policy': x.policy, 'procedure': contract('crucis.fixture.fixed_document'),
            'implementation': x.pin.reference, 'payload_fixed_before_launch': True, 'outcome_adaptive': False, 'fallback': 'forbidden'}, 'launch_schedule': x.schedule_ref}
    if edit_plan: edit_plan(plan)
    p = Builder('D01 immutable preissue full plan')
    plan_r, store = typed_document(p, selected_records.selected('Plan'), plan); add(store)
    p_root = p.add('projection_view', {'view_role': 'audience_projection', 'audience': qualified(audience, launch_view.package_id),
        'projection_contract': contract('crucis.fixture.plan'), 'members': index([plan_r]), 'claims': index(), 'limits': index()})
    plan_view = add(frame3(p, p_root, tuple(x.all_views.values())))
    plan_ref = qualified(plan_r, plan_view.package_id)
    observed = Builder('D01 synthetic positive association and stage binding')
    descriptor_validity, descriptor_validity_store = typed_document(observed, contract('s3.payload.validity'),
        {'owner': observed.producer, 'scope': scope(x.attempt), 'epoch': 'fixture-epoch',
         'valid_from': known(time_at(0)), 'valid_until': known(time_at(30)),
         'receiver_check': contract('crucis.fixture.live_receiver'), 'revocation': contract('crucis.fixture.local_fence')})
    add(descriptor_validity_store)
    subject_desc, desc_store = typed_document(observed, contract('s3.payload.native_descriptor'),
        {'authority': 'fixture', 'namespace': 'fixture', 'native_id': 'job-1', 'incarnation': known('fixture-incarnation'),
         'identity_rule': contract('crucis.fixture.explicit_identity'), 'validity': descriptor_validity, 'basis': [launch]})
    add(desc_store)
    subject = observed.add('native_subject', {'descriptor': subject_desc, 'origin_attempt': x.attempt, 'scope': scope(x.attempt), 'basis': [launch]})
    obs_frontier = observed.add('frontier', {'local_records': index([subject]), 'source_positions': index(), 'selection_rule': contract('crucis.fixture.stage_cutoff')})
    association = observed.add('native_association', {'attempt': x.attempt, 'native_subject': subject, 'relation': 'supported', 'basis': [launch], 'assessment': unknown()})
    owner_validity, validity_store = typed_document(observed, contract('s3.payload.validity'), {'owner': observed.producer, 'scope': scope(subject), 'epoch': 'fixture-epoch',
        'valid_from': known(time_at(0)), 'valid_until': known(time_at(30)), 'receiver_check': contract('crucis.fixture.live_receiver'), 'revocation': contract('crucis.fixture.local_fence')})
    add(validity_store)
    ownership = observed.add('ownership_context', {'owner': observed.producer, 'scope': scope(subject), 'validity': owner_validity,
        'receiver_guarantee': unknown(), 'basis': [launch], 'supersedes': []})
    # Stage observations are synthetic protocol evidence, not a claim of actual
    # native execution. The worker/process gate is a separate D03/D06 obligation.
    obs_native = B1('D01 synthetic stage observation')
    proposition = obs_native.add('proposition', {'predicate': c1('crucis.fixture.stage_reached'), 'arguments': [], 'conditioning': [], 'scope': scope(x.attempt)})
    observation = obs_native.add('observation', {'subject': x.attempt, 'proposition': proposition,
        'value': True, 'scope': scope(x.attempt), 'source_time': known(time_at(5)),
        'capture_time': known(time_at(5)), 'source': source1('observed'), 'event': unknown()})
    observation_view = add(frame1(obs_native, [observation], tuple(x.all_views.values())))
    before = {'contract': BEFORE, 'attempt': x.attempt, 'native_subject': qualified(subject, observed.package_id), 'stage_occurrence': identity(),
        'boundary': x.schedule['stage']['boundary'], 'ordinal': '1', 'captured_at': time_at(5), 'native_source': x.schedule['stage']['native_source'],
        'field_name': 'global_state.user_data.knowledge_docs', 'field_type': 'list', 'documents': ['Original generated fixture text'],
        'state_identity': 'fixture-state-1', 'domain_order': ['V1', 'V2', 'V3', 'V4', 'V5'], 'owner_epoch': 'fixture-epoch',
        'ownership': qualified(ownership, observed.package_id), 'original_launch': launch}
    if edit_before: edit_before(before)
    before_b = B1('D01 immutable before projection')
    before_r = capture_bytes(before_b, canonical(before), format_contract=BEFORE)
    before_view = add(frame1(before_b, [before_r]))
    stage = {'id': identity(), 'contract': records.selected('StageBinding'), 'source': x.source, 'plan': plan_ref,
        'native_subject': qualified(subject, observed.package_id), 'attempt': x.attempt, 'stage_occurrence': before['stage_occurrence'],
        'observed_boundary': x.schedule['stage']['boundary'], 'ordinal': '1', 'before_state': qualified(before_r, before_view.package_id), 'before_state_contract': BEFORE,
        'observation': qualified(observation, observation_view.package_id), 'frontier': qualified(obs_frontier, observed.package_id),
        'ownership': qualified(ownership, observed.package_id), 'window': window, 'launch_intent': launch,
        'association': qualified(association, observed.package_id)}
    if edit_stage: edit_stage(stage)
    stage_r, stage_store = typed_document(observed, records.selected('StageBinding'), stage); add(stage_store)
    o_root = observed.add('projection_view', {'view_role': 'audience_projection', 'audience': qualified(audience, launch_view.package_id),
        'projection_contract': contract('crucis.fixture.stage'), 'members': index([subject, association, ownership, stage_r]), 'claims': index(), 'limits': index()})
    stage_view = add(frame3(observed, o_root, tuple(v for v in x.all_views.values() if v.package_id != observed.package_id)))
    stage_ref = qualified(stage_r, stage_view.package_id)
    messages = B1('D01 fixed bridge request and response')
    session = messages.add('session', {'request': x.request, 'native_identity': unknown(), 'parent': not_applicable(), 'membership': index(), 'completion_rule': c1('fixture_session'), 'source': source1('observed')})
    authority = messages.add('authority_evidence', {'actor': x.bridge, 'policy': x.policy, 'operation': c1('append_document'),
        'subjects': [x.attempt], 'permitted_effects': ['s1.append_document'], 'decision': 'permitted', 'validity': scope(x.attempt), 'source': source1('observed')})
    action = messages.add('action_request', {'session': session, 'attempt': x.attempt, 'requester': x.bridge, 'endpoint': x.endpoint,
        'arguments': [], 'question': unknown(), 'authority': authority, 'native_action_identity': unknown(), 'source': source1('observed')})
    presentation = messages.add('presentation', {'information_contract': c2('crucis.stage_document'), 'payload': known({'artifact': x.document['condition_document']['rendered_document'], 'selector': not_applicable()}),
        'endpoint': known(x.endpoint), 'domain': known(x.domain['variables']), 'schema': not_applicable(), 'recipient': x.document_store,
        'state': 'permitted', 'attempt': x.attempt, 'source': source1('observed')})
    response = messages.add('action_response', {'request': action, 'responder': x.bridge, 'content': [x.document['condition_document']['rendered_document']],
        'response_state': 'returned', 'delivery': [presentation], 'source': source1('observed')})
    message_view = add(frame1(messages, [action, response, presentation], tuple(x.all_views.values())))
    ar, rr, pr = [qualified(r, message_view.package_id) for r in (action, response, presentation)]
    delivery = Builder('D01 fixed scientific delivery metadata')
    decision = delivery.add('action_decision', {'actions': index([ar]), 'rule': contract('crucis.fixture.fixed_document'), 'information': index(),
        'frontier': qualified(frontier, launch_view.package_id), 'selected': index([rr]), 'assessment': unknown()})
    validity_body = {'owner': qualified(observed.producer, observed.package_id), 'scope': scope(ar), 'epoch': 'fixture-epoch',
        'valid_from': known(time_at(5)), 'valid_until': known(time_at(30)), 'receiver_check': contract('crucis.fixture.live_receiver'),
        'revocation': contract('crucis.fixture.local_fence'), 'scientific_plan': plan_ref, 'stage_binding': stage_ref}
    validity_r, vs = typed_document(delivery, records.selected('StageActionValidity'), validity_body); add(vs)
    bundle = contract('crucis.fixture.single_document_bundle')
    correlation_r, cs = typed_document(delivery, contract('s3.payload.correlation'), {'contract': bundle, 'entries': [{'action': ar, 'response': rr, 'endpoint': x.endpoint}]}); add(cs)
    roles = [{'role': 's3.role.' + role, 'members': index([member])} for role, member in
        [('decision', decision), ('actions', ar), ('responses', rr), ('endpoint', x.endpoint), ('presentations', pr)]]
    parameters = [{'key': k, 'value': known(v)} for k, v in {'bundle': bundle, 'correlation': correlation_r, 'validity': validity_r}.items()] + [{'key': 'idempotency', 'value': not_applicable()}]
    binding = delivery.add('operation_binding', {'operation': contract('s3.op.deliver'), 'roles': roles, 'parameters': parameters})
    root_ref = delivery.add('account_view', copy.deepcopy(next(r['payload'] for r in launch_view.records if r['record_type'] == 's3.account_view')))
    # Qualify all copied local root references against the original launch view.
    from crucis_causal.execution.coordinator import relocate
    delivery._records[root_ref['target']]['payload'] = relocate(delivery._records[root_ref['target']]['payload'], launch_view.package_id)
    package = delivery.package(root_ref, tuple(x.all_views.values()))
    package['extensions'].append({'contract': CRITICAL, 'affects': [binding], 'critical_for': ['s3.op.deliver'],
        'payload': {'content_form': 'inline_utf8', 'text': canonical({'plan': plan_ref, 'stage': stage_ref}).decode('utf-8')}})
    view = add(codec.parse_snapshot(codec.dumps(package, L), L))
    resolver = codec.Resolver(x.read().views, limits=L)
    entries = []
    for role in roles:
        for r in role['members']['members']:
            record, pid = resolver.record(r, view.package_id)
            entries.append(api.BoundInput(role['role'], qualified(r, pid), record, pid, resolver.view(pid).digest))
    x.binding = api.ResolvedOperationBinding(next(r for r in view.records if r['id'] == binding['target']), {'package_id': view.package_id}, api.PinnedInputs(tuple(entries), tuple(x.all_views.values())))
    x.view, x.plan, x.stage, x.plan_ref, x.stage_ref, x.before = view, plan, stage, plan_ref, stage_ref, before
    return x
