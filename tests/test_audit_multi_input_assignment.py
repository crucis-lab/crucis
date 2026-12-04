"""Finite public order controls; no entropy assignment or study seeds."""
from itertools import permutations
import unittest

from crucis_causal.q1_pilot.multi_input_population import ARMS,LIMIT,order_from_word
from crucis_causal.execution.model import ExecutionError


class Orders(unittest.TestCase):
    def test_all_40320_orders_match_independent_lexicographic_enumerator(self):
        for rank,expected in enumerate(permutations(ARMS)):
            self.assertEqual(order_from_word(rank.to_bytes(32,'big')),(rank,expected))

    def test_tail_and_size_hold_without_replacement(self):
        self.assertEqual(2**256-LIMIT,25216)
        rank,order=order_from_word((LIMIT-1).to_bytes(32,'big'))
        self.assertEqual((rank,order),(40319,tuple(reversed(ARMS))))
        for value in (LIMIT,2**256-1):
            with self.assertRaisesRegex(ExecutionError,'order_tail'):order_from_word(value.to_bytes(32,'big'))
        for raw in (b'',bytes(31),bytes(33),'0'):
            with self.assertRaises(ExecutionError):order_from_word(raw)


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
