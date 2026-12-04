"""QDA-06 source-linked explanations; actual claim rendering remains with S6."""
from copy import deepcopy
from crucis_causal.measurement import resolution as s4
from crucis_causal.finding import resolution as s5
from crucis_causal.reporting import resolution as s6
from crucis_causal.reporting.rendering import plan_render, render, check_fidelity
from crucis_causal.reporting.verification import prepare_certificate
from crucis_causal.q1_study.claims import affected
from .accounts import key
from .contracts import fields, link, require


def diagnosis(value):
    fields(value, ('format','key','opportunity','cutoff','behavior','mechanism','evidence',
                   'alternatives','prediction','observed_check','uncertainty','safeguard_requirements',
                   'transfer_limits','predecessor'))
    require(value['format'] == {'name':'crucis.qda.diagnosis','version':'1.0.0'}, 'diagnosis_version')
    from crucis_causal.execution.model import canonical
    require(len(canonical(value)) <= 131072, 'diagnosis_byte_limit')
    for name in ('key','opportunity'): key(value[name])
    from .accounts import typed_ref
    typed_ref(value['cutoff'],'s3.frontier')
    require(type(value['evidence']) is list and 1 <= len(value['evidence']) <= 32, 'diagnosis_evidence')
    for item in value['evidence']: link(item)
    for name in ('behavior','mechanism','prediction','observed_check','uncertainty','safeguard_requirements','transfer_limits'):
        require(type(value[name]) is str and 0 < len(value[name]) <= 8192, 'diagnosis_text')
    require(type(value['alternatives']) is list and 1 <= len(value['alternatives']) <= 32, 'alternative_roster')
    seen = set()
    for row in value['alternatives']:
        fields(row,('key','state','evidence','limit')); key(row['key'])
        require(row['key'] not in seen and row['state'] in ('supported','contradicted','unresolved'), 'alternative_state')
        seen.add(row['key'])
        require(type(row['evidence']) is list and len(row['evidence']) <= 16 and type(row['limit']) is str, 'alternative_evidence')
        if row['state'] != 'unresolved': require(row['evidence'], 'alternative_without_evidence')
        for item in row['evidence']: link(item)
    if value['predecessor'] is not None: link(value['predecessor'])
    return deepcopy(value)


def lineage(*, measurement, finding=None, report=None, references):
    """Use each subsystem's real reader; never guess a cross-schema S3 Ref."""
    require(isinstance(measurement,s4.ResolvedView), 'actual_s4_view_required')
    if finding is not None: require(isinstance(finding,s5.ResolvedView), 'actual_s5_view_required')
    if report is not None: require(isinstance(report,s6.ResolvedAccount), 'actual_s6_view_required')
    require(type(references) is dict and {'question','scope','calculation','result'} <= set(references)
            and set(references) <= {'question','scope','calculation','result','finding','report'}, 'lineage_roles')
    expected = {'question':('s4.question_instance',measurement), 'scope':('s4.scope',measurement),
                'calculation':('s4.calculation',measurement),'result':('s4.result',measurement),
                'finding':('s5.assessment',finding),'report':('s6.view',report)}
    rows = {}
    for role,bound in references.items():
        fields(bound,('reference','anchor'))
        kind,view = expected[role]; require(view is not None, 'lineage_reader_missing')
        record = view.reader().read(bound['reference'],bound['anchor'])
        require(record.contract['name'] == kind, 'lineage_record_type')
        rows[role] = {'package':record.package_id,'record':record.record_id,'digest':record.package_digest}
    # Resolution proves identity/access. Actual semantic dependency, cutoff,
    # scientific suitability and S6 fidelity still require their own procedures.
    return {'roles':rows,'state':'typed_roles_resolved','semantic_closure_established':False,
            'public_release_authorized':False}


def technical_index(accounts):
    require(type(accounts) in (list,tuple) and len(accounts) <= 512, 'diagnosis_limit')
    checked = [diagnosis(v) for v in accounts]
    require(len({v['key'] for v in checked}) == len(checked), 'duplicate_diagnosis')
    return {'diagnoses':checked,'claim_level':'scoped_explanations_with_explicit_alternatives',
            'global_correctness_percentage':None,'Q2_guard_efficacy_established':False}
