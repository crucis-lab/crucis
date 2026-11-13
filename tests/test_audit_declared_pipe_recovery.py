"""Actual child termination/reopen at receiver fences, separate from scientific runs."""
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tests'))
import declared_stage_case as case
import declared_pipe_case as peer
from crucis_causal.execution.model import identity, reference
from crucis_causal.execution.owned_stage_pipe import PipeError


class ProcessRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.fixture = case.bind_stage(case.build())

    def oracle(self, root):
        path = root / 'oracle.jsonl'
        return [] if not path.exists() else [json.loads(line)['event'] for line in path.read_text().splitlines()]

    def test_actual_kills_before_and_after_append_preserve_unknown_fence_without_reapply(self):
        for gate, expected_count in (('after_send', 0), ('before_append', 0), ('after_append', 1), ('after_commit', 1)):
            with self.subTest(gate=gate), tempfile.TemporaryDirectory(prefix='crucis-stage-kill-') as tmp:
                root = Path(tmp); command = reference(identity(), 'effect_command', identity())
                errors = []
                with peer.process(root, self.fixture.before, self.fixture.schedule['bounds'], gate=gate) as (pipe, child):
                    def send():
                        try: pipe.insert(command, self.fixture.stage, self.fixture.before, 'Supplement')
                        except Exception as exc: errors.append(exc)
                    thread = threading.Thread(target=send); thread.start()
                    notice = pipe.notices.get(timeout=10)
                    self.assertEqual(notice['phase'], gate)
                    child.kill(); child.wait(timeout=5); thread.join(6)
                    self.assertFalse(thread.is_alive()); self.assertEqual(len(errors), 1)
                    self.assertIsInstance(errors[0], PipeError)
                self.assertEqual(self.oracle(root).count('append'), expected_count)
                with peer.process(root, self.fixture.before, self.fixture.schedule['bounds'], create=False, memory_available=False) as (fresh, _):
                    value = json.loads(fresh.lookup(command, self.fixture.stage))
                    self.assertEqual(value['classification'], 'positive' if gate == 'after_commit' else 'unknown')
                    if gate in ('before_append', 'after_append'):
                        with self.assertRaises(PipeError): fresh.insert(command, self.fixture.stage, self.fixture.before, 'Supplement')
                    with self.assertRaises(PipeError):
                        fresh.advance(self.fixture.plan['native']['launch_intent'], self.fixture.stage, command)
                self.assertEqual(self.oracle(root).count('append'), expected_count)
                self.assertNotIn('advance', self.oracle(root))

    def test_observation_close_does_not_terminate_actual_worker(self):
        with tempfile.TemporaryDirectory(prefix='crucis-stage-close-') as tmp:
            with peer.process(Path(tmp), self.fixture.before, self.fixture.schedule['bounds']) as (pipe, child):
                pipe.close_observation()
                self.assertIsNone(child.poll())
                with self.assertRaises(PipeError): pipe.lookup(reference(identity(), 'effect_command', identity()), self.fixture.stage)

    def test_committed_receipt_survives_death_before_any_native_advancement(self):
        with tempfile.TemporaryDirectory(prefix='crucis-stage-committed-') as tmp:
            root = Path(tmp); command = reference(identity(), 'effect_command', identity())
            with peer.process(root, self.fixture.before, self.fixture.schedule['bounds']) as (pipe, child):
                before = pipe.ready()['before']; self.assertEqual(before, self.fixture.before)
                receipt = pipe.insert(command, self.fixture.stage, before, 'Supplement')
                child.kill(); child.wait(timeout=5)
            with peer.process(root, self.fixture.before, self.fixture.schedule['bounds'], create=False, memory_available=False) as (fresh, _):
                self.assertEqual(fresh.lookup(command, self.fixture.stage), receipt)
            self.assertEqual(self.oracle(root), ['append'])

    def test_receiver_takeover_rejects_old_actual_session_and_duplicate_payload_change(self):
        with tempfile.TemporaryDirectory(prefix='crucis-stage-fence-') as tmp:
            root = Path(tmp); command = reference(identity(), 'effect_command', identity())
            with peer.process(root, self.fixture.before, self.fixture.schedule['bounds']) as (pipe, _):
                old = pipe._channel
                pipe.takeover(self.fixture.stage)
                current = pipe._channel; self.assertNotEqual(old, current)
                pipe._channel = old
                with self.assertRaises(PipeError): pipe.insert(command, self.fixture.stage, self.fixture.before, 'Supplement')
                self.assertEqual(self.oracle(root), [])
                pipe._channel = current
                first = pipe.insert(command, self.fixture.stage, self.fixture.before, 'Supplement')
                self.assertEqual(pipe.insert(command, self.fixture.stage, self.fixture.before, 'Supplement'), first)
                with self.assertRaises(PipeError): pipe.insert(command, self.fixture.stage, self.fixture.before, 'Changed bytes')
                self.assertEqual(self.oracle(root), ['append'])


if __name__ == '__main__': unittest.main()
