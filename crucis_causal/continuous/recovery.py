"""RC2 pure restart admission, distinct logical and consumed physical work.

S3 journal/storage owns durable commits. This leaf makes no storage/provider
idempotency claim from a request digest and accepts no cached row continuation.
"""
from dataclasses import dataclass
from crucis_causal.execution.model import ExecutionError,canonical


@dataclass(frozen=True)
class RunState:
    intent: bytes
    run_id: str
    predecessor: str | None
    logical_used: int
    physical_used: int


def begin(intent,run_id):return RunState(canonical(intent),run_id,None,0,0)


def charge(state,operations,*,logical_limit=250000,physical_limit):
    if any(type(n) is not int or n<0 for n in (operations,logical_limit,physical_limit)):
        raise ExecutionError('crucis.real_resource_quantity')
    if state.logical_used+operations>logical_limit or state.physical_used+operations>physical_limit:
        raise ExecutionError('crucis.real_resource_exhausted')
    return RunState(state.intent,state.run_id,state.predecessor,state.logical_used+operations,state.physical_used+operations)


def restart(state,intent,new_run_id,*,continuation,checkpoint=None):
    if checkpoint is not None:raise ExecutionError('crucis.real_checkpoint_continuation_unsupported')
    if (canonical(intent)!=state.intent or new_run_id==state.run_id or continuation!=state.run_id):
        raise ExecutionError('crucis.real_restart_identity')
    return RunState(state.intent,new_run_id,state.run_id,state.logical_used,state.physical_used)


def reconcile(expected,available):
    if type(expected) is not bytes or type(available) is not bytes or expected!=available:
        raise ExecutionError('crucis.real_capture_reconciliation_mismatch')
    return available
