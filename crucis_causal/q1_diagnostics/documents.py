"""Closed ordinary-JSON artifacts on S1 carriers; no S3 wire reinterpretation."""
import base64
from . import accounts, reporting, runplan, sources
from .contracts import fields, require, loads_json
from crucis_causal.execution.schema import validate_value


def outcome(value):
    fields(value, ('format','branch','binding','product','question','request_digest','source_digest',
        'maximum_request_microUSD','state','response_base64','parsed','reported_cost_microUSD',
        'unvalidated_cost','provider_job_identity','scope','full_workflow_result_established'))
    require(value['format'] == {'name':'crucis.qda.outcome','version':'1.0.0'}, 'outcome_version')
    for name in ('branch','product'):accounts.key(value[name])
    require(value['question'] in accounts.QUESTIONS and type(value['binding']) is str
            and len(value['binding']) == 64 and all(c in '0123456789abcdef' for c in value['binding']), 'outcome_identity')
    for name in ('request_digest','source_digest'):validate_value(value[name],'Digest')
    require(value['state'] in ('parsed','parse_failure','needs_external_response','reply_unobserved','auditor_fault'), 'outcome_state')
    require(type(value['maximum_request_microUSD']) is int and 0 <= value['maximum_request_microUSD'] <= 3_000_000, 'outcome_quote')
    cost=value['reported_cost_microUSD']
    require(cost is None or type(cost) is int and 0 <= cost <= 3_000_000, 'outcome_bill')
    require(value['unvalidated_cost'] is None or type(value['unvalidated_cost']) is str and len(value['unvalidated_cost']) <= 64, 'unvalidated_bill')
    require(value['provider_job_identity'] == 'not_established' and value['scope'] == 'request_boundary_component'
            and value['full_workflow_result_established'] is False, 'outcome_scope')
    if value['state'] == 'reply_unobserved':
        require(value['response_base64'] is None and value['parsed'] is None and cost is None, 'lost_reply_not_empty')
    else:
        require(type(value['response_base64']) is str and len(value['response_base64']) <= 174764, 'reply_encoding')
        try:
            raw=base64.b64decode(value['response_base64'],validate=True)
            require(len(raw) <= 131072 and base64.b64encode(raw).decode() == value['response_base64'], 'reply_encoding')
        except ValueError:require(False,'reply_encoding')
    require(type(value['parsed']) is dict if value['state'] == 'parsed' else value['parsed'] is None, 'parsed_disposition')
    return value


def validate(value):
    require(type(value) is dict and type(value.get('format')) is dict, 'document_format')
    name=value['format'].get('name')
    if name == 'crucis.qda.opportunity':return accounts.opportunity(value)
    if name == 'crucis.qda.source':return sources.validate(value)
    if name == 'crucis.qda.diagnosis':return reporting.diagnosis(value)
    if name == 'crucis.qda.outcome':return outcome(value)
    if name == 'crucis.qda.runplan':
        require(type(value.get('slots')) is list, 'runplan_slots')
        opportunities=[]
        for row in value['slots']:
            require(type(row) is dict and 'opportunity' in row, 'runplan_slots')
            if row['opportunity'] not in opportunities:opportunities.append(row['opportunity'])
        expected=runplan.plan(opportunities,tier=value.get('tier'),mode=value.get('mode'))
        require(value == expected, 'runplan_changed')
        return value
    require(False,'unknown_document_format')


def loads(raw):
    value=loads_json(raw,maximum=1048576)
    return validate(value)
