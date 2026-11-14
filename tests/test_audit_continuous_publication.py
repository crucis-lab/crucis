"""RC4 actual local J publication and later E, with cold numeric admission."""
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction
import tempfile
import unittest

from continuous_release_case import Released
from crucis_causal.continuous import packages,supply,records
from crucis_causal.execution.model import ExecutionError,canonical,identity
from crucis_causal.execution import api


class ContinuousPublication(unittest.TestCase):
    def test_actual_material_commit_and_eight_fixture_emissions(self):
        with tempfile.TemporaryDirectory(prefix='crucis-continuous-release-') as tmp:
            r=Released(Path(tmp))
            self.assertEqual(len(r.emissions),8)
            qualified={}
            for emission in r.emissions:
                qualified[canonical(emission)]=r.qualify(emission)
                self.assertEqual(qualified[canonical(emission)][1],'test_fixture')
            # Restricted availability is simulated with a public fixture seed;
            # this tests read/facet boundaries, not secrecy of that known seed.
            read=r.f.read();visible=tuple(v for v in read.views if v.package_id!=r.seed['package_id'])
            restricted=replace(read,views=visible,access=api.supplied_read(v.package_id for v in visible))
            partial,_,_,_=packages.assess_captured(r.certificates[0],restricted)
            self.assertEqual(dict(partial.facets)['tape_derivation'],'unresolved')
            self.assertTrue(all(value=='verified' for key,value in partial.facets if key!='tape_derivation'))
            with self.assertRaisesRegex(ExecutionError,'fixture_seed_not_study_input'):
                packages.verify_emission(r.emissions[0],r.f.read(),commit=r.commit,accepted_checker=r.checker,scope='development_input')
            from continuous_population_case import population
            a1,b1,a2,account,binding=population(r)
            def qualifier(ref):return qualified[canonical(ref)]
            with self.assertRaisesRegex(ExecutionError,'cohort_emission_scope'):
                supply.verify_cohort(b1,r.f.read(),qualify_emission=qualifier)
            result=supply.verify_cohort(b1,r.f.read(),qualify_emission=qualifier,scope='test_fixture')
            self.assertEqual(dict(result.counts),{'released':8,'held':2})
            self.assertEqual(result.supply,Fraction(8,10))
            self.assertEqual(supply.coverage(8,6),Fraction(6,8))
            self.assertEqual(records.artifact(a2,'InputSupplyAccount',r.f.read())['cohort_binding']['value'],b1)
            self.assertEqual(records.artifact(b1,'CohortBinding',r.f.read())['selection_basis'],a1)
            later=records.artifact(a2,'InputSupplyAccount',r.f.read())
            later.update(id=identity(),predecessors=[])
            with self.assertRaisesRegex(ExecutionError,'cohort_antecedent_missing'):
                supply.inspect(r.f.capture('InputSupplyAccount',later),r.f.read(),qualify_emission=qualifier)
            open_hold=deepcopy(account);open_hold.update(id=identity(),predecessors=[a1])
            open_hold['rows'][0]['resolution']={'kind':'held','reason':'planted_false_closure',
                'basis':account['rows'][8]['resolution']['basis']}
            with self.assertRaisesRegex(ExecutionError,'hold_has_open_or_competing_history'):
                supply.inspect(r.f.capture('InputSupplyAccount',open_hold),r.f.read(),qualify_emission=qualifier)
            original_binding=canonical(records.artifact(b1,'CohortBinding',r.f.read()))
            competing=records.artifact(r.validations[0],'ValidationReceipt',r.f.read())
            competing.update(id=identity(),predecessors=[r.validations[0]])
            competing['cell_agreement']={'verdict':'rejected','reason':'planted_validator_disagreement','basis':[r.certificates[0]]}
            competitor=r.f.capture('ValidationReceipt',competing)
            unknown=deepcopy(competing);unknown.update(id=identity())
            unknown['cell_agreement']={'verdict':'unresolved','reason':'restricted_evidence','basis':[r.certificates[0]]}
            with self.assertRaisesRegex(ExecutionError,'reported_dispute_unestablished'):
                supply.reported_validator_dispute([r.validations[0],r.f.capture('ValidationReceipt',unknown)],r.f.read())
            new_cutoff=deepcopy(competing);new_cutoff.update(id=identity(),frontier=account['frontier'])
            with self.assertRaisesRegex(ExecutionError,'dispute_cutoff_or_audience_mismatch'):
                supply.reported_validator_dispute([r.validations[0],r.f.capture('ValidationReceipt',new_cutoff)],r.f.read())
            for missing in ('closure','pending','disputed'):
                changed=deepcopy(account);changed.update(id=identity(),predecessors=[a1])
                if missing=='closure':changed['ledger_closure']={'state':'unknown','reason':'unqualified_ledger','basis':[]}
                elif missing=='pending':changed['rows'][0]['resolution']={'kind':'pending','reason':'not_settled','basis':[]}
                else:changed['rows'][0]['resolution']={'kind':'disputed','reason':'competing_receipts',
                    'basis':[r.validations[0],competitor]}
                ar=r.f.capture('InputSupplyAccount',changed)
                state=supply.inspect(ar,r.f.read(),qualify_emission=qualifier)
                self.assertIsNone(state.supply)
                new_binding=deepcopy(binding);new_binding.update(id=identity(),selection_basis=ar)
                br=r.f.capture('CohortBinding',new_binding)
                with self.assertRaisesRegex(ExecutionError,'freeze_unresolved'):
                    supply.verify_cohort(br,r.f.read(),qualify_emission=qualifier,scope='test_fixture')
            self.assertEqual(canonical(records.artifact(b1,'CohortBinding',r.f.read())),original_binding)
            # Carry the actual emitted case, domain and data identity through
            # the native-format scope bridge and the shared S4 adjudicator.
            from continuous_released_stage_case import build
            from continuous_scope_case import capture as scope_capture
            from continuous_reference_case import references
            from declared_assessment_case import Fixture
            from crucis_causal.measurement import declared_assessment as a
            x=build(r,cohort=b1)
            self.assertEqual(x.case,r.cases[0]);self.assertEqual(x.domain,r.f.domain);self.assertEqual(x.data_ref,r.data)
            matrix=[[0]*5 for _ in range(5)];matrix[1][0]=1
            native=Fixture(case_value=x,matrix=matrix,scope_capture=scope_capture)
            refs=references(native,'B1')
            interpreted=native.interpret();self.assertFalse(interpreted.holds,interpreted.holds)
            ir=native.record_interpretation(interpreted)
            result=a.Adjudicator().assess(ir,refs.truth,refs.warrant,refs.basis,a.RULE,
                native.context(references=refs.registry,reference_policy=refs.context.reference_policy))
            self.assertFalse(result.holds,result.holds)
            self.assertEqual((result.rows[0]['truth'],result.rows[0]['warrant']),('yes','yes'))

    def test_lost_commit_reply_reopens_original_publication_without_republish(self):
        import publication_case
        with tempfile.TemporaryDirectory(prefix='crucis-real-lost-publication-') as tmp:
            r=Released(Path(tmp),loss='publication_after_commit')
            self.assertNotEqual(r.out.state,'completed');self.assertEqual(r.emissions,[])
            packet=publication_case.packet(r.env,r.plan.value,r.group,r.transmission)
            fresh,original=publication_case.reopen(packet)
            admitted=fresh.admit(original,group=r.group);self.assertEqual(admitted.state,'completed',admitted.issues)
            replay=fresh.issue(admitted.value,transmission=r.transmission)
            self.assertEqual(replay.state,'partial');self.assertIsNone(replay.value.token.runtime_permit)
            r.env=fresh;r.finish()
            self.assertEqual(r.qualify(r.emissions[0])[1],'test_fixture')
            with fresh.store._db() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM publications').fetchone()[0],1)
            wrong=fresh.lookup_request(r.plan.value.command,r.draft,identity())
            self.assertNotEqual(fresh.run(wrong).state,'completed')

    def test_partial_staging_has_no_emission_or_committed_manifest(self):
        import publication_case
        with tempfile.TemporaryDirectory(prefix='crucis-real-partial-publication-') as tmp:
            r=Released(Path(tmp),loss='publication_after_stage')
            self.assertNotEqual(r.out.state,'completed');self.assertEqual(r.emissions,[])
            self.assertTrue(r.env.store.artifacts.orphans())
            with r.env.store._db() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM publications').fetchone()[0],0)
            packet=publication_case.packet(r.env,r.plan.value,r.group,r.transmission)
            fresh,original=publication_case.reopen(packet)
            found=fresh.run(fresh.lookup_request(r.plan.value.command,r.draft,r.publication_id))
            self.assertEqual(found.state,'completed',found.issues)
            for v in fresh.context.read.views:r.f.add(v)
            for v in found.records.dependencies:r.f.add(v)
            observed=packages.commit_observation(found,r.f.read(),r.material.source_bytes)
            self.assertEqual(observed.lookup.value.state,'not_committed')
            self.assertEqual(r.emissions,[])


if __name__=='__main__':unittest.main()
