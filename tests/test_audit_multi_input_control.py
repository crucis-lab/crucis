"""MI02 controlled actual SQLite state; injected clocks are not process timing."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from crucis_causal.execution.proof_control import ProofSetControl,WORK_NS,TOTAL_NS
from crucis_causal.execution.proof_history import lookup
from crucis_causal.execution.qualification_control import QualificationHold


def fixture(root,n=3):
    clock=[0]
    selected=[{'input_key':'input'+str(i)} for i in range(n)]
    c=ProofSetControl.create(Path(root)/'window.sqlite','a'*64,['slot'+str(i) for i in range(8)],
        {'cold_phase':1,'cold_check':n,'proof_worker':1},selection=selected,scope='test_fixture',
        clock=lambda:clock[0],live_gate=lambda:True,owner='owner',clock_identity='fixture-clock')
    checks=[{'input_key':x['input_key'],'check_key':'check'+str(i)} for i,x in enumerate(selected)]
    return c,clock,checks


class ProofSetControlCases(unittest.TestCase):
    def test_atomic_reservation_and_duplicate_identity(self):
        with TemporaryDirectory() as root:
            c,t,checks=fixture(root)
            self.assertEqual(c.reserve_phase('phase',checks),'reserved')
            self.assertEqual(c.reserve_phase('phase',checks),'existing_reserved')
            changed=[dict(x) for x in checks];changed[0]['check_key']='changed'
            with self.assertRaisesRegex(QualificationHold,'identity_conflict'):c.reserve_phase('phase',changed)
            self.assertEqual(sum(c.inspect()['used'].values()),5)
            with self.assertRaises(QualificationHold):c.input_proof_verified('a'*64)
            with self.assertRaisesRegex(QualificationHold,'unverified'):c.begin_slot('slot0')

    def test_unknown_entry_and_saved_ack_recover_no_reentry(self):
        with TemporaryDirectory() as root:
            c,t,checks=fixture(root,1);c.reserve_phase('phase',checks)
            def lose(label):raise OSError(label)
            with self.assertRaises(OSError):c.enter_phase('phase',fault=lose)
            self.assertEqual(lookup(c.path,'phase')['state'],'started_unknown')
            with self.assertRaisesRegex(QualificationHold,'reconcile_only'):c.enter_phase('phase')
            c.enter_check('phase','check0')
            with self.assertRaises(OSError):c.save_result('phase','check0',{'digest':'a'*64},fault=lose)
            cold=ProofSetControl(c.path,clock=lambda:t[0],live_gate=lambda:True,owner='owner')
            self.assertEqual(lookup(cold.path,'phase')['checks'][0]['result'],{'digest':'a'*64})
            self.assertEqual(cold.save_result('phase','check0',{'digest':'a'*64}),'existing_result')
            with self.assertRaises(QualificationHold):cold.enter_check('phase','check0')

    def test_partial_and_deadline_do_not_become_complete(self):
        with TemporaryDirectory() as root:
            c,t,checks=fixture(root);c.reserve_phase('phase',checks);c.enter_phase('phase')
            c.enter_check('phase','check0');c.save_result('phase','check0',{'digest':'a'*64})
            c.enter_check('phase','check1');t[0]=WORK_NS
            with self.assertRaises(QualificationHold):c.save_result('phase','check1',{'digest':'b'*64})
            t[0]=TOTAL_NS
            self.assertEqual(c.close_phase('phase',settled=True,receipt={'state':'observed'}),'closed_unresolved')
            snap=lookup(c.path,'phase')
            self.assertEqual([r['state'] for r in snap['checks']],['result_recorded','started_unknown','not_started'])
            self.assertEqual(c.close_phase('phase',settled=True,receipt={}), 'closed_unresolved')

    def test_same_phase_race_has_one_reservation_set(self):
        with TemporaryDirectory() as root:
            c,t,checks=fixture(root)
            with ThreadPoolExecutor(max_workers=2) as pool:
                result=list(pool.map(lambda _:c.reserve_phase('phase',checks),range(2)))
            self.assertEqual(sorted(result),['existing_reserved','reserved'])
            self.assertEqual(sum(c.inspect()['used'].values()),5)

    def test_clock_owner_and_budget_stay_original(self):
        with TemporaryDirectory() as root:
            c,t,checks=fixture(root,1);c.reserve_phase('phase',checks)
            t[0]=10;c.enter_phase('phase')
            t[0]=9
            with self.assertRaisesRegex(QualificationHold,'regression'):c.enter_check('phase','check0')
            t[0]=11;c.takeover('new-owner',expected_owner='owner',expected_clock_identity='fixture-clock')
            with self.assertRaises(QualificationHold):c.enter_check('phase','check0')
            cold=ProofSetControl(c.path,clock=lambda:t[0],live_gate=lambda:True,owner='new-owner')
            self.assertEqual(lookup(cold.path,'phase')['anchor'],0)
            cold.enter_check('phase','check0')
            self.assertEqual(sum(cold.inspect()['used'].values()),3)

    def test_failure_mid_reservation_rolls_back_local_set(self):
        with TemporaryDirectory() as root:
            c,t,checks=fixture(root)
            with closing(c._db()) as db:db.execute('UPDATE caps SET maximum=0 WHERE id=?',('cold_check',))
            with self.assertRaisesRegex(QualificationHold,'reservation_cap'):c.reserve_phase('phase',checks)
            self.assertEqual(lookup(c.path,'phase')['state'],'not_observed')
            self.assertEqual(c.inspect()['used'],{})


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
