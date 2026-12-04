"""ST03 declared numerical realization, observer and adverse controls."""
from dataclasses import replace
import importlib.util
import random
from pathlib import Path
import unittest
import numpy as np
from crucis_causal.execution.model import ExecutionError
from crucis_causal.q1_study.sources import fixture,avici_fixture,Generation,make_realizer
from crucis_causal.q1_study.realization import replay


class SourceTests(unittest.TestCase):
    def test_installed_realizer_is_pure_until_owned_method_entry(self):
        from dataclasses import asdict
        from crucis_causal.execution.inputs import RealizationInput,SourceValue,RealizationProduct
        from crucis_causal.execution.registry import supplied_callable,callable_value
        from crucis_causal.execution.model import canonical,contract,not_applicable
        from test_audit_execution_wire import implementation
        g=Generation('chain',8,5,'controlled_fixture');calls=[];values=[]
        def seed_access(inputs):calls.append('seed');return 12345
        def writer(value):
            values.append(value);return RealizationProduct((),(),(),(),not_applicable(),(),contract('fixture_reference'))
        op=contract('crucis.fixture_source')
        r=make_realizer(g,procedure=op,operation=op,implementation=implementation(b'fixture-realizer'),
            seed_access=supplied_callable(seed_access),product_writer=supplied_callable(writer))
        self.assertFalse(calls)
        inputs=RealizationInput({'payload':{'operation':op}},(SourceValue({},'s1.artifact_snapshot',canonical(asdict(g)),{}),),(),(type('R',(),{'reference':{}})(),),None,not_applicable())
        self.assertTrue(callable_value(r.validate)(inputs));self.assertFalse(calls)
        callable_value(r.method)(inputs);self.assertEqual(calls,['seed']);replay(values[0])
        with self.assertRaises(ExecutionError):Generation('avici_rff',2000,20,'main_study',topology='sf')
        with self.assertRaises(ExecutionError):Generation('chain',1000,5,'controlled_fixture')
    def test_equations_replay_and_changed_values_hold(self):
        profiles={'chain':['control','weak','high_noise','dense','heavy_tail','heteroskedastic'],
                  'latent':['control'],'selection':['control'],'time':['control','dynamic'],
                  'feedback':['control','cyclic']}
        for p,variants in profiles.items():
            for v in variants:
                with self.subTest(profile=p,variant=v):
                    r=fixture(p,variant=v);self.assertFalse(replay(r)['ideal_distribution_proved'])
                    bad=r.values.copy();bad[0,0]=np.nextafter(bad[0,0],np.inf)
                    with self.assertRaisesRegex(ExecutionError,'values_changed'):replay(replace(r,values=bad))
        r=fixture('feedback',variant='cyclic');a,b,c=r.values.T
        np.testing.assert_allclose(a-.4*b,r.noise[:,0],atol=1e-15,rtol=0)
        np.testing.assert_allclose(b-.4*a,r.noise[:,1],atol=1e-15,rtol=0)
        self.assertTrue(np.array_equal(c,a+r.noise[:,2]))

    def test_graph_and_fixture_boundary(self):
        r=fixture('chain');g=r.graph.astype(float);g[0,2]=.5
        with self.assertRaises(ExecutionError):replace(r,graph=g)
        for n in (0,25,1000):
            with self.assertRaises(ExecutionError):fixture('chain',rows=n)
        g=r.graph.copy();g[0,2]=1
        with self.assertRaisesRegex(ExecutionError,'graph_changed'):replay(replace(r,graph=g))
        with self.assertRaisesRegex(ExecutionError,'coordinates_changed'):replay(replace(r,columns=tuple(reversed(r.columns))))
        from crucis_causal.q1_study._source_worker import simulate
        with self.assertRaises(ValueError):simulate({'seed':1,'rows':2,'variables':5,'mechanism':'unknown','topology':'sf','observe':True})

    @unittest.skipUnless(importlib.util.find_spec('igraph'), 'optional isolated AVICI simulator dependencies unavailable')
    def test_avici_observer_equivalence_and_no_global_rng_effect(self):
        py_state=random.getstate();np_state=np.random.get_state()
        deps=Path(np.__file__).resolve().parent.parent
        for mechanism in ('linear','rff'):
            for topology in ('sf','sft'):
                observed=avici_fixture(mechanism=mechanism,topology=topology,rows=8,dependency_root=deps)
                plain=avici_fixture(mechanism=mechanism,topology=topology,rows=8,observe=False,dependency_root=deps)
                self.assertTrue(np.array_equal(observed.values,plain.values))
                self.assertTrue(np.array_equal(observed.graph,plain.graph))
                self.assertEqual(observed.parameters['rng_after'],plain.parameters['rng_after'])
                replay(observed)
                from crucis_causal.q1_study.oracles import functional_parent_support
                witness=functional_parent_support(observed.graph.tolist(),observed.parameters['nodes'],mechanism)
                self.assertFalse(witness['inactive_declared_edges'])
        from crucis_causal.q1_study.projections import source_view
        from crucis_causal.q1_study.material import decode_binary
        sentinel=avici_fixture(variables=50,rows=24,dependency_root=deps)
        replay(sentinel);view=source_view(sentinel)
        self.assertFalse(functional_parent_support(sentinel.graph.tolist(),sentinel.parameters['nodes'],'rff')['inactive_declared_edges'])
        self.assertEqual(decode_binary(view.binary()).values.shape,(24,50))
        with self.assertRaisesRegex(ExecutionError,'variable_limit'):view.csv()
        self.assertEqual(random.getstate(),py_state)
        self.assertEqual(np.random.get_state()[0],np_state[0])
        np.testing.assert_array_equal(np.random.get_state()[1],np_state[1])
