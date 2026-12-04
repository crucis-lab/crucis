"""QDA-01..06 bounded software controls, not new scientific study subjects."""
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction as F
import json
import io
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from uuid import uuid4

import numpy as np
from crucis_causal.execution.model import ExecutionError, canonical, digest
from crucis_causal.execution.store import ArtifactStore
from crucis_causal.q1_study.budget import Ledger, Liability
from crucis_causal.q1_study.runtime import Counter, Envelope
from crucis_causal.q1_diagnostics import accounts, boundaries, measurement, profiles, references, reporting, runplan, screen, sources
from crucis_causal.q1_diagnostics.runner import OneRequest, NativeParseError, NeedsExternalResponse, binding
from crucis_causal.q1_diagnostics.storage import Retention
from test_audit_q1_diagnostics import blob


def ref(kind):
    return {'binding':'external','package_id':str(uuid4()),'target':str(uuid4()),'target_type':kind}


def observed(state='known'):
    return {'state':state,'observations':[blob()] if state == 'known' else [blob(),blob()] if state == 'conflicting' else [],'reason':'controlled'}


def opportunity():
    return {'format':{'name':'crucis.qda.opportunity','version':'1.0.0'},'key':'op1','study':'qda',
            'unit':'SCM1','case':'case1','product':'controlled','question':'E1',
            'cutoff':ref('s3.frontier'),'audience':ref('s3.audience'),
            'input':observed(),'reference':observed(),'prefix':observed(),
            'eligibility':'held','qualifications':[],'predecessor':None}


class RuntimeFixture:
    def __init__(self, root, *, response=b'{"answer":"A"}', parser=None, transport=None, cost=0, quote=0, component=None, request=None):
        self.calls=[]; self.root=Path(root)
        prior=self.root/'prior.sqlite'
        with sqlite3.connect(prior) as db:
            db.execute('PRAGMA journal_mode=DELETE')
            db.execute('CREATE TABLE runs(id TEXT PRIMARY KEY,binding TEXT,cap INTEGER,known INTEGER,unknown INTEGER,state TEXT,evidence TEXT)')
        db.close()
        self.ledger=Ledger.create(self.root/'ledger.sqlite',prior,hard=1000,soft=500)
        self.component=component or boundaries.Component('controlled_component','E1',digest(b'controlled source'),
            lambda state,packet:{'model':'controlled','prompt':packet}, parser or (lambda raw:json.loads(raw)))
        self.request=request or {'model':'controlled','prompt':'fixed context'}
        self.binding=binding('branch1',self.request,self.component,counter_path=self.root/'counter.sqlite')
        self.envelope=Envelope('qda.component.1.'+self.binding,'controlled_fixture',1,0,2048,
            480_000_000_000,570_000_000_000,600_000_000_000,30_000_000_000,1048576)
        self.counter=Counter.create(self.root/'counter.sqlite',self.envelope)
        self.store=ArtifactStore(self.root/'artifacts')
        retention_envelope=replace(self.envelope,profile='qda.retention.1.fixture',requests=16,bytes=2*1048576)
        self.retention=Retention(Counter.create(self.root/'retention.sqlite',retention_envelope),retention_envelope,self.store,lambda:1)
        self.ledger.reserve('branch1',self.binding,100,expected_prior=self.ledger.inspect()['prior_binding'])
        def send(request):
            self.calls.append(request)
            if transport:return transport(request)
            return {'raw':response,'reported_cost_microUSD':cost}
        self.runner=OneRequest(branch='branch1',request=self.request,component=self.component,counter=self.counter,
            envelope=self.envelope,store=self.store,ledger=self.ledger,financial_key='branch1',physical_send=send,
            elapsed_ns=lambda:1,quote=lambda request,envelope:quote,retention=self.retention,uncertainty_limit_microUSD=1000)


