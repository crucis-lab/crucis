"""MI03 one actual fresh evaluation, with complete existing local publication."""
from contextlib import ExitStack
from copy import deepcopy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from multi_input_case import material_spec
from continuous_release_case import Released
from crucis_causal.continuous import packages,records,recipes,material_admission as a
from crucis_causal.execution import api
from crucis_causal.execution.model import ExecutionError


class MaterialOnly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack=ExitStack();root=cls.stack.enter_context(TemporaryDirectory(prefix='mi03-public-fixture-'))
        cls.released=Released(root,record_codec=records.for_profile(recipes.DIVERSE),family=recipes.COLLIDER,count=1,total_slots=1)
        cls.spec=material_spec(cls.released)
    @classmethod
    def tearDownClass(cls):cls.stack.close()

    def test_actual_once_and_unchanged_tuple_surface(self):
        r=self.released;v=a.InstalledMaterialVerifier(r.f.read,r.commit,r.checker)
        with patch.object(packages,'assess_captured',wraps=packages.assess_captured) as calls:
            result=v.verify(self.spec)
            self.assertTrue(result.verified,result.facets)
            self.assertEqual(calls.call_count,1)
            old=packages.verify_emission(r.emissions[0],r.f.read(),commit=r.commit,accepted_checker=r.checker,
                scope='test_fixture',record_codec=r.records)
            self.assertEqual(old,(result.data_sha256,result.scope));self.assertEqual(calls.call_count,2)
        with self.assertRaises(AttributeError):result.scope='development_input'

    def test_wrong_occurrence_or_checker_is_not_evaluated(self):
        v=a.InstalledMaterialVerifier(self.released.f.read,self.released.commit,self.released.checker)
        for field in ('case_revision','checker'):
            bad=deepcopy(self.spec)
            if field=='case_revision':bad[field]['target']='00000000-0000-4000-8000-000000000000'
            else:bad['checker']['component']['target']='00000000-0000-4000-8000-000000000000'
            with patch.object(packages,'assess_captured',wraps=packages.assess_captured) as calls:
                with self.assertRaises(ExecutionError):v.verify(bad)
                self.assertEqual(calls.call_count,0)

    def test_unavailable_seed_retains_actual_other_facets(self):
        r=self.released;denied=r.seed['package_id']
        def read():
            old=r.f.read();views=tuple(v for v in old.views if v.package_id!=denied)
            return api.PinnedReadContext(views,api.supplied_read([v.package_id for v in views]),old.registry,old.limits)
        result=a.InstalledMaterialVerifier(read,r.commit,r.checker).verify(self.spec)
        self.assertFalse(result.verified)
        self.assertEqual(result.facets['tape_derivation']['state'],'unresolved')
        self.assertEqual(result.facets['cell_agreement']['state'],'verified')
        self.assertEqual(result.facets['serialization']['state'],'verified')


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
