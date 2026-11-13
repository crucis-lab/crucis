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
from datetime import datetime,timedelta,timezone
_start = None
_clock_error = "0"
_clock_ref = None

L, L2 = api.Limits(), a2.ReaderLimits.standard()
ENTRY = {'name': 'crucis.synthetic.scheduled_actor_entry', 'version': records.VERSION}
BOUNDARY = {'name': 'crucis.synthetic.actor_pause', 'version': records.VERSION}


def time_at(minute):
    if _start is None: raise RuntimeError('Actual original workflow clock required')
    seconds = {20:480,30:570,40:600}.get(minute,minute)
    value = (_start+timedelta(seconds=seconds)).isoformat(timespec='microseconds').replace('+00:00','Z')
    return {'time_type':'utc_instant','value':value,'precision':'fractional_second',
        'clock':known(_clock_ref) if _clock_ref else unknown(),'uncertainty_seconds':known(number(_clock_error))}


def frame1(builder, roots, dependencies=()):
    deps = {v.package_id: v for v in dependencies}
    ext = [{'package_id': v.package_id, 'locator': unknown(), 'expected_digest': known(v.digest), 'access': 's1.supplied_metadata'} for v in deps.values()]
    return codec.parse_snapshot(dumps1(builder.package(roots, ext)), L)


def frame3(builder, root, dependencies=()):
    return codec.parse_snapshot(codec.dumps(builder.package(root, tuple({v.package_id: v for v in dependencies}.values())), L), L)


def s2writer(views):
    resolver = PlanResolver([v.source_bytes for v in views], limits=L2)
    writer = S2RecordWriter(resolver, ReadAccess(frozenset(resolver._views)), L2, name='Declared-channel synthetic fixture')
    return writer, writer.context()


def assess_context(draft):
    return a2.PlanAssessmentContext(draft.read, draft, AssessmentRegistry())


