"""Study preparation and forwarding through the original S3 lifecycle.

No live grant is minted here; S3 rechecks durable intent, exact binding, owners,
clock and physical boundary. Lost acknowledgements are reconciled, never replayed
as an automatic fresh launch by this layer.
"""
from dataclasses import dataclass
import weakref
from crucis_causal.execution import api
from crucis_causal.execution.coordinator import Coordinator as S3
from crucis_causal.execution.journal import resolve_binding
from crucis_causal.execution.model import ExecutionError,canonical,qualified
from crucis_causal.continuous.packages import positive
from crucis_causal.q1_pilot.main_admission import prepare as prepare_core
from . import records,frames
from .drivers import Products

QUALIFICATION={'name':'crucis.q1_study.case_qualification','version':records.VERSION}
FREEZE={'name':'crucis.q1_study.freeze_qualification','version':records.VERSION}
EFFECT_BINDING={'name':'crucis.q1_study.effect_binding_qualification','version':records.VERSION}
_KEY=object()
_ISSUED=weakref.WeakSet()


def case_question(product):
    if product not in records.PRODUCTS:raise ExecutionError('study.product')
    return {**QUALIFICATION,'name':QUALIFICATION['name']+'.'+product}


def assessment_scope(record,question,subjects,assessor,anchor):
    """Reject narrower conditional checks or aggregate scopes as exact joins."""
    p=record['payload'];actual=[canonical(qualified(r,anchor)) for r in p['scope']['subjects']]
    required=list(map(canonical,subjects))
    if (len(actual)!=len(required) or set(actual)!=set(required) or p['scope']['qualifiers'] or
        p['procedure']!=question or p['basis']['extent']!='complete_for_scope' or p['basis']['gaps']):
        raise ExecutionError('study.qualification_scope_or_procedure_mismatch')
    if qualified(record['producer'],anchor)!=assessor:raise ExecutionError('study.unadopted_assessor')


def core_selection(core,selected,slot):
    """Join readable study labels to legacy UUIDs through the actual S2 case."""
    matches=[row for row in core['slots'] if row['case_slot']==slot['subject']]
    if len(matches)!=1 or matches[0]['input_key']!=selected['input_key']:
        raise ExecutionError('study.core_case_identity_mismatch')
    return matches[0]


@dataclass(frozen=True,eq=False,init=False)
class PreparedCase:
    case_bytes: bytes
    case_pin_bytes: bytes
    freeze_bytes: bytes
    freeze_pin_bytes: bytes
    product: object
    def __init__(self,key,case_bytes,case_pin_bytes,freeze_bytes,product,*,freeze_pin_bytes=None):
        if key is not _KEY or freeze_pin_bytes is None:raise ExecutionError('study.installed_preparation_required')
        for name,value in [('case_bytes',case_bytes),('case_pin_bytes',case_pin_bytes),('freeze_bytes',freeze_bytes),('product',product),('freeze_pin_bytes',freeze_pin_bytes)]:
            object.__setattr__(self,name,value)
        _ISSUED.add(self)


