"""Pure scheduled-entry projection, distinct from the driver's transport frame.

DLV-08/09/10. ENTRY describes scientific launch metadata; NativeDriver emits
its own guarded-native invocation. No wire value chooses executable code, a
launcher or a scientific rule. Actual mechanics are explicitly installed.
"""
import copy

from . import stage_records as records
from .model import ExecutionError,canonical,digest,qualified
from .schema import validate_value


class ScheduledLaunchPreparer:
    def __init__(self,entry_profile,channel,schedule):
        validate_value(entry_profile,'Contract'); validate_value(channel,'Contract')
        validate_value(schedule,'KnownRef(s1.artifact_snapshot)')
        self.entry,self.channel,self.schedule=copy.deepcopy(entry_profile),copy.deepcopy(channel),copy.deepcopy(schedule)

    def decode(self,value):
        if type(value) is not dict or set(value)!={'kind','recipient','channel','native_contract','native'} or value['kind']!='s3.native_invocation' or value['native_contract']!=self.entry or value['channel']!=self.channel or value['native']!={'schedule':self.schedule}:
            raise ExecutionError('crucis.exact_scheduled_invocation_required')
        validate_value(value['recipient'],'K(KnownRef(s1.component))')
        if value['recipient']['state']!='known': raise ExecutionError('crucis.scheduled_recipient_unestablished')
        return copy.deepcopy(value)

    def prepare(self,binding,inputs,context):
        resolver=records.resolver_for(context); pid=binding.context['package_id']
        params={p['key']:p['value'] for p in binding.record['payload']['parameters']}
        invocation=self.decode(resolver.payload(params['invocation']['value'],pid,context.registry.payloads))
        schedule=records.loads('LaunchSchedule',records.artifact(self.schedule,context))
        if schedule['entry_profile']!=self.entry or invocation['recipient']['value']!=schedule['entry_recipient']:
            raise ExecutionError('crucis.scheduled_entry_binding_mismatch')
        if binding.record['payload']['operation']['name']!='s3.op.launch' or params['idempotency']['state']!='not_applicable':
            raise ExecutionError('crucis.scheduled_launch_not_idempotent')
        def one(role):
            entries=[e for e in inputs.entries if e.role=='s3.role.'+role]
            if len(entries)!=1: raise ExecutionError('crucis.scheduled_role_cardinality')
            return entries[0]
        request,attempt,native=one('request'),one('attempt'),one('binding')
        if native.record['payload']['state']!='ready' or native.record['payload']['request']['target']!=request.record['id'] or attempt.record['payload']['request']['target']!=request.record['id']:
            raise ExecutionError('crucis.scheduled_request_attempt_mismatch')
        presentations=[e for e in inputs.entries if e.role=='s3.role.presentations']
        if not presentations or any(e.record['record_type']!='s1.presentation' or e.record['payload']['state']!='permitted' for e in presentations):
            raise ExecutionError('crucis.scheduled_presentations_unestablished')
        if [r['target'] for r in native.record['payload']['presented']]!=[e.record['id'] for e in presentations]:
            raise ExecutionError('crucis.scheduled_presentations_binding_mismatch')
        return {'schedule':self.schedule,'invocation_digest':digest(canonical(invocation)),
            'request':qualified(request.reference,request.source_package),'attempt':qualified(attempt.reference,attempt.source_package),
            'presentations':[qualified(e.reference,e.source_package) for e in presentations]}
