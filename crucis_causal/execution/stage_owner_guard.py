"""Actual host-owner checks at the local receiver's final callback boundary.

DLV-08/09/10. Bind already issued opaque grants and their actual owner services,
not permission descriptions. Existing S3 admission/one-use dispatch remains
mandatory. These successive cooperative checks do not promise atomic revocation
across processes. No owner/grant reconstruction, takeover or clock extension.
"""
import copy
import threading

from . import api, codec
from .journal import binding_digest, resolve_binding
from .model import ExecutionError, canonical, contract
from .schema import validate_value


class LiveStageOwnerGuard:
    def __init__(self,before):
        self.before=copy.deepcopy(before); self.leases={}; self.lock=threading.RLock()

    def __reduce__(self): raise TypeError('Actual owner guard is not serializable')
    def __copy__(self): raise TypeError('Actual owner guard is not copyable')
    def __deepcopy__(self,memo): raise TypeError('Actual owner guard is not copyable')

    def bind(self,command,binding,entries):
        validate_value(command,'KnownRef(effect_command)')
        if command['binding']!='external': raise ExecutionError('crucis.qualified_stage_owner_command_required')
        if not isinstance(binding,api.ResolvedOperationBinding) or not entries:
            raise ExecutionError('crucis.actual_stage_owner_binding_required')
        op=binding.record['payload']['operation']
        if op not in tuple(contract(x) for x in ('s3.op.launch','s3.op.deliver','s3.op.lookup_delivery')):
            raise ExecutionError('crucis.stage_owner_operation_unqualified')
        if any(not isinstance(grant,api.OpaqueGrant) or not isinstance(context,api.RuntimeContext) for owner,grant,context in entries):
            raise ExecutionError('crucis.actual_stage_owner_grants_required')
        for owner,grant,context in entries:
            resolver=codec.Resolver(context.read.views,limits=context.read.limits)
            record,pid=resolver.record(command,command['package_id'])
            if record['record_type']!='s3.effect_command' or record['payload']['operation']!=op or binding_digest(resolve_binding(record['payload']['binding'],pid,resolver))!=binding_digest(binding):
                raise ExecutionError('crucis.stage_owner_command_binding_mismatch')
        fingerprint=(binding_digest(binding),tuple((id(owner),id(grant),id(context.control)) for owner,grant,context in entries))
        key=canonical(command)
        with self.lock:
            prior=self.leases.get(key)
            if prior is not None:
                if prior[0]!=fingerprint: raise ExecutionError('crucis.stage_owner_command_rebound')
                return
            self.leases[key]=(fingerprint,binding,tuple(entries))

    def guard(self,operation,command,before):
        if before!=self.before: return False
        if operation in ('attach_control','observe_stage'):
            key=canonical(before['original_launch']); expected=contract('s3.op.launch')
        elif operation=='advance':
            if command!=before['original_launch']: return False
            key=canonical(command); expected=contract('s3.op.launch')
        elif operation=='insert_document_once': key=canonical(command); expected=contract('s3.op.deliver')
        elif operation=='lookup_insertion':
            # Lookup permission belongs to its own read operation. It must name
            # the original insertion, never replace that command's authority.
            expected=contract('s3.op.lookup_delivery'); key=None
            with self.lock:
                candidates=[k for k,(_,b,_) in self.leases.items() if b.record['payload']['operation']==expected and
                    any(e.role=='s3.role.delivery_command' and e.reference==command for e in b.inputs.entries)]
            if len(candidates)!=1: return False
            key=candidates[0]
        else: return False  # Takeover requires a separately qualified protocol.
        with self.lock: lease=self.leases.get(key)
        if lease is None: return False
        _,binding,entries=lease
        if binding.record['payload']['operation']!=expected: return False
        for owner,grant,context in entries:
            checked=owner.check(grant,binding,expected,context)
            if checked.state!='completed' or not isinstance(checked.value,api.ValidityReceipt) or checked.value.decision!='permitted' or checked.value.binding_digest!=binding_digest(binding):
                return False
        return True