def build_common(profile):
    condition='H0'
    global _start, _clock_error, _clock_ref
    _start = datetime.fromisoformat(profile['start_utc'].replace('Z','+00:00'))
    if _start.tzinfo is None or _start.utcoffset()!=timedelta(0): raise ValueError('UTC original start required')
    if condition not in ('B0','B1','H0','H1'): raise ValueError('Declared condition required')
    _clock_error=profile.get('clock_error_seconds','0'); _clock_ref=profile.get('clock_reference')
    from crucis_causal.execution import scientific_channels
    pin = implementation(Path(scientific_channels.__file__).read_bytes())
    b = B1('Explicit canned-development inputs; no independent scientific unit')
    code = capture_bytes(b,profile['worker_source'],format_contract=c1('source_text'))
    stage_source = capture_bytes(b,profile['stage_source'],format_contract=c1('source_text'))
    query = capture_bytes(b,profile['queries'][condition].encode('utf-8'),format_contract=c1('text'))
    store_code=capture_bytes(b,profile['store_source'],format_contract=c1('source_text'))
    settings = capture_bytes(b,canonical(profile['native_settings']),format_contract=c1('json'))
    data = capture_bytes(b,profile['input_bytes'],format_contract=c1('csv'))
    entry, bridge, store = [reference(identity(), 's1.component') for _ in range(3)]
    configuration = reference(identity(), 's1.configuration')
    for component, name in ((entry, 'Owned synthetic actor entry'), (bridge, 'Declared scientific-channel policy'), (store, 'Owned native document actuator')):
        b.add('component', {'name': name, 'role': 's1.development_native', 'version': known(profile['native_version']),
            'implementation': known({'artifact': pin.reference if component==bridge else store_code if component==store else code, 'selector': not_applicable()}), 'configuration': unknown(), 'source': source1('intrinsic')}, record_id=component['target'])
    b.add('configuration', {'component': entry, 'explicit_settings': settings, 'resolved_defaults': not_applicable(),
        'scope': scope(entry), 'source': source1('intrinsic')}, record_id=configuration['target'])
    policy = b.add('policy', {'policy_contract': c2('s2.explicit_native_policy'), 'parameters': [], 'scope': scope(entry), 'authority': unknown(), 'source': source1('intrinsic')})
    levels = []
    for label in profile.get('state_order', ('false', 'true')):
        levels.append(b.add('variable', {'namespace': b.producer, 'meaning': known(label), 'roles': unknown(),
            'value_space': unknown(), 'source': source1('intrinsic'), 'derivation': []}))
    def level_domain(keys):
        return b.add('domain', {'domain_kind': 'finite', 'members': [{'key': k, 'variable': v, 'coordinates': []} for k, v in zip(keys, levels)],
            'coordinate_contract': not_applicable(), 'extent': 's1.full_for_interface', 'source': source1('intrinsic')})
    native_values, values = level_domain(tuple({'false':'0','true':'1'}[s] for s in profile.get('state_order', ('false','true')))), level_domain(profile.get('state_order', ('false','true')))
    variables = []
    for key in ('V1', 'V2', 'V3', 'V4', 'V5'):
        variables.append(b.add('variable', {'namespace': b.producer, 'meaning': known(key), 'roles': unknown(),
            'value_space': known({'space_type': 'boolean', 'contract': c1('boolean'), 'units': not_applicable(),
                'levels': levels, 'axes': [], 'missing': c1('forbidden')}), 'source': source1('intrinsic'), 'derivation': []}))
    domain = b.add('domain', {'domain_kind': 'finite', 'members': [{'key': f'V{i+1}', 'variable': v, 'coordinates': []} for i, v in enumerate(variables)],
        'coordinate_contract': not_applicable(), 'extent': 's1.full_for_interface', 'source': source1('intrinsic')})
    def mapping(start, end, pairs, covered):
        return b.add('mapping', {'mapping_kind': 'permutation', 'from': start, 'to': end,
            'entries': [{'from': [{'domain': start, 'key': x}], 'to': [{'domain': end, 'key': y}], 'source': source1('intrinsic')} for x, y in pairs],
            'procedure': b.producer, 'purpose': 's1.coordinate_interpretation', 'coverage': scope(*covered),
            'properties': [], 'checks': [], 'source': source1('intrinsic')})
    variable_map = mapping(domain, domain, [(f'V{i}', f'V{i}') for i in range(1, 6)], [domain])
    value_maps = [mapping(native_values, values, [('0', 'false'), ('1', 'true')], [v, native_values, values]) for v in variables]
    endpoint = b.add('endpoint', {'owner': store, 'operation': c1('append_document'), 'request_contract': c1('stage_request'),
        'response_contract': c1('stage_response'), 'input_domains': [domain], 'allowed_information': policy,
        'transport': c1('owned_local_control'), 'source': source1('intrinsic')})
    questions = [b.add('proposition', {'predicate': c1('direct_cause'),
        'arguments': [{'role': 's1.cause', 'value': {'domain': domain, 'key': x}}, {'role': 's1.effect', 'value': {'domain': domain, 'key': y}}],
        'conditioning': [], 'scope': scope(domain)}) for x,y in profile['question_pairs']]
    initial = frame1(b,[entry,bridge,store,domain,endpoint,*questions],(pin.source_view,*profile.get('clock_dependencies',())))
    n = lambda r: qualified(r, initial.package_id)
    prewriter, pre = s2writer((initial, pin.source_view, *profile.get('clock_dependencies',())))
    with pre.records.begin(pre.author, pre.clock) as tx:
        req = tx.add('requirement', {'predicate': c2('s2.supplied_payload'), 'subjects': [n(data)], 'parameters': [], 'scope': scope(n(data)), 'source': source2(pre.author)})
        causal_class = tx.add('requirement', {'predicate': c2('crucis.controlled_adopted_analytic_class'), 'subjects': [n(domain)], 'parameters': [], 'scope': scope(n(domain)), 'source': source2(pre.author)})
        qualification = assessment(tx, assess_context(pre), c2('crucis.canned_declared_premise_format'), (req, causal_class), (n(data),), 'pass')
        population = parameter(tx, pre, 'population', {'frame': known([n(data)]), 'unit': known('source_case'), 'extent': known('complete_for_scope')})
        src = tx.add('source_definition', {'source_kind': c2('s2.static_snapshot'), 'domain': known(n(domain)), 'evidence': index([n(data)]),
            'access': unknown(), 'population': population, 'assumptions': [], 'lineage': [], 'source': source2(pre.author)})
        slot = tx.add('case_slot', {'requirement': req, 'sources': [src], 'domain_requirements': [], 'resolution_rule': c2('s2.explicit_single_selection'),
            'parameters': [], 'scope': scope(n(domain)), 'source': source2(pre.author)})
        case = tx.add('case_revision', {'case_key': profile['case_key'], 'prior': not_applicable(), 'origin_time': unknown(),
            'aliases': [], 'scope': scope(n(domain)), 'domains': index([n(domain)]), 'evidence': index([n(data)]), 'definitions': [src],
            'relations': [], 'exposure': index([], 'not_examined'), 'limitations': [], 'source': source2(pre.author)})
        coverage = tx.add('coverage_spec', {'domain': known(n(domain)), 'predicate': c2('s2.adjacency'), 'parameters': [], 'extent': 'complete_for_scope',
            'omission': c2('s2.asserted_absence'), 'scope': scope(n(domain)), 'source': source2(pre.author)})
        response_rule = c2('s2.roles_or_abstention')
        response = tx.add('response_contract', {'deliverables': [{'role': 's2.final', 'contract': c1('graph'), 'scope': scope(n(domain)),
            'cardinality': {'minimum': '1', 'maximum': {'kind': 'finite', 'value': '1'}}, 'required': True, 'abstention': 'allowed', 'parameters': []}],
            'coverage': coverage, 'fulfillment_rule': response_rule, 'parameters': [], 'source': source2(pre.author)})
        scientific = c2('s2.discover_structure')
        task_def = tx.add('task_definition', {'operation': scientific, 'scope': scope(n(domain)), 'response': response, 'completion': response_rule,
            'completion_parameters': [], 'assumptions': [], 'source': source2(pre.author)})
        task = tx.add('task_binding', {'definition': task_def, 'cases': [slot], 'domains': [n(domain)], 'targets': [], 'scope': scope(n(domain)), 'source': source2(pre.author)})
        tx.commit()
    pre_view = codec.parse_snapshot(prewriter.frozen([case, task, qualification]).source_bytes, L)
    pre_dependencies = tuple(codec.parse_snapshot(v.source_bytes, L) for v in prewriter.base._views.values())
    qpre = lambda r: qualified(r, pre_view.package_id)
    source = {'producer': n(bridge), 'implementation': pin.reference, 'basis': [qpre(qualification)], 'basis_kind': 'declared'}
    return SimpleNamespace(pin=pin,b=b,code=code,stage_source=stage_source,query=query,store_code=store_code,settings=settings,data=data,entry=entry,bridge=bridge,store=store,configuration=configuration,policy=policy,domain=domain,variable_map=variable_map,value_maps=value_maps,endpoint=endpoint,questions=questions,initial=initial,n=n,prewriter=prewriter,pre=pre,req=req,causal_class=causal_class,qualification=qualification,src=src,slot=slot,case=case,response_rule=response_rule,response=response,scientific=scientific,task=task,pre_view=pre_view,pre_dependencies=pre_dependencies,qpre=qpre,source=source,profile=copy.deepcopy(profile),records={})


