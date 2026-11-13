"""Observe an actual owned connection; metadata alone cannot supply this witness.

DLV-08/09/10. This qualifies the cooperative handle/command/attempt/state link,
not input truth, scientific meaning, callback source, hostile isolation or future
permission. A supported stage association still needs its explicit scoped
assessment/publication. Existing reported records are never rewritten.
"""
from dataclasses import dataclass

from . import api, stage_records as records
from .drivers import NativeDriver, _capture
from .identity import coordinate
from .model import ExecutionError, canonical, qualified
from .private_actuator import PrivateActuator
from .stage_boundary import decode_before
from .stage_owner_guard import LiveStageOwnerGuard

PROFILE={'name':'crucis.owned_private_stage.connection_witness','version':'0.1.0-design.1'}


@dataclass(frozen=True,slots=True)
class ConnectionWitness:
    current: dict
    epoch: str
    artifact: dict
    evidence: api.RecordDelta


def inspect_connection(driver,handle,before,guard,context):
    before=decode_before(canonical(before))
    if not isinstance(driver,NativeDriver) or not isinstance(guard,LiveStageOwnerGuard):
        raise ExecutionError('crucis.actual_stage_services_required')
    resolver=records.resolver_for(context)
    subject,pid=resolver.record(before['native_subject'],before['native_subject']['package_id'])
    if subject['record_type']!='s3.native_subject' or qualified(subject['payload']['origin_attempt'],pid)!=before['attempt']:
        raise ExecutionError('crucis.actual_stage_origin_mismatch')
    descriptor=resolver.payload(subject['payload']['descriptor'],pid,context.registry.payloads)
    connection=driver.connections.get(handle,descriptor=descriptor,role='s3.connection.controller',epoch=before['owner_epoch'])
    if connection.source!=before['original_launch'] or not isinstance(connection.runtime,PrivateActuator):
        raise ExecutionError('crucis.actual_private_stage_connection_mismatch')
    actor=connection.runtime
    if actor.process.poll() is not None or guard.guard('observe_stage',None,before) is not True:
        raise ExecutionError('crucis.actual_stage_live_owner_unestablished')
    actual=actor.read()
    if actual!={k:before[k] for k in ('state_identity','documents','domain_order')} or actual!=actor.ready():
        raise ExecutionError('crucis.actual_stage_projection_changed')
    origins=tuple(qualified(r,pid) for r in subject['payload']['basis'])
    if not origins or any(r['target_type']!='s1.artifact_snapshot' for r in origins):
        raise ExecutionError('crucis.actual_stage_launch_capture_unavailable')
    body={'contract':PROFILE,'command':before['original_launch'],'attempt':before['attempt'],
        'native_subject':before['native_subject'],'descriptor':descriptor,'controller_epoch':connection.epoch,
        'owned_outer_process_id':str(actor.process.pid),'worker_source_sha256':actor.source,
        'private_channel_nonce':actor.channel,'stage_occurrence':before['stage_occurrence'],'current':actual,
        'scope':'Actual owned controller/command/attempt and live state projection; callback/input/meaning/isolation qualifications remain separate.'}
    artifact,snapshot=_capture(canonical(body),PROFILE,context.views,origins=origins,basis='derived')
    return ConnectionWitness(actual,connection.epoch,artifact,api.RecordDelta(snapshot.records,(),(snapshot,*context.views)))