class AccountCases(unittest.TestCase):
    def test_exact_opportunity_and_unknown_are_preserved(self):
        x=opportunity();x['reference']=observed('unknown')
        self.assertEqual(accounts.opportunity(x)['reference']['state'],'unknown')
        x['eligibility']='eligible'
        with self.assertRaises(ExecutionError):accounts.opportunity(x)

    def test_conflicting_observations_are_plural_not_latest_wins(self):
        x=opportunity();x['reference']=observed('conflicting')
        self.assertEqual(len(accounts.opportunity(x)['reference']['observations']),2)
        x['reference']['observations'].pop()
        with self.assertRaises(ExecutionError):accounts.opportunity(x)

    def test_revisions_do_not_add_independent_units(self):
        a=opportunity();b=deepcopy(a);b['key']='op2';b['predecessor']=blob();b['cutoff']=ref('s3.frontier')
        self.assertTrue(accounts.revised(a,b)['same_scientific_unit'])
        self.assertEqual(len(accounts.inventory([a,b])['declared_units']),1)
        b['case']='other'
        with self.assertRaises(ExecutionError):accounts.revised(a,b)

    def test_wrong_reference_type_unknown_fields_and_duplicate_revision_reject(self):
        x=opportunity();x['cutoff']=ref('s3.audience')
        with self.assertRaises(ExecutionError):accounts.opportunity(x)
        x=opportunity();x['extra']=False
        with self.assertRaises(ExecutionError):accounts.opportunity(x)
        x=opportunity()
        with self.assertRaises(ExecutionError):accounts.inventory([x,x])

    def test_fixed_denominators_keep_failed_and_unrun_slots(self):
        from crucis_causal.q1_diagnostics.selection import population
        result=population(['a','b','c'],{'a':'native_failure','b':'unknown_effect'})
        self.assertEqual(result['intended'],3);self.assertEqual(result['counts']['planned'],1)
        with self.assertRaises(ExecutionError):population(['a'],{'b':'complete'})

    def test_actual_content_store_retains_old_and_new_cutoffs(self):
        with tempfile.TemporaryDirectory() as root:
            store=ArtifactStore(root);a=opportunity();b=deepcopy(a);b['key']='later'
            x,y=accounts.retain(a,store),accounts.retain(b,store)
            self.assertEqual(store.read(x),canonical(a));self.assertNotEqual(x,y)


class SourceCases(unittest.TestCase):
    def test_all_six_controls_are_explicit_not_official_family_draws(self):
        for family in sources.FAMILIES:
            s,z,x=sources.fixture(family)
            self.assertEqual(s['provenance'],'controlled_fixture');self.assertTrue(np.isfinite(x).all())
            np.testing.assert_array_equal(x,sources.evaluate(s,z))
            self.assertFalse(references.wiring(s)['causal_activity_established'])

    def test_linear_equations_match_independent_scalar_recursion(self):
        s,z,x=sources.fixture('lg');oracle=[]
        for row in z:
            result=[]
            for i,noise in enumerate(row):result.append((.7*result[-1] if i else 0)+.4*noise)
            oracle.append(result)
        np.testing.assert_allclose(x,oracle,rtol=0,atol=1e-15)

    def test_piecewise_sigmoid_and_quadratic_against_scalar_equations(self):
        from math import tanh
        s,z,_=sources.fixture('lg',rows=3)
        s['domain']=s['domain'][:2];s['order']=s['order'][:2];s['nodes']=s['nodes'][:2];s['family']='gauntlet';z=z[:,:2]
        for kind,extra,calc in [('quadratic',{},lambda a:a*a),('absolute',{},abs),
            ('piecewise',{'knot':.1,'left':.4,'right':1.2},lambda a:(a-.1)*(.4 if a < .1 else 1.2)),
            ('sigmoid',{'rate':.8},lambda a:tanh(.8*a))]:
            t=deepcopy(s);t['nodes'][1]['mean']={'kind':kind,'parameters':{'weights':[.7],'offset':0.,**extra}}
            x=sources.evaluate(t,z)
            np.testing.assert_allclose(x[:,1],[calc(.7*a)+.4*b for a,b in zip(x[:,0],z[:,1])],rtol=0,atol=1e-15)

    def test_numerical_mapping_and_label_permutation_commute(self):
        s,z,x=sources.fixture('anm');order=list(reversed(s['domain']))
        raw,receipt=sources.observe(x,s['domain'],order,standardize=True)
        rows=np.array([[float(v) for v in line.split(',')] for line in raw.decode().splitlines()[1:]])
        self.assertTrue(references.mapping(x,rows,receipt)['numeric_mapping_checked'])
        graph=[[int((a,b) in references.wiring(s)['directed_wiring']) for b in order] for a in order]
        self.assertTrue(references.check_graph(s,graph,order)['wiring_matches'])
        graph[0][0]=1
        with self.assertRaises(ExecutionError):references.check_graph(s,graph,order)

    def test_cycle_wrong_shape_noise_and_nonfinite_hold(self):
        s,z,_=sources.fixture('lg');s['nodes'][0]['parents']=['X4']
        with self.assertRaises(ExecutionError):sources.validate(s)
        s,z,_=sources.fixture('lg');z[0,0]=float('nan')
        with self.assertRaises(ExecutionError):sources.evaluate(s,z)
        with self.assertRaises(ExecutionError):sources.fixture('lg',rows=600)
        s['nodes'][0]['noise']='unknown-law'
        with self.assertRaises(ExecutionError):sources.validate(s)

    def test_reference_identity_and_uncertain_activity_withhold(self):
        checks=dict.fromkeys(('source_identity','domain_mapping','semantic_target','causal_activity','numerical_observation'),'passed')
        checks['causal_activity']='unknown'
        result=references.applicability(subject='a',reference_subject='a',question='adjacency',reference_question='adjacency',checks=checks)
        self.assertEqual(result['state'],'held')
        with self.assertRaises(ExecutionError):references.applicability(subject='a',reference_subject='b',question='x',reference_question='x',checks=checks)


