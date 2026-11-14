"""RC1 closed format, semantic-boundary and legacy-default controls."""
import copy
from fractions import Fraction as F
import unittest

from crucis_causal.continuous import records
from crucis_causal.execution import stage_records as categorical
from crucis_causal.execution.model import ExecutionError,canonical
from continuous_case import documents,premise,number


class ContinuousRecords(unittest.TestCase):
    def test_all_fifteen_forms_roundtrip_without_qualification(self):
        values=documents()
        self.assertEqual(len(values),15)
        for shape,value in values.items():
            with self.subTest(shape=shape):self.assertEqual(records.loads(shape,canonical(value)),value)
        self.assertEqual(values['ValidationReceipt']['binding']['verdict'],'unresolved')

    def test_unknown_versions_fields_and_noncanonical_quantities_reject(self):
        for shape,value in documents().items():
            for mode in ('extra','version'):
                bad=copy.deepcopy(value)
                if mode=='extra':bad['desired_answer']='yes'
                else:bad['contract']['version']='999.0.0'
                with self.subTest(shape=shape,mode=mode),self.assertRaises(ExecutionError):records.validate(shape,bad)
        bad=documents()['CellTable'];bad['rows'][0][1]='-0'
        with self.assertRaises(ExecutionError):records.validate('CellTable',bad)
        bad['rows'][0][1]=str(2**42+1)
        with self.assertRaises(ExecutionError):records.validate('CellTable',bad)

    def test_new_real_analytic_record_does_not_change_categorical_default(self):
        r=premise(True)
        self.assertEqual(records.validate('AnalyticRecord',r),r)
        with self.assertRaises(ExecutionError):categorical.validate('AnalyticRecord',r)
        with self.assertRaises(ExecutionError):
            records.validate('AnalyticRecord',{**r,'contract':categorical.selected('AnalyticRecord')})

    def test_plan_schedule_roundtrip_and_explicit_registry_selection(self):
        from declared_stage_case import build,bind_stage
        from crucis_causal.execution.registry import PayloadRegistry
        case=bind_stage(build())
        domain={'variables':case.domain['variables'],'variable_map':case.domain['variable_map'],
            'coordinates':premise()['coordinate_basis']}
        values={'Plan':case.plan,'LaunchSchedule':case.schedule,'AnalyticRecord':premise()}
        registry=PayloadRegistry();categorical.install(registry)
        for shape in ('Plan','LaunchSchedule'):
            original=values[shape]
            self.assertEqual(categorical.validate(shape,original),original)
            values[shape]={**original,'contract':records.selected(shape),'domain':domain}
            self.assertEqual(records.loads(shape,canonical(values[shape])),values[shape])
            with self.assertRaises(ExecutionError):categorical.validate(shape,values[shape])
        for shape,value in values.items():
            with self.assertRaises(ExecutionError):registry.decode(records.selected(shape),value)
        records.install(registry)
        for shape,value in values.items():
            self.assertEqual(registry.decode(records.selected(shape),value),value)
            wrong={**records.selected(shape),'version':'999'}
            with self.assertRaises(ExecutionError):registry.decode(wrong,value)
        self.assertEqual(registry.decode(categorical.selected('Plan'),case.plan),case.plan)
        partial=PayloadRegistry()
        partial.register(records.selected('LaunchSchedule'),lambda v:v)
        with self.assertRaises(ExecutionError):records.install(partial)
        self.assertFalse(partial.supports(records.selected('Plan')))

    def test_exact_event_clamp_and_probability_boundaries(self):
        edits=[lambda r:r['outcome_event'].update(variable='V5'),
            lambda r:r.update(cause_values=[number(0),number(0)]),
            lambda r:r.update(contrast=number('1/3')),
            lambda r:r['event_probabilities'].__setitem__(0,number('5/4')),
            lambda r:r['intervention']['clamps'].append(copy.deepcopy(r['intervention']['clamps'][0]))]
        for edit in edits:
            r=premise(True);edit(r)
            with self.assertRaises(ExecutionError):records.validate('AnalyticRecord',r)

    def test_numeric_policy_and_known_facet_require_evidence(self):
        r=documents()['ObservationPolicy'];r['quantizer']['quantum']=number(F(1,2**39))
        with self.assertRaises(ExecutionError):records.validate('ObservationPolicy',r)
        r=documents()['ValidationReceipt'];r['cell_agreement']['verdict']='verified'
        with self.assertRaises(ExecutionError):records.validate('ValidationReceipt',r)

    def test_duplicate_roles_supply_slots_and_precision_progress_reject(self):
        r=documents()['RealModel'];r['roles'][1]['role']='X'
        with self.assertRaises(ExecutionError):records.validate('RealModel',r)
        r=documents()['InputSupplyAccount'];r['rows'].append(copy.deepcopy(r['rows'][0]))
        with self.assertRaises(ExecutionError):records.validate('InputSupplyAccount',r)
        r=documents()['GenerationObservation'];r['result']['completed_rows']='416'
        with self.assertRaises(ExecutionError):records.validate('GenerationObservation',r)

    def test_strict_bytes_depth_duplicate_keys_and_null_are_not_missingness(self):
        raw=canonical(documents()['RealModel'])
        for bad in (raw.decode().encode('utf-16'),b'\xef\xbb\xbf'+raw,
                raw[:-1]+b',"family_version":"1"}',raw.replace(b'"1"',b'null',1),
                b'['*100+raw+b']'*100,b'a'*16777217):
            with self.assertRaises(ExecutionError):records.loads('RealModel',bad)


if __name__=='__main__':unittest.main()