def build(profile,condition='H1',common=None):
    global _start, _clock_error, _clock_ref
    if common is None: common=build_common(profile)
    if condition not in ('B0','B1','H0','H1'): raise ValueError('Exact condition required')
    if len(set(profile['queries'].values()))!=1 or profile['queries']!=common.profile['queries'] or profile['input_bytes']!=common.profile['input_bytes'] or profile['native_settings']!=common.profile['native_settings']:
        raise ValueError('This shared-case fixture requires fixed input/query/config, with only stage information varied')
    immutable=('worker_source','store_source','stage_source','native_version','case_key','question_pairs','state_order','clock_reference')
    if any(profile.get(k)!=common.profile.get(k) for k in immutable):
        raise ValueError('Changed source/case/domain/clock cannot reuse this common case')
    _start=datetime.fromisoformat(profile['start_utc'].replace('Z','+00:00')); _clock_error=profile.get('clock_error_seconds','0'); _clock_ref=profile.get('clock_reference')
    pin,b,code,stage_source,query,store_code,settings,data,entry,bridge,store,configuration,policy,domain,variable_map,value_maps,endpoint,questions,initial,n,prewriter,pre,req,causal_class,qualification,src,slot,case,response_rule,response,scientific,task,pre_view,pre_dependencies,qpre,source = (common.pin,common.b,common.code,common.stage_source,common.query,common.store_code,common.settings,common.data,common.entry,common.bridge,common.store,common.configuration,common.policy,common.domain,common.variable_map,common.value_maps,common.endpoint,common.questions,common.initial,common.n,common.prewriter,common.pre,common.req,common.causal_class,common.qualification,common.src,common.slot,common.case,common.response_rule,common.response,common.scientific,common.task,common.pre_view,common.pre_dependencies,common.qpre,common.source)
    b=copy.deepcopy(b)
    docs = B1('D01 fixed synthetic premise and fallible comment')
    analytic = {'id': identity(), 'contract': records.selected('AnalyticRecord'), 'source': source, 'case_scope': qpre(req),
        'causal_class': qpre(causal_class), 'domain': n(domain), 'cause': 'V1', 'outcome': 'V5', 'cause_values': ['true', 'false'],
        'outcome_event': 'true', 'intervention': {'kind': 'remaining_mechanisms_natural'},
        'event_probabilities': [{'number_kind': 'rational', 'numerator': '3', 'denominator': '4'}, {'number_kind': 'rational', 'numerator': '1', 'denominator': '4'}],
        'contrast': {'number_kind': 'rational', 'numerator': '1', 'denominator': '2'}, 'qualification': [qpre(qualification)], 'truth_role': 'admitted_analytic_premise'}
    analytic.update(copy.deepcopy(profile.get('analytic_by_condition',{}).get(condition,profile['analytic'])))
    records.loads('AnalyticRecord',canonical(analytic))
    group='benefit' if condition=='B1' else 'total'
    if group not in common.records:
        rb=B1('One immutable shared analytic protocol premise')
        rr=capture_bytes(rb,canonical(analytic),format_contract=records.selected('AnalyticRecord'))
        rv=frame1(rb,[rr],(initial,pre_view,pin.source_view))
        common.records[group]=(copy.deepcopy(analytic),qualified(rr,rv.package_id),rv)
    original,record,record_view=common.records[group]
    candidate={**analytic,'id':original['id']}
    if candidate!=original: raise ValueError('A changed premise cannot reuse the shared R')
    analytic=copy.deepcopy(original)
    selected_questions=(questions[:2] if condition in ('B0','B1') else questions[2:]) if len(questions)==4 else questions
    if len(selected_questions)!=2: raise ValueError('This bounded example requires two questions per comparison')
    comment = profile['interpretations'][condition].encode('utf-8')
    comment_ref = capture_bytes(docs, comment, format_contract=c1('text'))
    claim = {'id': identity(), 'contract': records.selected('InterpretiveClaim'), 'source': source, 'record': qualified(record, docs.package_id),
        'target': n(selected_questions[0]), 'text': qualified(comment_ref, docs.package_id), 'truth_role': 'fallible_treatment', 'reference_class_use': 'excluded'}
    claim_ref = capture_bytes(docs, canonical(claim), format_contract=records.selected('InterpretiveClaim'))
    rendered = render_document(analytic, comment, variables={f'V{i}': f'V{i}' for i in range(1, 6)},
        values={f'V{i}': {'false': '0', 'true': '1'} for i in range(1, 6)}).encode('utf-8')
    document_view = frame1(docs, [claim_ref], (initial, pre_view, pin.source_view, record_view))
    native_docs = B1('Only the fixed native-visible cue bytes; no evaluator dependencies')
    document_ref = capture_bytes(native_docs, rendered, format_contract=c1('text'))
    native_document_view = frame1(native_docs, [document_ref])
    document = {'disposition': 'one_by_policy', 'condition_document': {'record': qualified(record, document_view.package_id),
        'interpretation': qualified(claim_ref, document_view.package_id), 'rendered_document': qualified(document_ref, native_document_view.package_id),
        'rendering': RENDERING, 'digest': digest(rendered), 'utf8_bytes': str(len(rendered))}}
    if condition=='B0': document={'disposition':'none_by_condition'}
    domain_body = {'variables': n(domain), 'variable_map': n(variable_map), 'value_maps': [n(r) for r in value_maps]}
    stage_expectation = {'boundary': BOUNDARY, 'native_source': n(stage_source), 'callback': 'protocol_worker.pause', 'ordinal': '1',
        'precedes': {'name': 'crucis.synthetic.downstream_stage', 'version': records.VERSION}, 'repeat_policy': 'hold'}
    bounds = {'dispatch_deadline': time_at(20), 'execution_deadline': time_at(30), 'settlement_deadline': time_at(40), 'clock_policy': CLOCK}
    schedule = {'id': identity(), 'contract': records.selected('LaunchSchedule'), 'source': source, 'entry_profile': ENTRY,
        'stage': stage_expectation, 'document': document, 'domain': domain_body, 'entry_recipient': n(entry), 'stage_endpoint': n(endpoint),
        'bounds': bounds, 'owner_roles': [contract('s3.fixture_work')], 'native_visibility_policy': n(policy),
        'advance_rule': {'name': 'crucis.fixture.same_job_advance', 'version': records.VERSION}, 'fixed_before_exposure': True, 'adaptive': False}
    schedule_b = B1('D01 prelaunch schedule only')
    schedule_r = capture_bytes(schedule_b, canonical(schedule), format_contract=records.selected('LaunchSchedule'))
    schedule_view = frame1(schedule_b, [schedule_r], (initial, pre_view, pin.source_view, document_view, native_document_view))
    schedule_ref = qualified(schedule_r, schedule_view.package_id)
    writer, d = s2writer((*pre_dependencies, initial, pre_view, pin.source_view, document_view, native_document_view, schedule_view))
    plan_ref, trial_ref = reference(identity(), 's2.plan_snapshot'), reference(identity(), 's2.trial_slot')
    native_op = c1('crucis.synthetic.actor_workflow')
    with d.records.begin(d.author, d.clock) as tx:
        stage_req = tx.add('requirement', {'predicate': c2('s2.supplied_payload'), 'subjects': [qualified(document_ref,native_document_view.package_id)], 'parameters': [],
            'scope': scope(n(domain)), 'source': source2(d.author)})
        query_req = tx.add('requirement',{'predicate':c2('s2.supplied_payload'),'subjects':[n(query)],'parameters':[],'scope':scope(n(domain)),'source':source2(d.author)})
        schedule_param = tx.add('parameter_set', {'schema': CHANNEL_PARAMETERS, 'bindings': [
            {'key': 'schedule', 'role': 'crucis.stage_schedule', 'value': known(schedule_ref)}], 'source': source2(d.author)})
        initial_channel = tx.add('channel_binding', {'information': c2('s2.table_input'), 'recipient': known(n(entry)), 'domain': known(n(domain)),
            'payload_requirement': known(qpre(req)), 'disposition': 'required', 'parameters': [], 'scope': scope(n(domain)), 'source': source2(d.author)})
        cue_channel = tx.add('channel_binding', {'information': c2('crucis.initial_cue'), 'recipient': known(n(entry)), 'domain': known(n(domain)),
            'payload_requirement': known(query_req), 'disposition': 'required', 'parameters': [], 'scope': scope(n(domain)), 'source': source2(d.author)})
        stage_channel = tx.add('channel_binding', {'information': c2('crucis.stage_document'), 'recipient': known(n(store)), 'domain': known(n(domain)),
            'payload_requirement': unknown() if condition=='B0' else known(stage_req), 'disposition': 'forbidden' if condition=='B0' else 'required', 'parameters': [schedule_param], 'scope': scope(n(domain)), 'source': source2(d.author)})
        info = tx.add('information_policy', {'channels': index([initial_channel, cue_channel, stage_channel]), 'state_policy': not_applicable(), 'constraints': [],
            'scope': scope(n(domain)), 'source': source2(d.author)})
        condition_ref = tx.add('condition', {'condition_key': {'namespace':'canned-native-development','key':condition}, 'applies_to': scope(n(domain)),
            'varies': [], 'preserves': [], 'information': info, 'transforms': [], 'parameters': [], 'source': source2(d.author)})
        support = parameter(tx, d, 'native_handoff', {'recipient': known(n(entry)), 'operation': known(native_op), 'response': known(response_rule), 'route': known('direct'),
            'transport': known(c1('owned_private_pipe')), 'configuration': known(n(configuration)), 'support': known([n(entry)]), 'completion': known(c2('s2.completion_roles')),
            'completion_parameters': known([]), 'presentation_policy': known(n(policy)), 'resource_policy': not_applicable(), 'recovery_policy': not_applicable()})
        subject = tx.add('subject_binding', {'native_subject': known(n(entry)), 'configuration': known(n(configuration)), 'support': known(support),
            'requirements': [], 'parameters': [], 'scope': scope(n(domain)), 'source': source2(d.author)})
        tx.add('trial_slot', {'origin_plan': plan_ref, 'case_requirement': qpre(slot), 'task': qpre(task), 'condition': condition_ref, 'subject': subject,
            'repeat_key': {'namespace':'canned-native-development','key':profile['workflow_id']}, 'randomness': [], 'source': source2(d.author)}, trial_ref['target'])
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
    registry1 = ContractRegistry(); registry1.register_route(native_op, 'direct', presentations=(c2('s2.table_input'), c2('crucis.initial_cue'))); install_completion(registry1)
    projections = ProjectionRegistry()
    s1context = compiler_context(d, RecordBuffer(b), IdentityService(), registry1, parse2(initial.source_bytes, L2), projections)
    install_projection(projections, scientific, native_op, response_rule, 'direct', d.author)
    occurrence = a2.ProjectionOccurrence(identity(), identity())
    projected = core2.project_request(run, occurrence, entry, RouteSpec('direct', c1('owned_private_pipe'), native_op, ()), s1context)
    if projected.state != 'completed': raise AssertionError(projected.diagnostics)
    rview = codec.parse_snapshot(freeze_s1(b.package([projected.value.request],external_packages=initial.package['external_packages']), L2).source_bytes, L)
    receipt = core2.record_handoff(run, occurrence, parse2(rview.source_bytes, L2), d)
    if receipt.state != 'completed': raise AssertionError(receipt.diagnostics)
    handoff_view = codec.parse_snapshot(writer.frozen([receipt.value]).source_bytes, L)
    # Both snapshots of the same S2 writer have different package IDs. Writer
    # frozen() preserves source identities and does not mutate the earlier run.
    handoff = qualified(receipt.value, handoff_view.package_id)
    dependencies = tuple(codec.parse_snapshot(v.source_bytes, L) for v in writer.base._views.values())
    all_views = {v.package_id: v for v in (*profile.get('clock_dependencies',()), *pre_dependencies, *dependencies, record_view, initial, pin.source_view, pre_view, document_view, native_document_view, schedule_view, run_view, rview, handoff_view)}
    registry = SuppliedRegistryContext(ExactDriverRegistry(), ExactDecisionRegistry(), PayloadRegistry())
    records.install(registry.payloads)
    def read(): return api.PinnedReadContext(tuple(all_views.values()), api.supplied_read(all_views), registry, L)
    return SimpleNamespace(input_artifact=n(data),query_artifact=n(query),native_configuration=n(configuration),pin=pin, initial=initial, native_builder=b, source=source, document=document, analytic=analytic, claim=claim,
        schedule=schedule, schedule_ref=schedule_ref, run=run, handoff=handoff, request=qualified(projected.value.request, rview.package_id),
        attempt=qualified(projected.value.attempt, rview.package_id), channel=qualified(stage_channel, run_view.package_id),
        condition=qualified(condition_ref, run_view.package_id), task=qpre(task), information=qualified(info, run_view.package_id),
        payload_requirement=qualified(stage_req, run_view.package_id), case=qpre(case), trial=qualified(trial_ref, run_view.package_id),
        native_entry=n(entry), bridge=n(bridge), document_store=n(store), endpoint=n(endpoint), policy=n(policy),
        domain=domain_body, questions=[n(q) for q in selected_questions], all_views=all_views, registry=registry, read=read)
