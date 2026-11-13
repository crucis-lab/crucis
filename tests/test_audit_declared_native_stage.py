"""Copilot mechanical bindings on synthetic objects/functions, not native runs."""
import copy
from pathlib import Path
import sys
import threading
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tests'))
import declared_stage_case as case
from test_audit_execution_wire import implementation
from crucis_causal.execution.model import ExecutionError
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.systems.copilot_stage import KnowledgeAccessor, wrap_knowledge_info


def knowledge_info(args, global_state):
    args.calls += 1
    global_state.user_data.knowledge_docs = ['Original synthetic knowledge']
    return global_state


def replacement(args, global_state): return SimpleNamespace(user_data=global_state.user_data)


class NativeStageMechanics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = case.bind_stage(case.build())
        cls.pin = implementation(Path(__file__).read_bytes())

    def setUp(self):
        self.state = SimpleNamespace(user_data=SimpleNamespace(knowledge_docs=['Generated one', 'Generated two'],
            processed_data=SimpleNamespace(columns=['V1', 'V2', 'V3', 'V4', 'V5'])))
        self.event = threading.Event()

    def accessor(self): return KnowledgeAccessor(self.state, self.fixture.before, self.pin, self.event)

    def test_accessor_preserves_live_list_order_and_whole_document_bytes(self):
        original = self.state.user_data.knowledge_docs
        a = self.accessor(); before = a.read()
        self.assertEqual(before['documents'], ['Generated one', 'Generated two'])
        self.assertNotEqual(before['state_identity'], self.fixture.before['state_identity'])
        a.append('Supplement\nWith exact whitespace  ')
        self.assertIs(self.state.user_data.knowledge_docs, original)
        self.assertEqual(a.read()['documents'], ['Generated one', 'Generated two', 'Supplement\nWith exact whitespace  '])
        self.assertFalse(self.event.is_set()); a.advance(); self.assertTrue(self.event.is_set())

    def test_live_object_replacement_and_changed_actual_column_order_hold(self):
        a = self.accessor()
        self.state.user_data.knowledge_docs = list(self.state.user_data.knowledge_docs)
        with self.assertRaisesRegex(ExecutionError, 'live_object_replaced'): a.read()
        self.setUp(); a = self.accessor()
        self.state.user_data.processed_data.columns.reverse()
        with self.assertRaisesRegex(ExecutionError, 'domain_order_changed'): a.append('Supplement')

    def test_non_string_native_text_is_not_normalized(self):
        self.state.user_data.knowledge_docs = [None]
        with self.assertRaisesRegex(ExecutionError, 'document_list_required'): self.accessor()
        self.state.user_data.knowledge_docs = ['Native text']; a = self.accessor()
        with self.assertRaisesRegex(ExecutionError, 'whole_document_required'): a.append(['Split', 'text'])

    def test_already_released_pause_cannot_be_presented_as_new_stage(self):
        self.event.set()
        with self.assertRaisesRegex(ExecutionError, 'already_advanced'): self.accessor()

    def test_wrapper_observes_one_exact_return_and_preserves_native_object(self):
        seen = []
        def pause(global_state): seen.append(list(global_state.user_data.knowledge_docs))
        wrapped = wrap_knowledge_info(knowledge_info, self.pin, supplied_callable(pause), callback=__name__ + '.knowledge_info')
        args = SimpleNamespace(calls=0)
        self.assertIs(wrapped(args, self.state), self.state)
        self.assertEqual(seen, [['Original synthetic knowledge']])
        with self.assertRaisesRegex(ExecutionError, 'boundary_repeated'): wrapped(args, self.state)
        self.assertEqual(args.calls, 1)

    def test_wrong_callback_or_actual_source_mismatch_rejects_before_call(self):
        def pause(global_state): raise AssertionError('Must not run')
        with self.assertRaisesRegex(ExecutionError, 'callback_identity_mismatch'):
            wrap_knowledge_info(knowledge_info, self.pin, supplied_callable(pause))
        wrong = implementation(b'Different source bytes')
        with self.assertRaisesRegex(ExecutionError, 'actual_source_mismatch'):
            wrap_knowledge_info(knowledge_info, wrong, supplied_callable(pause), callback=__name__ + '.knowledge_info')

    def test_native_returning_new_state_is_held_without_inserting(self):
        seen = []
        def pause(global_state): seen.append(global_state)
        wrapped = wrap_knowledge_info(replacement, self.pin, supplied_callable(pause), callback=__name__ + '.replacement')
        with self.assertRaisesRegex(ExecutionError, 'knowledge_state_replaced'):
            wrapped(SimpleNamespace(), self.state)
        self.assertEqual(seen, [])


if __name__ == '__main__': unittest.main()
