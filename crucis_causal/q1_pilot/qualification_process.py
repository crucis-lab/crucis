"""One installed owned helper under unchanged T00 timing/collection semantics.

No command is read from serialized records. The host supplies the pinned helper
vector after actual S3/user authority is installed. Construction never starts it.
"""
import hashlib
import time
from . import timing
from crucis_causal.execution.qualification_control import QualificationHold,canonical


def run_shared_helper(control,command,data,*,source_sha256,manifest_sha256):
    if type(command) not in (list,tuple) or not command or any(type(s) is not str for s in command):
        raise QualificationHold('proof_helper.installed_command_required')
    if type(data) is not bytes or len(data)>262144:raise QualificationHold('proof_helper.input_bound')
    def room(db,m,now):
        if now-m['start']+120*10**9>m['active_ns']:raise QualificationHold('proof_helper.collection_room')
    control._change(room)
    if control.reserve('cold_process',manifest_sha256,details={'command_sha256':hashlib.sha256(canonical(command)).hexdigest()})!='reserved':
        raise QualificationHold('proof_helper.original_process_reconcile_only')
    origin=time.perf_counter_ns()
    def remaining():
        return max(0,120*10**9-(time.perf_counter_ns()-origin))
    def guarded():
        if control.live_gate() is not True:raise QualificationHold('proof_helper.current_permission')
        return time.perf_counter_ns()
    context=timing.CollectionContext(timing.POLICY_HASHES['owned_qualification_window'],remaining)
    return timing.run_owned(list(command),data,attempt_id=manifest_sha256,stage='plan',work_ns=110*10**9,
        collection_context=context,program={'kind':'owned_q1_worker','source_sha256':source_sha256,
            'command_sha256':hashlib.sha256(canonical(command)).hexdigest()},read_ns=guarded)
