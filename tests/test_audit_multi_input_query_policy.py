"""Q01/Q03: real captured queries and S2 role joins, no Native/model calls."""
from copy import copy, deepcopy
from dataclasses import replace
import unittest

from multi_input_window_case import window
from continuous_release_case import raw_capture
import declared_stage_case as fixture
from crucis_causal.q1_pilot import query_policy as q, multi_input_manifest as m
from crucis_causal.continuous import multi_input_records as wire
from crucis_causal.execution import codec, stage_records as stage, proof_records as core
from crucis_causal.execution.model import canonical, digest, qualified, known
from crucis_causal.experiments.model import contract as c2, source, unknown
from crucis_causal.connections.model import contract as c1


def captured(f, raw, fmt):
    return core.bound_blob(raw_capture(f, raw, fmt), f.read())


def query_window(original, minutes='5', *, cue_disposition='required', extra_cue=False):
    w=copy(original);w.x=copy(original.x);w.x.f=copy(original.x.f)
    f=w.x.f;f.views=dict(original.x.f.views);w.manifest=deepcopy(original.manifest)
    def resolve(ref):
        r,pid=stage.resolver_for(f.read()).record(ref,ref['package_id'])
        value=deepcopy(r['payload'])
        def qualify(v):
            if isinstance(v,dict):
                if v.get('binding')=='internal':return qualified(v,pid)
                return {k:qualify(x) for k,x in v.items()}
            if isinstance(v,list):return [qualify(x) for x in v]
            return v
        return qualify(value)
    for slot,doc in zip(w.manifest['workflow_slots'],w.manifest['documents']):
        condition=m.condition_key(slot['condition'],f.read())
        plan=__import__('json').loads(wire.resolver(f.read()).blob(slot['native_plan']))
        plan['native_query']=q.base_query(minutes)+plan['native_query'][len(q.QUERY):]
        query=captured(f,plan['native_query'].encode(),c1('text'))
        info=resolve(doc['entry']['information_policy']);cond=resolve(slot['condition'])
        run=resolve(slot['run']);trial=resolve(run['trial'])
        reader=stage.resolver_for(f.read())
        dependencies={v.package_id:v for v in reader.closure(slot['run']['package_id'])}
        dependencies[query['artifact']['package_id']]=f.views[query['artifact']['package_id']]
        writer,ctx=fixture.s2writer(tuple(dependencies.values()))
        with ctx.records.begin(ctx.author,ctx.clock) as tx:
            req=tx.add('requirement',{'predicate':c2('s2.supplied_payload'),'subjects':[query['artifact']],
                'parameters':[],'scope':deepcopy(cond['applies_to']),'source':source(ctx.author)})
            cue_body={'information':c2('crucis.initial_cue'),'recipient':unknown(),
                'domain':known(f.domain['variables']),'payload_requirement':known(req),'disposition':cue_disposition,
                'parameters':[],'scope':deepcopy(cond['applies_to']),'source':source(ctx.author)}
            cue=tx.add('channel_binding',cue_body)
            if extra_cue:info['channels']['members'].append(tx.add('channel_binding',cue_body))
            info['channels']['members'].append(cue);iref=tx.add('information_policy',info)
            cond['information']=iref;cref=tx.add('condition',cond)
            trial['condition']=cref;tref=tx.add('trial_slot',trial)
            run['trial']=tref;rref=tx.add('run_binding',run);tx.commit()
        view=f.add(codec.parse_snapshot(writer.view().source_bytes,fixture.L))
        for v in writer.base._views.values():f.add(codec.parse_snapshot(v.source_bytes,fixture.L))
        slot['run']=qualified(rref,view.package_id);slot['condition']=qualified(cref,view.package_id)
        doc['condition']=slot['condition'];doc['entry']['information_policy']=qualified(iref,view.package_id)
        slot['native_plan']=captured(f,canonical(plan),c1('octets'))
        policy=q.descriptor(minutes=minutes,native_source_digest=w.manifest['environment']['native_source']['content_digest'],condition=condition,query=query)
        slot['route']['policy']=captured(f,canonical(policy),q.FORMAT)
    return w


