"""QDA-00..03 controlled conformance, not Native scientific campaigns."""
from copy import deepcopy
from fractions import Fraction as F
from itertools import combinations
import json
import math
import unittest
from uuid import uuid4

import numpy as np
from crucis_causal.execution.model import ExecutionError, canonical
from crucis_causal.q1_diagnostics import contracts as c, packets as p, forks, measurement as m


def blob(raw=b'captured'):
    return c.captured_link({'binding':'external', 'package_id':str(uuid4()),
        'target':str(uuid4()), 'target_type':'s1.artifact_snapshot'}, raw)


def prefix(question='E1', names=None):
    roles = set(c.ROLES)
    if question == 'E1': roles |= {'post_bootstrap_graph', 'bootstrap_evidence'}
    return {'format':{'name':'crucis.qda.prefix', 'version':'1.0.0'},
        'question':question, 'boundary':c.BOUNDARIES[question], 'domain':names or ['X','Y'],
        'components':{k:blob() for k in sorted(roles)}}


class PacketTests(unittest.TestCase):
    def test_CSV_packet_binds_exact_bytes_and_complete_domain(self):
        raw=b'X,Y\n-2,4\n-1,1\n0,0\n1,1\n2,4\n';item=blob(raw)
        packet=p.e2_from_csv(raw,item,delivered=True)
        self.assertEqual(packet['summaries']['sample_size'],5)
        self.assertEqual(packet['summaries']['pairs'][0]['pearson_r']['value'],'0')
        with self.assertRaises(ExecutionError):p.e2_from_csv(raw+b'3,9\n',item,delivered=True)

    def test_CSV_invalid_control_is_not_silently_accepted(self):
        for raw in (b'X,Y\n1,nan\n2,3\n3,4\n', b'X,x\n1,2\n2,3\n3,4\n',
                    b'X,Y\n1,2,3\n2,3\n3,4\n'):
            with self.assertRaises(ExecutionError):p.e2_from_csv(raw,blob(raw),delivered=False)

    def test_mixed_boolean_and_string_input_do_not_coerce_to_numbers(self):
        for data in ([[True,1],[2,3],[3,4]], [['1',2],[2,3],[3,4]]):
            with self.assertRaises(ExecutionError):p.summaries(data,['X','Y'])

    def test_E1_changes_comment_not_record_or_provenance(self):
        s=prefix(); b=blob(); kw=dict(names=s['domain'],observed_record='Measured total effect.',basis=[b])
        a=p.e1(**kw,comment='Directness open.'); t=p.e1(**kw,comment='Direct edge.')
        plan=forks.branch_plan(s,a,t)
        self.assertFalse(plan['dispatch_authorized']); self.assertFalse(plan['native_restoration_established'])
        t['observed_record']='Different numbers.'
        with self.assertRaises(ExecutionError): forks.branch_plan(s,a,t)

    def test_E1_wrong_basis_holds(self):
        s=prefix(); a=p.e1(names=s['domain'],observed_record='Record',comment='a',basis=[blob()])
        b=deepcopy(a); b['comment']='b'; b['basis']=[blob()]
        with self.assertRaises(ExecutionError): forks.branch_plan(s,a,b)

    def test_E2_unknown_control_is_not_fake_zero(self):
        s=prefix('E2'); data=[[-2,4],[-1,1],[0,0],[1,1],[2,4]]
        kw=dict(names=s['domain'],values=data,input_artifact=s['components']['input'])
        a=p.e2(**kw,delivered=False); b=p.e2(**kw,delivered=True)
        self.assertIsNone(a['summaries']); self.assertIn('No diagnostic supplied.',p.candidate_text(a))
        self.assertEqual(b['summaries']['pairs'][0]['pearson_r']['value'],'0')
        self.assertGreater(float(b['summaries']['pairs'][0]['distance_correlation']['value']),.4)
        forks.branch_plan(s,a,b)
        a['summaries']={'sample_size':5,'pairs':[]}
        with self.assertRaises(ExecutionError):p.validate(a)

    def test_distance_statistic_against_independent_exact_rational_oracle(self):
        x=[-2,-1,0,1,2]; y=[4,1,0,1,4]; n=len(x)
        def center(values):
            distances=[[F(abs(a-b)) for b in values] for a in values]
            rows=[sum(row)/n for row in distances]; overall=sum(rows)/n
            return [[distances[i][j]-rows[i]-rows[j]+overall for j in range(n)] for i in range(n)]
        a,b=center(x),center(y)
        cross=sum(a[i][j]*b[i][j] for i in range(n) for j in range(n))/n**2
        va=sum(v*v for row in a for v in row)/n**2; vb=sum(v*v for row in b for v in row)/n**2
        expected=math.sqrt(float(cross)/math.sqrt(float(va*vb)))
        actual=p.summaries(list(zip(x,y)),['X','Y'])['pairs'][0]
        self.assertAlmostEqual(float(actual['distance_correlation']['value']),expected,places=13)

    def test_joint_row_permutation_translation_and_positive_scaling(self):
        x=np.array([[-2,4],[-1,1],[0,0],[1,1],[2,4]],float)
        a=p.summaries(x,['X','Y'])['pairs'][0]
        for data in (x[::-1],x*np.array([3.,5.])+np.array([7.,-3.])):
            b=p.summaries(data,['X','Y'])['pairs'][0]
            for k in ('pearson_r','distance_correlation'):
                self.assertAlmostEqual(float(a[k]['value']),float(b[k]['value']),places=13)

    def test_identical_columns_and_constants_have_distinct_meanings(self):
        x=[[-2,-2,1],[-1,-1,1],[0,0,1],[1,1,1],[2,2,1]]
        rows=p.summaries(x,['X','Y','Z'])['pairs']
        self.assertAlmostEqual(float(rows[0]['distance_correlation']['value']),1.)
        self.assertEqual(rows[1]['pearson_r'],{'state':'undefined_constant_column'})
        self.assertEqual(rows[1]['distance_correlation'],{'state':'undefined_constant_column'})

    def test_all_pairs_in_domain_order_no_oracle_metadata(self):
        data=[[1,2,3],[2,1,4],[3,4,1]]; b=blob()
        packet=p.e2(names=['Z','X','Y'],values=data,input_artifact=b,delivered=True)
        self.assertEqual([(r['left'],r['right']) for r in packet['summaries']['pairs']],list(combinations(['Z','X','Y'],2)))
        visible=json.loads(p.candidate_text(packet))
        self.assertNotIn('input',visible); self.assertNotIn('basis',visible)
        packet['source_truth']='X causes Y'
        with self.assertRaises(ExecutionError):p.validate(packet)

    def test_nonfinite_boolean_complex_and_oversized_data_hold(self):
        for data in ([[1,2],[2,float('nan')],[3,4]], [[True,False]]*3,
                     [[1j,2j]]*3, np.ones((601,2))):
            with self.assertRaises(ExecutionError):p.summaries(data,['X','Y'])

    def test_pair_omission_reordering_and_invalid_statistic_hold(self):
        packet=p.e2(names=['X','Y','Z'],values=[[1,2,3],[2,1,4],[3,4,1]],input_artifact=blob(),delivered=True)
        bad=deepcopy(packet);bad['summaries']['pairs'].pop()
        with self.assertRaises(ExecutionError):p.validate(bad)
        bad=deepcopy(packet);bad['summaries']['pairs'].reverse()
        with self.assertRaises(ExecutionError):p.validate(bad)
        bad=deepcopy(packet);bad['summaries']['pairs'][0]['distance_correlation']['value']='1.1'
        with self.assertRaises(ExecutionError):p.validate(bad)

    def test_case_collision_and_invalid_version_hold(self):
        with self.assertRaises(ExecutionError):p.summaries([[1,2],[2,3],[3,4]],['X','x'])
        packet=p.e1(names=['X','Y'],observed_record='record',comment='comment',basis=[blob()])
        packet['format']['version']='2.0.0'
        with self.assertRaises(ExecutionError):p.validate(packet)


