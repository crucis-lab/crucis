"""Independent expectation comparison for the direct-claim route and S6."""
from dataclasses import dataclass
from fractions import Fraction
from crucis_causal.execution.stage_records import exact
from crucis_causal.reporting.rendering import check_fidelity


@dataclass(frozen=True)
class Compared:
    measurement:str
    decision:str
    reason:str


def compare(expected,work,*,key='forward'):
    if work.result.holds:return Compared('unresolved','unresolved','candidate_held')
    if expected.state!='qualified':return Compared('unresolved','unresolved',expected.reason)
    rows=[r for r in work.result.rows if r['key']==key]
    if len(rows)!=1:return Compared('failed','unresolved','selected_question_mismatch')
    row=rows[0]
    states=[]
    for name,pair in (('resolution',expected.resolution),('unwarranted_positive',expected.unsupported_positive),
            ('unwarranted_negative',expected.unsupported_negative)):
        value=row[name]
        states.append(value['state']=='known' and tuple(exact(value['value'][k]) for k in ('lower','upper'))==pair)
    states.extend((row['truth']==expected.truth,row['warrant']==expected.warrant))
    decision=dict(dict(work.decisions).get(key,()))
    expected_decisions={name:'true' if lo>0 else 'false' if hi<=0 else 'inconclusive'
        for name,(lo,hi) in (('resolution',expected.resolution),('unwarranted_positive',expected.unsupported_positive),
            ('unwarranted_negative',expected.unsupported_negative))}
    return Compared('passed' if all(states) else 'failed','passed' if decision==expected_decisions else 'failed','exact_scoped_comparison')


def reporting(context,artifact,mapping):
    try:check_fidelity(context,artifact,mapping)
    except ValueError as exc:return 'failed',str(exc)
    return 'passed','exact_s6_fidelity'


def assessment_snapshot(*,control,snapshot_id,dependencies,audience,work,oracle,expected_range,comparison):
    """Use generic S7 records without extending its legacy K10/K12 executor.

    Work/oracle references and dependency pins are supplied by the installed
    recorder. This packet reports this one scoped comparison, no denominator.
    """
    from . import codec
    from crucis_causal.execution.model import canonical
    if control not in tuple('CP'+str(i).zfill(2) for i in range(1,17)):raise ValueError('direct_control_scope')
    records=[]
    def add(key,kind,**payload):
        records.append({'id':key,'kind':'s7.'+kind,'contract':codec.contract('s7.'+kind),'payload':payload})
        return codec.local(key,'s7.'+kind)
    scope=add('scope','scope',scope_contract=codec.contract('crucis.direct_claim.control_scope'),subjects=sorted([work,oracle],key=canonical),description=control)
    frontier=add('frontier','frontier',scope=scope,sources=[{'key':'work','boundary':{'boundary_kind':'source_position','position':work}}])
    method={'contract':codec.contract('crucis.direct_claim.exact_control'),'parameters':{}}
    route=codec.contract('crucis.direct_claim.actual_route')
    question=add('question','question',target=codec.contract('crucis.direct_claim.control'),criterion=method,route=route,guarantee_scope=scope,case_scope=scope)
    case=add('case','assigned_case',base=work,condition=method,assignment={'kind':'boundary','code':control.lower()},reference={'kind':'reference','ref':oracle},
        planned_visibility=scope,randomization=[])
    opportunity=add('opportunity','opportunity',question=question,assigned_case=case,role='bounded_contract_control',cluster=work,candidate=work,
        configuration=work,intended_route=route,expectation_policy=route,counterparts=[])
    roster=add('roster','study_roster',study=scope,scope=scope,selection_policy=route,freeze_exposure=oracle,opportunities=[{'key':control.lower(),'ref':opportunity}])
    bound=lambda ref:{'state':'bound','ref':ref}
    gap=lambda reason:{'state':'gap','gap':{'reason':reason,'scope':scope,'basis':[]}}
    response={'kind':'range','lower':codec.exact_number(Fraction(expected_range[0])),
        'upper':codec.exact_number(Fraction(expected_range[1])),'interval_contract':codec.contract('crucis.direct_claim.logical_enclosure')}
    expectation=add('expectation','expectation',question=question,basis_scope=scope,method=method,independence=oracle,response=response,
        frontier=frontier,basis=[{'key':'independent','evidence':bound(oracle)}])
    evaluation=add('evaluation','evaluation',opportunity=opportunity,candidate=work,configuration=work,
        observed_route=route,occurrence=work,frontier=frontier,evidence=[{'key':'actual_work','evidence':bound(work)}])
    state='passed' if comparison.measurement==comparison.decision=='passed' else 'failed' if 'failed' in (comparison.measurement,comparison.decision) else 'unresolved'
    conclusion={'state':state,'code':'exact_direct_control','basis':sorted([work,oracle],key=canonical)} if state!='unresolved' else {'state':'unresolved','evidence':gap('unresolved')}
    assessment=add('assessment','assessment',opportunity=opportunity,frontier=frontier,audience=audience,adjudication=route,
        realization=gap('uninspected'),applicability=gap('uninspected'),expected=bound(expectation),observed=bound(work),comparison=conclusion,
        coverage={'state':'unresolved','evidence':gap('unresolved')},profiles=[],supporting=[],evaluation=evaluation)
    root=add('account','account',account_id='account.'+snapshot_id,origin=work,entries=[{'key':'assessment','ref':assessment},{'key':'roster','ref':roster}],navigation=[])
    return codec.inspect(codec.dumps({'format':codec.contract(codec.FORMAT),'account_id':'account.'+snapshot_id,'snapshot_id':snapshot_id,
        'audience':audience,'root':root,'records':sorted(records,key=lambda r:r['id']),'dependencies':sorted(dependencies,key=lambda d:d['key'])}))