class PlanningCases(unittest.TestCase):
    def test_incomplete_menu_retains_upper_uncertainty(self):
        rows={('a','pc_fisherz'):{'state':'complete','utility':(F(1,2),F(1,2)),'receipt':blob()}}
        out=screen.collect(['a'],rows)
        self.assertEqual(out['intended'],4);self.assertEqual(out['menus']['a']['upper'],1)
        rows[('a','ges')]={'state':'native_failure','utility':(0,0),'receipt':blob()}
        with self.assertRaises(ExecutionError):screen.collect(['a'],rows)

    def test_fixed_menu_and_48_fit_slots(self):
        self.assertEqual(len(screen.plan(['c%d'%i for i in range(12)])['slots']),48)
        with self.assertRaises(ExecutionError):screen.plan(['a'],methods=['PC'])

    def test_pilot_eight_requests_and_nested_repetitions(self):
        out=runplan.plan(['E1case','E2case'])
        self.assertEqual(len(out['slots']),8);self.assertEqual(out['requests_per_branch'],1)
        self.assertFalse(out['scientific_units_inferred']);self.assertFalse(out['dispatch_authorized'])

    def test_financial_caps_include_predecessor_unknowns(self):
        result=runplan.financial([Liability('prior',72_939_553,0,0,'receipt')],tier='pilot',actual_max_request_microUSD=150000)
        self.assertEqual(result['actual_request_cover'],1_200_000)
        self.assertFalse(result['spending_authority_conferred'])
        with self.assertRaises(ExecutionError):runplan.financial([],tier='pilot',actual_max_request_microUSD=4_000_000)

    def test_no_effect_pair_can_meet_checkpoint_but_not_authorize_expansion(self):
        row={'interpretable_pair':True,'information_difference':True,'costs_closed':True,'local_effects_closed':True,'receipt':blob()}
        result=runplan.expansion({'E1':row,'E2':row})
        self.assertFalse(result['positive_effect_required']);self.assertFalse(result['next_tier_authorized'])

    def test_readiness_needs_every_actual_receipt(self):
        gates={name:{'state':'qualified','receipt':blob()} for name in runplan.GATES}
        self.assertEqual(runplan.readiness(gates)['state'],'ready_for_authority_review')
        gates['source_reference']={'state':'unperformed','receipt':None}
        self.assertEqual(runplan.readiness(gates)['state'],'held')

    def test_heldout_preparation_stays_unassigned(self):
        slots=profiles.heldout_roster();self.assertEqual(len(slots),24)
        self.assertTrue(all(x['assignment'] is None and x['candidate_output'] is None for x in slots))
        self.assertEqual(profiles.inspect('E3','matmcd')['declared_support'],'held')

    def test_unsupported_abstention_is_not_negative_or_empty_answer(self):
        x=boundaries.e3_request(native_request={'prompt':'original'},path=['prompt'],supports_abstention=False)
        self.assertEqual(x['state'],'held');self.assertIsNone(x['request'])
        x=boundaries.e3_request(native_request={'prompt':'original'},path=['prompt'],supports_abstention=True)
        self.assertIn('insufficient information',x['request']['prompt'])

    def test_e4_preserves_actual_world_and_no_finite_warrant_claim(self):
        a={'world':blob(),'prefix':blob(),'question':'direction','action':blob(),'observation':blob(),'receipt':blob()}
        b=deepcopy(a);b['action']=blob();b['observation']=blob()
        self.assertFalse(boundaries.e4_observation_pair(a,b)['finite_sample_warrant_established'])
        b['world']=blob()
        with self.assertRaises(ExecutionError):boundaries.e4_observation_pair(a,b)


