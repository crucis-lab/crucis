"""CP01-CP16 scoped direct-claim controls; actual APIs, independent expectations."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import unittest
from multi_input_claim_case import direct,finding_plan
from crucis_causal.continuous import recipes
from crucis_causal.validation import direct_claim_comparison as compare,direct_claim_oracle as oracle
from crucis_causal.q1_pilot.multi_input_claim_paths import ClaimReceipt,coverage,affected,units,CONTROLS


class ClaimPaths(unittest.TestCase):
    def test_CP01_to_CP06_actual_direct_and_overreach_across_sources(self):
        for family in (recipes.CHAIN,recipes.BRANCH,recipes.COLLIDER):
            for condition in ('B1','H1'):
                x=direct(family,condition);c=compare.compare(x.expected,x.work)
                self.assertEqual((c.measurement,c.decision),('passed','passed'),(family,condition,c,x.work))

    def test_CP07_CP08_absence_and_incomplete_evidence_are_distinct(self):
        from continuous_absence_case import assess_absence
        from multi_input_claim_case import C
        x=assess_absence(C,recipes.COLLIDER)
        self.assertFalse(x.result.holds);self.assertIs(x.received,False)
        self.assertEqual(x.basis['admitted_premises'],[])
        expected=oracle.expect(family=recipes.COLLIDER,condition='B0',native='no',construction='qualified')
        self.assertEqual(expected.warrant,'indeterminate')
        missing=oracle.expect(family=recipes.COLLIDER,condition='B0',native='no',evidence='incomplete',construction='qualified')
        self.assertEqual((missing.state,missing.warrant),('unresolved','unresolved'))
        # Actual incomplete ingress capture: no closed-empty-basis inference.
        from declared_absence_case import AbsenceFixture
        from continuous_stage_case import build
        from crucis_causal.measurement.declared_assessment import _basis
        f=AbsenceFixture(case_value=build('B1',record_codec=C,family=recipes.COLLIDER))
        basis,_,context=f.qualified_basis(continuation=False)
        self.assertIsNone(_basis(basis,context).received)

    def test_CP09_wrong_intact_selected_output_is_held(self):
        from crucis_causal.validation.direct_claim_route import evaluate
        x=direct(recipes.CHAIN,'B1');other=direct(recipes.BRANCH,'B1')
        result=evaluate(occurrence=x.context.occurrence,interpretation=other.interpretation,
            truth=x.refs.truth,warrant=x.refs.warrant,basis=x.refs.basis,context=x.context)
        self.assertTrue(result.result.holds)

    def test_CP10_actual_S5_record_ack_loss_recovers_same_decision(self):
        from crucis_causal.finding.work import Coordinator
        from crucis_causal.finding.evidence import materialize_recorded
        from test_audit_measurement_work import work_fixture
        from test_audit_finding_planning import view,REQUEST
        from crucis_causal.execution.journal import Journal
        x=direct(recipes.COLLIDER,'H1');p,supplied,registry,evaluator=finding_plan(x)
        bound=view(p,supplied)
        calls=[0];evaluations=[0];original=evaluator.evaluate
        def counted(prepared):evaluations[0]+=1;return original(prepared)
        evaluator=replace(evaluator,evaluate=counted)
        def lose(label):
            if label=='after_journal_commit':
                calls[0]+=1
                if calls[0]==3:raise OSError('controlled lost decision reply')
        with work_fixture() as (root,journal,account,context):
            from crucis_causal.validation.direct_claim_route import prepare_measurement_record
            from crucis_causal.reporting.recording import record,lookup_record,prepare_record
            from crucis_causal.execution.model import identity
            def drop(_label):
                if _label=='after_journal_commit':raise OSError('controlled sidecar record reply loss')
            measurement_intent=prepare_measurement_record(x.work,journal.head(account,context).value,identity())
            self.assertEqual(record(measurement_intent,journal,replace(context,fault=drop)).state,'unknown')
            self.assertEqual(lookup_record(measurement_intent,journal,context).state,'committed')
            self.assertEqual(record(measurement_intent,journal,context).state,'committed')
            service=Coordinator(journal,account,replace(context,fault=lose),[evaluator])
            work=service.execute(REQUEST,'direct-control',bound)
            self.assertEqual(work.state,'evaluated',work.issues)
            saved=service.record(work);self.assertEqual(saved.state,'unresolved')
            reopened=Journal(root)
            restored_context=replace(context,control=reopened.control(account))
            cold=Coordinator(reopened,account,restored_context,[])
            recovered=cold.recover('direct-control',work.basis_digest)
            self.assertEqual(recovered.state,'recorded');self.assertEqual(json.loads(recovered.event_bytes)['occurrence'],work.occurrence)
            self.assertEqual(cold.record(work).state,'committed')
            self.assertEqual(evaluations[0],1)
            output=materialize_recorded(REQUEST,bound,registry,cold,'direct-control',work.basis_digest,'finding.direct.control')
            decision=output.view.read({'ref_kind':'local','target_id':'decision','expected_contract':{'name':'s5.decision','version':'0.1.0-proposal.1'}})
            self.assertEqual(decision.value['payload']['outcome']['state'],'met')
            from multi_input_claim_case import render_finding
            from test_audit_reporting_rendering import resolved
            package,sources,artifacts,artifact,mapping=render_finding(output)
            self.assertEqual(compare.reporting(resolved(package,sources,artifacts),artifact,mapping)[0],'passed')
            from crucis_causal.reporting import codec
            report_snapshot=codec.inspect(codec.dumps(package))
            self.assertNotEqual(reopened.head(account,context).state,'completed')
            report_intent=prepare_record(report_snapshot,reopened.head(account,restored_context).value,identity())
            self.assertEqual(record(report_intent,reopened,replace(restored_context,fault=drop)).state,'unknown')
            self.assertEqual(lookup_record(report_intent,reopened,restored_context).state,'committed')
            self.assertEqual(record(report_intent,reopened,restored_context).state,'committed')
            original=next(iter(artifacts.values()));changed=original.replace(b'met',b'missed')
            self.assertNotEqual(original,changed)
            k=next(iter(artifacts));artifacts[k]=changed
            from test_audit_reporting_wire import payload
            from crucis_causal.reporting import codec
            payload(package,'rendered')['pin']=artifact['content_pin']=codec.pin(changed)
            self.assertEqual(compare.reporting(resolved(package,sources,artifacts),artifact,mapping)[0],'failed')

    def test_CP11_actual_S6_misleading_bytes_fail_fidelity(self):
        from test_audit_reporting_rendering import rendered_fixture,resolved
        from test_audit_reporting_wire import payload
        from crucis_causal.reporting import codec
        package,sources,artifacts,_,artifact,mapping=rendered_fixture('json')
        self.assertEqual(compare.reporting(resolved(package,sources,artifacts),artifact,mapping)[0],'passed')
        k=package['snapshot_id'],'rendered';artifacts[k]=artifacts[k].replace(b'0.12',b'0.09')
        payload(package,'rendered')['pin']=artifact['content_pin']=codec.pin(artifacts[k])
        self.assertEqual(compare.reporting(resolved(package,sources,artifacts),artifact,mapping)[0],'failed')

    def test_CP12_restricted_evidence_is_not_public_reconstruction(self):
        from test_audit_reporting_selection import actual_private,account
        from crucis_causal.reporting.selection import check_lineage
        from crucis_causal.reporting.resolution import ResolutionError
        snapshot,sources,_,view,claim=actual_private(name='direct-restricted')
        with self.assertRaises(ResolutionError):
            check_lineage(account(snapshot,sources,denied={'measurement.direct-restricted'}).reader(),view,claim,lambda *_:True)

    def test_CP13_CP14_competing_heads_and_dependency_sensitive_reassessment(self):
        receipts=[ClaimReceipt('CP01','old',('C0',),'passed','passed','passed','passed','passed'),
            ClaimReceipt('CP03','old',('C2',),'passed','passed','passed','passed','passed')]
        competing=replace(receipts[0],measurement='failed')
        self.assertEqual(coverage([*receipts,competing])['CP01'],'disputed')
        state=affected(receipts,{'C2'})
        self.assertEqual(state[receipts[0].pin],'unaffected_exact_dependencies');self.assertEqual(state[receipts[1].pin],'reassess')
        revised=replace(receipts[1],cutoff='new',evidence=('C2-corrected',))
        self.assertNotEqual(revised.pin,receipts[1].pin);self.assertEqual(receipts[1].cutoff,'old')
        x=direct(recipes.COLLIDER,'H1');wrong=deepcopy(x.premise)
        from continuous_case import number
        wrong.update(event_probabilities=[number('23/32'),number('9/32')],contrast=number('7/16'))
        q=oracle.qualify_inputs(family=recipes.COLLIDER,condition='H1',model=x.source_model,
            model_ref=x.causal_class['source_model'],causal_class=x.causal_class,premise=wrong)
        self.assertEqual((q.truth_profile,q.premise),('qualified','failed'))
        e=oracle.expect(family=recipes.COLLIDER,condition='H1',native='yes',construction=q.truth_profile,evidence='incomplete')
        self.assertEqual((e.truth,e.warrant,e.state),('no','unresolved','unresolved'))
        self.assertNotEqual(q.source_pin,x.qualification.source_pin)

    def test_CP15_CP16_strength_and_units_do_not_expand_by_label(self):
        e=oracle.expect(family=recipes.CHAIN,condition='B1',native='yes',strength='unconditional_truth',construction='qualified')
        self.assertEqual(e.state,'unresolved')
        x=units(tuple('case'+str(i) for i in range(6)),tuple('arm'+str(i) for i in range(8)))
        self.assertEqual((x['input_occurrences'],x['workflow_slots']),(6,48))
        self.assertEqual(len(CONTROLS),16)
        self.assertEqual(set(coverage([]).values()),{'unresolved'})

    def test_generic_S7_packet_retains_scoped_comparison_and_coverage_gap(self):
        from crucis_causal.validation import codec
        from crucis_causal.validation.direct_claim_comparison import assessment_snapshot
        from crucis_causal.reporting.codec import external
        from crucis_causal.execution.model import canonical
        from dataclasses import asdict
        from crucis_causal.connections.model import Builder
        from crucis_causal.connections.evidence import capture_bytes
        from crucis_causal.connections.codec import dumps
        x=direct(recipes.COLLIDER,'H1');b=Builder('MI independent literal expectation receipt')
        artifact=capture_bytes(b,canonical(asdict(x.expected)));package=b.package([artifact]);raw=dumps(package)
        from crucis_causal.validation.direct_claim_route import result_bytes
        from crucis_causal.execution.model import Builder as S3,qualified
        from crucis_causal.execution.coordinator import typed_document
        import declared_stage_case as old
        carrier=S3('MI actual direct work for generic S7 comparison')
        work_ref,storage=typed_document(carrier,{'name':'crucis.direct_claim_path.work','version':'1'},json.loads(result_bytes(x.work)))
        x.f.add(storage)
        source=x.f.add(old.frame3(carrier,x.f.projection(carrier,[work_ref]),tuple(x.f.x.all_views.values())))
        work_ref=qualified(work_ref,source.package_id)
        audience=x.context.audience;av=x.f.x.all_views[audience['package_id']]
        deps=[{'key':'independent','package_id':package['package_id'],'format':package['format'],'pin':codec.pin(raw)},
            {'key':'work','package_id':source.package_id,'format':source.format,'pin':codec.pin(source.source_bytes)},
            {'key':'audience','package_id':av.package_id,'format':av.format,'pin':codec.pin(av.source_bytes)}]
        deps.sort(key=lambda x:x['key'])
        snap=assessment_snapshot(control='CP06',snapshot_id='mi.cp06',dependencies=deps,
            audience=external('audience',audience['target'],'s3.audience','0.1.0-proposal.3'),
            work=external('work',work_ref['target'],'s3.typed_payload','0.1.0-proposal.3'),
            oracle=external('independent',artifact['target'],'s1.artifact_snapshot','0.1.0-proposal.1'),
            expected_range=(1,1),comparison=compare.compare(x.expected,x.work))
        assessment=next(r['payload'] for r in snap.package['records'] if r['id']=='assessment')
        self.assertEqual(assessment['comparison']['state'],'passed');self.assertEqual(assessment['coverage']['state'],'unresolved')


if __name__=='__main__':unittest.main()

# Full-suite fixture accounting is isolated; focused invocations stay direct.
from multi_input_isolation import load_tests
