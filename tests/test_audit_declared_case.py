"""Source-case drafts keep declarations distinct from passes and membership."""
import copy
from dataclasses import replace
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/'tests'))
import declared_stage_case as case
from crucis_causal.execution import stage_records as records
from crucis_causal.execution.model import qualified,reference
from crucis_causal.experiments.declared_case import CaseSpec,prepare
from crucis_causal.experiments.model import contract


class DeclaredCaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.x=case.build()

    def spec(self):
        x=self.x; resolver=records.resolver_for(x.read())
        views=tuple(v for v in resolver.closure(x.run['package_id']) if v.format['name'] in ('s1.connection_package','s2.experiment_package'))
        writer,context=case.s2writer(views)
        data=next(r for r in x.initial.records if r['record_type']=='s1.artifact_snapshot' and r['payload']['format'].get('value',{}).get('name')=='s1.csv')
        task,tpid=resolver.record(x.task,x.task['package_id'])
        definition,dpid=resolver.record(task['payload']['definition'],tpid)
        response,rpid=resolver.record(definition['payload']['response'],dpid)
        p=response['payload']
        deliverables=copy.deepcopy(p['deliverables'])
        from crucis_causal.execution.coordinator import relocate
        deliverables=relocate(deliverables,rpid)
        spec=CaseSpec({'namespace':'new-public-development','key':'declared-source-only'},x.domain['variables'],
            (qualified(reference(data['id'],'s1.artifact_snapshot'),x.initial.package_id),),contract('s2.static_snapshot'),
            contract('s2.discover_structure'),tuple(deliverables),qualified(p['coverage'],rpid),p['fulfillment_rule'])
        return writer,context,spec

    def test_new_case_uses_exact_supplied_evidence_without_qualification_claim(self):
        writer,context,spec=self.spec(); result=prepare(spec,context)
        self.assertEqual(result.state,'completed',result.diagnostics)
        revision=writer.get(result.value.case_revision)['payload']
        self.assertEqual(revision['evidence']['members'],list(spec.evidence))
        self.assertEqual(revision['exposure']['extent'],'not_examined')
        self.assertFalse(any(r['record_type'] in ('s2.assessment','s2.run_binding','s2.collection_membership') for r in result.additions.records))
        self.assertNotEqual(result.value.case_revision['target'],self.x.case['target'])

    def test_missing_domain_or_wrong_evidence_kind_rejects_atomically(self):
        for change in ({'domain':self.x.request},{'evidence':(self.x.domain['variables'],)}):
            writer,context,spec=self.spec(); before=set(writer._records)
            result=prepare(replace(spec,**change),context)
            self.assertEqual(result.state,'rejected'); self.assertEqual(set(writer._records),before)

    def test_empty_evidence_does_not_create_a_source(self):
        writer,context,spec=self.spec(); before=set(writer._records)
        result=prepare(replace(spec,evidence=()),context)
        self.assertEqual(result.state,'rejected'); self.assertEqual(set(writer._records),before)


if __name__=='__main__': unittest.main()