class SenderCases(unittest.TestCase):
    def fixture(self,**kw):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);return RuntimeFixture(tmp.name,**kw)

    def test_exactly_one_entry_and_cold_recovery_without_reexecution(self):
        f=self.fixture();result=json.loads(f.runner.execute())
        self.assertEqual(result['state'],'parsed');self.assertEqual(len(f.calls),1)
        self.assertEqual(f.runner.recover()['state'],'retained_result')
        with self.assertRaises(ExecutionError):f.runner.execute()
        self.assertEqual(len(f.calls),1)

    def test_lost_reply_keeps_full_unknown_cover_and_cannot_retry(self):
        def lost(_):raise OSError('controlled lost reply')
        f=self.fixture(transport=lost)
        result=json.loads(f.runner.execute());self.assertEqual(result['state'],'reply_unobserved')
        self.assertEqual(f.ledger.inspect()['new_cover'],100)
        self.assertIsNone(f.runner.recover()['result'][0]['response_base64'])
        with self.assertRaises(ExecutionError):f.runner.execute()
        self.assertEqual(len(f.calls),1)

    def test_parse_failure_is_distinct_and_preserves_raw_reply(self):
        def bad(_):raise NativeParseError()
        f=self.fixture(response=b'not JSON',parser=bad)
        result=json.loads(f.runner.execute());self.assertEqual(result['state'],'parse_failure')
        self.assertIsNotNone(result['response_base64']);self.assertEqual(f.ledger.inspect()['new_cover'],0)

    def test_parser_needing_external_reply_stops_at_component_cutoff(self):
        def another(_):raise NeedsExternalResponse()
        f=self.fixture(parser=another)
        self.assertEqual(json.loads(f.runner.execute())['state'],'needs_external_response')
        self.assertEqual(len(f.calls),1)

    def test_bad_bill_retains_body_and_full_cover_as_auditor_fault(self):
        f=self.fixture(cost=101)
        result=json.loads(f.runner.execute());self.assertEqual(result['state'],'auditor_fault')
        self.assertIsNotNone(result['response_base64']);self.assertEqual(f.ledger.inspect()['new_cover'],100)

    def test_quote_and_changed_request_hold_before_entry(self):
        f=self.fixture(quote=101)
        with self.assertRaises(ExecutionError):f.runner.execute()
        self.assertEqual(f.counter.snapshot(),());self.assertEqual(f.calls,[])
        f=self.fixture();f.runner.request['prompt']='changed'
        with self.assertRaises(ExecutionError):f.runner.execute()
        self.assertEqual(f.calls,[])

    def test_result_install_then_settlement_loss_recovers_same_body(self):
        f=self.fixture();original=f.ledger.settle
        def lost(*a,**k):raise OSError('controlled settlement boundary')
        f.ledger.settle=lost
        with self.assertRaises(OSError):f.runner.execute()
        f.ledger.settle=original
        result=f.runner.reconcile_settlement();self.assertEqual(len(f.calls),1)
        self.assertFalse(result['provider_invoice_verified']);self.assertEqual(f.ledger.inspect()['new_cover'],0)

    def test_inherited_profile_cannot_be_silently_relabelled_live(self):
        f=self.fixture()
        with self.assertRaises(ExecutionError):
            OneRequest(branch='branch1',request=f.request,component=f.component,counter=f.counter,
                envelope=replace(f.envelope,purpose='main_study'),store=f.store,ledger=f.ledger,
                financial_key='branch1',physical_send=lambda _:None,elapsed_ns=lambda:1,quote=lambda *a:0,retention=f.retention)

    def test_credentials_are_rejected_before_capture(self):
        with self.assertRaises(ExecutionError):boundaries.no_credentials({'nested':[{'Authorization':'not a real key'}]})


