"""Own the exact child used by physical receiver controls; never import research code."""
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess
import sys

from test_audit_execution_wire import implementation
from crucis_causal.execution.model import canonical
from crucis_causal.execution.owned_stage_pipe import OwnedStagePipe

WORKER = Path(__file__).resolve().parent / 'audit_fixtures/declared_stage/receiver_worker.py'


@contextmanager
def process(root, before, bounds, *, gate='none', create=True, memory_available=True):
    pin = implementation(WORKER.read_bytes())
    environment = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'PATH') if k in os.environ}
    environment.update(PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1')
    child = subprocess.Popen([sys.executable, '-B', str(WORKER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, env=environment,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    pipe = OwnedStagePipe(child, pin, timeout=5)
    try:
        child.stdin.write(canonical({'before': before, 'bounds': bounds, 'ledger': str(root / 'receiver.sqlite'),
            'oracle': str(root / 'oracle.jsonl'), 'create': create, 'gate': gate, 'memory_available': memory_available}) + b'\n')
        child.stdin.flush()
        pipe.ready()
        yield pipe, child
    finally:
        if child.poll() is None:
            child.terminate()
            try: child.wait(timeout=5)
            except subprocess.TimeoutExpired: child.kill(); child.wait(timeout=5)
        pipe.release_after_exit()
