"""History lookup has no verifier, worker or authority-minting path."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_audit_multi_input_control import fixture
from crucis_causal.execution.proof_history import lookup


class ProofHistory(unittest.TestCase):
    def test_closing_unsettled_is_permanent_and_facts_survive_reopen(self):
        with TemporaryDirectory() as root:
            c,t,checks=fixture(root,1)
            c.reserve_phase('phase',checks);c.enter_phase('phase');c.enter_check('phase','check0')
            c.save_result('phase','check0',{'digest':'a'*64})
            self.assertEqual(c.close_phase('phase',settled=False,receipt={'reason':'unavailable'}),'closed_unresolved')
            self.assertEqual(c.close_phase('phase',settled=True,receipt={}), 'closed_unresolved')
            first=lookup(c.path,'phase');t[0]=10**15
            self.assertEqual(lookup(c.path,'phase'),first)
            self.assertEqual([f['kind'] for f in first['facts']],
                ['reserved','entry_unknown','check_entry_unknown','result_recorded','result_commit_observed','closed_unresolved'])


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
