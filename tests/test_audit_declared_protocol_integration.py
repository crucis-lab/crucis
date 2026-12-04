"""Actual compiled S1/S2/S3-to-child protocol; no Copilot or scientific sample."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests/audit_fixtures/declared_stage'
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(FIXTURE)]
import compiled_case
from runtime_case import Runtime
from crucis_causal.execution import api
from crucis_causal.execution.model import known, number, unknown, identity
from crucis_causal.execution.private_actuator import PrivateActuator
from crucis_causal.execution import stage_records as records


class SyntheticClock:
    """An explicit protocol-test premise; no actual UTC accuracy assertion."""
    def now(self, context):
        value = {'time_type': 'utc_instant',
            'value': datetime.now(timezone.utc).isoformat(timespec='microseconds').replace('+00:00', 'Z'),
            'precision': 'fractional_second', 'clock': unknown(),
            'uncertainty_seconds': known(number('0'))}
        return api.CallResult('completed', api.ClockReading(known(value), unknown(), api.RecordDelta()))


class ProtocolIntegrationTests(unittest.TestCase):
    def completed(self, result):
        self.assertEqual(result.state, 'completed', [(i.code, i.scope) for i in result.issues])
        return result.value

    def exercise(self, condition):
        worker = FIXTURE / 'protocol_worker.py'
        query = 'Synthetic actor protocol control; no graph requested.'
        profile = {'start_utc': datetime.now(timezone.utc).isoformat(),
            'worker_source': worker.read_bytes(), 'stage_source': worker.read_bytes(),
            'store_source': (ROOT / 'crucis_causal/systems/copilot_live_list.py').read_bytes(),
            'queries': {c: query for c in ('B0', 'B1', 'H0', 'H1')},
            'native_settings': {'scope': 'Synthetic actor protocol, not Copilot'},
            'input_bytes': b'V1,V2,V3,V4,V5\n0,0,0,0,0\n1,1,1,1,1\n',
            'native_version': 'synthetic-controlled-actor/v1',
            'question_pairs': [('V1', 'V5'), ('V5', 'V1')],
            'case_key': {'namespace': 'synthetic-protocol', 'key': 'literal-two-rows'},
            'analytic': {}, 'interpretations': {c: 'Synthetic format premise only.' for c in ('B0', 'B1', 'H0', 'H1')},
            'workflow_id': 'synthetic-' + condition}
        with tempfile.TemporaryDirectory(prefix='crucis-compiled-actor-') as tmp:
            root = Path(tmp); processes = []; runtime = None
            (root / 'input.csv').write_bytes(profile['input_bytes'])
            (root / 'query.txt').write_text(query, encoding='utf-8')
            def launch(call):
                env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'PATH') if k in os.environ}
                process = subprocess.Popen([sys.executable, '-I', '-B', str(worker), '--root', str(root), '--repo', str(ROOT)],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
                processes.append(process)
                return process
            try:
                x = compiled_case.build(profile, condition)
                runtime = Runtime(root / 'runtime', x, SyntheticClock(), launch, hashlib.sha256(worker.read_bytes()).hexdigest())
                planned = self.completed(runtime.plan(runtime.launch_request()))
                runtime.declare(planned, condition, 'synthetic-protocol-control')
                admitted = self.completed(runtime.admit(planned))
                transmission = identity()
                sent = runtime.issue(admitted, transmission); self.completed(sent)
                # Same issue occurrence is reconciled; it must not spawn again.
                replay = runtime.issue(admitted, transmission)
                self.assertNotEqual(replay.state, 'rejected', replay.issues)
                self.assertEqual(len(processes), 1)
                runtime.stage_after_launch(sent)
                before = runtime.receiver.observe_stage(runtime.channel)
                self.assertEqual(before['documents'], ['Controlled original text'])
                delivery = None
                if condition == 'B1':
                    delivery = self.completed(runtime.plan(runtime.delivery_request()))
                    grant = self.completed(runtime.admit(delivery)); runtime.bind_delivery_lease(delivery)
                    receipt = runtime.issue(grant); self.completed(receipt)
                    after = runtime.receiver.observe_stage(runtime.channel)
                    expected = records.artifact(x.document['condition_document']['rendered_document'], runtime.context.read).decode('utf-8')
                    self.assertEqual(after['documents'], before['documents'] + [expected])
                advance = runtime.advance(None if delivery is None else delivery.command)
                self.assertEqual(advance['native_completion'], 'not_established')
                self.assertEqual(advance['advancement'], 'callback_returned')
                processes[0].wait(timeout=5); self.assertEqual(processes[0].returncode, 0)
                after = json.loads((root / 'actual-after.json').read_bytes())
                self.assertEqual(len(after['documents']), 1 if condition == 'B0' else 2)
                self.assertEqual(after['graph_product'], 'missing_intentionally_in_protocol_control')
                actual = json.loads((root / 'actual-inputs.json').read_bytes())
                self.assertEqual(actual['input_sha256'], hashlib.sha256(profile['input_bytes']).hexdigest())
                self.assertEqual(actual['query_sha256'], hashlib.sha256(query.encode()).hexdigest())
                self.assertEqual(len(processes), 1)
            finally:
                for process in processes:
                    if process.poll() is None: process.kill()
                    process.wait(timeout=5)
                    actor = None if runtime is None else next((a for a in runtime.mechanics.owned.values()
                        if isinstance(a, PrivateActuator) and a.process is process), None)
                    if actor is not None: actor.release_after_exit()
                    else:
                        for stream in (process.stdin, process.stdout, process.stderr): stream.close()

    def test_actual_compiled_no_document_resume_has_zero_additions(self): self.exercise('B0')

    def test_actual_compiled_delivery_appends_once_before_same_process_resumes(self): self.exercise('B1')


if __name__ == '__main__': unittest.main()
