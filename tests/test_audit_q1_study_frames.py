"""ST02 actual captured S1 and S2 frame joins plus recovery controls."""
from copy import deepcopy
from dataclasses import replace
import unittest
from q1_study_case import lane,head,pin,ref,known,unknown
from crucis_causal.execution.model import ExecutionError,canonical,digest
from crucis_causal.q1_study import records as w,frames,assignment


class FrameTests(unittest.TestCase):
    def test_history_cannot_erase_held_members_or_change_frame(self):
        s=lane();p=pin('StudyLaneSpec');p['content_digest']=digest(canonical(s))
        a={**head('RealizationAccount'),'purpose':s['purpose'],'lane':p,
           'assignment':s['assignment'],'members':[{'key':x['key'],'state':'planned','material':unknown(),
           'evidence':[],'reason':'not_started'} for x in s['slots']]}
        self.assertEqual(len(frames.supply(s,a)['members']),2)
        before=deepcopy(a);before['members'][0].update(state='held',evidence=[ref('s3.assessment')])
        pp=pin('RealizationAccount');pp['content_digest']=digest(canonical(before))
        after=deepcopy(a);after.update(id=head('RealizationAccount','later')['id'],predecessors=[pp],change_basis=[ref('s3.assessment')])
        with self.assertRaisesRegex(ExecutionError,'erased'):frames.transition(pp,before,after)
        after['members'][0]=deepcopy(before['members'][0]);self.assertEqual(frames.transition(pp,before,after),after)
        a['lane']['content_digest']=digest(b'wrong frame')
        with self.assertRaisesRegex(ExecutionError,'supply_membership'):frames.supply(s,a)

    def test_lost_assignment_reply_reconciles_original(self):
        class Owner:
            saved=None;entries=0
            def lookup(self,op):return self.saved
            def allocate(self,op,binding,slots,purpose):
                self.entries+=1;self.saved={'binding':binding,'slots':slots,'purpose':purpose};raise TimeoutError()
        owner=Owner();intent=assignment.request(lane(),'fixture-operation')
        with self.assertRaises(TimeoutError):assignment.assign(intent,owner)
        got=assignment.assign(intent,owner);self.assertEqual(got['slots'],('control','test'));self.assertEqual(owner.entries,1)
        s=lane();s['query']['content_digest']=digest(b'changed')
        with self.assertRaisesRegex(ExecutionError,'conflict'):assignment.assign(assignment.request(s,'fixture-operation'),owner)

    def test_actual_captured_frame_and_source_pin_join(self):
        from continuous_package_case import Fixture
        from continuous_release_case import raw_capture
        from crucis_causal.connections.model import contract
        from crucis_causal.execution import proof_records as core
        f=Fixture(total_slots=2);s=lane();s.update(frame=f.frame,audience=f.audience)
        s['source']=f.records.artifact(f.models['source'],'RealModel',f.read())['source']
        b=raw_capture(f,b'fixture source',contract('utf8'));q=raw_capture(f,b'fixture query',contract('utf8'))
        for row,subject in zip(s['slots'],f.slots):row.update(subject=subject,source=core.bound_blob(b,f.read()))
        s['query']=core.bound_blob(q,f.read())
        def capture(value):
            r=raw_capture(f,w.dumps('StudyLaneSpec',value),w.selected('StudyLaneSpec'))
            return core.bound_artifact(r,'StudyLaneSpec',f.read(),w.codec().formats)
        p=capture(s);self.assertEqual(frames.lane(p,w.resolver(f.read())),s)
        bad=deepcopy(s);bad['slots'][1]['subject']=ref('s2.case_slot','borrowed')
        with self.assertRaisesRegex(ExecutionError,'frame_membership'):frames.lane(capture(bad),w.resolver(f.read()))
        context=f.read();context=replace(context,limits=replace(context.limits,max_external_bytes='128'))
        with self.assertRaises(ExecutionError):frames.lane(p,w.resolver(context))
