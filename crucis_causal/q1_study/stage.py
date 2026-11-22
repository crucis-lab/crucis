"""Additive main-stage carriers; legacy development formats remain closed.

DLV-08/09/10. Decoding is not admission. Main stage eligibility additionally
requires the actual prepared case, exact effect assessment and core material
witness. No seed, provider, Native launcher or authority is obtained from JSON.
"""
from copy import deepcopy
import json
from functools import lru_cache

from jsonschema import Draft202012Validator
from crucis_causal.continuous import records as continuous, recipes, delivery
from crucis_causal.continuous.packages import positive
from crucis_causal.execution import api, codec, stage_records as base, proof_records
from crucis_causal.execution.model import ExecutionError, canonical, qualified, walk
from crucis_causal.execution.journal import resolve_binding
from crucis_causal.execution.scientific import match_run
from . import records as study

VERSION='1.0.0'
SCALAR=continuous.for_profile(recipes.DIVERSE)
MAIN=frozenset(('Plan','StageBinding','StageActionValidity','DeliveryObservation'))
POLICY={'name':'crucis.q1_study.stage_policy','version':VERSION}


def selected(shape):
    names={'Plan':'stage_plan','StageBinding':'stage_binding',
           'StageActionValidity':'stage_action_validity','DeliveryObservation':'delivery_observation'}
    return {'name':'crucis.q1_study.'+names[shape],'version':VERSION} if shape in MAIN else SCALAR.selected(shape)


@lru_cache(maxsize=1)
def definitions():
    defs=deepcopy(continuous.definitions(recipes.DIVERSE))
    pins=proof_records.definitions({}, {})
    # Namespace only the bound-pin definitions. Other stage/numerical types
    # retain their original grammar rather than inheriting unrelated changes.
    for old,new in [('NatText','MainNatText'),('FullDigest','MainFullDigest'),('BoundBlob','MainBoundBlob')]:
        value=deepcopy(pins[old])
        def rewrite(item):
            if isinstance(item,dict):
                for k,v in item.items():
                    if k=='$ref' and v in ('#/$defs/NatText','#/$defs/FullDigest'):
                        item[k]={'#/$defs/NatText':'#/$defs/MainNatText','#/$defs/FullDigest':'#/$defs/MainFullDigest'}[v]
                    else:rewrite(v)
            elif isinstance(item,list):
                for child in item:rewrite(child)
        rewrite(value);defs[new]=value
    bound=deepcopy(defs['MainBoundBlob'])
    bound['properties']['payload_format']={'const':study.selected('QualifiedCase')}
    bound['required'].append('payload_format');defs['MainQualifiedCase']=bound
    defs['Scientific']['properties']['phase']={'const':'main_study'}
    for shape in MAIN:defs[shape]['properties']['contract']={'const':selected(shape)}
    defs['Plan']['properties'].update(qualified_case={'$ref':'#/$defs/MainQualifiedCase'},freeze={'$ref':'#/$defs/MainBoundBlob'})
    defs['Plan']['required'].extend(('qualified_case','freeze'))
    return defs


@lru_cache(maxsize=4)
def validator(shape):
    if shape not in MAIN:raise ExecutionError('study.main_stage_shape')
    return Draft202012Validator({'$defs':definitions(),'$ref':'#/$defs/'+shape})


def validate(shape,value):
    if shape not in MAIN:return SCALAR.validate(shape,value)
    raw=canonical(value)
    if len(raw)>16777216:raise ExecutionError('study.main_stage_byte_limit')
    value=codec.loads(raw,api.Limits())
    error=next(validator(shape).iter_errors(value),None)
    if error:raise ExecutionError('study.main_stage_grammar','/'+ '/'.join(map(str,error.absolute_path)))
    codec._semantics({'records':[],'payload':value})
    # The new schema already checked the exact new identity and main phase.
    # Reuse the shared field invariants without asking the legacy identity
    # checker to recognize a new contract. No phase/field is substituted and
    # this view is never passed to a legacy decoder or published as a Plan.
    base._local_invariants(shape,{k:v for k,v in value.items() if k!='contract'})
    return value


def loads(shape,raw):return validate(shape,codec.loads(raw,api.Limits()))