class MeasurementCases(unittest.TestCase):
    def test_lineage_ports_use_actual_S4_S5_S6_record_contracts(self):
        from test_audit_reporting_selection import actual_private,account
        from crucis_causal.measurement import codec as codec4,resolution as resolution4
        from crucis_causal.finding import codec as codec5,resolution as resolution5
        from crucis_causal.execution.api import supplied_read
        snapshot,supplied,_,report_ref,_=actual_private()
        measurement_raw=supplied['measurement.reporting'];measurement_doc=json.loads(measurement_raw)
        view4=resolution4.resolve(codec4.inspect(measurement_raw),supplied,
            supplied_read({measurement_doc['snapshot_id'],*supplied}))
        refs={}
        for role,kind in (('question','s4.question_instance'),('scope','s4.scope'),('calculation','s4.calculation'),('result','s4.result')):
            row=next(r for r in measurement_doc['records'] if r['kind']==kind)
            refs[role]={'reference':{'ref_kind':'local','target_id':row['id'],'expected_contract':row['contract']},'anchor':None}
        finding_raw=next(raw for raw in supplied.values() if json.loads(raw)['format']['name']==codec5.FORMAT)
        finding_doc=json.loads(finding_raw)
        view5=resolution5.resolve(codec5.inspect(finding_raw),supplied,
            supplied_read({finding_doc['snapshot_id'],*supplied}))
        row=next(r for r in finding_doc['records'] if r['kind']=='s5.assessment')
        refs['finding']={'reference':{'ref_kind':'local','target_id':row['id'],'expected_contract':row['contract']},'anchor':None}
        refs['report']={'reference':report_ref,'anchor':None}
        result=reporting.lineage(measurement=view4,finding=view5,report=account(snapshot,supplied),references=refs)
        self.assertEqual(set(result['roles']),{'question','scope','calculation','result','finding','report'})
        self.assertFalse(result['semantic_closure_established']);self.assertFalse(result['public_release_authorized'])

    def test_truth_warrant_and_unknown_masks_are_independent(self):
        result=measurement.component_judgments(['a'],{'a':'yes'},{'a':'no'},{'a':'indeterminate'})
        self.assertEqual(result['truth'].matched,0);self.assertEqual(result['truth'].judged,('a',))
        self.assertEqual(result['warrant'].judged,());self.assertFalse(result['final_graph_effect_established'])

    def test_actual_s4_recording_and_recovery_delegates_to_existing_journal(self):
        from test_audit_measurement_work import work_fixture,work_inputs,PLAN
        from crucis_causal.measurement import Coordinator
        view,evaluator,calls=work_inputs()
        with work_fixture() as (_,journal,account,context):
            owner=Coordinator(journal,account,context,[evaluator])
            work,record=measurement.record_calculation(owner,PLAN,'qda-measurement-control',view)
            self.assertEqual(record.state,'committed')
            self.assertEqual(owner.recover(work.invocation_id,work.basis_digest).state,'recorded')
            self.assertEqual(calls,['covered','judged_count'])

    def test_correction_reopens_only_actual_dependents(self):
        out=reporting.affected({'input':(),'ref':(),'number':('input','ref'),'chart':('number',),'separate':('input',)},('ref',))
        self.assertEqual(out['reopen'],('chart','number','ref'))
        self.assertIn(('separate',('input',)),out['unaffected'])


