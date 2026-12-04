"""Pure worker guards/loaders only; upstream Main/SDK/algorithms never execute."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from fractions import Fraction
import unittest

from test_audit_multi_input_wire import csv
from crucis_causal._support import continuous_wire
from crucis_causal.systems import copilot_canned_worker as worker


class WorkerBoundary(unittest.TestCase):
    def test_v4_requires_explicit_pinned_neutral_helper(self):
        case={'input_profile':continuous_wire.PROFILE,'rows':1000,'columns':list(continuous_wire.COLUMNS)}
        raw=csv(Fraction(9,2)+Fraction(1,2**41))
        with self.assertRaises(worker.ProtocolHold):worker.validate_controlled_input(raw,case)
        with TemporaryDirectory() as root:
            path=Path(root)/'continuous_wire.py';path.write_bytes(Path(continuous_wire.__file__).read_bytes())
            plan={'mechanical_helpers':{'continuous_wire.py':sha256(path.read_bytes()).hexdigest()}}
            guard=worker.load_continuous_v4_guard(plan,root)
            worker.validate_controlled_input(raw,case,wire_guard=guard)
            path.write_bytes(path.read_bytes()+b'\n# altered\n')
            with self.assertRaises(worker.ProtocolHold):worker.load_continuous_v4_guard(plan,root)

    def test_old_profile_keeps_its_own_bounds(self):
        case={'input_profile':'controlled-continuous-five-variable/v3','rows':1000,'columns':list(continuous_wire.COLUMNS)}
        worker.validate_controlled_input(csv(Fraction(1,2**41)),case)
        with self.assertRaises(worker.ProtocolHold):worker.validate_controlled_input(csv(Fraction(11,2)+Fraction(1,2**41)),case)


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
