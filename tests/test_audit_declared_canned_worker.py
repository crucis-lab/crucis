"""Pure input/delivery guards only; importing does not start a native workflow."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import unittest
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from crucis_causal.systems import copilot_canned_worker as worker


class CannedWorkerGuards(unittest.TestCase):
    def test_binary_profile_accepts_exact_columns_and_keeps_nominal_codes(self):
        case={'input_profile':'controlled-binary-five-variable/v1','rows':2,'columns':['V1','V2','V3','V4','V5']}
        raw=b'V1,V2,V3,V4,V5\n0,1,0,1,0\n1,0,1,0,1\n'
        worker.validate_controlled_input(raw,case)
        for changed in (raw.replace(b'V1,V2',b'V2,V1'),raw.replace(b'0,1',b'0.0,1'),raw.replace(b'0,1',b'2,1')):
            with self.assertRaises(worker.ProtocolHold): worker.validate_controlled_input(changed,case)

    def test_bound_and_unqualified_profiles_are_not_silently_repaired(self):
        raw=b'V1,V2,V3,V4,V5\n0,1,0,1,0\n'
        for case in ({'input_profile':'old','rows':1,'columns':['V1','V2','V3','V4','V5']},
            {'input_profile':'controlled-binary-five-variable/v1','rows':1001,'columns':['V1','V2','V3','V4','V5']}):
            with self.assertRaises(worker.ProtocolHold): worker.validate_controlled_input(raw,case)

    def test_paid_scope_rejects_before_importing_or_launching_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); plan=root/'plan.json'; plan.write_text('{"schema":"crucis.declared_canned_native/v1"}')
            scope=root/'scope.json'; scope.write_text(json.dumps({'mode':'paid','plan_sha256':worker.sha(plan.read_bytes())}))
            with patch.object(sys,'argv',['worker','--plan',str(plan),'--scope',str(scope)]), self.assertRaisesRegex(worker.ProtocolHold,'worker_scope_binding'):
                worker.main()

    def test_partial_or_changed_response_is_not_delivered(self):
        metadata={'delivery_disposition':'complete_safe_http_body_once','raw_available':True,'capture_complete':False,
            'http_status':200,'raw_bytes':2,'raw_sha256':worker.sha(b'ok')}
        with self.assertRaises(worker.ProtocolHold): worker.bridge_response(metadata,b'ok')
        metadata['capture_complete']=True
        self.assertEqual(worker.bridge_response(metadata,b'ok')[1],b'ok')
        with self.assertRaises(worker.ProtocolHold): worker.bridge_response(metadata,b'no')


if __name__=='__main__': unittest.main()