class BindingTests(unittest.TestCase):
    def test_actual_S1_capture_resolves_through_S3_access_and_digest_checks(self):
        from crucis_causal.connections.model import Builder
        from crucis_causal.connections.evidence import capture_bytes
        from crucis_causal.connections.codec import dumps
        from crucis_causal.execution import api, codec
        from crucis_causal.execution.registry import (SuppliedRegistryContext,
            ExactDriverRegistry, ExactDecisionRegistry, PayloadRegistry)
        b=Builder('QDA controlled capture');raw=b'exact scientific input'
        ref=capture_bytes(b,raw); view=codec.parse_snapshot(dumps(b.package([ref])),api.Limits())
        external={**ref,'binding':'external','package_id':view.package_id}
        item=c.captured_link(external,raw)
        registry=SuppliedRegistryContext(ExactDriverRegistry(),ExactDecisionRegistry(),PayloadRegistry())
        context=api.PinnedReadContext((view,),api.supplied_read([view.package_id]),registry,api.Limits())
        self.assertEqual(c.read_captured(item,context),raw)
        denied=api.PinnedReadContext((view,),api.supplied_read([]),registry,api.Limits())
        with self.assertRaises(ExecutionError):c.read_captured(item,denied)
        item['digest']['value']='0'*64
        with self.assertRaises(ExecutionError):c.read_captured(item,context)

    def test_syntax_never_claims_native_restoration(self):
        s=prefix();result=c.check_prefix_bytes(s,lambda _:b'captured')
        self.assertFalse(result['native_restoration_established'])
        self.assertEqual(result['scope'],'captured_content_integrity_only')

    def test_missing_component_and_changed_blob_hold(self):
        s=prefix();del s['components']['rng_evidence']
        with self.assertRaises(ExecutionError):c.prefix(s)
        with self.assertRaises(ExecutionError):c.check_prefix_bytes(prefix(),lambda _:b'changed')

    def test_duplicate_json_nonfinite_and_unknown_format_hold(self):
        for raw in (b'{"format":{},"format":{}}',b'{"x":NaN}',b'{"format":"bad"}'):
            with self.assertRaises((ValueError,ExecutionError)):c.loads(raw)

    def test_request_difference_rejects_other_changes(self):
        a={'model':'same','messages':[{'role':'system','content':'before PACKET-A after'}]}
        b=deepcopy(a);b['messages'][0]['content']='before PACKET-B after'
        kw=dict(path=['messages',0,'content'],control_text='PACKET-A',test_text='PACKET-B')
        result=forks.request_difference(a,b,**kw)
        self.assertTrue(result['same_outside_packet']);self.assertFalse(result['delivery_or_model_cause_established'])
        b['model']='changed'
        with self.assertRaises(ExecutionError):forks.request_difference(a,b,**kw)

    def test_ambiguous_absent_or_bad_path_does_not_redact_silently(self):
        for content,path in [('A A',['content']),('missing',['content']),('A',[-1])]:
            with self.assertRaises(ExecutionError):forks.request_difference({'content':content},{'content':'B'},path=path,control_text='A',test_text='B')

    def test_E2_different_input_or_domain_hold(self):
        s=prefix('E2');kw=dict(names=s['domain'],values=[[1,2],[2,3],[3,1]])
        a=p.e2(**kw,input_artifact=s['components']['input'],delivered=False)
        b=p.e2(**kw,input_artifact=blob(b'other'),delivered=True)
        with self.assertRaises(ExecutionError):forks.branch_plan(s,a,b)


