"""D03 local receiver mechanics; no native worker, S3 grant or provider calls.

Real process death, broker transport and native callbacks remain separate gates.
"""
import copy
from pathlib import Path
import sys
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tests'))
import declared_stage_case as case
from test_audit_execution_wire import implementation
from crucis_causal.execution import api
from crucis_causal.execution.model import ExecutionError, identity, known, reference, unknown
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.execution.stage_receiver import StageReceiver, StageAccessor


class Memory:
    def __init__(self, before):
        self.state, self.appends, self.advances = copy.deepcopy(before), 0, 0
        self.allowed, self.minute, self.fail, self.corrupt = True, 6, False, False
        self.entered, self.release = None, None
    def read(self): return copy.deepcopy(self.state)
    def append(self, document):
        self.appends += 1; self.state['documents'].append(document)
        if self.corrupt: self.state['documents'] = [document]
        if self.entered:
            self.entered.set()
            if not self.release.wait(5): raise AssertionError('test synchronization timed out')
        if self.fail: raise RuntimeError('Controlled acknowledgement loss after mutation')
    def advance(self): self.advances += 1
    def guard(self, operation, command, before): return self.allowed
    def clock(self): return api.ClockReading(known(case.time_at(self.minute)), unknown(), api.RecordDelta())


class ReceiverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = case.bind_stage(case.build())
        cls.pin = implementation(Path(__file__).read_bytes())

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='crucis-stage-receiver-')
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'receiver.sqlite'
        self.memory = Memory(self.fixture.before)
        self.receiver = self.open(create=True)
        self.channel = self.receiver.open_channel()
        self.command = reference(identity(), 'effect_command', identity())
        self.advance_command = reference(identity(), 'effect_command', identity())

    def open(self, disposition='one_by_policy', before=None, *, create=False):
        m = self.memory
        return StageReceiver(self.path, before or self.fixture.before, self.fixture.schedule['bounds'], disposition,
            StageAccessor(self.pin, supplied_callable(m.read), supplied_callable(m.append), supplied_callable(m.advance)),
            supplied_callable(m.guard), supplied_callable(m.clock), create=create)

    def test_one_append_exact_duplicate_reuses_receipt_and_changed_bytes_reject(self):
        r, c = self.receiver, self.channel
        first = r.insert_document_once(c, self.command, 'Supplement')
        self.assertEqual(r.insert_document_once(c, self.command, 'Supplement'), first)
        self.assertEqual(self.memory.appends, 1)
        self.assertEqual(self.memory.state['documents'], self.fixture.before['documents'] + ['Supplement'])
        self.assertEqual(first['advancement'], 'still_paused')
        with self.assertRaisesRegex(ExecutionError, 'command_bytes_changed'):
            r.insert_document_once(c, self.command, 'Different')
        with self.assertRaisesRegex(ExecutionError, 'stage_already_claimed'):
            r.insert_document_once(c, reference(identity(), 'effect_command', identity()), 'Supplement')

    def test_reopen_reads_committed_receipt_without_reconstructing_memory(self):
        receipt = self.receiver.insert_document_once(self.channel, self.command, 'Supplement')
        reopened = self.open(); channel = reopened.open_channel()
        self.assertEqual(reopened.lookup_insertion(channel, self.command), receipt)
        self.assertEqual(self.memory.appends, 1)

    def test_lost_post_mutation_receipt_stays_unknown_and_cannot_reapply_or_advance(self):
        self.memory.fail = True
        with self.assertRaisesRegex(RuntimeError, 'acknowledgement loss'):
            self.receiver.insert_document_once(self.channel, self.command, 'Supplement')
        reopened = self.open(); channel = reopened.open_channel()
        self.assertEqual(reopened.lookup_insertion(channel, self.command)['classification'], 'unknown')
        with self.assertRaisesRegex(ExecutionError, 'insertion_unresolved_no_reapply'):
            reopened.insert_document_once(channel, self.command, 'Supplement')
        with self.assertRaisesRegex(ExecutionError, 'inflight_effect_unsettled'): reopened.takeover(channel)
        with self.assertRaisesRegex(ExecutionError, 'advance_not_settled'):
            reopened.advance_after_delivery(channel, self.advance_command, self.command)
        self.assertEqual((self.memory.appends, self.memory.advances), (1, 0))

    def test_exact_after_projection_is_required_without_compensating_rollback(self):
        self.memory.corrupt = True
        with self.assertRaisesRegex(ExecutionError, 'not_exactly_one_append'):
            self.receiver.insert_document_once(self.channel, self.command, 'Supplement')
        self.assertEqual(self.receiver.lookup_insertion(self.channel, self.command)['classification'], 'unknown')
        self.assertEqual(self.memory.appends, 1)
        self.assertEqual(self.memory.state['documents'], ['Supplement'])

    def test_changed_before_state_wrong_owner_and_expired_clock_precede_mutation(self):
        self.memory.state['state_identity'] = 'Different live object'
        with self.assertRaisesRegex(ExecutionError, 'before_state_changed'):
            self.receiver.insert_document_once(self.channel, self.command, 'Supplement')
        self.memory.state = copy.deepcopy(self.fixture.before); self.memory.allowed = False
        with self.assertRaisesRegex(ExecutionError, 'live_receiver_owner_denied'):
            self.receiver.insert_document_once(self.channel, self.command, 'Supplement')
        self.memory.allowed = True; self.memory.minute = 50
        with self.assertRaises(ExecutionError): self.receiver.insert_document_once(self.channel, self.command, 'Supplement')
        self.assertEqual(self.memory.appends, 0)

    def test_takeover_invalidates_previous_actual_channel_and_json_is_not_a_capability(self):
        new = self.receiver.takeover(self.channel)
        with self.assertRaisesRegex(ExecutionError, 'owner_capability_binding_mismatch'):
            self.receiver.insert_document_once(self.channel, self.command, 'Supplement')
        with self.assertRaisesRegex(ExecutionError, 'actual_owner_capability_required'):
            self.receiver.insert_document_once({'epoch': 'claimed'}, self.command, 'Supplement')
        self.receiver.insert_document_once(new, self.command, 'Supplement')
        self.assertEqual(self.memory.appends, 1)

    def test_no_document_advancement_preserves_original_docs_and_is_not_completion(self):
        # New explicitly owned ledger; never an empty delivery request.
        self.path = Path(self.temp.name) / 'baseline.sqlite'
        receiver = self.open('none_by_condition', create=True); channel = receiver.open_channel()
        receipt = receiver.advance_without_document(channel, self.advance_command)
        self.assertEqual(receiver.advance_without_document(channel, self.advance_command), receipt)
        self.assertEqual(receipt['native_completion'], 'not_established')
        self.assertEqual(self.memory.state, self.fixture.before)
        self.assertEqual((self.memory.appends, self.memory.advances), (0, 1))
        with self.assertRaisesRegex(ExecutionError, 'document_forbidden'):
            receiver.insert_document_once(channel, self.command, 'Supplement')

    def test_delivery_and_advancement_are_separate_durable_operations(self):
        with self.assertRaisesRegex(ExecutionError, 'document_required_before_advance'):
            self.receiver.advance_without_document(self.channel, self.advance_command)
        self.receiver.insert_document_once(self.channel, self.command, 'Supplement')
        self.assertEqual(self.memory.advances, 0)
        receipt = self.receiver.advance_after_delivery(self.channel, self.advance_command, self.command)
        self.assertEqual(self.receiver.advance_after_delivery(self.channel, self.advance_command, self.command), receipt)
        self.assertEqual((self.memory.appends, self.memory.advances), (1, 1))

    def test_two_receiver_connections_cannot_claim_the_same_paused_stage(self):
        other = self.open(); channel = other.open_channel()
        entered, release = threading.Event(), threading.Event()
        self.memory.entered, self.memory.release = entered, release
        errors = []
        def first():
            try: self.receiver.insert_document_once(self.channel, self.command, 'Supplement')
            except Exception as exc: errors.append(exc)
        thread = threading.Thread(target=first)
        thread.start()
        try:
            self.assertTrue(entered.wait(5))
            with self.assertRaisesRegex(ExecutionError, 'stage_already_claimed'):
                other.insert_document_once(channel, reference(identity(), 'effect_command', identity()), 'Supplement')
        finally: release.set(); thread.join(5)
        self.assertFalse(thread.is_alive()); self.assertEqual(errors, [])
        self.assertEqual(self.memory.appends, 1)

    def test_changed_pinned_binding_cannot_reuse_existing_ledger(self):
        before = copy.deepcopy(self.fixture.before); before['owner_epoch'] = 'Different owner epoch'
        with self.assertRaisesRegex(ExecutionError, 'stage_binding_mismatch'): self.open(before=before)
        with self.assertRaisesRegex(ExecutionError, 'stage_binding_mismatch'): self.open('forbidden_by_route')

    def test_missing_ledger_is_not_interpreted_as_a_new_unused_stage(self):
        with self.assertRaisesRegex(ExecutionError, 'ledger_already_exists'): self.open(create=True)
        self.path = Path(self.temp.name) / 'missing.sqlite'
        with self.assertRaisesRegex(ExecutionError, 'ledger_unavailable'): self.open()
        self.assertFalse(self.path.exists())


if __name__ == '__main__': unittest.main()
