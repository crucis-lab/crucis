"""Distinct actual publications must not borrow one another's commit evidence.

Public fixed tapes only. These tests qualify the cold source bridge, not native
dispatch, scientific sampling or the complete live six-input population.
"""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing
import hashlib
import json
import os
import tempfile
import time
import unittest

from multi_input_release_case import MixedReleased,raw_capture,assessment,frontier,old,publication_case
from continuous_release_case import dependencies
from multi_input_case import sample,capture,pin as syntactic_pin,material_spec,verification_source
from crucis_causal.continuous import recipes,records,packages,numeric,multi_input_records as wire,proof_verifier
from crucis_causal.execution import api,stage_records as base,proof_records as core,proof_process
from crucis_causal.execution.proof_control import ProofSetControl
from crucis_causal.execution.proof_phase import PhaseCoordinator,CapturedResult,PhaseHold
from crucis_causal.execution.model import Builder,identity,qualified,reference,canonical,contract,digest,walk,ExecutionError
from crucis_causal.q1_pilot import multi_input_manifest


class DistinctPublications(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=TemporaryDirectory(prefix='mi-distinct-pubs-')
        cls.r=r=MixedReleased(Path(cls.temp.name)/'publication',record_codec=records.for_profile(recipes.DIVERSE),count=3)
        cls.f=f=r.f;cls.contexts={};cls.specs={};cls.headers={};cls.checks=[];cls.environments=[]
        for j in range(3):
            b=Builder('One original material publication for controlled input '+str(j))
            # Close scientific roles and direct references without importing
            # unrelated later journal history into the material package.
            members=[r.certificates[j],r.validations[j],r.cases[j],r.datas[j]]
            root=f.projection(b,members)
            needed=packages.material_role_packages(members,f.read(),record_codec=r.records)
            needed.update(v.package_id for v in dependencies(f,b._records))
            material=f.add(old.frame3(b,root,tuple(f.views[pid] for pid in sorted(needed))))
            # Actual inputs are separately admitted. Give each publication an
            # original account/store, rather than accumulating unrelated prior
            # publications in one synthetic fixture journal.
            env=publication_case.Environment(Path(cls.temp.name)/('input-'+str(j)))
            cls.environments.append(env)
            env.include(*base.resolver_for(f.read()).closure(material.package_id))
            frozen=env.freeze(material,f.audience)
            if frozen.state!='completed':raise AssertionError(frozen.issues)
            request=env.publish_request(frozen.value);plan=env.plan(request)
            if plan.state!='completed':raise AssertionError(plan.issues)
            admitted=env.admit(plan.value)
            if admitted.state!='completed':raise AssertionError(admitted.issues)
            issued=env.issue(admitted.value)
            if issued.state!='completed':raise AssertionError(issued.issues)
            key=next(p['value']['value'] for p in request.parameters if p['key']=='publication_id')
            found=env.run(env.lookup_request(plan.value.command,frozen.value,key))
            if found.state!='completed':raise AssertionError(found.issues)
            for view in env.context.read.views:f.add(view)
            receipts=[qualified(reference(rec['id'],'s3.publication_receipt'),v.package_id)
                for v in found.records.dependencies for rec in v.records
                if rec['record_type']=='s3.publication_receipt' and rec['payload']['subject_package']==material.package_id
                and any(root['id'] in {q['target'] for q in v.package['roots']}
                    and root['record_type']=='s3.projection_view'
                    and root['payload']['projection_contract']==contract('s3.publication_commit_receipt') for root in v.records)]
            receipts=list({canonical(ref):ref for ref in receipts}.values())
            if len(receipts)!=1:raise AssertionError('one original matching publication receipt')
            receipt=receipts[0];f.frontier=frontier(f,[receipt,r.certificates[j],r.validations[j],r.cases[j]])
            check=assessment(f,packages.PUBLICATION_CHECK,[r.certificates[j],r.validations[j],r.cases[j],receipt])
            emission=r.records.artifact(r.emissions[j],'InputEmission',f.read())
            emission.update(id=identity(),material_package={'package_id':material.package_id,'format':material.format,
                **numeric.pin(material.source_bytes)},publication_receipt=receipt,publication_checks=[check],frontier=f.frontier)
            emitted=f.capture('InputEmission',emission)
            s=material_spec(r,j);s['emission']=core.bound_artifact(emitted,'InputEmission',f.read(),wire.codec().formats)
            s['frontier']=f.frontier;sp=capture(f,'MaterialSpec',s);check_key=identity()
            cls.specs[check_key]=s;cls.contexts[check_key]=(found,env.store.artifacts.read(material.digest))
            cls.checks.append({'input_key':s['input_key'],'material_spec':sp,
                'release_proof':sample('ProofSetSpec')['selected'][0]['release_proof'],'check_key':check_key})
            h=sample('MaterialAssessment',check_key);cls.headers[check_key]={k:h[k] for k in ('id','contract','source','predecessors','change_basis','conflicts_with')}
            cls.headers[check_key]['source']=verification_source(f,s)
        assert len({r[0].value.token.command['target'] for r in cls.contexts.values()})==3

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def intent(self,checks,operation=None,control=None):
        f=self.f;i=sample('VerificationIntent',identity());i.update(operation_id=operation or identity(),source=self.specs[self.checks[0]['check_key']]['source'])
        command,pid=packages.record(self.r.lookup_issue.value.token.command,f.read())
        owner=qualified(command['producer'],pid)
        # Manifest/release-proof references are syntactic here. This test
        # exercises the source carrier and phase; it cannot issue readiness.
        i['purpose']={'kind':'window_cold_phase','manifest':syntactic_pin('WindowManifest'),
            'proof_set':syntactic_pin('ProofSetSpec'),'window_id':identity(),'control_store_id':identity(),
            'owner':owner,'owner_epoch':'0','checks':checks}
        if control is not None:
            snapshot=PhaseCoordinator(control).lookup(operation)
            with closing(control._db()) as db:m=control._meta(db)
            i['purpose'].update(control_store_id=m['proof_store_id'],owner_epoch=str(m['epoch']))
            i['anchor'].update(domain='perf_counter',epoch=m['proof_store_id'],tick_ns=str(snapshot['anchor']))
            i['outer_window']['anchor'].update(domain='perf_counter',epoch=m['proof_store_id'],tick_ns=str(m['start']))
        return capture(f,'VerificationIntent',i)

    def export(self,intent,contexts=None,**extra):
        read=self.f.read();resolver=base.resolver_for(read);pins=wire.resolver(read);needed=set()
        # Consumer read scope contains complete necessary closures, not every
        # unrelated view accumulated by this multi-publication test account.
        for check in self.checks:pins.closure(check['material_spec'],'MaterialSpec')
        pins.artifact(intent,'VerificationIntent')
        needed.update(pins.packages)
        for spec in self.specs.values():
            e=self.r.records.loads('InputEmission',pins.artifact(spec['emission'],'InputEmission'))
            needed.update(packages.material_role_packages([e['certificate'],e['validation'],e['case_revision'],e['data']['artifact']],
                read,record_codec=self.r.records))
            # Foreign opaque payloads do not declare these later semantic
            # assessments as S1 package dependencies. They remain required.
            refs=[*spec['verification_policy']['qualification'],*spec['checker']['qualification'],
                spec['frontier'],spec['audience'],*e['publication_checks'],e['frontier'],e['audience']]
            for ref in refs:needed.update(v.package_id for v in resolver.closure(ref['package_id']))
        for issue,_ in (contexts.values() if contexts is not None else [self.contexts[self.checks[0]['check_key']]]):
            for v in issue.records.dependencies:needed.update(x.package_id for x in resolver.closure(v.package_id))
            for ref in (issue.value.token.command,issue.value.result.binding,*issue.value.result.receipts['members']):
                needed.update(v.package_id for v in resolver.closure(ref['package_id']))
        for h in self.headers.values():
            for _,item,_ in walk(h['source']):
                if isinstance(item,dict) and item.get('binding')=='external':
                    needed.update(v.package_id for v in resolver.closure(item['package_id']))
        views=tuple(v for v in read.views if v.package_id in needed)
        read=api.PinnedReadContext(views,api.supplied_read([v.package_id for v in views]),read.registry,read.limits)
        self.source_scope={'views':len(views),'snapshot_bytes':sum(len(v.source_bytes) for v in views)}
        return proof_verifier.export_sources(read,specs=self.specs,headers=self.headers,
            intent_pin=intent,procedure=next(iter(self.specs.values()))['verification_policy']['implementation'],
            frontier=self.f.frontier,audience=self.f.audience,publication_contexts=contexts,**extra)

    def test_actual_three_publication_owned_phase_and_recorded_recovery(self):
        f=self.f;operation=identity()
        with TemporaryDirectory(prefix='mi-distinct-phase-') as temp:
            c=ProofSetControl.create(Path(temp)/'control.sqlite','a'*64,['slot'],multi_input_manifest.limits('controlled_fixture',3),
                selection=[{'input_key':r['input_key']} for r in self.checks],scope='test_fixture',clock=time.perf_counter_ns,
                live_gate=lambda:True,owner=canonical(self.checks[0]['material_spec']['artifact']).decode(),clock_identity='perf_counter')
            coordinator=PhaseCoordinator(c);intent=[]
            def prepare():
                intent.append(self.intent(self.checks,operation,c))
                return self.export(intent[0],self.contexts)
            def validate(raw,check):
                p=wire.loads('MaterialAssessment',raw)
                self.assertEqual(p['check_key'],check['check_key']);self.assertEqual(p['material_spec'],check['material_spec'])
                self.assertTrue(core.all_verified(p['facets']),p['facets'])
                return p
            def seal(p):
                pin=capture(f,'MaterialAssessment',p)
                return CapturedResult(pin,f.views[pin['artifact']['package_id']].source_bytes)
            program=proof_process.install_program(Path(proof_verifier.__file__),scope='test_fixture')
            try:
                phase=coordinator.run(operation,self.checks,program=program,root=Path(temp)/'retained',
                    prepare_sources=prepare,capture_result=seal,validate_result=validate)
            except PhaseHold as exc:
                import json
                self.fail(json.dumps({'source_scope':getattr(self,'source_scope',None),
                    'receipt':exc.receipt,'original_phase':coordinator.lookup(operation)}))
            self.assertEqual(len(phase.body['results']),3)
            # Restore qualifies the retained sources/results; no worker or verifier.
            def qualify_capture(binding):
                self.assertEqual(binding['operation_id'],operation)
                self.assertEqual(binding['source_digest'],phase.body['source_digest'])
                self.assertEqual(binding['receipt_digest'],phase.body['receipt_digest'])
                self.assertEqual(binding['results'],[r['result'] for r in phase.body['results']])
                return digest(canonical(binding))
            def read_result(pin,raw):
                self.assertEqual(raw,f.views[pin['artifact']['package_id']].source_bytes)
                return wire.resolver(f.read()).artifact(pin,'MaterialAssessment')
            from continuous_numeric_case import counts
            before=dict(counts)
            restored=coordinator.restore(operation,root=Path(temp)/'retained',program=program,
                qualify_capture=qualify_capture,read_result=read_result)
            self.assertEqual(before,counts)
            self.assertEqual(phase.body,restored.body)
            # Retain the actual bounded source/result/receipt bytes before the
            # ordinary test temporary directory closes. This is a reporting
            # copy made after settlement, not another live control or phase.
            evidence=Path(tempfile.mkdtemp(prefix='mi-distinct-proof-receipt-',dir=os.environ.get('CRUCIS_TEST_TEMP')))
            files=[(p.name,p.read_bytes()) for p in sorted((Path(temp)/'retained').iterdir()) if p.is_file()]
            files.append(('control.sqlite',c.path.read_bytes()))
            self.assertLessEqual(len(files),512)
            self.assertLessEqual(sum(len(raw) for _,raw in files),64*1048576)
            manifest=[]
            for name,raw in files:
                self.assertLessEqual(len(raw),16*1048576)
                with (evidence/name).open('xb') as stream:
                    stream.write(raw);stream.flush();os.fsync(stream.fileno())
                manifest.append({'name':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
            report={'schema':'crucis.controlled.distinct_publication_phase/v1','phase':phase.body,
                'source_scope':self.source_scope,'recovered_same_phase':True,'parent_counters_before':before,
                'parent_counters_after':dict(counts),'files':manifest,'copied_after_settlement':True,
                'not_a_live_control':True,'native_application':False,'provider_request':False}
            with (evidence/'capture.json').open('xb') as stream:
                stream.write(canonical(report));stream.flush();os.fsync(stream.fileno())

    def test_missing_swapped_extra_and_ambiguous_legacy_publications_reject_before_math(self):
        from continuous_numeric_case import counts
        i=self.intent(self.checks);keys=list(self.contexts);before=dict(counts)
        bad=dict(self.contexts);del bad[keys[-1]]
        with self.assertRaisesRegex(ExecutionError,'exact_publication_context_set'):self.export(i,bad)
        bad=dict(self.contexts);bad[identity()]=bad[keys[0]]
        with self.assertRaisesRegex(ExecutionError,'exact_publication_context_set'):self.export(i,bad)
        bad=dict(self.contexts);bad[keys[0]],bad[keys[1]]=bad[keys[1]],bad[keys[0]]
        with self.assertRaisesRegex(ExecutionError,'material_publication_mismatch'):self.export(i,bad)
        issue,raw=self.contexts[keys[0]]
        with self.assertRaisesRegex(ExecutionError,'material_publication_mismatch'):self.export(i,lookup_issue=issue,readback=raw)
        self.assertEqual(before,counts)

    def test_decoded_substitution_missing_keys_and_unknown_carrier_version_reject(self):
        import json
        from continuous_numeric_case import counts
        i=self.intent(self.checks);raw=self.export(i,self.contexts);v=json.loads(raw);keys=list(v['publications'])
        before=dict(counts)
        for mode in ('swapped','missing','extra','version'):
            bad=deepcopy(v)
            if mode=='swapped':bad['publications'][keys[0]],bad['publications'][keys[1]]=bad['publications'][keys[1]],bad['publications'][keys[0]]
            elif mode=='missing':del bad['publications'][keys[0]]
            elif mode=='extra':bad['publications'][identity()]=bad['publications'][keys[0]]
            else:bad['schema']='crucis.continuous.proof_source_envelope/v3'
            with self.subTest(mode=mode),self.assertRaises(ExecutionError):proof_verifier.install(canonical(bad),'test_fixture')
        self.assertEqual(before,counts)


from multi_input_isolation import load_tests

if __name__=='__main__':unittest.main()
