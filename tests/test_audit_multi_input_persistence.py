"""MI02 persistence cutoffs: actual SQLite, controlled clocks, zero helpers."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from test_audit_multi_input_control import fixture
from crucis_causal.execution.proof_control import ProofSetControl,WORK_NS,TOTAL_NS
from crucis_causal.execution.proof_history import lookup
from crucis_causal.execution.qualification_control import QualificationHold,WindowControl


class PersistenceBoundaries(unittest.TestCase):
    def test_reservation_ack_loss_reopens_original_capacity(self):
        with TemporaryDirectory() as root:
            c,t,checks=fixture(root,1)
            def lost(_):raise OSError('controlled reply loss')
            with self.assertRaises(OSError):c.reserve_phase('phase',checks,fault=lost)
            cold=ProofSetControl(c.path,clock=lambda:t[0],live_gate=lambda:True,owner='owner')
            before=cold.inspect()['used']
            self.assertEqual(cold.reserve_phase('phase',checks),'existing_reserved')
            self.assertEqual(cold.inspect()['used'],before)
            self.assertEqual(lookup(cold.path,'phase')['anchor'],0)

    def test_check_entry_ack_loss_does_not_reenter_or_advance(self):
        with TemporaryDirectory() as root:
            c,t,checks=fixture(root);c.reserve_phase('phase',checks);c.enter_phase('phase')
            c.enter_check('phase','check0')
            # Caller loses the reply after the transaction; reopen the actual DB.
            cold=ProofSetControl(c.path,clock=lambda:t[0],live_gate=lambda:True,owner='owner')
            self.assertEqual(lookup(cold.path,'phase')['checks'][0]['state'],'started_unknown')
            with self.assertRaisesRegex(QualificationHold,'reconcile_only'):cold.enter_check('phase','check0')
            with self.assertRaisesRegex(QualificationHold,'prior_check_unresolved'):cold.enter_check('phase','check1')

    def test_result_commit_without_observation_preserves_uncertainty(self):
        with TemporaryDirectory() as root:
            c,t,checks=fixture(root,1);c.reserve_phase('phase',checks);c.enter_phase('phase');c.enter_check('phase','check0')
            calls=[0]
            def clock():
                calls[0]+=1
                if calls[0]==3:raise OSError('controlled loss after first commit')
                return 0
            c.clock=clock
            with self.assertRaises(OSError):c.save_result('phase','check0',{'pin':'original'})
            cold=ProofSetControl(c.path,clock=lambda:0,live_gate=lambda:True,owner='owner')
            prior=lookup(cold.path,'phase')
            self.assertEqual(prior['checks'][0]['result'],{'pin':'original'})
            self.assertNotIn('result_commit_observed',[f['kind'] for f in prior['facts']])
            self.assertEqual(cold.save_result('phase','check0',{'pin':'original'}),'existing_result')
            self.assertEqual(lookup(cold.path,'phase'),prior)
            with self.assertRaises(QualificationHold):cold.begin_slot('slot0')

    def test_result_commit_observed_at_cutoff_stays_late(self):
        with TemporaryDirectory() as root:
            c,t,checks=fixture(root,1);c.reserve_phase('phase',checks);c.enter_phase('phase');c.enter_check('phase','check0')
            ticks=iter([0,0,WORK_NS,WORK_NS,WORK_NS]);c.clock=lambda:next(ticks)
            with self.assertRaisesRegex(QualificationHold,'after_work_deadline'):c.save_result('phase','check0',{'pin':'original'})
            cold=ProofSetControl(c.path,clock=lambda:WORK_NS,live_gate=lambda:True,owner='owner')
            self.assertEqual(lookup(cold.path,'phase')['checks'][0]['state'],'late_result')
            self.assertEqual(cold.save_result('phase','check0',{'pin':'original'}),'existing_result')
            self.assertEqual(cold.close_phase('phase',settled=True,receipt={}),'closed_unresolved')

    def test_close_ack_loss_and_late_close_never_renew_deadline(self):
        for late in (False,True):
            with self.subTest(late=late),TemporaryDirectory() as root:
                c,t,checks=fixture(root,1);c.reserve_phase('phase',checks);c.enter_phase('phase');c.enter_check('phase','check0')
                c.save_result('phase','check0',{'pin':'original'})
                if late:
                    ticks=iter([0,0,TOTAL_NS,TOTAL_NS,TOTAL_NS]);c.clock=lambda:next(ticks)
                def lost(_):raise OSError('controlled closing reply loss')
                with self.assertRaises(OSError):c.close_phase('phase',settled=True,receipt={'id':'original'},fault=lost)
                now=TOTAL_NS if late else 0
                cold=ProofSetControl(c.path,clock=lambda:now,live_gate=lambda:True,owner='owner')
                expected='closed_unresolved' if late else 'closed_complete'
                self.assertEqual(cold.close_phase('phase',settled=True,receipt={'id':'replacement'}),expected)
                snap=lookup(cold.path,'phase')
                self.assertEqual(snap['closing']['receipt'],{'id':'original'})
                self.assertEqual((snap['anchor'],snap['work_end'],snap['total_end']),(0,WORK_NS,TOTAL_NS))

    def test_partial_profile_initialization_cannot_open_as_new_profile(self):
        with TemporaryDirectory() as root:
            c=WindowControl.create(Path(root)/'partial.sqlite','a'*64,['slot'],{},clock=lambda:0,
                live_gate=lambda:True,owner='owner',clock_identity='controlled',execution_scope='controlled_fixture')
            with self.assertRaisesRegex(QualificationHold,'profile_unestablished'):
                ProofSetControl(c.path,clock=lambda:0,live_gate=lambda:True,owner='owner')


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