class Records:
    """Explicit installed codec selection; no legacy format is reinterpreted."""
    profile=recipes.DIVERSE
    VERSION=VERSION
    selected=staticmethod(selected)
    validate=staticmethod(validate)
    loads=staticmethod(loads)
    def __getattr__(self,name):return getattr(SCALAR,name) if hasattr(SCALAR,name) else getattr(base,name)
    def install(self,payloads):
        if any(payloads.supports(selected(s)) for s in MAIN):raise ExecutionError('study.main_stage_duplicate_install')
        if not payloads.supports(base.selected('Plan')):base.install(payloads)
        if not payloads.supports(SCALAR.selected('Plan')):SCALAR.install(payloads)
        for shape in MAIN:payloads.register(selected(shape),lambda value,shape=shape:validate(shape,value))
    def typed(self,ref,shape,context):
        if shape not in MAIN:return SCALAR.typed(ref,shape,context)
        resolver=base.resolver_for(context);record,pid=resolver.record(ref,ref['package_id']);resolver.closure(pid)
        if record['record_type']!='s3.typed_payload' or record['payload']['payload_contract']!=selected(shape):
            raise ExecutionError('study.main_stage_typed_identity')
        value=validate(shape,resolver.payload(ref,pid,context.registry.payloads))
        self._source(value,resolver);return value
    def artifact(self,ref,shape,context):
        if shape not in MAIN:return SCALAR.artifact(ref,shape,context)
        resolver=base.resolver_for(context);record,pid=resolver.record(ref,ref['package_id']);resolver.closure(pid)
        if record['record_type']!='s1.artifact_snapshot' or record['payload']['format'].get('state')!='known' or record['payload']['format'].get('value')!=selected(shape):
            raise ExecutionError('study.main_stage_artifact_identity')
        value=loads(shape,base.artifact(ref,context));self._source(value,resolver);return value
    @staticmethod
    def _source(value,resolver):
        for _,item,_ in walk(value['source']):
            if isinstance(item,dict) and item.get('binding')=='external' and 'target_type' in item:
                resolver.record(item,item['package_id']);resolver.closure(item['package_id'])


RECORDS=Records()