def prepare_case(case_pin,freeze_pin,*,read,products,driver_registry,adopted_assessor,freeze_checks,core_arguments=None):
    """Resolve exact membership/material and adopted scoped S3 checks. No effects."""
    if not isinstance(products,Products):raise ExecutionError('study.product_registry_required')
    resolve=records.resolver(read)
    case=records.validate('QualifiedCase',resolve.artifact(case_pin,'QualifiedCase'))
    lane=frames.lane(case['lane'],resolve)
    if lane['purpose']!=case['purpose'] or case['slot'] not in {x['key'] for x in lane['slots']} or case['product'] not in lane['products']:
        raise ExecutionError('study.case_frame_or_purpose_mismatch')
    slot=next(x for x in lane['slots'] if x['key']==case['slot'])
    material=records.validate('MaterialSpec',resolve.artifact(case['material'],'MaterialSpec'))
    reference=records.validate('ReferenceBasis',resolve.artifact(case['reference'],'ReferenceBasis'))
    if material['purpose']!=case['purpose'] or material['actual']['state']!='known':raise ExecutionError('study.material_not_realized')
    width=len(material['columns']);rows=int(material['rows'])
    if case['product'] in ('copilot_stock','copilot_delivery','matmcd_azure') and (width>20 or width==20 and rows>1000):
        raise ExecutionError('study.model_input_shape_outside_roster')
    if case['purpose']=='main_study' and lane['lane']=='harder' and (rows!=1000 or width not in (10,20,50)):
        raise ExecutionError('study.harder_input_shape')
    if case['purpose']=='main_study' and lane['lane']=='core':
        if core_arguments is None:raise ExecutionError('study.actual_core_preparation_required')
        from crucis_causal.q1_pilot import main_records
        from crucis_causal.q1_pilot.main_admission import study as read_core
        arguments=dict(core_arguments)
        if arguments.get('read') is not read:raise ExecutionError('study.core_read_context_mismatch')
        prepared_core=prepare_core(**arguments)
        core=read_core(prepared_core['study'],main_records.resolver(read));selected=prepared_core['selected'][0]
        core_selection(core,selected,slot)
        if (core['frame']!=lane['frame'] or width!=5 or rows!=1000 or
            material['numerical_policy']!='core_interval' or selected['data']['artifact']!=material['actual']['value']['artifact']):
            raise ExecutionError('study.core_material_or_frame_mismatch')
    if any(x['audience']!=case['audience'] for x in (lane,material,reference)):raise ExecutionError('study.audience_mismatch')
    if material['origin']!=slot['source']:raise ExecutionError('study.material_source_mismatch')
    resolve.blob(material['actual']['value']);resolve.blob(material['projection']);resolve.blob(material['license'])
    resolve.blob(reference['derivation']);resolve.blob(reference['available_information'])
    for countermodel in reference['countermodels']:resolve.blob(countermodel)
    freeze=resolve.blob(freeze_pin)
    if not freeze_checks:raise ExecutionError('study.freeze_unqualified')
    product=products.require(case['product'],driver_registry,purpose=case['purpose'],query=resolve.blob(lane['query']),source=resolve.blob(slot['source']))
    # Assess premises before capturing the resulting QualifiedCase. Requiring
    # the result itself as its own qualification subject would create a cycle.
    premises=[case['lane']['artifact'],case['material']['artifact'],case['reference']['artifact'],
              slot['subject'],lane['query']['artifact'],product.descriptor.implementation.reference]
    for checks,question,subjects in ((case['qualification'],case_question(case['product']),premises),
        (freeze_checks,FREEZE,[case_pin['artifact'],freeze_pin['artifact']])):
        for check in checks:
            r=positive(check,question,subjects,read)
            assessment_scope(r,question,subjects,adopted_assessor,check['package_id'])
    return PreparedCase(_KEY,canonical(case),canonical(case_pin),freeze,product,freeze_pin_bytes=canonical(freeze_pin))


class Coordinator:
    def __init__(self,s3):
        if not isinstance(s3,S3):raise ExecutionError('study.actual_s3_coordinator_required')
        self.s3=s3
    def dispatch(self,case,prepared,expected_head,context,admission_occurrence,transmission_occurrence,*,binding_checks,adopted_assessor):
        if not isinstance(case,PreparedCase) or case not in _ISSUED or not isinstance(prepared,api.PreparedOperation):raise ExecutionError('study.prepared_case_required')
        binding=resolve_binding(prepared.binding,prepared.source_view.package_id,
            records.core.stage.resolver_for(context.read))
        import json
        case_ref=json.loads(case.case_pin_bytes)['artifact']
        # Launch roles have a closed S3 grammar and cannot carry an extra S1
        # artifact. Bind the exact original operation and case with a separate
        # adopted assessment instead of weakening that grammar or Native args.
        if not binding_checks:raise ExecutionError('study.effect_binding_unqualified')
        for check in binding_checks:
            r=positive(check,EFFECT_BINDING,[prepared.binding,case_ref],context.read)
            assessment_scope(r,EFFECT_BINDING,[prepared.binding,case_ref],adopted_assessor,check['package_id'])
        body=json.loads(case.case_bytes)
        if body['purpose']=='main_study':
            parameters={p['key']:p['value'] for p in binding.record['payload']['parameters']}
            if parameters.get('purpose',{}).get('value')!='scientific_run':raise ExecutionError('study.main_scientific_binding_required')
        if prepared.driver.method is not case.product.descriptor.method:raise ExecutionError('study.dispatch_product_mismatch')
        admitted=self.s3.admit(prepared,expected_head,context,admission_occurrence)
        if admitted.state!='completed':return admitted
        return self.s3.issue(admitted.value,context,transmission_occurrence)
    def reconcile(self,view,goal,context):
        if goal.kind not in ('wait','reconcile','reconnect','stop','close'):raise ExecutionError('study.fresh_effect_requires_new_admission')
        return self.s3.recover(view,goal,context)
