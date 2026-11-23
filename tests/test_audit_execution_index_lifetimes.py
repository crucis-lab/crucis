"""Temporary validation indexes must not remain live during Native work."""
import gc
from pathlib import Path
import sys
import unittest
import weakref
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'tests/audit_fixtures/sc3_runtime'))
import dispatch_case as case
from test_audit_execution_journal import scratch
from crucis_causal.execution import drivers
from crucis_causal.execution.registry import supplied_callable


class IndexLifetimes(unittest.TestCase):
    def test_validated_indexes_are_released_before_independent_native_receiver(self):
        with scratch() as root,case.service(root/'provider') as (client,_):
            env=case.Environment(root/'coordinator',client)
            coordinator_refs=[];driver_refs=[];observed=[]
            actual=env.coordinator._actual
            exact=drivers._exact_request
            native=env.mechanics.invoke

            def observe_actual(*args,**kwargs):
                result=actual(*args,**kwargs)
                coordinator_refs.append(weakref.ref(result[1]))
                return result

            def observe_exact(*args,**kwargs):
                result=exact(*args,**kwargs)
                driver_refs.append(weakref.ref(result[1]))
                return result

            def receive(call):
                gc.collect()
                observed.append((bool(coordinator_refs),bool(driver_refs),
                    all(ref() is None for ref in coordinator_refs),
                    all(ref() is None for ref in driver_refs)))
                return native(call)

            env.driver.methods['s3.op.launch']=supplied_callable(receive)
            with patch.object(env.coordinator,'_actual',side_effect=observe_actual),patch.object(drivers,'_exact_request',side_effect=observe_exact):
                result=env.run(env.launch())
            self.assertEqual(result.state,'completed',result.issues)
            self.assertEqual(observed,[(True,True,True,True)])
            self.assertEqual(len(client.call('oracle')['jobs']),1)


if __name__=='__main__':unittest.main()
