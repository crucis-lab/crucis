"""Actual supplied process launch mechanics for the existing guarded NativeDriver.

DLV-08/09/10. An installer supplies the pure invocation checker AND actual
launcher; no wire path/command creates either. NativeDriver checks the journal,
one-use issue and live owner before invoking this mechanic. Failed acknowledgments
never cause a second spawn. Host memory is not durable provider reconciliation;
destroyed controller/pipe remains unsupported, even if the child might live.
"""
import inspect
import math
import subprocess
import threading

from .drivers import NativeReply
from .model import ExecutionError, canonical, contract, identity, known, qualified, unknown_ref
from .private_actuator import PrivateActuator
from .registry import callable_value


class StagedProcessMechanics:
    def __init__(self,checker,launcher,worker_sha256,*,timeout=30):
        if list(inspect.signature(callable_value(checker)).parameters) != ['binding','inputs','context'] or list(inspect.signature(callable_value(launcher)).parameters) != ['call']:
            raise ExecutionError('crucis.explicit_staged_process_signatures')
        if type(worker_sha256) is not str or len(worker_sha256)!=64 or any(c not in '0123456789abcdef' for c in worker_sha256) or type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=30:
            raise ExecutionError('crucis.staged_process_pin_or_clock_unqualified')
        self.checker,self.launcher,self.worker_sha256,self.timeout=checker,launcher,worker_sha256,timeout
        self.namespace=identity(); self.claimed=set(); self.owned={}; self.lock=threading.Lock()

    def prepare(self,binding,inputs,context):
        return callable_value(self.checker)(binding,inputs,context)

    def invoke(self,call):
        key=canonical(call.request.command)
        with self.lock:
            if key in self.claimed: raise ExecutionError('crucis.staged_launch_already_claimed_no_respawn')
            self.claimed.add(key)
        # The S3 journal issued this exact command before the native boundary.
        # Local command claim is another in-process fence, not crash recovery.
        process=callable_value(self.launcher)(call)
        if not isinstance(process,subprocess.Popen): raise ExecutionError('crucis.actual_spawned_process_required')
        # Retain cleanup ownership immediately, including failed readiness.
        with self.lock: self.owned[key]=process
        actor=PrivateActuator(process,self.worker_sha256,timeout=self.timeout)
        with self.lock: self.owned[key]=actor
        initial=actor.ready()
        incarnation=identity()
        descriptor={'authority':'crucis_owned_local_process','namespace':self.namespace,
            'native_id':str(process.pid),'incarnation':known(incarnation),
            'identity_rule':contract('crucis.private_process_and_ready_binding'),
            'validity':unknown_ref('typed_payload'),'basis':[]}
        origin=next(qualified(e.reference,e.source_package) for e in call.request.inputs.entries if e.role=='s3.role.attempt')
        raw=canonical({'process_pid':str(process.pid),'private_channel':actor.channel,
            'worker_sha256':self.worker_sha256,'initial_projection':initial,
            'claim':'actual process and private readiness observed; native completion unestablished'})
        return NativeReply(raw,{'name':'s1.json','version':'0.1.0-proposal.1'},known(True),
            descriptor=descriptor,runtime=actor,epoch=incarnation,origin_attempt=origin)

    def owned_runtime(self,command):
        # Read actual owned objects only; never reconstruct from serialized PID.
        with self.lock:
            value=self.owned.get(canonical(command))
        if value is None: raise ExecutionError('crucis.actual_owned_process_unavailable')
        return value

    def lookup(self,call):
        raise ExecutionError('crucis.staged_process_reconciliation_not_installed')

    def attach(self,call):
        raise ExecutionError('crucis.staged_process_reattachment_not_installed')
