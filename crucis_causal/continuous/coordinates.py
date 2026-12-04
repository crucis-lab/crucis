"""Real-coordinate admission over supplied S1/S2/S3 evidence; no file discovery."""
from dataclasses import dataclass

from crucis_causal.execution import stage_records as base
from crucis_causal.execution.model import ExecutionError,canonical,qualified
from crucis_causal.connections.model import contract as s1_contract
from . import records

COORDINATE_CHECK={'name':'crucis.real_coordinate_admission','version':'0.1.0-proposal.2'}


def _record(resolver,ref):
    if ref.get('binding')!='external':raise ExecutionError('crucis.real_qualified_reference_required')
    return resolver.record(ref,ref['package_id'])


def _same(resolver,ref,pid,target):
    a,ap=resolver.record(ref,pid);b,bp=_record(resolver,target)
    if ap!=bp or a!=b:raise ExecutionError('crucis.real_domain_reference_mismatch')


@dataclass(frozen=True)
class Coordinates:
    target_to_native: tuple
    native_to_target: tuple
    role_variables: tuple
    domain_keys: tuple

    @property
    def variables(self):return dict(self.target_to_native)


def domain_parts(domain_spec,coordinate,observation,model,case_scope,resolver,*,record_codec=records):
    """Check actual supplied S1 domains and mappings, not assessment pass flags.

    This primitive does not qualify the coordinate artifact's provenance/checks;
    qualify() below additionally resolves their full captured dependencies.
    """
    records=record_codec
    from .records import coherent
    coherent(coordinate,observation,model,record_codec=records)
    records.validate('CoordinateBasis',coordinate)
    records.validate('ObservationPolicy',observation)
    records.validate('RealModel',model)
    if (set(domain_spec)!={'variables','variable_map','coordinates'}
            or coordinate['variables']!=domain_spec['variables']
            or coordinate['variable_map']!=domain_spec['variable_map']
            or coordinate['case_scope']!=case_scope or observation['case_scope']!=case_scope
            or observation['domain']!=domain_spec['variables']
            or model['domain']!=domain_spec['variables']
            or coordinate['observation_policy']!=model['observation_policy']):
        raise ExecutionError('crucis.real_coordinate_binding')
    domain,pid=_record(resolver,domain_spec['variables']);d=domain['payload']
    if domain['record_type']!='s1.domain' or d['domain_kind']!='finite' or d['extent']!='s1.full_for_interface' or len(d['members'])!=5:
        raise ExecutionError('crucis.real_complete_variable_domain')
    keys=[row['key'] for row in d['members']]
    if len(set(keys))!=5 or {r['variable'] for r in coordinate['rows']}!=set(keys):
        raise ExecutionError('crucis.real_coordinate_coverage')
    for member in d['members']:
        variable,_=resolver.record(member['variable'],pid)
        space=variable['payload']['value_space']
        if variable['record_type']!='s1.variable' or space['state']!='known':
            raise ExecutionError('crucis.real_value_space_unestablished')
        value=space['value']
        if (value['space_type']!='real' or value['contract']!=s1_contract('real')
                or value['levels'] or value['axes'] or value['units']['state']!='not_applicable'):
            raise ExecutionError('crucis.real_scalar_value_space_required')
    mapping,mpid=_record(resolver,domain_spec['variable_map']);m=mapping['payload']
    if mapping['record_type']!='s1.mapping' or m['mapping_kind']!='permutation':
        raise ExecutionError('crucis.real_variable_permutation_required')
    _same(resolver,m['to'],mpid,domain_spec['variables'])
    origin,opid=resolver.record(m['from'],mpid)
    if (origin['record_type']!='s1.domain' or origin['payload']['domain_kind']!='finite'
            or origin['payload']['extent']!='s1.full_for_interface'
            or [row['key'] for row in origin['payload']['members']]!=list(records.COLUMNS)):
        raise ExecutionError('crucis.real_native_column_domain')
    pairs=[]
    for entry in m['entries']:
        if len(entry['from'])!=1 or len(entry['to'])!=1:
            raise ExecutionError('crucis.real_variable_permutation_required')
        _same(resolver,entry['from'][0]['domain'],mpid,qualified(m['from'],mpid))
        _same(resolver,entry['to'][0]['domain'],mpid,domain_spec['variables'])
        pairs.append((entry['from'][0]['key'],entry['to'][0]['key']))
    if len(pairs)!=5 or len({a for a,b in pairs})!=5 or len({b for a,b in pairs})!=5 or {a for a,b in pairs}!=set(records.COLUMNS) or {b for a,b in pairs}!=set(keys):
        raise ExecutionError('crucis.real_incomplete_variable_map')
    role_map={r['role']:r['variable'] for r in model['roles']}
    translated=dict(pairs)
    if any(translated[column]!=role_map[role] for column,role in zip(records.COLUMNS,records.ROLES)):
        raise ExecutionError('crucis.real_producer_mapping_does_not_commute')
    return Coordinates(tuple((b,a) for a,b in pairs),tuple(pairs),
        tuple((r,role_map[r]) for r in records.ROLES),tuple(keys))


def qualify(domain_spec,model_ref,case_scope,context,*,record_codec=records):
    records=record_codec
    resolver=base.resolver_for(context)
    coordinate=records.artifact(domain_spec['coordinates'],'CoordinateBasis',context)
    model=records.artifact(model_ref,'RealModel',context)
    observation=records.artifact(coordinate['observation_policy'],'ObservationPolicy',context)
    result=domain_parts(domain_spec,coordinate,observation,model,case_scope,resolver,record_codec=records)
    required={canonical(r) for r in (domain_spec['variables'],domain_spec['variable_map'],
        case_scope,coordinate['observation_policy'],model_ref)}
    accepted=False
    for ref in coordinate['qualification']:
        check,pid=_record(resolver,ref);p=check['payload']
        if check['record_type']=='s2.assessment':
            subjects={canonical(qualified(r,pid)) for r in p['subjects']}
            ok=p['claim']==COORDINATE_CHECK and p['result']=='pass'
        elif check['record_type']=='s3.assessment':
            subjects={canonical(qualified(r,pid)) for r in p['scope']['subjects']}
            ok=(p['question']==COORDINATE_CHECK and p['result'].get('state')=='known'
                and p['result'].get('value') is True and not p['conflicts_with'])
        else:raise ExecutionError('crucis.real_coordinate_check_kind')
        if not ok or not required<=subjects:
            raise ExecutionError('crucis.real_coordinate_check_unqualified')
        if canonical(domain_spec['coordinates']) in subjects:
            raise ExecutionError('crucis.real_coordinate_circular_check')
        accepted=True
    if not accepted:raise ExecutionError('crucis.real_coordinate_check_missing')
    return result
