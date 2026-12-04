"""Actual no-addition continuation across an owned child-process pipe."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
import declared_stage_case as case
from test_audit_execution_wire import implementation
from crucis_causal.execution.model import canonical,identity,reference
from crucis_causal.execution.owned_stage_pipe import OwnedStagePipe,PipeError

WORKER=ROOT/'tests/audit_fixtures/declared_stage/no_document_worker.py'


@contextmanager
def process(root,x):
    env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','TEMP','TMP','PATH') if k in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
    child=subprocess.Popen([sys.executable,'-B',str(WORKER)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,env=env,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    pipe=OwnedStagePipe(child,implementation(WORKER.read_bytes()),timeout=5)
    try:
        child.stdin.write(canonical({'before':x.before,'bounds':x.schedule['bounds'],
            'ledger':str(root/'receiver.sqlite'),'oracle':str(root/'oracle.jsonl')})+b'\n'); child.stdin.flush()
        pipe.ready(); yield pipe,child
    finally:
        if child.poll() is None:
            child.terminate()
            try:child.wait(timeout=5)
            except subprocess.TimeoutExpired:child.kill();child.wait(timeout=5)
        pipe.release_after_exit()


class NoDocumentPipeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.x=case.bind_stage(case.build())

    def test_no_document_advancement_and_exact_replay_cross_actual_pipe_once(self):
        with tempfile.TemporaryDirectory(prefix='crucis-no-document-') as root:
            root=Path(root)
            with process(root,self.x) as (pipe,child):
                command=self.x.plan['native']['launch_intent']
                first=pipe.advance(command,self.x.stage)
                self.assertIsNone(first['delivery_command']); self.assertEqual(first['document_disposition'],'none_by_condition')
                self.assertEqual(first['advancement'],'callback_returned'); self.assertEqual(first['native_completion'],'not_established')
                self.assertEqual(pipe.advance(command,self.x.stage),first)
                events=[json.loads(line) for line in (root/'oracle.jsonl').read_bytes().splitlines()]
                self.assertEqual(events,[{'event':'advance'}]); self.assertIsNone(child.poll())
                pipe.close_observation(); self.assertIsNone(child.poll())

    def test_no_document_receiver_rejects_insert_without_effect(self):
        with tempfile.TemporaryDirectory(prefix='crucis-no-document-') as root:
            root=Path(root)
            with process(root,self.x) as (pipe,child):
                with self.assertRaises(PipeError):
                    pipe.insert(reference(identity(),'effect_command',identity()),self.x.stage,self.x.before,'Unapproved addition')
                self.assertFalse((root/'oracle.jsonl').exists()); self.assertIsNone(child.poll())

    def test_wrong_stage_rejects_continuation_without_effect(self):
        with tempfile.TemporaryDirectory(prefix='crucis-no-document-') as root:
            root=Path(root)
            with process(root,self.x) as (pipe,child):
                with self.assertRaises(PipeError): pipe.advance(self.x.plan['native']['launch_intent'],{'stage_occurrence':identity()})
                self.assertFalse((root/'oracle.jsonl').exists()); self.assertIsNone(child.poll())


if __name__=='__main__': unittest.main()
