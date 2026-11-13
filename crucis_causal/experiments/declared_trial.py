"""Generic explicit single-slot scientific spine using existing S2 contracts.

DLV-08/09/10. This constructs new condition/trial/resolution metadata; it never
relabels an existing run. It asserts no assessment pass, scientific truth,
independent case, native readiness or permission. Callers supply those premises
and use the existing bind_run/compiler gates separately.
"""
from dataclasses import dataclass

from .errors import ServiceError
from .model import contract, index, known, not_applicable, reference, scope, source
from .operations import atomic, get, parameter


@dataclass(frozen=True, slots=True)
class NativeProjection:
    recipient: dict
    configuration: dict
    operation: dict
    response: dict
    route: str
    transport: dict
    completion: dict
    presentation_policy: dict
    resource_policy: dict
    recovery_policy: dict


@dataclass(frozen=True, slots=True)
class Channel:
    information: dict
    recipient: dict
    domain: dict
    payload_requirement: dict
    disposition: str
    parameters: tuple = ()


@dataclass(frozen=True, slots=True)
class TrialSpec:
    source_case: dict
    case_slot: dict
    case_requirement: dict
    task: dict
    domain: dict
    condition_key: dict
    repeat_key: dict
    purpose: dict
    native: NativeProjection
    channels: tuple
    definitions: tuple
    limits: tuple


@dataclass(frozen=True, slots=True)
class TrialDraft:
    plan: dict
    trial: dict
    condition: dict
    information: dict
    subject: dict
    resolution: dict


def prepare(spec, context):
    """Return an atomic S2 draft, still requiring actual eligibility assessments."""
    def build(tx):
        if not isinstance(spec, TrialSpec) or not isinstance(spec.native, NativeProjection) or not isinstance(spec.channels, tuple) or not 1<=len(spec.channels)<=64:
            raise ServiceError('s2.declared_trial_spec_required')
        get(spec.source_case,context,'s2.case_revision'); slot=get(spec.case_slot,context,'s2.case_slot')
        requirement=get(spec.case_requirement,context,'s2.requirement')
        located=context.read.resolver.record(spec.case_slot,context.read.active_package,context.read.access,context.read.limits)
        actual=context.read.resolver.record(slot['payload']['requirement'],located.package_id,context.read.access,context.read.limits)
        if actual.record!=requirement: raise ServiceError('s2.declared_case_requirement_mismatch')
        get(spec.task,context,'s2.task_binding'); get(spec.domain,context,'s1.domain')
        n=spec.native; get(n.recipient,context,'s1.component'); get(n.configuration,context,'s1.configuration'); get(n.presentation_policy,context,'s1.policy')
        if type(n.route) is not str or not n.route: raise ServiceError('s2.declared_route_unqualified')
        channel_refs=[]; seen=set()
        for channel in spec.channels:
            if not isinstance(channel,Channel): raise ServiceError('s2.declared_channel_required')
            # Duplicate channels with the same recipient/type make ingress
            # correlation ambiguous; express multiple inputs in a schema or
            # separate explicit recipient boundary instead of guessing.
            from .codec import record_bytes
            key=record_bytes([channel.information,channel.recipient])
            if key in seen: raise ServiceError('s2.declared_channel_ambiguous')
            seen.add(key)
            channel_refs.append(tx.add('channel_binding',{'information':channel.information,'recipient':channel.recipient,
                'domain':channel.domain,'payload_requirement':channel.payload_requirement,'disposition':channel.disposition,
                'parameters':list(channel.parameters),'scope':scope(spec.domain),'source':source(context.author)}))
        information=tx.add('information_policy',{'channels':index(channel_refs),'state_policy':not_applicable(),
            'constraints':[],'scope':scope(spec.domain),'source':source(context.author)})
        condition=tx.add('condition',{'condition_key':spec.condition_key,'applies_to':scope(spec.domain),
            'varies':[],'preserves':[],'information':information,'transforms':[],'parameters':[],'source':source(context.author)})
        support=parameter(tx,context,'native_handoff',{'recipient':known(n.recipient),'operation':known(n.operation),
            'response':known(n.response),'route':known(n.route),'transport':known(n.transport),'configuration':known(n.configuration),
            'support':known([n.recipient]),'completion':known(n.completion),'completion_parameters':known([]),
            'presentation_policy':known(n.presentation_policy),'resource_policy':n.resource_policy,'recovery_policy':n.recovery_policy})
        subject=tx.add('subject_binding',{'native_subject':known(n.recipient),'configuration':known(n.configuration),
            'support':known(support),'requirements':[],'parameters':[],'scope':scope(spec.domain),'source':source(context.author)})
        plan=reference(context.identities.allocate(),'plan_snapshot')
        trial=tx.add('trial_slot',{'origin_plan':plan,'case_requirement':spec.case_slot,'task':spec.task,
            'condition':condition,'subject':subject,'repeat_key':spec.repeat_key,'randomness':[],'source':source(context.author)})
        tx.add('plan_snapshot',{'purpose':spec.purpose,'definitions':list(spec.definitions),'collections':[spec.case_slot],
            'tasks':[spec.task],'conditions':[condition],'subjects':[subject],'comparisons':[],'trials':index([trial]),
            'resolution_requirements':[spec.case_requirement],'commitment_requirements':[],'prior_evidence':index(),
            'limitations':list(spec.limits),'source':source(context.author)},plan['target'])
        resolution=tx.add('resolution_receipt',{'entries':[{'role':'s2.case','requirement':spec.case_requirement,
            'selected':index([spec.source_case]),'rule':contract('s2.explicit_single_selection'),'basis':[spec.source_case]}],
            'candidates':index([spec.source_case]),'scope':scope(spec.case_requirement),'source':source(context.author)})
        value=TrialDraft(plan,trial,condition,information,subject,resolution)
        return value,(),(plan,trial,resolution)
    return atomic(context,build)