def join(plan,prepared_case,read,*,binding_checks,adopted_assessor,material):
    """Exact main-core join, separate from syntax and original S3 authority.

    The issued material witness supplies the actual S2 case revision. Repeating
    this pure check cannot issue a grant, release a liability or launch work.
    """
    from .coordinator import PreparedCase,_ISSUED,EFFECT_BINDING,assessment_scope
    from crucis_causal.q1_pilot import main_admission
    plan=validate('Plan',plan)
    if not isinstance(prepared_case,PreparedCase) or prepared_case not in _ISSUED:
        raise ExecutionError('study.main_stage_prepared_case_required')
    pin=json.loads(prepared_case.case_pin_bytes)
    if plan['qualified_case']!=pin:raise ExecutionError('study.main_stage_case_mismatch')
    if plan['freeze']!=json.loads(prepared_case.freeze_pin_bytes):raise ExecutionError('study.main_stage_freeze_identity_mismatch')
    if not isinstance(material,main_admission.Material) or material not in main_admission._ISSUED:
        raise ExecutionError('study.main_stage_material_required')
    resolve=study.resolver(read)
    case=resolve.artifact(pin,'QualifiedCase')
    if canonical(case)!=prepared_case.case_bytes or case['purpose']!='main_study':raise ExecutionError('study.main_stage_case_purpose')
    if resolve.blob(plan['freeze'])!=prepared_case.freeze_bytes:raise ExecutionError('study.main_stage_freeze_mismatch')
    lane=resolve.artifact(case['lane'],'StudyLaneSpec')
    if lane['lane']!='core':raise ExecutionError('study.main_stage_core_profile_only')
    actual=resolve.artifact(case['material'],'MaterialSpec')
    if actual['actual']['state']!='known' or actual['actual']['value']['content_digest']['value']!=material.data_sha256:
        raise ExecutionError('study.main_stage_material_mismatch')
    r=base.resolver_for(read);command,pid=r.record(plan['native']['launch_intent'],plan['native']['launch_intent']['package_id'])
    if command['record_type']!='s3.effect_command':raise ExecutionError('study.main_stage_launch_command')
    binding=qualified(command['payload']['binding'],pid)
    resolved=resolve_binding(binding,pid,r)
    for role,expected in [('request',plan['native']['request']),('attempt',plan['native']['attempt']),
                          ('binding',plan['native']['binding']),('scientific_binding',plan['scientific']['run'])]:
        entries=[e for e in resolved.inputs.entries if e.role=='s3.role.'+role]
        if len(entries)!=1 or qualified(entries[0].reference,entries[0].source_package)!=expected:
            raise ExecutionError('study.main_stage_original_launch_mismatch')
    parameters={p['key']:p['value'] for p in resolved.record['payload']['parameters']}
    if parameters['purpose'].get('value')!='scientific_run':raise ExecutionError('study.main_stage_scientific_purpose')
    if not binding_checks:raise ExecutionError('study.main_stage_effect_binding_required')
    for check in binding_checks:
        record=positive(check,EFFECT_BINDING,[binding,pin['artifact']],read)
        assessment_scope(record,EFFECT_BINDING,[binding,pin['artifact']],adopted_assessor,check['package_id'])
    match=match_run(plan['scientific']['run'],plan['native']['request'],plan['native']['attempt'],plan['native']['handoff'],r)
    task,tpid=r.record(plan['scientific']['task'],plan['scientific']['task']['package_id'])
    expected=json.loads(material.member_bytes)['case_revision']['value']
    if task['record_type']!='s2.task_binding' or [qualified(x,tpid) for x in task['payload']['cases']]!=[expected]:
        raise ExecutionError('study.main_stage_case_revision_mismatch')
    if [qualified(x,tpid) for x in task['payload']['domains']]!=[plan['domain']['variables']]:
        raise ExecutionError('study.main_stage_task_domain_mismatch')
    run,rpid=r.record(match.run,match.run['package_id']);trial,trialpid=r.record(run['payload']['trial'],rpid)
    if qualified(trial['payload']['task'],trialpid)!=plan['scientific']['task']:
        raise ExecutionError('study.main_stage_task_mismatch')
    if qualified(trial['payload']['condition'],trialpid)!=plan['scientific']['condition']:
        raise ExecutionError('study.main_stage_condition_mismatch')
    condition,cpid=r.record(plan['scientific']['condition'],plan['scientific']['condition']['package_id'])
    if qualified(condition['payload']['information'],cpid)!=plan['scientific']['information_policy']:
        raise ExecutionError('study.main_stage_information_mismatch')
    return case


class CoreProfile:
    """Main carrier around the unchanged .3 continuous domain/document rule."""
    records=RECORDS
    policy=POLICY
    def __init__(self,class_definition,*,prepared_case,material,binding_checks,adopted_assessor):
        self.class_definition=class_definition
        self.prepared_case,self.material=prepared_case,material
        self.binding_checks,self.adopted_assessor=tuple(binding_checks),adopted_assessor
    @property
    def rendering(self):return delivery.rendering(SCALAR)
    def domain(self,plan,context):
        from crucis_causal.q1_pilot import main_admission,main_records
        if not isinstance(self.material,main_admission.Material) or self.material not in main_admission._ISSUED:
            raise ExecutionError('study.main_stage_material_required')
        member=json.loads(self.material.member_bytes)
        resolve=main_records.resolver(context)
        intent=resolve.artifact(member['intent']['value'],'RealizationIntent')
        generation=SCALAR.artifact(intent['generation_spec'],'GenerationSpec',context)
        if generation['reference_class']!=self.class_definition:
            raise ExecutionError('study.main_stage_source_class_mismatch')
        if plan.get('contract')==selected('Plan'):
            join(plan,self.prepared_case,context,binding_checks=self.binding_checks,adopted_assessor=self.adopted_assessor,material=self.material)
        else:SCALAR.validate('LaunchSchedule',plan)
        # RealProfile explicitly supports this domain-only request. It is not
        # a fabricated old Plan carrying a substituted main phase.
        return delivery.RealProfile(self.class_definition,SCALAR).domain({'domain':plan['domain']},context)
    def document(self,plan,context):return delivery.RealProfile.document(self,plan,context)
