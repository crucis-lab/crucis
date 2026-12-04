"""M2 controlled preparations. No Copilot import, Docker or development seed."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import unittest

from crucis_causal.systems.copilot_numeric_observer import NumericObserver,matrix,decoded,NumericObservationError
from crucis_causal.execution.qualification_control import WindowControl,RetainedStore,QualificationHold
from crucis_causal.execution.qualification_lifecycle import OwnedLifecycle
from crucis_causal.execution import fit_budget
from crucis_causal.continuous.admission import SharedAdmission,context_identity
from crucis_causal.q1_pilot.native_manifest import controller_caps,SLOTS,MIB


class Preparations(unittest.TestCase):
    def window(self,root,caps=None):
        now=[0];live=[True]
        c=WindowControl.create(root/'window.sqlite','a'*64,[s[0] for s in SLOTS],caps or controller_caps(),
            clock=lambda:now[0],live_gate=lambda:live[0],owner='one',clock_identity='fixed-controlled-clock')
        return c,now,live

    def test_exact_finite_matrix_and_wrong_rows_nonfinite_noncanonical(self):
        values=[[float(i+j)/16 for j in range(5)] for i in range(1000)]
        captured=matrix(values,['V1','V2','V3','V4','V5'],range(1000))
        self.assertEqual(decoded(captured),values)
        for bad in (values[:-1],[[float('nan')]*5]*1000,[[1]*5]*1000):
            with self.assertRaises(NumericObservationError):matrix(bad,captured['columns'],range(1000))
        with self.assertRaises(NumericObservationError):matrix(values,captured['columns'],list(reversed(range(1000))))
        bad=copy.deepcopy(captured);bad['binary64_hex'][0][0]='0x0p+0'
        with self.assertRaises(NumericObservationError):decoded(bad)

    def observer_fixture(self,root,body):
        # Compile the exact canonical filename qualified by the observer.
        # Windows temporary paths may arrive through short-name/case aliases.
        root=Path(root).resolve()
        text='def parser(data):\n '+body+'\ndef query(data):\n return data\ndef imputation(df):\n return df\ndef statistics(global_state):\n return global_state\n'
        path=root/'controlled.py';path.write_text(text,encoding='utf-8')
        spec=importlib.util.spec_from_file_location('m2_controlled',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        targets={k:{'path':path.name,'name':k,'first_line':getattr(module,k).__code__.co_firstlineno,
            'sha256':hashlib.sha256(path.read_bytes()).hexdigest()} for k in ('parser','query','imputation','statistics')}
        seen=[]
        def reader(role,local,result,after):return result if after else local.get('data',local.get('df',local.get('global_state')))
        obs=NumericObserver(root,targets,'b'*64,reader,lambda *args:{'captured':True},lambda k,v:seen.append((k,v)))
        return module,obs,seen

    @unittest.skipUnless(sys.platform=='win32','Windows case-insensitive path alias control')
    def test_controlled_fixture_compiles_the_qualified_windows_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();alias=Path(str(root).swapcase())
            if not alias.exists():self.skipTest('temporary filesystem is case-sensitive')
            self.assertTrue(alias.samefile(root))
            mod,obs,seen=self.observer_fixture(alias,'return data')
            self.assertEqual(mod.parser.__code__.co_filename,str((root/'controlled.py').resolve()))
            old=sys.gettrace();sys.settrace(obs.trace)
            try:result=mod.parser('fixed alias fixture')
            finally:sys.settrace(old)
            self.assertEqual(result,'fixed alias fixture')
            self.assertEqual(len(seen),1)
            self.assertTrue(seen[0][1]['normal_return'])

    def test_real_trace_distinguishes_normal_none_and_exception_unwind(self):
        for body,normal in (('return data',True),('return None',True),('raise ValueError("controlled")',False)):
            with tempfile.TemporaryDirectory() as tmp:
                mod,obs,seen=self.observer_fixture(Path(tmp),body)
                old=sys.gettrace();sys.settrace(obs.trace)
                try:
                    try:mod.parser({'all_rows':'fixed public metadata'})
                    except ValueError:pass
                finally:sys.settrace(old)
                self.assertEqual(seen[0][1]['normal_return'],normal)
                self.assertEqual(seen[0][1]['complete'],body=='return data')
                self.assertFalse(obs.summary()['complete'])

    def test_handled_exception_then_actual_return_remains_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            body='try:\n  raise ValueError("handled")\n except ValueError:\n  return data'
            mod,obs,seen=self.observer_fixture(Path(tmp),body)
            old=sys.gettrace();sys.settrace(obs.trace)
            try:mod.parser('fixed fixture')
            finally:sys.settrace(old)
            self.assertTrue(seen[0][1]['normal_return']);self.assertTrue(seen[0][1]['exception_seen'])

    def test_native_readers_copy_before_mutation_and_capture_only_scaler_attributes(self):
        from types import SimpleNamespace
        from crucis_causal.systems.copilot_numeric_observer import NativeReaders
        values=[[float(i+j)/1024 for j in range(5)] for i in range(1000)]
        class Frame:
            columns=['V1','V2','V3','V4','V5'];index=list(range(1000))
            def to_numpy(self,*,copy):
                if copy is not True:raise AssertionError('capture must copy')
                return SimpleNamespace(tolist=lambda:[list(r) for r in values])
        readers=NativeReaders(Frame,lambda value:value);df=Frame()
        captured=readers.read('query',{'data':df},None,False)
        values[0][0]=99.0;self.assertNotEqual(decoded(captured)[0][0],values[0][0])
        scaler=SimpleNamespace(mean_=[1.0]*5,scale_=[2.0]*5,var_=[4.0]*5,n_features_in_=5,n_samples_seen_=1000)
        p=readers.parameters('imputation',{'scaler':scaler,'ts':False,'continuous_features':Frame.columns,'categorical_features':[]})
        self.assertEqual(p['scaler']['mean_'],[1.0]*5)
        with self.assertRaises(NumericObservationError):readers.parameters('imputation',{'scaler':SimpleNamespace()})
        with self.assertRaises(NumericObservationError):readers.read('parser',{'file_path':'/wrong'},df,True)

    def test_actual_owner_and_publication_metadata_keep_page_caps(self):
        from crucis_causal.execution.qualification_storage import BoundedOwner,BoundedJournal,BoundedPublicationStore
        from test_audit_execution_wire import implementation
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);c,_,_=self.window(root)
            owner=BoundedOwner(root/'owner',{},quota=RetainedStore(root,c,'N01.owner'),database_capacity=MIB)
            journal=BoundedJournal(root/'journal',quota=RetainedStore(root,c,'N01.journal'),database_capacity=MIB)
            store=BoundedPublicationStore(root/'publication',owner.owner,implementation(),journal,None,((owner,None),),
                quota=RetainedStore(root,c,'N01.publication'),database_capacity=MIB)
            for port in (owner,journal,store):
                for _ in range(2):
                    with port._db() as db:self.assertLess(db.execute('PRAGMA max_page_count').fetchone()[0],128)
            for method in (store.publish,store.lookup_commit,store.cas_pointer,store.install_copy,store.locate,store.revoke,store.delete):
                with self.assertRaisesRegex(QualificationHold,'material_effect_not_authorized'):method()

    def test_producer_change_and_reentry_do_not_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);mod,obs,_=self.observer_fixture(root,'return data')
            (root/'controlled.py').write_text('changed',encoding='utf-8')
            old=sys.gettrace();sys.settrace(obs.trace)
            try:
                with self.assertRaises(NumericObservationError):mod.parser('same body')
            finally:sys.settrace(old)

    def test_complete_trace_composes_with_actual_parser_gate_without_producer(self):
        from crucis_causal.continuous.input import check_parser
        # Literal repeated dyadic midpoint fixture, not a generated development case.
        text='0.'+str(5**41).rjust(41,'0')
        raw=('V1,V2,V3,V4,V5\n'+(','.join([text]*5)+'\n')*1000).encode()
        values=[[float.fromhex('0x1.0p-41')]*5 for _ in range(1000)]
        captured=matrix(values,['V1','V2','V3','V4','V5'],range(1000))
        with tempfile.TemporaryDirectory() as tmp:
            mod,obs,seen=self.observer_fixture(Path(tmp),'return data')
            old=sys.gettrace();sys.settrace(obs.trace)
            try:
                for name in ('parser','query','imputation','statistics'):getattr(mod,name)(captured)
            finally:sys.settrace(old)
            self.assertTrue(obs.summary()['complete'])
            parser=next(r for _,r in seen if r['role']=='parser')
            self.assertEqual(check_parser(raw,decoded(parser['after']),input_sha256=hashlib.sha256(raw).hexdigest(),
                normal_return=parser['normal_return'],complete=parser['complete']),'verified')
            rows=decoded(parser['after']);rows[999][4]+=2**-40
            self.assertEqual(check_parser(raw,rows,input_sha256=hashlib.sha256(raw).hexdigest(),normal_return=True,complete=True),'rejected')

    def test_manifest_exact_routes_scopes_cues_and_allocation(self):
        from crucis_causal.q1_pilot.native_manifest import prepare,validate,NUMERIC
        from crucis_causal.execution.qualification_control import canonical
        paths={v[0] for v in NUMERIC.values()}
        bases={route:{'source_pins':{},'source_members':[{'path':p,'sha256':'e'*64,'bytes':1} for p in paths],
            'limits':{},'fixture':{'provider_calls':0,'responses':{'algorithm_rerank':{'algorithm':route}}}}
            for route in {s[1] for s in SLOTS}}
        docs={}
        for condition in ('B1','H0','H1'):
            text='CONTROLLED literal '+condition
            docs[condition]={'record':'B' if condition=='B1' else 'H','record_sha256':('b' if condition=='B1' else 'c')*64,
                'interpretation_sha256':'d'*64,'text':text,'sha256':hashlib.sha256(text.encode()).hexdigest()}
        helpers={k:'f'*64 for k in ('private_actuator.py','copilot_live_list.py','fit_budget.py','copilot_bootstrap_observer.py','copilot_numeric_observer.py')}
        from crucis_causal.execution.qualification_control import fingerprint
        context={'scope':'development_input','data_sha256':'a'*64,'emission':{'ref':'controlled'},'cohort':{'ref':'controlled-cohort'}}
        basis={'expected_context':context,'context_sha256':fingerprint(context),'emission':context['emission'],'cohort':context['cohort']}
        m=prepare(input_pin={'rows':1000,'columns':5,'bytes':222467,'sha256':'a'*64},basis=basis,base_plans=bases,
            documents=docs,worker_sha='0'*64,helpers=helpers,software={},source_identity='fixed-control')
        self.assertTrue(validate(m));self.assertEqual(len(m['slots']),8)
        self.assertTrue(all(r['input_scope']=='development_input' and r['scope']['mode']=='fixture' for r in m['slots']))
        for field,value in (('fits_total',193),('window_ns',6301*10**9),('provider_requests',1),('native_authority',True)):
            bad=copy.deepcopy(m);bad['limits'][field]=value
            with self.assertRaises(QualificationHold):validate(bad)
        bad=copy.deepcopy(m);bad['slots'][0]['plan']['limits']['memory_bytes']=4*1024**3
        bad['slots'][0]['plan_sha256']=hashlib.sha256(canonical(bad['slots'][0]['plan'])+b'\n').hexdigest()
        bad['slots'][0]['scope']['plan_sha256']=bad['slots'][0]['plan_sha256']
        bad['slots'][0]['scope_sha256']=hashlib.sha256(canonical(bad['slots'][0]['scope'])+b'\n').hexdigest()
        with self.assertRaisesRegex(QualificationHold,'native_ceiling'):validate(bad)

    def test_real_S3_database_quota_on_every_connection_and_partial_artifact(self):
        from crucis_causal.execution.qualification_storage import BoundedJournal,RetainedArtifacts
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);c,_,_=self.window(root)
            journal=BoundedJournal(root/'native-journal',quota=RetainedStore(root,c,'N01.journal'),database_capacity=262144)
            for _ in range(2):
                with journal._db() as db:self.assertLess(db.execute('PRAGMA max_page_count').fetchone()[0],32)
            with self.assertRaises(sqlite3.DatabaseError):
                with journal._db() as db:
                    db.execute('CREATE TABLE bounded_probe(raw BLOB)')
                    db.execute('INSERT INTO bounded_probe VALUES (?)',(b'x'*262144,))
            quota=RetainedStore(root,c,'N01.metadata');store=RetainedArtifacts(root/'bytes',quota)
            raw=b'fixed controlled bytes';pin=store.stage(raw);self.assertEqual(store.read(pin),raw)
            before=c.inspect()['used'].copy();self.assertEqual(store.stage(raw),pin);self.assertEqual(c.inspect()['used'],before)

    def test_shared_proof_one_backend_and_all_context_changes_hold(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);control,now,live=self.window(root);calls=[]
            expected=context_identity(emission={'ref':'one'},data_sha256='d'*64,scope='test_fixture',checker={'sha':'e'*64},
                frontier={'ref':'cutoff'},audience={'ref':'local'},dependencies=[['x','a'*64]],software={'core':'f'*64})
            current=copy.deepcopy(expected)
            p=SharedAdmission(root/'proof.sqlite',expected,current_context=lambda:current,
                verifier=lambda:(calls.append(1) or ('d'*64,'test_fixture')),control=control,create=True)
            with self.assertRaises(QualificationHold):p.callback()(expected['emission'])
            p.verify_once()
            for _ in range(8):self.assertEqual(p.callback()(expected['emission']),('d'*64,'test_fixture'))
            self.assertEqual(len(calls),1)
            for field,value in (('emission',{'ref':'other'}),('data_sha256','0'*64),('checker',{}),('frontier',{}),('audience',{}),('dependencies',[]),('software',{}),('scope','development_input')):
                old=current[field];current[field]=value
                with self.assertRaises(QualificationHold):p.callback()(expected['emission'])
                current[field]=old
            with self.assertRaises(QualificationHold):p.verify_once()
            self.assertEqual(len(calls),1)

    def test_development_label_cannot_install_an_arbitrary_success_callback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);c,_,_=self.window(root)
            context=context_identity(emission={'ref':'one'},cohort={'ref':'one-case'},data_sha256='a'*64,scope='development_input',
                checker={'reference':{},'content_digest':{}},frontier={},audience={},dependencies=[],software={})
            with self.assertRaisesRegex(QualificationHold,'installed_core_backend'):
                SharedAdmission(root/'not-created.sqlite',context,current_context=lambda:context,
                    verifier=lambda:('a'*64,'development_input'),control=c,create=True)
            self.assertFalse((root/'not-created.sqlite').exists())

    def test_installed_backend_calls_core_once_and_requires_one_of_one_cohort(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from crucis_causal.continuous.admission import CapturedVerifier
        ref={'ref':'one-emission'};cohort={'ref':'one-cohort'};read=object();commit=object();checker=object()
        backend=CapturedVerifier(ref,cohort,lambda:read,commit,checker,'test_fixture')
        result=('a'*64,'test_fixture')
        def coherent(cohort_ref,actual_read,*,qualify_emission,scope):
            self.assertEqual(cohort_ref,cohort);self.assertIs(actual_read,read)
            for _ in range(8):self.assertEqual(qualify_emission(ref),result)
            with self.assertRaises(QualificationHold):qualify_emission({'ref':'different'})
            return SimpleNamespace(closed=True,released=[1],counts=[('released',1)])
        with patch('crucis_causal.continuous.packages.verify_emission',return_value=result) as core,\
                patch('crucis_causal.continuous.supply.verify_cohort',side_effect=coherent):
            self.assertEqual(backend(),result);self.assertEqual(core.call_count,1)
            core.assert_called_once_with(ref,read,commit=commit,accepted_checker=checker,scope='test_fixture')
        with patch('crucis_causal.continuous.packages.verify_emission',return_value=result),\
                patch('crucis_causal.continuous.supply.verify_cohort',return_value=SimpleNamespace(closed=True,released=[1],counts=[('released',1),('held',1)])):
            with self.assertRaises(QualificationHold):backend()

    def test_partial_proof_failure_and_concurrent_consumers_never_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);control,_,_=self.window(root)
            context={'emission':{'ref':'one'},'data_sha256':'a'*64,'scope':'test_fixture'}
            entered=threading.Event();release=threading.Event();calls=[]
            def verifier():calls.append(1);entered.set();release.wait(5);raise RuntimeError('controlled missing replay material')
            p=SharedAdmission(root/'proof.sqlite',context,current_context=lambda:context,verifier=verifier,control=control,create=True)
            errors=[]
            def first():
                try:p.verify_once()
                except Exception as exc:errors.append(type(exc).__name__)
            worker=threading.Thread(target=first);worker.start();self.assertTrue(entered.wait(3))
            with self.assertRaises(QualificationHold):p.verify_once()
            release.set();worker.join(5);self.assertFalse(worker.is_alive())
            with self.assertRaises(QualificationHold):p.callback()(context['emission'])
            self.assertEqual(calls,[1]);self.assertEqual(errors,['RuntimeError'])

    def test_order_clock_first_hold_takeover_and_exact_original_intent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);control,now,live=self.window(root)
            with self.assertRaises(QualificationHold):control.begin_slot('N02')
            control.begin_slot('N01')
            self.assertEqual(control.intend('N01','create','id1'),'first_intent')
            self.assertEqual(control.intend('N01','create','id1'),'reconcile_original')
            with self.assertRaises(QualificationHold):control.intend('N01','create','id2')
            control.takeover('two',expected_owner='one',expected_clock_identity='fixed-controlled-clock')
            with self.assertRaises(QualificationHold):control.reserve('cold_proof','old-owner')
            newer=WindowControl(control.path,clock=lambda:now[0],live_gate=lambda:live[0],owner='two')
            self.assertEqual(newer.close_slot('N01',gates={},process_reaped=False,container_removed=False,collection_closed=True),'unknown')
            with self.assertRaises(QualificationHold):newer.begin_slot('N02')
            now[0]=6300*10**9
            with self.assertRaises(QualificationHold):newer.observe('id1','observed','late')

    def test_native_scope_proof_gate_stale_clock_revocation_and_takeover_ABA(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);now=[0];live=[True]
            c=WindowControl.create(root/'window.sqlite','a'*64,['N01'],{'cold_proof':1},clock=lambda:now[0],
                live_gate=lambda:live[0],owner='one',clock_identity='controlled',execution_scope='development_input',expected_proof='proof')
            with self.assertRaisesRegex(QualificationHold,'proof_unverified'):c.begin_slot('N01')
            c.reserve('cold_proof','proof')
            with self.assertRaises(QualificationHold):c.input_proof_verified('wrong')
            c.input_proof_verified('proof');c.begin_slot('N01')
            c.takeover('two',expected_owner='one',expected_clock_identity='controlled')
            other=WindowControl(c.path,clock=lambda:now[0],live_gate=lambda:live[0],owner='two')
            other.takeover('one',expected_owner='two',expected_clock_identity='controlled')
            with self.assertRaises(QualificationHold):c.intend('N01','create','old-object')
            new=WindowControl(c.path,clock=lambda:now[0],live_gate=lambda:live[0],owner='one')
            live[0]=False
            with self.assertRaises(QualificationHold):new.intend('N01','create','not-permitted')
            live[0]=True;now[0]=100;new.intend('N01','create','original')
            now[0]=99
            with self.assertRaises(QualificationHold):new.observe('original','observed','too-early')
            now[0]=6301*10**9
            closed=new.close_collection();self.assertTrue(closed['meta']['closed'])
            self.assertEqual(closed['effects'][0][3],'unknown')

    def test_conflicting_receipts_hold_without_erasing_original_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            c,_,_=self.window(Path(tmp));c.begin_slot('N01');c.intend('N01','create','original')
            self.assertEqual(c.observe('original','observed','receipt-A'),'observed')
            self.assertEqual(c.observe('original','observed','receipt-B'),'disputed')
            self.assertEqual(c.inspect()['effects'][0][3],'disputed')
            with self.assertRaises(QualificationHold):c.intend('N01','start','not-safe')

    def test_requested_container_boundary_rejects_network_mount_and_credentials(self):
        from crucis_causal.q1_pilot.native_manifest import container_recipe,validate_recipe
        with tempfile.TemporaryDirectory() as tmp:
            row={'slot':'N01','plan':{'image':'sha256:'+'a'*64,'model':'CANNED metadata only'}}
            recipe=container_recipe(row,Path(tmp),'abc123')
            self.assertIn('not_live_isolation',validate_recipe(recipe,row,Path(tmp),'abc123'))
            for field,value in (('network','bridge'),('read_only_base',False),('mounts',[]),('environment',{'OPENAI_API_KEY':'unapproved'})):
                bad=copy.deepcopy(recipe);bad[field]=value
                with self.assertRaises(QualificationHold):validate_recipe(bad,row,Path(tmp),'abc123')

    def test_owned_timing_helper_uses_one_process_reservation_without_native_code(self):
        from crucis_causal.q1_pilot.qualification_process import run_shared_helper
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);c,_,_=self.window(root)
            raw=b'import sys\nsys.stdin.buffer.read()\nprint("CONTROLLED: no numerical/native call")\n'
            p=root/'controlled.py';p.write_bytes(raw);command=[sys.executable,'-I','-B',str(p)]
            receipt=run_shared_helper(c,command,b'fixed public bytes',source_sha256=hashlib.sha256(raw).hexdigest(),manifest_sha256='e'*64)
            self.assertEqual(receipt['disposition'],'completed');self.assertEqual(receipt['settlement'],'settled')
            with self.assertRaises(QualificationHold):run_shared_helper(c,command,b'fixed public bytes',source_sha256=hashlib.sha256(raw).hexdigest(),manifest_sha256='e'*64)

    def test_retained_partial_stage_cannot_reenter_or_reclaim_budget(self):
        from crucis_causal.execution.qualification_storage import RetainedArtifacts
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);c,_,_=self.window(root);store=RetainedArtifacts(root/'artifacts',RetainedStore(root,c,'N01.metadata'))
            def fault(label):
                if label=='artifact_after_flush':raise RuntimeError('controlled death point')
            store.inner.fault=fault
            with self.assertRaises(RuntimeError):store.stage(b'fixed partial fixture')
            before=c.inspect()['used'];self.assertEqual(len(store.orphans()),1)
            store.inner.fault=None
            with self.assertRaises(QualificationHold):store.stage(b'fixed partial fixture')
            self.assertEqual(c.inspect()['used'],before)

    def test_atomic_counter_partial_storage_and_terminal_reserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);caps=controller_caps();caps['N01.worker.data.bytes']=4
            control,now,live=self.window(root,caps);store=RetainedStore(root/'capture',control,'N01.worker')
            store.write('full.bin',b'abcd')
            with self.assertRaises(QualificationHold):store.write('extra.bin',b'e')
            self.assertFalse((root/'capture/extra.bin').exists())
            with self.assertRaises(QualificationHold):store.write('../escape',b'x')
            now[0]=5200*10**9
            store.write('terminal.json',b'{}',terminal=True)
            self.assertEqual((root/'capture/terminal.json').read_bytes(),b'{}')
            self.assertEqual(store.census(items=512,capacity=100,one_item=100)['items'],2)
            with self.assertRaises(QualificationHold):store.census(items=1,capacity=100,one_item=100)

    def test_concurrent_global_reservations_and_explicit_eight_fit_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);control,_,_=self.window(root,{'limited':3});out=[]
            def reserve(i):
                try:out.append(control.reserve('limited',str(i)))
                except QualificationHold:out.append('held')
            threads=[threading.Thread(target=reserve,args=(i,)) for i in range(8)]
            for t in threads:t.start()
            for t in threads:t.join(5)
            self.assertEqual(out.count('reserved'),3);self.assertEqual(control.inspect()['used']['limited'],3)
            path=root/'fits.sqlite'
            with self.assertRaises(fit_budget.FitBudgetError):fit_budget.create(path,192,{s[0]:24 for s in SLOTS})
            fit_budget.create(path,192,{s[0]:24 for s in SLOTS},profile='crucis.q1.free_native.eight/v1')
            for sid,_,_,_ in SLOTS:
                for _ in range(24):fit_budget.enter(path,sid,'controlled no native fit')
                with self.assertRaises(fit_budget.FitBudgetError):fit_budget.enter(path,sid,'one too many')
            self.assertEqual(len(fit_budget.read(path)['entries']),192)

    def test_actual_owned_identity_lost_replies_never_duplicate_create_start_remove(self):
        with tempfile.TemporaryDirectory() as tmp:
            control,_,_=self.window(Path(tmp));control.begin_slot('N01')
            recipe={'name':'controlled-owned','owner':'owner','image':'fixed-image'}
            class Port:
                def __init__(self):self.value={'state':'absent','observation':'exact_owned_engine_not_found'};self.calls=[]
                def inspect(self,name):return dict(self.value)
                def create(self,r):self.calls.append('create');self.value={'state':'created','id':'one','started':False,**r};raise TimeoutError('lost create ack')
                def start(self,cid):self.calls.append('start');self.value.update(state='running',started=True);raise TimeoutError('lost start ack')
                def remove(self,cid):self.calls.append('remove');self.value={'state':'absent','observation':'exact_owned_engine_not_found'};raise TimeoutError('lost remove ack')
            port=Port();owned=OwnedLifecycle(control,'N01',recipe,port)
            with self.assertRaises(QualificationHold):owned.start()
            with self.assertRaises(QualificationHold):owned.cleanup()
            for operation in (owned.create,owned.start,owned.cleanup):
                with self.assertRaises(TimeoutError):operation()
                self.assertEqual(operation()['state'],'observed')
            self.assertEqual(port.calls,['create','start','remove'])
            port.value={'state':'absent','observation':'transport error'}
            with self.assertRaises(QualificationHold):owned.inspect()


if __name__=='__main__':unittest.main()
