"""Operational S4 readback of a captured component, not a causal quality score."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.connections.codec import dumps as dumps1
from crucis_causal.connections.validation import content_bytes
from crucis_causal.execution import api, codec as s3
from crucis_causal.execution.model import canonical
from crucis_causal.measurement import codec, resolution
from crucis_causal.measurement.calculation import Evaluator, CalculationHold, exact_number
from crucis_causal.measurement.planning import ProcedureDescriptor
from .accounts import resolve_ref
from .contracts import read_captured, require
from .documents import loads

PROCEDURE = {'name':'qda.component_readback','version':'1.0.0'}


def calculate(output, budget):
    """Count Native nominations in an exact captured parsed response only."""
    from crucis_causal.measurement.resolution import ResolvedRecord
    values = [v for slot in output.slots if slot.key == 'native_capture' for v in slot.values]
    if len(values) != 1 or not isinstance(values[0],ResolvedRecord):raise CalculationHold('qda.capture_required')
    value=loads(content_bytes(values[0].value['payload']['content']))
    if value['state'] != 'parsed':raise CalculationHold('qda.component_answer_unavailable')
    selected={'E1':'judge_answers','E2':'algorithm_candidates','E3':'judge_answers'}.get(value['question'])
    if selected is None:raise CalculationHold('qda.component_reader_unqualified')
    candidates=value['parsed'].get(selected)
    if not isinstance(candidates,dict):raise CalculationHold('qda.nomination_reader_mismatch')
    return {'tag':'defined','value':exact_number(len(candidates))}


@dataclass(frozen=True)
class PreparedProbe:
    view: object
    goal: dict
    evaluator: Evaluator


def prepare(*, native_capture, audience, read, source_builder, snapshot_id, account_id, inner_access):
    """Build a source-pinned operational procedure with supplied outer/inner grants.

    No read grant, execution authority, truth label or scientific pass is minted.
    """
    read_captured(native_capture,read);resolve_ref(audience,'s3.audience',read)
    require(isinstance(inner_access,api.ReadCapability) and inner_access.permits(snapshot_id)
            and inner_access.permits(source_builder.package_id),'probe_read_grant')
    require(len(source_builder._records) == 2,'fresh_probe_builder')
    code=Path(__file__).read_bytes(); artifact=capture_bytes(source_builder,code)
    code_view=s3.parse_snapshot(dumps1(source_builder.package([artifact])),read.limits)
    supplied={v.package_id:v.source_bytes for v in read.views};supplied[code_view.package_id]=code_view.source_bytes
    parsed={v.package_id:v for v in read.views};parsed[code_view.package_id]=code_view
    roots=sorted({native_capture['artifact']['package_id'],audience['package_id'],code_view.package_id})
    aliases={pid:'dep.%d'%i for i,pid in enumerate(roots)}
    def external(ref):
        record,pid=s3.Resolver(tuple(parsed.values()),limits=read.limits).record(ref,ref['package_id'])
        return {'ref_kind':'external','dependency_key':aliases[pid],'target_id':record['id'],'expected_contract':record['contract']}
    def local(k,kind):return {'ref_kind':'local','target_id':k,'expected_contract':{'name':'s4.'+kind,'version':codec.VERSION}}
    records=[]
    def add(k,kind,payload):
        records.append({'id':k,'kind':'s4.'+kind,'contract':{'name':'s4.'+kind,'version':codec.VERSION},'payload':payload})
        return local(k,kind)
    capture_ref=external(native_capture['artifact'])
    code_ref=external({**artifact,'binding':'external','package_id':code_view.package_id})
    observer=external({**source_builder.producer,'binding':'external','package_id':code_view.package_id})
    audience_ref=external(audience); frontier=[{'key':'captured-component','position':capture_ref}]
    src=add('source','source',{'subject':'qda.captured_component_item_count','attribution':observer,'extent':'complete',
        'observations':[capture_ref],'basis':[],'verbatim':'Operational parser readback only; no method quality or causal correctness claim.'})
    acct=add('account','account',{'observer':observer,'sources':[src]})
    scope=add('scope','scope',{'scope_kind':'subject','subject':src,
        'quantity':{'name':'qda.component_item_count','version':'1.0.0'},'units':{'name':'qda.parsed_item','version':'1.0.0'},'basis':[src]})
    slots=[{'key':'native_capture','role_class':'evidence','contract':{'name':'s1.artifact_snapshot','version':code_view.format['version']},
            'minimum':'1','maximum':'1','collection':'single'}]
    roles=[{'key':'item_count','value_contract':{'name':'qda.nonnegative_count','version':'1.0.0'},'requirements':[]}]
    definition=add('definition','question_definition',{'target':PROCEDURE,'slots':slots,'output_roles':roles})
    question=add('question','question_instance',{'definition':definition,'target_slots':[]})
    binding=add('binding','binding',{'question':question,'slots':[{'key':'native_capture','values':[capture_ref]}],
                                  'selection':src,'frontier':frontier})
    request=add('request','request',{'goals':[{'key':'count','question':question,'output_role':'item_count',
                          'scope':scope,'profiles':['p2'],'binding':binding}]})
    implementation={'ref_kind':'artifact','artifact_record':code_ref,
        'content_pin':{'algorithm':'sha256','digest':sha256(code).hexdigest(),'length':str(len(code)),'extent':{'extent_kind':'whole'}}}
    procedure=add('procedure','procedure',{'definition':PROCEDURE,'implementation':implementation,'configuration':src,
                                         'dependencies':[],'slots':slots,'output_roles':roles})
    goal=add('plan','plan',{'goal':{'request':request,'goal_key':'count'},'procedure':procedure,
        'outputs':[{'key':'item_count','binding':binding,'output_role':'item_count','subject_key':'component','scope':scope}],
        'premises':[],'basis':[src],'limits':src})
    package={'format':{'name':codec.FORMAT,'version':codec.VERSION},'snapshot_id':snapshot_id,'account_id':account_id,
        'audience':audience_ref,'frontier':frontier,'roots':[acct],'records':sorted(records,key=lambda r:r['id']),
        'dependencies':[{'key':aliases[pid],'package_id':pid,'format':parsed[pid].format,
            'pin':{'algorithm':'sha256','digest':sha256(supplied[pid]).hexdigest(),'length':str(len(supplied[pid])),
                   'extent':{'extent_kind':'whole'}}} for pid in roots]}
    view=resolution.resolve(codec.inspect(codec.dumps(package)),supplied,inner_access)
    evaluator=Evaluator(ProcedureDescriptor.from_declaration(PROCEDURE,sha256(code).hexdigest(),slots,roles),code,calculate)
    return PreparedProbe(view,goal,evaluator)
