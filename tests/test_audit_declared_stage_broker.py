"""New delivery uses actual S3 owners/journal/one-use permit; stage metadata synthetic."""
from pathlib import Path
from contextlib import ExitStack
import json
import sys
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tests'))
from declared_broker_case import Environment
import declared_pipe_case as peer
from crucis_causal.execution import stage_records as records
from crucis_causal.execution.model import identity


class LostReply:
    def __init__(self, delegate): self.delegate, self.sends = delegate, 0
    def insert(self, command, stage, before, document):
        self.sends += 1
        self.delegate.insert(command, stage, before, document)
        raise OSError('Controlled reply loss after receiver commit')
    def lookup(self, command, stage): return self.delegate.lookup(command, stage)


class BrokerAuthorityTests(unittest.TestCase):
    def test_actual_scientific_admission_owners_issue_and_single_receiver_append(self):
        with tempfile.TemporaryDirectory(prefix='crucis-stage-broker-') as tmp:
            env = Environment(Path(tmp))
            prepared = env.plan(); self.assertEqual(prepared.state, 'completed', prepared.issues)
            self.assertEqual(env.memory.appends, 0)
            admission = env.admit(prepared.value); self.assertEqual(admission.state, 'completed', admission.issues)
            self.assertEqual(env.memory.appends, 0)
            issued = env.issue(admission.value)
            self.assertEqual(issued.state, 'completed', issued.issues)
            self.assertEqual((env.memory.appends, env.memory.advances), (1, 0))
            exposure = [r['payload']['facet'] for r in issued.records.records if r['record_type'] == 's3.exposure_entry']
            self.assertEqual(set(exposure), {'transmitted', 'delivered'})

    def test_revoked_actual_owner_grant_prevents_receiver_effect(self):
        with tempfile.TemporaryDirectory(prefix='crucis-stage-owner-') as tmp:
            env = Environment(Path(tmp))
            prepared = env.plan(); self.assertEqual(prepared.state, 'completed', prepared.issues)
            admission = env.admit(prepared.value); self.assertEqual(admission.state, 'completed', admission.issues)
            env.owner.authority.revoke(admission.value.live_grants[0])
            denied = env.issue(admission.value)
            self.assertNotEqual(denied.state, 'completed')
            self.assertEqual(env.memory.appends, 0)

    def test_lost_ack_replays_original_issue_then_queries_without_duplicate_append(self):
        with tempfile.TemporaryDirectory(prefix='crucis-stage-lost-ack-') as tmp:
            env = Environment(Path(tmp), transport_factory=LostReply)
            prepared = env.plan(); self.assertEqual(prepared.state, 'completed', prepared.issues)
            admission = env.admit(prepared.value); self.assertEqual(admission.state, 'completed', admission.issues)
            transmission = identity()
            lost = env.issue(admission.value, transmission)
            self.assertNotEqual(lost.state, 'completed')
            self.assertEqual((env.memory.appends, env.transport.sends), (1, 1))
            replay = env.issue(admission.value, transmission)
            self.assertNotEqual(replay.state, 'completed')
            self.assertEqual((env.memory.appends, env.transport.sends), (1, 1))
            query = env.plan(env.lookup(prepared.value.command)); self.assertEqual(query.state, 'completed', query.issues)
            admitted = env.admit(query.value); self.assertEqual(admitted.state, 'completed', admitted.issues)
            found = env.issue(admitted.value); self.assertEqual(found.state, 'completed', found.issues)
            self.assertEqual((env.memory.appends, env.transport.sends), (1, 1))
            self.assertFalse(any(r['record_type'] == 's3.exposure_entry' for r in found.records.records))

    def test_returned_delivery_observation_resolves_exact_original_artifacts(self):
        with tempfile.TemporaryDirectory(prefix='crucis-stage-custody-') as tmp:
            env = Environment(Path(tmp))
            prepared = env.plan(); self.assertEqual(prepared.state, 'completed', prepared.issues)
            admitted = env.admit(prepared.value); self.assertEqual(admitted.state, 'completed', admitted.issues)
            sent = env.issue(admitted.value); self.assertEqual(sent.state, 'completed', sent.issues)
            refs = sent.value.result.receipts['members']
            values = [records.typed(r, 'DeliveryObservation', env.context.read) for r in refs]
            self.assertEqual({v['facet'] for v in values}, {'mutation', 'receiver_commit'})
            for value in values:
                self.assertEqual(value['command']['value'], prepared.value.command)
                self.assertEqual(value['plan'], env.x.plan_ref)
                self.assertEqual(value['stage_binding'], env.x.stage_ref)
                raw = records.artifact(value['after_state']['value'], env.context.read)
                after = records.codec.loads(raw, env.context.read.limits)
                self.assertEqual(after['documents'][:-1], env.x.before['documents'])

    def test_real_S3_issue_to_killed_private_peer_reconciles_only_original_command(self):
        with tempfile.TemporaryDirectory(prefix='crucis-stage-full-kill-') as tmp, ExitStack() as stack:
            root = Path(tmp); child_root = root / 'peer'; child_root.mkdir()
            owned = {}
            def transport(local):
                pipe, child = stack.enter_context(peer.process(child_root, local.receiver.before, local.receiver.bounds, gate='after_commit'))
                owned.update(pipe=pipe, child=child)
                return pipe
            env = Environment(root, transport_factory=transport)
            prepared = env.plan(); self.assertEqual(prepared.state, 'completed', prepared.issues)
            admitted = env.admit(prepared.value); self.assertEqual(admitted.state, 'completed', admitted.issues)
            transmission = identity(); results = []
            thread = threading.Thread(target=lambda: results.append(env.issue(admitted.value, transmission)))
            thread.start()
            self.assertEqual(owned['pipe'].notices.get(timeout=20)['phase'], 'after_commit')
            owned['child'].kill(); owned['child'].wait(timeout=5); thread.join(20)
            self.assertFalse(thread.is_alive()); self.assertEqual(len(results), 1)
            self.assertNotEqual(results[0].state, 'completed')
            replay = env.issue(admitted.value, transmission)
            self.assertNotEqual(replay.state, 'completed')
            self.assertIsNone(replay.value.token.runtime_permit)
            requests = [json.loads(raw) for direction, raw in owned['pipe'].transcript if direction == 'sent']
            self.assertEqual([r['operation'] for r in requests], ['insert'])
            # A new administrative reader process is not a native attempt or a
            # restored memory image. It can only report the original ledger.
            fresh, _ = stack.enter_context(peer.process(child_root, env.x.before, env.x.schedule['bounds'],
                create=False, memory_available=False))
            env.broker.transport = fresh
            query = env.plan(env.lookup(prepared.value.command)); self.assertEqual(query.state, 'completed', query.issues)
            readmitted = env.admit(query.value); self.assertEqual(readmitted.state, 'completed', readmitted.issues)
            found = env.issue(readmitted.value); self.assertEqual(found.state, 'completed', found.issues)
            events = [json.loads(line)['event'] for line in (child_root / 'oracle.jsonl').read_text().splitlines()]
            self.assertEqual(events, ['append'])
            self.assertFalse(any(r['record_type'] == 's3.exposure_entry' for r in found.records.records))


if __name__ == '__main__': unittest.main()
