"""ST10 connected S4/S5/S6 controls and explicit qualification limits."""
from fractions import Fraction as F
import unittest
from crucis_causal.q1_study import claims,reporting,validation
from crucis_causal.execution.model import ExecutionError


class JourneyTests(unittest.TestCase):
    def test_actual_core_s4_route_against_independent_s7_expectation(self):
        from multi_input_claim_case import direct
        from crucis_causal.continuous import recipes
        from crucis_causal.validation.direct_claim_comparison import compare
        for condition in ('B1','H1'):
            x=direct(recipes.CHAIN,condition)
            work=claims.evaluate_direct(occurrence=x.context.occurrence,interpretation=x.interpretation,
                truth=x.refs.truth,warrant=x.refs.warrant,basis=x.refs.basis,context=x.context)
            got=compare(x.expected,work)
            self.assertEqual((got.measurement,got.decision),('passed','passed'))
        # No new oracle scope is claimed for AVICI/frontier/measured questions.

    def test_actual_s5_s6_ack_loss_and_misleading_report_control(self):
        from test_audit_multi_input_claim_paths import ClaimPaths
        ClaimPaths('test_CP10_actual_S5_record_ack_loss_recovers_same_decision').test_CP10_actual_S5_record_ack_loss_recovers_same_decision()

    def test_denominators_uncertainty_and_dependency_corrections(self):
        ledger=reporting.population(('a','b','c'),{'a':'complete','b':'held'})
        self.assertEqual(ledger['intended'],3);self.assertEqual(ledger['counts']['unrun'],1)
        u=claims.uncertainty(n=30,lower=F(0),upper=F(0),assumptions_qualified=True)
        self.assertAlmostEqual(u['halfwidth'],.5816742396011606)
        from crucis_causal.q1_study.oracles import exponential_bounds
        self.assertGreater(exponential_bounds(claims.LOG_160_UPPER)[0],160)
        self.assertLess(exponential_bounds(F(5075173815,1000000000))[1],160)
        self.assertGreaterEqual(u['halfwidth']**2,2*claims.LOG_160_UPPER/30)
        self.assertIsNone(claims.uncertainty(n=30,lower=0,upper=1,assumptions_qualified=False)['sampling_coverage'])
        self.assertEqual(claims.decision('gt',0,F(-1,4),F(1,4)),'inconclusive')
        deps={'input':(),'reference':(),'result':('input','reference'),'chart':('result',),'separate':('input',)}
        changes=claims.affected(deps,('reference',))
        self.assertEqual(changes['reopen'],('chart','reference','result'))
        self.assertIn(('separate',('input',)),changes['unaffected'])

    def test_scoped_freeze_cannot_omit_essential_gate(self):
        with self.assertRaisesRegex(ExecutionError,'coverage'):validation.freeze((),None,scope='fixture')

    def test_actual_captured_readiness_checks_do_not_turn_unknown_into_ready(self):
        from continuous_package_case import Fixture
        from continuous_release_case import assessment
        from crucis_causal.execution.model import qualified
        from crucis_causal.q1_study.records import resolver
        from dataclasses import replace
        f=Fixture(total_slots=1);gates=[]
        for name in validation.GATES:
            q={'name':'crucis.q1_study.gate.'+name,'version':'1.0.0'}
            a=assessment(f,q,[f.case_scope],at=f.frontier)
            record,_=resolver(f.read()).record(a,'s3.assessment')
            gates.append(validation.Gate(name,(f.case_scope,),(a,),qualified(record['producer'],a['package_id']),f.frontier))
        result=validation.freeze(gates,f.read(),scope='fixture evidence-selection boundary only')
        self.assertEqual(result['state'],'ready_for_review');self.assertFalse(result['main_launch_authorized'])
        gates[0]=replace(gates[0],assessments=())
        self.assertEqual(validation.freeze(gates,f.read(),scope='fixture')['state'],'held')
