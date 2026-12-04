"""RC1 actual S1 real-variable/mapping controls; full qualification is RC4."""
from copy import deepcopy
import unittest

from continuous_case import documents,model,ref
from crucis_causal.connections.model import Builder,contract,source
from crucis_causal.connections.codec import dumps
from crucis_causal.execution import api,codec
from crucis_causal.execution.model import known,unknown,not_applicable,qualified,scope,ExecutionError
from crucis_causal.continuous.coordinates import domain_parts


def parts(swap=False,unresolved=False):
    b=Builder('Public controlled real-domain fixture; no dataset')
    variables=[]
    for i in range(5):
        value=known({'space_type':'real','contract':contract('real'),'units':not_applicable(),
            'levels':[],'axes':[],'missing':contract('forbidden')})
        variables.append(b.add('variable',{'namespace':b.producer,'meaning':known('V'+str(i+1)),
            'roles':unknown(),'value_space':unknown() if unresolved and i==0 else value,
            'source':source('intrinsic'),'derivation':[]}))
    domain=b.add('domain',{'domain_kind':'finite','members':[{'key':'V'+str(i+1),
        'variable':v,'coordinates':[]} for i,v in enumerate(variables)],
        'coordinate_contract':not_applicable(),'extent':'s1.full_for_interface','source':source('intrinsic')})
    pairs=[('V'+str(i+1),'V'+str(i+1)) for i in range(5)]
    if swap:pairs[:2]=[('V1','V2'),('V2','V1')]
    mapping=b.add('mapping',{'mapping_kind':'permutation','from':domain,'to':domain,
        'entries':[{'from':[{'domain':domain,'key':a}],'to':[{'domain':domain,'key':c}],
            'source':source('intrinsic')} for a,c in pairs],
        'procedure':b.producer,'purpose':'s1.coordinate_interpretation','coverage':scope(domain),
        'properties':[],'checks':[],'source':source('intrinsic')})
    view=codec.parse_snapshot(dumps(b.package([domain,mapping])),api.Limits())
    resolver=codec.Resolver([view],limits=api.Limits());domain=qualified(domain,view.package_id);mapping=qualified(mapping,view.package_id)
    values=documents();c=values['CoordinateBasis'];o=values['ObservationPolicy'];m=model()
    c.update(variables=domain,variable_map=mapping);o['domain']=domain;m['domain']=domain
    return ({'variables':domain,'variable_map':mapping,'coordinates':ref('s1.artifact_snapshot','coordinates')},
        c,o,m,c['case_scope'],resolver)


class ContinuousCoordinates(unittest.TestCase):
    def test_finite_variable_index_does_not_enumerate_real_value_levels(self):
        result=domain_parts(*parts())
        self.assertEqual(result.variables,{f'V{i}':f'V{i}' for i in range(1,6)})
        self.assertEqual(len(result.role_variables),5)

    def test_bijection_that_does_not_commute_with_producer_order_rejects(self):
        with self.assertRaisesRegex(ExecutionError,'does_not_commute'):domain_parts(*parts(swap=True))

    def test_unknown_value_space_is_not_assumed_real(self):
        with self.assertRaisesRegex(ExecutionError,'unestablished'):domain_parts(*parts(unresolved=True))

    def test_policy_scope_and_coordinate_coverage_are_exact(self):
        for edit in ('case','rows','policy'):
            args=list(parts())
            if edit=='case':args[4]=ref('s2.requirement','wrong-case')
            elif edit=='rows':args[1]['rows'][0]['variable']='not-covered'
            else:args[3]['observation_policy']=ref('s1.artifact_snapshot','different')
            with self.assertRaises(ExecutionError):domain_parts(*args)

    def test_actual_captured_provenance_and_antecedent_qualification(self):
        from continuous_package_case import Fixture
        from crucis_causal.continuous.coordinates import qualify
        from dataclasses import replace
        f=Fixture()
        self.assertEqual(qualify(f.domain,f.models['source'],f.case_scope,f.read()).domain_keys,
            ('V1','V2','V3','V4','V5'))
        with self.assertRaises(ExecutionError):
            qualify(f.domain,f.models['source'],f.case_scope,replace(f.read(),access=api.supplied_read([])))


if __name__=='__main__':unittest.main()