class MeasurementTests(unittest.TestCase):
    def test_unknown_pair_is_an_outer_range_not_zero(self):
        r=m.paired_ranges([(0,0),None],[(1,1),(1,1)])
        self.assertEqual((r['lower'],r['upper']),(F(1,2),F(1)))
        self.assertIsNone(r['sampling_coverage']);self.assertFalse(r['independent_SCM_count_inferred'])

    def test_all_unknowns_and_adverse_contrast(self):
        r=m.paired_ranges([None,None],[None,None]);self.assertEqual((r['lower'],r['upper']),(-1,1))
        r=m.paired_ranges([(1,1)],[(0,0)]);self.assertEqual((r['lower'],r['upper']),(-1,-1))

    def test_missing_method_prevents_exact_menu_ceiling(self):
        r=m.menu_range({'A':(F(4,5),F(4,5)),'B':None},declared_menu=['A','B'])
        self.assertEqual((r['lower'],r['upper']),(F(4,5),1));self.assertFalse(r['global_optimum'])
        with self.assertRaises(ExecutionError):m.menu_range({'A':(1,1)},declared_menu=['A','B'])

    def test_float_scores_wrong_repetition_count_and_inverted_ranges_hold(self):
        for a,b in [([(0.,0.)],[(1,1)]), ([(1,0)],[(0,0)]), ([],[])]:
            with self.assertRaises(ExecutionError):m.paired_ranges(a,b)


if __name__=='__main__':unittest.main()
