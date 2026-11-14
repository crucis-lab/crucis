"""RC2 facet, restricted-replay and restart gates; public fixtures only."""
from copy import deepcopy
import unittest

from continuous_case import documents,art,uid
from continuous_numeric_case import fixture,counts
from crucis_causal.continuous import bit_source,numeric,validation,recovery
from crucis_causal.execution.model import canonical,ExecutionError


def material():
    docs=documents();pin,t,c=fixture(0)
    h=docs['CellTable'];h['rows']=[list(row) for row in c.rows]
    raw=canonical(h);cert=docs['ProducerCertificate']
    def bind(name,data,ref):return {'artifact':ref,**numeric.pin(data)}
    cert['data']=bind('data',c.csv,art('data'))
    cert['tape']=bind('tape',t,art('tape'))
    cert['cell_table']=bind('cells',raw,art('cells'))
    cert['producer_run']=h['producer_run']
    docs['SeedBinding']['material']=bind('seed',bytes(32),art('public-test-seed'))
    _,implementation,environment=bit_source.evidence()
    refs={'certificate':art('certificate'),'cell_table':art('cells'),'generation_spec':art('spec'),
        'intent':art('intent'),'seed_binding':art('seed'),'source_model':art('model'),
        'observation_policy':art('observation')}
    kwargs=dict(references=refs,data=c.csv,tape=t,cell_bytes=raw,seed=bytes(32),pcg_pin=pin,
        implementation_bytes=implementation,environment_bytes=environment)
    args=[cert,h,docs['GenerationSpec'],docs['RealizationIntent'],docs['SeedBinding'],docs['RealModel'],docs['ObservationPolicy']]
    return args,kwargs


class ContinuousValidation(unittest.TestCase):
    def test_five_facets_and_restricted_replay_remain_distinct(self):
        args,kw=material()
        result=validation.assess(*args,**kw)
        self.assertTrue(result.all_verified,result)
        result=validation.assess(*args,**{**kw,'seed':None})
        self.assertEqual(dict(result.facets)['tape_derivation'],'unresolved')
        self.assertEqual(dict(result.facets)['cell_agreement'],'verified')
        self.assertFalse(result.all_verified)
        from dataclasses import replace
        from unittest.mock import patch
        with patch.object(bit_source,'actual_pin',return_value=replace(kw['pcg_pin'],environment_sha256='f'*64)):
            changed=validation.assess(*args,**kw)
        self.assertEqual(dict(changed.facets)['tape_derivation'],'unresolved')
        self.assertEqual(dict(changed.facets)['cell_agreement'],'verified')

    def test_changed_role_source_environment_and_certificate_reference_hold(self):
        for fault in ('model','environment','certificate','run','bit','seed_size'):
            args,kw=material()
            if fault=='model':args[5]['family']='uniform_chain_5.triangle'
            elif fault=='environment':kw['environment_bytes']+=b'changed'
            elif fault=='certificate':args[0]['generation_spec']=art('different')
            elif fault=='run':args[1]['producer_run']=uid('other-run')
            elif fault=='bit':kw['tape']=kw['tape'][:-1]+bytes([kw['tape'][-1]^1])
            else:
                kw['seed']=bytes(31)
                args[4]['material'].update(numeric.pin(kw['seed']))
            with self.subTest(fault=fault):self.assertFalse(validation.assess(*args,**kw).all_verified)

    def test_restart_keeps_intent_continuation_and_consumed_work(self):
        intent=documents()['RealizationIntent'];s=recovery.begin(intent,uid('run-1'))
        s=recovery.charge(s,100000,physical_limit=500000)
        r=recovery.restart(s,intent,uid('run-2'),continuation=s.run_id)
        self.assertEqual((r.logical_used,r.physical_used),(100000,100000))
        r=recovery.charge(r,100000,physical_limit=500000)
        with self.assertRaises(ExecutionError):recovery.charge(r,100000,physical_limit=500000)
        for change in ('seed','run','link','checkpoint'):
            i=deepcopy(intent);run=uid('run-3');link=r.run_id;checkpoint=None
            if change=='seed':i['seed_binding']=art('new-seed')
            elif change=='run':run=r.run_id
            elif change=='link':link='wrong'
            else:checkpoint={'row':'417'}
            with self.assertRaises(ExecutionError):recovery.restart(r,i,run,continuation=link,checkpoint=checkpoint)
        self.assertEqual(recovery.reconcile(b'exact',b'exact'),b'exact')
        with self.assertRaises(ExecutionError):recovery.reconcile(b'exact',b'changed')


if __name__=='__main__':unittest.main()
