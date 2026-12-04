"""File-only canned transport controls; no worker, provider or scientific run."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from crucis_causal.execution.canned_spool import CannedSpool, CannedSpoolError, _wire


class CannedSpoolTests(unittest.TestCase):
    def setup_spool(self,root,reply='CANNED',*,edit=None):
        requests=root/'requests'; requests.mkdir(); responses=root/'responses'; responses.mkdir()
        plan={'schema':'crucis.declared_canned_native/v1','model':'development-model-label',
            'limits':{'actual_sends':20,'body_bytes':1048576},'role_limits':{'domain_knowledge':1},
            'fixture':{'responses':{'domain_knowledge':reply},'usage':{'prompt_tokens':1,'completion_tokens':1,'total_tokens':2}}}
        body=_wire({'model':plan['model'],'messages':[{'role':'user','content':'Original prompt'}]})
        meta={'schema':'crucis-native-broker-request/v1','index':1,'scope_sha256':'scope','plan_sha256':'plan',
            'body_sha256':hashlib.sha256(body).hexdigest(),'body_bytes':len(body),'role':'domain_knowledge','role_key':None}
        if edit: edit(meta)
        raw=_wire(meta)
        (requests/'request-0001.body').write_bytes(body); (requests/'request-0001.json').write_bytes(raw)
        (requests/'request-0001.ready').write_bytes(_wire({'metadata_sha256':hashlib.sha256(raw).hexdigest(),'body_sha256':hashlib.sha256(body).hexdigest()}))
        spool=CannedSpool(requests,responses,plan,'plan','scope',10,lambda:True,lambda:1)
        return spool,body

    def test_exact_request_preserved_reply_committed_once_and_zero_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            spool,body=self.setup_spool(Path(tmp)); self.assertTrue(spool.available()); self.assertFalse(spool.available())
            self.assertEqual((spool.requests/'request-0001.body').read_bytes(),body)
            meta=json.loads((spool.responses/'response-0001.json').read_bytes())
            raw=(spool.responses/'response-0001.raw').read_bytes()
            self.assertEqual(meta['raw_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(json.loads(raw)['choices'][0]['message']['content'],'CANNED')
            self.assertEqual(spool.completed[0]['provider_requests'],0)

    def test_wrong_scope_body_identity_or_role_does_not_write_reply(self):
        for edit in (lambda x:x.update(scope_sha256='different'),lambda x:x.update(body_bytes=1),lambda x:x.update(role='undeclared')):
            with tempfile.TemporaryDirectory() as tmp:
                spool,_=self.setup_spool(Path(tmp),edit=edit)
                with self.assertRaises(CannedSpoolError): spool.available()
                self.assertEqual(list(spool.responses.iterdir()),[])

    def test_expired_or_revoked_owner_does_not_write_reply(self):
        for clock,guard in ((lambda:10,lambda:True),(lambda:1,lambda:False)):
            with tempfile.TemporaryDirectory() as tmp:
                spool,_=self.setup_spool(Path(tmp)); spool.clock,spool.guard=clock,guard
                with self.assertRaisesRegex(CannedSpoolError,'original_clock_or_owner_denied'): spool.available()
                self.assertEqual(list(spool.responses.iterdir()),[])

    def test_reply_bound_is_enforced_before_any_effect(self):
        with tempfile.TemporaryDirectory() as tmp:
            spool,_=self.setup_spool(Path(tmp),reply='x'*131072)
            with self.assertRaisesRegex(CannedSpoolError,'reply_cap'): spool.available()
            self.assertEqual(list(spool.responses.iterdir()),[])

    def test_lost_permission_before_marker_keeps_partial_and_never_retries(self):
        with tempfile.TemporaryDirectory() as tmp:
            spool,_=self.setup_spool(Path(tmp)); calls=[]
            def guard(): calls.append(True); return len(calls)<3
            spool.guard=guard
            with self.assertRaisesRegex(CannedSpoolError,'original_clock_or_owner_denied'): spool.available()
            self.assertTrue((spool.responses/'response-0001.raw').exists())
            self.assertFalse((spool.responses/'response-0001.ready').exists())
            spool.guard=lambda:True
            with self.assertRaisesRegex(CannedSpoolError,'prior_partial_response_no_retry'): spool.available()
            self.assertEqual(spool.completed,[])


if __name__=='__main__': unittest.main()
