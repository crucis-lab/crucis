"""ST09 actual captured evidence, scoped availability and exact ten-case roster."""
from dataclasses import replace
import unittest
from crucis_causal.connections.model import contract
from crucis_causal.execution import proof_records as core
from crucis_causal.execution.model import ExecutionError
from crucis_causal.q1_study import fixed_cases as f


class FixedCaseTests(unittest.TestCase):
    def test_ten_packages_keep_origins_and_restricted_gaps(self):
        from continuous_package_case import Fixture
        from continuous_release_case import raw_capture
        fixture=Fixture(total_slots=1)
        r=raw_capture(fixture,b'known fixture evidence, not a scientific Native response',contract('utf8'))
        pin=core.bound_blob(r,fixture.read())
        roles=tuple((k,{'state':'known','value':pin,'basis':[]}) for k in f.REQUIRED)
        packages=[f.Package(k,product,origin,roles,('no population-frequency claim',),fixture.frontier,fixture.audience) for k,(product,origin) in f.ROSTER.items()]
        result=f.inventory(packages,fixture.read());self.assertEqual(len(result),10)
        self.assertTrue(all(x['population_frequency']=='withheld' for x in result))
        changed=dict(roles);changed['reference']={'state':'restricted','reason':'private','basis':[]}
        held=f.inspect(replace(packages[0],roles=tuple(changed.items())),fixture.read())
        self.assertEqual(held['held'],('reference',))
        with self.assertRaises(ExecutionError):f.inventory(packages[:-1],fixture.read())
