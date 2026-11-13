"""Bind an actual private native actor to the common host StageReceiver.

No metadata creates a process, actor or source implementation. The caller
supplies actual owned objects; the receiver must recheck the live owner before
every effect. Child replies are observed mechanics, never S3 authority.
"""
import copy

from .model import ExecutionError, canonical
from .private_actuator import PrivateActuator
from .registry import supplied_callable, _verify_implementation
from .stage_boundary import decode_before
from .stage_receiver import StageAccessor


def bind_actor(actor,template,implementation):
    if not isinstance(actor,PrivateActuator): raise ExecutionError('crucis.actual_native_actor_required')
    _verify_implementation(implementation)
    before = decode_before(canonical(template))
    initial = actor.ready()
    if initial != {key:before[key] for key in ('state_identity','documents','domain_order')}:
        raise ExecutionError('crucis.actual_actor_before_mismatch')
    def read():
        value = actor.read()
        if value['state_identity'] != before['state_identity'] or value['domain_order'] != before['domain_order']:
            raise ExecutionError('crucis.actual_actor_state_changed')
        return decode_before(canonical({**copy.deepcopy(before),'documents':value['documents']}),after=True)
    def append(document): actor.append(document)
    def advance(): actor.advance()
    return StageAccessor(implementation,supplied_callable(read),supplied_callable(append),supplied_callable(advance))