class QueryPolicy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=window(paid=True,profile=wire.PAID_BUDGET)
        cls.new=query_window(cls.old)

    def test_legacy_and_complete_eight_arm_query_binding(self):
        self.assertEqual(len(m.validate(self.old.manifest,self.old.x.f.read())),8)
        rows=m.validate(self.new.manifest,self.new.x.f.read())
        self.assertEqual(len(rows),8)
        self.assertTrue(all(r[-1]['native_query'].startswith(q.base_query('5')) for r in rows))

    def test_canonical_quantity_and_bounded_decoding(self):
        for n in ('0.000001','5','0.5','1440','10.000001'):q.base_query(n)
        for n in ('0','05','5.0','5.','+5','5e0',' 5','５','1440.1','0.0000001',5,True,'9'*17):
            with self.subTest(n=n),self.assertRaises(Exception):q.base_query(n)
        with self.assertRaises(Exception):q.loads(b'{' + b' ' * 65536 + b'}')
        with self.assertRaises(Exception):q.loads(b'{"schema":"x","schema":"x"}')
        with self.assertRaises(Exception):q.loads(b'{"x":NaN}')

    def test_changed_query_under_old_policy_and_mixed_bases_reject(self):
        v=deepcopy(self.new.manifest)
        v['workflow_slots'][0]['route']['policy']=self.old.manifest['workflow_slots'][0]['route']['policy']
        with self.assertRaisesRegex(Exception,'native_query_document_mismatch'):m.validate(v,self.new.x.f.read())
        other=query_window(self.old,'6')
        f=copy(self.new.x.f);f.views={**f.views,**other.x.f.views}
        v=deepcopy(self.new.manifest);v['workflow_slots'][0]=other.manifest['workflow_slots'][0];v['documents'][0]=other.manifest['documents'][0]
        with self.assertRaisesRegex(Exception,'mixed_bases'):m.validate(v,f.read())

    def test_descriptor_format_condition_source_and_payload_mismatches(self):
        f=copy(self.new.x.f);f.views=dict(f.views);original=self.new.manifest['workflow_slots'][0]['route']['policy']
        value=q.loads(wire.resolver(f.read()).blob(original))
        for field,wrong in (('condition','H1'),('unit','seconds'),('base_query','arbitrary'),('native_source_digest',digest(b'wrong')),
                            ('query',self.new.manifest['environment']['native_source'])):
            v=deepcopy(self.new.manifest);bad=deepcopy(value);bad[field]=wrong
            v['workflow_slots'][0]['route']['policy']=captured(f,canonical(bad),q.FORMAT)
            with self.subTest(field=field),self.assertRaises(Exception):m.validate(v,f.read())
        v=deepcopy(self.new.manifest);v['workflow_slots'][0]['route']['policy']=captured(f,canonical(value),{**q.FORMAT,'version':'2.0.0'})
        with self.assertRaisesRegex(Exception,'query_policy_version'):m.validate(v,f.read())

    def test_missing_dependencies_and_imported_read_budget_do_not_reset(self):
        f=copy(self.new.x.f);f.views=dict(f.views)
        slot=self.new.manifest['workflow_slots'][0];p=q.loads(wire.resolver(f.read()).blob(slot['route']['policy']))
        del f.views[p['query']['artifact']['package_id']]
        with self.assertRaises(Exception):m.validate(self.new.manifest,f.read())
        context=self.new.x.f.read();context=replace(context,limits=replace(context.limits,max_external_bytes='1024'))
        with self.assertRaises(Exception):m.validate(self.new.manifest,context)

    def test_same_bytes_wrong_S2_subject_reject(self):
        f=copy(self.new.x.f);f.views=dict(f.views);v=deepcopy(self.new.manifest)
        value=q.loads(wire.resolver(f.read()).blob(v['workflow_slots'][0]['route']['policy']))
        raw=wire.resolver(f.read()).blob(value['query'])
        value['query']=captured(f,raw,c1('text'))
        v['workflow_slots'][0]['route']['policy']=captured(f,canonical(value),q.FORMAT)
        with self.assertRaisesRegex(Exception,'query_subject'):m.validate(v,f.read())

    def test_optional_or_ambiguous_initial_cue_reject(self):
        for kwargs,reason in (({'cue_disposition':'permitted'},'cue_requirement'),({'extra_cue':True},'cue_cardinality')):
            v=query_window(self.old,**kwargs)
            with self.subTest(kwargs=kwargs),self.assertRaisesRegex(Exception,reason):m.validate(v.manifest,v.x.f.read())

    def test_new_policy_requires_the_paid_budget_profile(self):
        slot=self.new.manifest['workflow_slots'][0]
        with self.assertRaisesRegex(Exception,'query_policy_profile'):
            q.resolve(slot['route']['policy'],native_source=self.new.manifest['environment']['native_source'],
                condition='B0',information=self.new.manifest['documents'][0]['entry']['information_policy'],
                plan_query='',document=None,resolver=wire.resolver(self.new.x.f.read()),profile=None)


if __name__=='__main__':unittest.main()

from multi_input_isolation import load_tests
