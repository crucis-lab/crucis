"""Test-only isolation preserves scope, adverse results and consumed attempts."""
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import multi_input_isolation as isolation


def dummy():
    class Example(unittest.TestCase):
        def test_example(self):raise AssertionError('The proxy must not run this body')
    return Example('test_example')


class IsolationControls(unittest.TestCase):
    def test_focused_scope_stays_direct_and_new_discovery_cannot_reuse_pass(self):
        original=dummy();standard=unittest.TestSuite([original])
        with patch.object(isolation,'_CURRENT',isolation.Batch()),patch.dict(os.environ,{isolation.CHILD:'0'}):
            self.assertIs(isolation.load_tests(None,standard,'test_audit_multi_input_*.py'),standard)
            first=list(isolation.load_tests(None,standard,'test_audit_*.py'))[0]
            second=list(isolation.load_tests(None,standard,'test_audit_*.py'))[0]
            self.assertEqual(first.id(),original.id());self.assertIsNot(first.batch,second.batch)
            with patch.dict(os.environ,{isolation.CHILD:'1'}):
                self.assertIs(isolation.load_tests(None,standard,'test_audit_*.py'),standard)

    def test_proxy_preserves_pass_failure_error_and_skip(self):
        original=dummy()
        for state in ('passed','failed','error','skipped'):
            with self.subTest(state=state):
                batch=SimpleNamespace(execute=lambda:{'results':{original.id():{'state':state,'detail':'controlled child result'}}})
                proxy=isolation.IsolatedCase(original,batch);result=unittest.TestResult();proxy.run(result)
                self.assertEqual(result.testsRun,1)
                self.assertEqual((len(result.failures),len(result.errors),len(result.skipped)),
                    (int(state=='failed'),int(state=='error'),int(state=='skipped')))

    def test_failed_child_is_one_consumed_attempt_without_retry(self):
        batch=isolation.Batch();batch.expected.add(dummy().id())
        with patch.object(isolation.subprocess,'run',return_value=SimpleNamespace(returncode=1)) as run:
            for _ in range(2):
                with self.assertRaises(isolation.ChildError):batch.execute()
            self.assertEqual(run.call_count,1)


if __name__=='__main__':unittest.main()

from multi_input_isolation import load_tests
