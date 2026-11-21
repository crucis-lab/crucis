"""ST00 closed decoding and purpose/coverage boundaries."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from q1_study_case import lane, material
from crucis_causal.execution.model import ExecutionError
from crucis_causal.q1_study import records as w


class StudyContracts(unittest.TestCase):
    def test_fixture_roundtrip_confers_no_dispatch(self):
        x=lane(); self.assertEqual(w.loads('StudyLaneSpec',w.dumps('StudyLaneSpec',x)),x)
        self.assertEqual(x['dispatch_authority'],'not_conferred')

    def test_unknown_fields_versions_roles_and_duplicate_keys_fail(self):
        for change in (lambda x:x.update(extra=True), lambda x:x['contract'].update(version='2'),
                       lambda x:x['frame'].update(target_type='s1.output'),
                       lambda x:x['products'].append('unregistered')):
            x=lane(); change(x)
            with self.assertRaises(ExecutionError):w.validate('StudyLaneSpec',x)
        with self.assertRaises(ExecutionError):w.loads('StudyLaneSpec',b'{"id":1,"id":2}')

    def test_short_fixture_cannot_become_main(self):
        x=lane();x['purpose']='main_study'
        with self.assertRaisesRegex(ExecutionError,'frame_size'):w.validate('StudyLaneSpec',x)

    def test_duplicate_and_cross_unit_control_and_cycle_fail(self):
        for change in (lambda x:x['slots'].__setitem__(1,deepcopy(x['slots'][0])),
                       lambda x:x['slots'][1].update(unit='other'),
                       lambda x:x['slots'][0].update(control=deepcopy(x['slots'][1]['control']))):
            x=lane();change(x)
            with self.assertRaises(ExecutionError):w.validate('StudyLaneSpec',x)

    def test_material_columns_and_limits_are_closed(self):
        x=material();self.assertEqual(w.loads('MaterialSpec',w.dumps('MaterialSpec',x)),x)
        for change in (lambda x:x['columns'].append('X01'),lambda x:x.update(rows='2001')):
            x=material();change(x)
            with self.assertRaises(ExecutionError):w.validate('MaterialSpec',x)

    def test_exported_schema_matches_installed_declarations(self):
        path=Path(w.__file__).with_name('wire.schema.json')
        self.assertEqual(json.loads(path.read_text()),w.schema())
