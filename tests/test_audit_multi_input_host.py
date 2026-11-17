"""Host preparation is pure and cannot turn a record into execution authority."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from multi_input_window_case import window
from crucis_causal.q1_pilot import multi_input_host as host
from crucis_causal.execution.model import ExecutionError


class Hosts(unittest.TestCase):
    def test_exact_preparation_and_fake_readiness_refused(self):
        w=window();prepared=host.prepare(w.manifest_pin,w.x.f.read())
        self.assertEqual((len(prepared.rows),prepared.scope),(8,'test_fixture'))
        with self.assertRaises(ExecutionError):host.HostBinding(prepared,{'ready':True},None)
        self.assertEqual(prepared.manifest_bytes,__import__('crucis_causal.execution.model',fromlist=['canonical']).canonical(w.manifest))


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
