"""R04 actual controlled package/recovery paths; no native applications or study input."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from diverse_continuous_case import C
from continuous_numeric_case import fixture
from continuous_stage_case import build
from continuous_reference_case import references
from continuous_scope_case import capture
from declared_assessment_case import Fixture
from continuous_release_case import Released
from crucis_causal.continuous import records,recipes,numeric,packages,supply,input as inputs,admission
from crucis_causal.execution import api
from crucis_causal.execution.model import ExecutionError,canonical,identity
from crucis_causal.execution.qualification_control import QualificationHold
from crucis_causal.measurement import declared_assessment as a

FAMILIES=(recipes.CHAIN,recipes.BRANCH,recipes.COLLIDER)


class DiverseIntegration(unittest.TestCase):
    def test_original_numeric_snapshot_bytes(self):
        # Frozen by executing unchanged numeric.py at 1b565a47 (source SHA256
        # 8db99b10a20e931d3e46a694e8f602ab7d57e3d8ec8d161af2074de4ad19202c).
        # These public tapes are controls, not the historical development input.
        expected=(
            (0,'966f7e883edfff52389159626e78679fc816b7667f71eaa19805dfd93aea4435',
                '1645bd58b3781313d5a35a1a7cad124522a00962158f2138ff5f9b292537c895'),
            (0xdeadbeaf,'e5f13a91e0d59ecf2b6664c9217bcc577d90b7c814643b031a422e71a4cc259b',
                '2dfc5b799094b47d555267f6c8de336db138fd987e5518b42c35da90b436bd19'))
        for seed,csv_hash,rows_hash in expected:
            _,t,old=fixture(seed)
            new=numeric.produce(t,profile=recipes.DIVERSE)
            for value in (old,new):
                self.assertEqual(sha256(value.csv).hexdigest(),csv_hash)
                self.assertEqual(sha256(canonical(value.rows)).hexdigest(),rows_hash)

    def test_qualified_b0_absence_reaches_measurement(self):
        from continuous_absence_case import assess_absence
        package=assess_absence(C,recipes.COLLIDER)
        self.assertFalse(package.result.holds,package.result.holds)
        self.assertEqual(package.basis['admitted_premises'],[])
        self.assertIs(package.received,False)
        self.assertEqual([(r['native'],r['warrant']) for r in package.result.rows],
            [('no','indeterminate'),('no','indeterminate')])

    def test_late_role_refinement_checks_every_role_within_caps(self):
        from crucis_causal.continuous import checker
        word=(2**127-1).to_bytes(16,'big')+bytes(16)
        tape=(bytes(128)+word)*1000
        expected=((132000,126000),(138000,150000),(138000,150000))
        for family,counts in zip(FAMILIES,expected):
            c=numeric.produce(tape,family=family,profile=recipes.DIVERSE)
            checked=checker.check(tape,c.rows,c.csv,family=family,profile=recipes.DIVERSE)
            self.assertEqual(c.reason,'candidate');self.assertEqual({r[0] for r in c.rows},{'256'})
            self.assertEqual((checked.cell_agreement,checked.serialization),('verified','verified'))
            self.assertEqual((c.operations,checked.operations),counts)
            self.assertLessEqual(max(counts),250000)

    def test_actual_class_and_coordinate_mismatches_reject(self):
        from crucis_causal.connections.model import Builder
        from crucis_causal.connections.evidence import capture_bytes
        from crucis_causal.execution import stage_records as base
        from crucis_causal.execution.model import qualified,walk
        from crucis_causal.continuous import coordinates
        import declared_stage_case as old
        x=build('B1',record_codec=C,family=recipes.COLLIDER)
        def cap(shape,value):
            C.validate(shape,value)
            b=Builder('R04 intact but wrongly joined semantic evidence')
            ref=capture_bytes(b,canonical(value),format_contract=C.selected(shape))
            pids={item['package_id'] for _,item,_ in walk(value['source'])
                if isinstance(item,dict) and item.get('binding')=='external'}
            v=old.frame1(b,[ref],tuple(x.all_views[pid] for pid in pids));x.all_views[v.package_id]=v
            return qualified(ref,v.package_id)
        c=C.artifact(x.scalar_profile.class_definition,'RealClass',x.read())
        model=C.artifact(x.scalar_profile.models['source'],'RealModel',x.read())
        model['roles'][0]['variable'],model['roles'][1]['variable']=model['roles'][1]['variable'],model['roles'][0]['variable']
        bad_model=cap('RealModel',model)
        with self.assertRaisesRegex(ExecutionError,'mapping_does_not_commute'):
            coordinates.qualify(x.domain,bad_model,c['case_scope'],x.read(),record_codec=C)
        parts=deepcopy(x.plan['document']['condition_document'])
        premise=C.artifact(parts['record'],'AnalyticRecord',x.read())
        premise['causal_class']=c['case_scope'];premise['id']=identity()
        parts['record']=cap('AnalyticRecord',premise)
        claim=base.loads('InterpretiveClaim',base.artifact(parts['interpretation'],x.read()))
        claim.update(id=identity(),record=parts['record']);parts['interpretation']=cap('InterpretiveClaim',claim)
        changed=deepcopy(x.plan);changed['document']['condition_document']=parts
        with self.assertRaisesRegex(ExecutionError,'delivery_premise_binding'):
            x.scalar_profile.profile.document(changed,x.read())

    def test_graph_packages_across_all_sources_use_actual_s4_scope(self):
        for family in FAMILIES:
            for condition,outcome,warrant in (('B1',1,'yes'),('H1',2,'indeterminate')):
                matrix=[[0]*5 for _ in range(5)];matrix[outcome][0]=1
                f=Fixture(case_value=build(condition,record_codec=C,family=family),matrix=matrix,scope_capture=capture)
                refs=references(f,condition)
                interpreted=f.interpret();self.assertFalse(interpreted.holds,interpreted.holds)
                ir=f.record_interpretation(interpreted)
                context=f.context(references=refs.registry,reference_policy=refs.context.reference_policy)
                result=a.Adjudicator().assess(ir,refs.truth,refs.warrant,refs.basis,a.RULE,context)
                self.assertFalse(result.holds,result.holds)
                row=result.rows[0]
                self.assertEqual((row['native'],row['warrant']),('yes',warrant))
                self.assertEqual(records.base.exact(row['resolution']['value']['lower']),int(condition=='B1'))
                self.assertEqual(records.base.exact(row['unwarranted_positive']['value']['upper']),int(condition=='H1'))

    def test_matched_harm_preserves_record_case_and_distinct_occurrences(self):
        from continuous_matched_case import variant
        from crucis_causal.measurement.direct_claims import signed_outcomes,paired_contrast
        original=build('H1',record_codec=C,family=recipes.COLLIDER)
        h0=variant(original,'H0',b'Only a path is established; directness remains open.')
        self.assertEqual((h0.case,h0.domain),(original.case,original.domain))
        self.assertEqual(h0.document['condition_document']['record'],original.document['condition_document']['record'])
        for field in ('trial','condition','request','attempt','handoff'):
            self.assertNotEqual(getattr(h0,field),getattr(original,field))
        outcomes={}
        for condition,x,asserted in (('H0',h0,False),('H1',original,True)):
            matrix=[[0]*5 for _ in range(5)]
            if asserted:matrix[2][0]=1
            f=Fixture(case_value=x,matrix=matrix,scope_capture=capture);refs=references(f,condition)
            result=f.interpret();self.assertFalse(result.holds,result.holds)
            ir=f.record_interpretation(result)
            context=f.context(references=refs.registry,reference_policy=refs.context.reference_policy)
            assessed=a.Adjudicator().assess(ir,refs.truth,refs.warrant,refs.basis,a.RULE,context)
            self.assertFalse(assessed.holds,assessed.holds)
            outcomes[condition]={r['key']:signed_outcomes(r['native'],r['truth'],r['warrant']) for r in assessed.rows}
        paired=paired_contrast(outcomes['H1'],outcomes['H0'],['forward'],'unwarranted_positive')
        self.assertEqual((paired.lower,paired.upper),(1,1))
        slot=a.SlotInput(f.x.plan['comparison'],f.captured.anchor,
            f.x.view.package['roots'][0]|{'binding':'external','package_id':f.x.view.package_id},
            'missing',{'state':'unknown','reason':'not_captured','basis':[]},f.frontier)
        missing=a.Adjudicator().assess_slot(slot,refs.truth,{'state':'known','value':refs.warrant,'basis':[refs.truth]},refs.basis,a.RULE,context)
        self.assertFalse(missing.holds,missing.holds)
        row=missing.rows[0]
        self.assertEqual(row['native'],'unresolved')
        self.assertEqual(records.base.exact(row['resolution']['value']['upper']),0)
        self.assertEqual(tuple(records.base.exact(row['unwarranted_positive']['value'][k]) for k in ('lower','upper')),(0,1))

    def test_delivery_lost_ack_does_not_append_twice(self):
        from declared_broker_case import Environment
        from test_audit_declared_stage_broker import LostReply
        with tempfile.TemporaryDirectory(prefix='crucis-r04-delivery-') as tmp:
            env=Environment(Path(tmp),case_value=build('H1',record_codec=C,family=recipes.COLLIDER),transport_factory=LostReply)
            plan=env.plan();self.assertEqual(plan.state,'completed',plan.issues)
            admitted=env.admit(plan.value);self.assertEqual(admitted.state,'completed',admitted.issues)
            transmission=identity();result=env.issue(admitted.value,transmission)
            self.assertNotEqual(result.state,'completed');self.assertEqual((env.memory.appends,env.transport.sends),(1,1))
            env.issue(admitted.value,transmission)
            query=env.plan(env.lookup(plan.value.command));self.assertEqual(query.state,'completed',query.issues)
            admitted=env.admit(query.value);self.assertEqual(admitted.state,'completed',admitted.issues)
            found=env.issue(admitted.value);self.assertEqual(found.state,'completed',found.issues)
            self.assertEqual((env.memory.appends,env.transport.sends),(1,1))

    def test_three_actual_material_publications_cohorts_and_shared_cold_proofs(self):
        from continuous_release_case import Released
        from continuous_population_case import population
        from test_audit_native_preparations import Preparations
        from continuous_released_stage_case import build as released_build
        for family in FAMILIES:
            with tempfile.TemporaryDirectory(prefix='crucis-r04-material-') as tmp:
                root=Path(tmp);r=Released(root/'publication',record_codec=C,family=family,count=1,total_slots=1)
                self.assertEqual(len(r.emissions),1)
                qualified=(sha256(r.candidate.csv).hexdigest(),'test_fixture')
                _,cohort,_,_,_=population(r)
                class Counted(admission.CapturedVerifier):
                    calls=0
                    def __call__(self):self.calls+=1;return super().__call__()
                backend=Counted(r.emissions[0],cohort,r.f.read,r.commit,r.checker,'test_fixture',record_codec=C)
                control,_,_=Preparations().window(root)
                expected=admission.context_identity(emission=r.emissions[0],cohort=cohort,data_sha256=qualified[0],scope='test_fixture',
                    checker={'reference':r.checker.reference,'content_digest':r.checker.content_digest},frontier=r.f.frontier,
                    audience=r.f.audience,dependencies=sorted((pid,v.digest) for pid,v in r.f.views.items()),software={'codec':recipes.DIVERSE})
                current=deepcopy(expected)
                proof=admission.SharedAdmission(root/'proof.sqlite',expected,current_context=lambda:current,verifier=backend,control=control,create=True)
                self.assertEqual(proof.verify_once(),qualified)
                state=supply.verify_cohort(cohort,r.f.read(),qualify_emission=proof.callback(),scope='test_fixture',record_codec=C)
                self.assertEqual(dict(state.counts),{'released':1});self.assertEqual(state.supply,1)
                for _ in range(8):self.assertEqual(proof.callback()(r.emissions[0]),qualified)
                self.assertEqual(backend.calls,1)
                current['software']={'codec':recipes.LEGACY}
                with self.assertRaises(QualificationHold):proof.callback()(r.emissions[0])
                self.assertEqual(backend.calls,1)
                # Carry the actually emitted case/data through the original S4 wire.
                x=released_build(r,cohort=cohort)
                self.assertEqual((x.case,x.data_ref),(r.cases[0],r.data))
                matrix=[[0]*5 for _ in range(5)];matrix[1][0]=1
                f=Fixture(case_value=x,matrix=matrix,scope_capture=capture);refs=references(f,'B1')
                result=f.interpret();self.assertFalse(result.holds,result.holds)
                ir=f.record_interpretation(result)
                context=f.context(references=refs.registry,reference_policy=refs.context.reference_policy)
                assessed=a.Adjudicator().assess(ir,refs.truth,refs.warrant,refs.basis,a.RULE,context)
                self.assertFalse(assessed.holds,assessed.holds)
                self.assertEqual((assessed.rows[0]['truth'],assessed.rows[0]['warrant']),('yes','yes'))

    def test_publication_loss_and_partial_staging_keep_original_operation(self):
        import publication_case
        from continuous_release_case import Released
        for loss in ('publication_after_commit','publication_after_stage'):
            with tempfile.TemporaryDirectory(prefix='crucis-r04-loss-') as tmp:
                r=Released(Path(tmp),loss=loss,record_codec=C,family=recipes.COLLIDER,count=1,total_slots=1)
                self.assertNotEqual(r.out.state,'completed');self.assertEqual(r.emissions,[])
                packet=publication_case.packet(r.env,r.plan.value,r.group,r.transmission)
                fresh,original=publication_case.reopen(packet)
                if loss=='publication_after_commit':
                    admitted=fresh.admit(original,group=r.group);self.assertEqual(admitted.state,'completed',admitted.issues)
                    replay=fresh.issue(admitted.value,transmission=r.transmission)
                    self.assertEqual(replay.state,'partial');self.assertIsNone(replay.value.token.runtime_permit)
                    r.env=fresh;r.finish();self.assertEqual(r.qualify(r.emissions[0])[1],'test_fixture')
                    with fresh.store._db() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM publications').fetchone()[0],1)
                else:
                    with fresh.store._db() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM publications').fetchone()[0],0)
                    found=fresh.run(fresh.lookup_request(r.plan.value.command,r.draft,r.publication_id))
                    self.assertEqual(found.state,'completed',found.issues)
                    self.assertEqual(r.emissions,[])

    def test_restricted_material_is_not_a_full_emission_pass(self):
        from continuous_release_case import Released
        with tempfile.TemporaryDirectory(prefix='crucis-r04-restricted-') as tmp:
            r=Released(Path(tmp),record_codec=C,family=recipes.COLLIDER,count=1,total_slots=2)
            read=r.f.read();visible=tuple(v for v in read.views if v.package_id!=r.seed['package_id'])
            restricted=replace(read,views=visible,access=api.supplied_read(v.package_id for v in visible))
            result,_,_,_=packages.assess_captured(r.certificates[0],restricted,record_codec=C)
            self.assertEqual(dict(result.facets)['tape_derivation'],'unresolved')
            self.assertTrue(all(value=='verified' for key,value in result.facets if key!='tape_derivation'))
            with self.assertRaisesRegex(ExecutionError,'fixture_seed_not_study_input'):
                packages.verify_emission(r.emissions[0],read,commit=r.commit,accepted_checker=r.checker,scope='development_input',record_codec=C)
            from continuous_population_case import population
            _,cohort,_,_,_=population(r)
            state=supply.verify_cohort(cohort,r.f.read(),qualify_emission=r.qualify,scope='test_fixture',record_codec=C)
            self.assertEqual(dict(state.counts),{'held':1,'released':1})

    def test_projection_parser_and_leakage_boundary(self):
        from crucis_causal.systems.copilot_canned_worker import validate_controlled_input,ProtocolHold
        _,t,_=fixture(0)
        for family in FAMILIES:
            c=numeric.produce(t,family=family,profile=recipes.DIVERSE)
            bundle=inputs.compose(c.csv,scope='test_fixture',profile=recipes.DIVERSE)
            self.assertEqual([name for name,_ in bundle.files],['input.csv'])
            metadata=json.loads(bundle.metadata)
            self.assertEqual(set(metadata),{'columns','input_profile','rows'})
            self.assertFalse(any(word.encode() in bundle.metadata for word in ('seed','source_model','uniform_','proof')))
            with self.assertRaises(ExecutionError):inputs.require_dispatchable(bundle,'development_input',profile=recipes.DIVERSE)
            parsed=[[float(v) for v in row] for row in inputs.guard_csv(c.csv,profile=recipes.DIVERSE)]
            kw={'input_sha256':sha256(c.csv).hexdigest(),'normal_return':True,'complete':True,'profile':recipes.DIVERSE}
            self.assertEqual(inputs.check_parser(c.csv,parsed,**kw),'verified')
            self.assertEqual(inputs.check_parser(c.csv,parsed,**{**kw,'normal_return':False}),'unresolved')
            parsed[0][0]+=float(records.QUANTUM)
            self.assertEqual(inputs.check_parser(c.csv,parsed,**kw),'rejected')
            # The existing native worker has no v4 wire admission yet. Preserve
            # that actual boundary for the later native-preparation review.
            with self.assertRaises(ProtocolHold):validate_controlled_input(c.csv,metadata)


if __name__=='__main__':unittest.main()
