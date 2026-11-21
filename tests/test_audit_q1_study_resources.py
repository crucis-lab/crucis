"""ST08 conservative cover and actual concurrent durable before-entry controls."""
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as F
from pathlib import Path
import tempfile
import unittest
from crucis_causal.execution.model import ExecutionError
from crucis_causal.q1_study.budget import Liability,coverage,request_quote,reallocate
from crucis_causal.q1_study.budget import Ledger
from crucis_causal.q1_study.runtime import Envelope,Counter


class ResourceTests(unittest.TestCase):
    def test_aggregate_predecessor_guard_and_lost_bill_recovery(self):
        import sqlite3
        from contextlib import closing
        with tempfile.TemporaryDirectory() as t:
            prior=Path(t)/'prior.sqlite'
            with closing(sqlite3.connect(prior)) as db,db:
                db.execute('CREATE TABLE runs(id TEXT PRIMARY KEY,binding TEXT,cap INTEGER,known INTEGER,unknown INTEGER,state TEXT,evidence TEXT)')
                db.execute("INSERT INTO runs VALUES('old',?,10,2,1,'closed','retained')",('a'*64,))
                db.execute("INSERT INTO runs VALUES('pending',?,4,NULL,NULL,'reserved',NULL)",('b'*64,))
            l=Ledger.create(Path(t)/'main.sqlite',prior,hard=20,soft=5);before=l.inspect()
            self.assertEqual(before['prior_cover'],7)
            l.reserve('one','c'*64,13,expected_prior=before['prior_binding'])
            self.assertEqual(l.inspect()['remaining'],0)
            with self.assertRaisesRegex(ExecutionError,'reconciliation'):l.reserve('one','c'*64,13,expected_prior=before['prior_binding'])
            with self.assertRaisesRegex(ExecutionError,'hard_ceiling'):l.reserve('two','d'*64,1,expected_prior=before['prior_binding'])
            reopened=Ledger(l.path,prior);self.assertEqual(reopened.inspect()['new_cover'],13)
            reopened.settle('one','c'*64,2,3,'actual-bill')
            reopened.settle('one','c'*64,2,3,'actual-bill')
            self.assertEqual(reopened.inspect()['total_cover'],12)
            with self.assertRaisesRegex(ExecutionError,'conflicting_bill'):reopened.settle('one','c'*64,2,0,'changed')
            with closing(sqlite3.connect(prior)) as db,db:db.execute("INSERT INTO runs VALUES('later',?,1,NULL,NULL,'reserved',NULL)",('e'*64,))
            with self.assertRaisesRegex(ExecutionError,'predecessor_changed'):reopened.reserve('later','f'*64,1,expected_prior=before['prior_binding'])

    def test_unknown_reserved_and_new_cover_are_all_counted(self):
        a=Liability('old',3,2,4,'retained-receipt')
        self.assertEqual(coverage([a],{'core':11},hard=20,soft=5)['remaining'],0)
        self.assertFalse(coverage([a],{'core':12},hard=20,soft=5)['hard_admissible'])
        with self.assertRaises(ExecutionError):coverage([a,a],{},hard=20,soft=5)
        self.assertEqual(request_quote(input_tokens=3,completion_tokens=2,input_price=F(1,2),completion_price=2),6)
        self.assertEqual(reallocate({'a':5,'b':2},source='a',destination='b',amount=3,uncommitted=3),{'a':2,'b':5})
        with self.assertRaises(ExecutionError):reallocate({'a':5,'b':2},source='a',destination='b',amount=3,uncommitted=2)

    def test_concurrent_entries_duplicate_loss_and_changed_profile(self):
        from dataclasses import replace
        e=Envelope('fixture-v1','controlled_fixture',2,1,100,100,120,130,10,1000)
        with tempfile.TemporaryDirectory() as t:
            c=Counter.create(Path(t)/'counter.sqlite',e)
            def enter(i):
                try:c.enter(str(i),'requests',1,1,envelope=e);return True
                except ExecutionError:return False
            with ThreadPoolExecutor(max_workers=4) as pool:self.assertEqual(sum(pool.map(enter,range(4))),2)
            self.assertEqual(len(c.snapshot()),2)
            old=c.snapshot()[0][0]
            with self.assertRaisesRegex(ExecutionError,'reconciliation'):c.enter(old,'requests',1,1,envelope=e)
            with self.assertRaisesRegex(ExecutionError,'profile_changed'):c.enter('new','fits',1,1,envelope=replace(e,fits=2))
            with self.assertRaisesRegex(ExecutionError,'deadline'):c.enter('late','fits',1,100,envelope=e)
            c.enter('fit','fits',1,2,envelope=e)
            with self.assertRaisesRegex(ExecutionError,'ceiling'):c.enter('fit2','fits',1,3,envelope=e)
            self.assertEqual(len(Counter(c.path).snapshot()),3)
