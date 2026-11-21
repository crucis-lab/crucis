"""ST07 real installed S3 registry and cooperative lifecycle boundaries."""
from pathlib import Path
import tempfile
import unittest
from crucis_causal.execution.model import ExecutionError
from crucis_causal.execution import api
from crucis_causal.q1_study.drivers import Products,Product
from crucis_causal.q1_study.coordinator import Coordinator,PreparedCase


class DriverTests(unittest.TestCase):
    def test_readable_core_label_joins_legacy_uuid_by_s2_identity(self):
        from copy import deepcopy
        from test_audit_main_admission import planned
        from crucis_causal.q1_pilot.main_records import validate
        from crucis_causal.q1_study.coordinator import core_selection
        core=validate('MainStudySpec',planned())
        first,other=core['slots'][:2]
        slot={'key':'C0m01','subject':first['case_slot']}
        selected={'input_key':first['input_key']}
        self.assertNotEqual(slot['key'],selected['input_key'])
        self.assertEqual(core_selection(core,selected,slot),first)
        with self.assertRaisesRegex(ExecutionError,'case_identity'):
            core_selection(core,{'input_key':other['input_key']},slot)
        with self.assertRaisesRegex(ExecutionError,'case_identity'):
            core_selection(core,selected,{**slot,'subject':other['case_slot']})
        duplicate=deepcopy(core);duplicate['slots'].append(deepcopy(first))
        with self.assertRaisesRegex(ExecutionError,'case_identity'):
            core_selection(duplicate,selected,slot)

    def test_aggregate_conditional_or_partial_check_is_not_exact_qualification(self):
        from copy import deepcopy
        from crucis_causal.execution.model import index,scope,qualified
        from q1_study_case import ref
        from crucis_causal.q1_study.coordinator import assessment_scope,QUALIFICATION
        a=ref('s1.artifact_snapshot','a');b=ref('s1.artifact_snapshot','b');producer=ref('s3.component')
        anchor=producer['package_id'];r={'producer':producer,'payload':{'scope':scope(a),'procedure':QUALIFICATION,'basis':index([a])}}
        assessment_scope(r,QUALIFICATION,[a],producer,anchor)
        bad=deepcopy(r);bad['payload']['scope']['subjects'].append(b)
        with self.assertRaisesRegex(ExecutionError,'scope'):assessment_scope(bad,QUALIFICATION,[a],producer,anchor)
        bad=deepcopy(r);bad['payload']['basis']['extent']='partial'
        with self.assertRaisesRegex(ExecutionError,'scope'):assessment_scope(bad,QUALIFICATION,[a],producer,anchor)

    def test_actual_captured_case_premises_and_adopted_check_join(self):
        from copy import deepcopy
        from q1_study_case import lane,head,known
        from continuous_package_case import Fixture
        from continuous_release_case import raw_capture,dependencies
        import declared_stage_case as old
        from crucis_causal.connections.model import contract as c1
        from crucis_causal.execution import proof_records as core
        from crucis_causal.execution.model import Builder,canonical,contract,index,scope,qualified,reference,identity
        from crucis_causal.q1_study import records as w
        from crucis_causal.q1_study.coordinator import prepare_case,case_question,FREEZE,EFFECT_BINDING
        from crucis_causal.execution.coordinator import read_with
        from dataclasses import replace
        from test_audit_execution_coordinator import setup
        f=Fixture(total_slots=2)
        with tempfile.TemporaryDirectory() as t:
            calls=[];env=setup(Path(t),probe=calls)
            s3,ctx,view,request,journal,jctx,_,_,commission=env
            for view in ctx.read.views:f.add(view)
            descriptor=ctx.drivers.lookup(request.operation)
            product=Product('pc',descriptor,b'fixture query',b'fixture source','controlled_fixture')
            def blob(raw):return core.bound_blob(raw_capture(f,raw,c1('utf8')),f.read())
            source=blob(b'fixture source');query=blob(b'fixture query');data=blob(b'X1,X2\n1,2\n3,4\n')
            src=f.records.artifact(f.models['source'],'RealModel',f.read())['source']
            def header(shape):return {**head(shape), 'source':src,'audience':f.audience}
            def capture(shape,value):
                return core.bound_artifact(raw_capture(f,w.dumps(shape,value),w.selected(shape)),shape,f.read(),w.codec().formats)
            s={**lane(),**header('StudyLaneSpec'),'frame':f.frame,'query':query,'products':['pc']}
            for row,subject in zip(s['slots'],f.slots):row.update(subject=subject,source=source)
            lp=capture('StudyLaneSpec',s)
            m={**header('MaterialSpec'),'purpose':'controlled_fixture','origin':source,'member':'fixture.csv','rows':'2',
               'columns':['X1','X2'],'projection':source,'license':source,'actual':known(data),'numerical_policy':'conventional_binary64'}
            mp=capture('MaterialSpec',m)
            r={**header('ReferenceBasis'),'question':f.case_scope,'level':'full_direct','model_class':'fixture_only',
               'assumptions':[],'derivation':source,'countermodels':[],'positive':[],'negative':[],'unknown':['unqualified_science'],
               'available_information':source,'cutoff':f.frontier}
            rp=capture('ReferenceBasis',r)
            assessor_builder=Builder('Explicit fixture assessor, not a scientific qualification')
            av=f.add(old.frame3(assessor_builder,f.projection(assessor_builder,[]),tuple(f.views.values())))
            assessor=qualified(assessor_builder.producer,av.package_id)
            def check(question,subjects):
                b=Builder('Actual captured assessment with adopted fixture producer');b.producer=assessor
                q=b.add('assessment',{'question':question,'scope':scope(*subjects),'result':{'state':'known','value':True,'basis':[]},
                    'basis':index(subjects),'frontier':f.frontier,'procedure':question,'revises':[],'conflicts_with':[]})
                v=f.add(old.frame3(b,f.projection(b,[q]),tuple(f.views.values())))
                return qualified(q,v.package_id)
            premises=[lp['artifact'],mp['artifact'],rp['artifact'],f.slots[0],query['artifact'],descriptor.implementation.reference]
            qc=check(case_question('pc'),premises)
            c={**header('QualifiedCase'),'purpose':'controlled_fixture','lane':lp,'slot':'control','material':mp,
               'reference':rp,'product':'pc','qualification':[qc],'dispatch_authority':'not_conferred'}
            cp=capture('QualifiedCase',c);freeze=blob(b'exact fixture freeze, not main authority')
            fq=check(FREEZE,[cp['artifact'],freeze['artifact']])
            kwargs=dict(read=f.read(),products=Products((product,)),driver_registry=ctx.drivers,adopted_assessor=assessor,freeze_checks=[fq])
            prepared=prepare_case(cp,freeze,**kwargs)
            self.assertIsInstance(prepared,PreparedCase)
            plan=s3.plan(view,request,ctx.read);self.assertEqual(plan.state,'completed')
            for dependency in (*plan.records.dependencies,plan.value.source_view):f.add(dependency)
            effect_check=check(EFFECT_BINDING,[plan.value.binding,cp['artifact']])
            ctx=replace(ctx,read=read_with(ctx.read,*f.views.values()))
            coordinator=Coordinator(s3);group=identity();transmission=identity()
            head_now=lambda:journal.head(reference(commission.account_id,'account'),jctx).value
            issued=coordinator.dispatch(prepared,plan.value,head_now(),ctx,group,transmission,
                binding_checks=(effect_check,),adopted_assessor=assessor)
            self.assertEqual(issued.state,'completed',issued.issues);self.assertEqual(calls,[b'health'])
            replayed=coordinator.dispatch(prepared,plan.value,head_now(),ctx,group,transmission,
                binding_checks=(effect_check,),adopted_assessor=assessor)
            self.assertEqual(replayed.state,'completed',replayed.issues);self.assertEqual(calls,[b'health'])
            kwargs['adopted_assessor']=f.bridge
            with self.assertRaisesRegex(ExecutionError,'unadopted'):prepare_case(cp,freeze,**kwargs)

    def test_exact_actual_installed_descriptor_and_purpose(self):
        from test_audit_execution_coordinator import setup
        with tempfile.TemporaryDirectory() as t:
            s3,ctx,view,request,*_=setup(Path(t),probe=[])
            descriptor=ctx.drivers.lookup(request.operation)
            product=Product('pc',descriptor,b'fixture query',b'fixture source','controlled_fixture')
            p=Products((product,))
            self.assertIs(p.require('pc',ctx.drivers,purpose='controlled_fixture',query=b'fixture query',source=b'fixture source'),product)
            with self.assertRaisesRegex(ExecutionError,'purpose_mismatch'):
                p.require('pc',ctx.drivers,purpose='main_study',query=b'fixture query',source=b'fixture source')
            with self.assertRaisesRegex(ExecutionError,'uninstalled'):p.require('fci',ctx.drivers,purpose='main_study',query=b'x',source=b'y')
            with self.assertRaisesRegex(ExecutionError,'installed_preparation'):PreparedCase(None,b'{}',b'{}',b'{}',product)
            c=Coordinator(s3)
            with self.assertRaisesRegex(ExecutionError,'new_admission'):
                c.reconcile(view,api.RecoveryGoal('restart',{},{}),ctx)
            with self.assertRaises(ExecutionError):c.dispatch({},None,None,ctx,'a','b',binding_checks=(),adopted_assessor={})