class ExtendedConformance(unittest.TestCase):
    def test_counter_rebinding_and_completion_override_hold_before_entry(self):
        with tempfile.TemporaryDirectory() as root:
            f=RuntimeFixture(root)
            other=Counter.create(Path(root)/'other-counter.sqlite',f.envelope)
            with self.assertRaises(ExecutionError):
                OneRequest(branch='branch1',request=f.request,component=f.component,counter=other,
                    envelope=f.envelope,store=f.store,ledger=f.ledger,financial_key='branch1',
                    physical_send=lambda _:None,elapsed_ns=lambda:1,quote=lambda *a:0,retention=f.retention)
            self.assertEqual(other.snapshot(),());self.assertEqual(f.calls,[])
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ExecutionError):RuntimeFixture(root,request={'max_tokens':2049})

    def test_wrong_S3_subject_holds_before_arguments_or_send(self):
        from types import SimpleNamespace
        from crucis_causal.q1_diagnostics.runner import Mechanics
        with tempfile.TemporaryDirectory() as root:
            f=RuntimeFixture(root);calls=[]
            m=Mechanics(f.runner,prepare_arguments=lambda *a:calls.append('prepared'),
                subject={k:ref(t) for k,t in (('request','s1.request'),('attempt','s1.attempt'),('scientific_binding','s2.run_binding'))})
            with self.assertRaises(ExecutionError):m.prepare(None,SimpleNamespace(entries=()),None)
            self.assertEqual(calls,[]);self.assertEqual(f.calls,[])

    def test_retention_cannot_write_distinct_bodies_under_one_allocation(self):
        with tempfile.TemporaryDirectory() as root:
            f=RuntimeFixture(root);allocation=f.retention.reserve(digest(b'allocation')['value'],100)
            pin=f.retention.put(allocation,b'first')
            self.assertEqual(f.retention.put(allocation,b'first'),pin)
            with self.assertRaises((OSError,ExecutionError)):f.retention.put(allocation,b'different')
            self.assertEqual(f.store.read(pin),b'first')
            self.assertEqual(f.retention.coverage()['reserved_byte_cover'],100)

    def test_stream_intake_checks_bytes_before_capture_and_cache_is_selection_bound(self):
        from crucis_causal.connections.model import Builder
        from crucis_causal.q1_diagnostics.inventory import capture_stream,ContentCache,opportunities
        builder=Builder('controlled stream');raw=b'preserved source';before=len(builder._records)
        with self.assertRaises(ExecutionError):capture_stream(builder,io.BytesIO(raw),digest(b'wrong'))
        self.assertEqual(len(builder._records),before)
        link=capture_stream(builder,io.BytesIO(raw),digest(raw))
        self.assertEqual(link['digest'],digest(raw))
        with self.assertRaises(ExecutionError):capture_stream(builder,io.BytesIO(raw),digest(raw),maximum=2)
        cache=ContentCache(entries=1,bytes=32);cache.put(digest(raw),{'field':'early'},b'early')
        self.assertIsNone(cache.get(digest(raw),{'field':'final'}))
        with self.assertRaises(ExecutionError):cache.put(digest(raw),{'field':'early'},b'changed')
        cache.put(digest(raw),{'field':'final'},b'final');self.assertIsNone(cache.get(digest(raw),{'field':'early'}))
        row=canonical(opportunity())+b'\n'
        self.assertEqual(len(list(opportunities(io.BytesIO(row)))),1)
        with self.assertRaises(ExecutionError):list(opportunities(io.BytesIO(row+row)))

    def test_packet_roundtrip_allows_its_declared_sample_size_integer(self):
        from crucis_causal.q1_diagnostics import packets,contracts
        raw=b'X,Y\n1,2\n2,3\n3,1\n'
        p=packets.e2_from_csv(raw,blob(raw),delivered=True)
        self.assertEqual(contracts.loads(canonical(p)),p)
        for bad in (b'{"x":1,"x":2}',b'{"x":1e999}',b'['*40+b'0'+b']'*40):
            with self.assertRaises(ExecutionError):contracts.loads_json(bad)

    def test_all_new_document_types_roundtrip_and_versions_hold(self):
        from crucis_causal.q1_diagnostics.documents import loads
        s,_,_=sources.fixture('lg')
        for value in (opportunity(),s,runplan.plan(['a','b'])):
            self.assertEqual(loads(canonical(value)),value)
            bad=deepcopy(value);bad['format']['version']='2.0.0'
            with self.assertRaises(ExecutionError):loads(canonical(bad))

    def test_recreation_candidate_is_reproducible_and_keeps_truth_out_of_csv(self):
        from crucis_causal.q1_diagnostics import recreation
        for family in sources.FAMILIES:
            a=np.random.Generator(np.random.PCG64(1701));b=np.random.Generator(np.random.PCG64(1701))
            sa=recreation.model(family,a,variables=5,purpose='controlled_fixture');sb=recreation.model(family,b,variables=5,purpose='controlled_fixture')
            self.assertEqual(sa,sb)
            x=recreation.realize(sa,a,rows=12,purpose='controlled_fixture');y=recreation.realize(sb,b,rows=12,purpose='controlled_fixture')
            self.assertEqual(x['candidate_csv'],y['candidate_csv'])
            self.assertNotIn(family,x['candidate_csv'].decode());self.assertFalse(x['scientific_admission_established'])

    def test_source_family_tag_cannot_hide_wrong_mechanism(self):
        s,_,_=sources.fixture('gauntlet');s['family']='lg'
        with self.assertRaises(ExecutionError):sources.validate(s)

    def test_shared_storage_cover_holds_before_physical_entry(self):
        with tempfile.TemporaryDirectory() as root:
            f=RuntimeFixture(root)
            other=digest(b'other allocation')['value'];f.retention.reserve(other,2*1048576)
            with self.assertRaises(ExecutionError):f.runner.execute()
            self.assertEqual(f.calls,[])
            self.assertEqual(f.retention.coverage()['reserved_byte_cover'],2*1048576)

    def test_admission_stops_on_uncertainty_and_auditor_fault(self):
        with tempfile.TemporaryDirectory() as root:
            f=RuntimeFixture(root);f.runner.uncertainty_limit=99
            with self.assertRaises(ExecutionError):f.runner.execute()
            self.assertEqual(f.calls,[])
        with tempfile.TemporaryDirectory() as root:
            f=RuntimeFixture(root,cost=101);f.runner.execute()
            self.assertTrue(f.ledger.inspect()['runs'][0][6].startswith('qda.auditor_fault.'))
            with self.assertRaisesRegex(ExecutionError,'auditor_fault'):f.runner.execute()

    def test_diagnosis_keeps_unresolved_rivals_and_requires_evidence_for_decisions(self):
        value={'format':{'name':'crucis.qda.diagnosis','version':'1.0.0'},'key':'d1','opportunity':'o1',
            'cutoff':ref('s3.frontier'),'behavior':'observed','mechanism':'proposed','evidence':[blob()],
            'alternatives':[{'key':'prompt','state':'unresolved','evidence':[],'limit':'not tested'}],
            'prediction':'counterfactual','observed_check':'recorded','uncertainty':'explicit',
            'safeguard_requirements':'candidate-visible premises','transfer_limits':'this boundary only','predecessor':None}
        self.assertFalse(reporting.technical_index([value])['Q2_guard_efficacy_established'])
        from crucis_causal.q1_diagnostics.documents import loads
        self.assertEqual(loads(canonical(value)),value)
        value['alternatives'][0]['state']='contradicted'
        with self.assertRaises(ExecutionError):reporting.diagnosis(value)


if __name__ == '__main__':unittest.main()
