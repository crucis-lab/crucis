"""Bridge construction with existing S4 encoding and explicit independent grants."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
import declared_stage_case as case
from crucis_causal.connections.model import Builder
from crucis_causal.execution import api
from crucis_causal.execution.model import ExecutionError, identity
from crucis_causal.measurement.codec import inspect
from crucis_causal.measurement.declared_scope import read_scope
from crucis_causal.measurement.declared_scope_capture import capture


class ScopeConstructionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.x = case.bind_stage(case.build())

    def prepare(self):
        x = self.x; builder = Builder('Owned premeasurement capture')
        snapshot = 'snapshot.direct.'+identity()
        read = x.read(); identities = [v.package_id for v in read.views]
        read = replace(read, access=api.supplied_read([*identities, builder.package_id]))
        args = dict(snapshot_id=snapshot, account_id='account.direct', domain=x.domain['variables'],
            questions=list(zip(('forward','reverse'), x.questions)), primary_keys=['forward'], diagnostic_keys=['reverse'],
            audience=x.plan['recipients']['audience'], observer=x.bridge,
            inner_access=api.supplied_read([*identities, snapshot]))
        return builder, read, args

    def test_original_format_exact_scope_and_independent_grants(self):
        b, read, args = self.prepare(); result = capture(b, read, **args)
        self.assertEqual(inspect(result.raw).snapshot_id, args['snapshot_id'])
        self.assertEqual(result.scope.primary_keys, ('forward',)); self.assertEqual(result.scope.diagnostic_keys, ('reverse',))
        self.assertEqual(result.scope.domain, args['domain'])
        self.assertEqual(result.anchor['snapshot']['package_id'], b.package_id)
        self.assertEqual(result.artifact_view.source_bytes, result.context.read.views[-1].source_bytes)

    def test_outer_grant_does_not_supply_inner_permission(self):
        b, read, args = self.prepare(); before = set(b._records)
        args['inner_access'] = api.supplied_read([v.package_id for v in read.views])
        with self.assertRaisesRegex(ExecutionError, 'scope_read_denied'): capture(b, read, **args)
        self.assertEqual(set(b._records), before)

    def test_inner_grant_does_not_supply_outer_permission(self):
        b, read, args = self.prepare(); before = set(b._records)
        read = replace(read, access=api.supplied_read(v.package_id for v in read.views))
        with self.assertRaisesRegex(ExecutionError, 'outer_read_denied'): capture(b, read, **args)
        self.assertEqual(set(b._records), before)

    def test_mask_gap_and_overlap_do_not_create_a_capture(self):
        for primary, diagnostic in ((['forward'], []), (['forward'], ['forward','reverse'])):
            with self.subTest(primary=primary, diagnostic=diagnostic):
                b, read, args = self.prepare(); before = set(b._records)
                args.update(primary_keys=primary, diagnostic_keys=diagnostic)
                with self.assertRaises(ExecutionError): capture(b, read, **args)
                self.assertEqual(set(b._records), before)

    def test_wrong_question_domain_is_rejected(self):
        b, read, args = self.prepare(); args['domain'] = self.x.domain['value_maps'][0]
        with self.assertRaises(ExecutionError): capture(b, read, **args)

    def test_nonfresh_carrier_is_rejected(self):
        b, read, args = self.prepare(); b.add('policy', {'incomplete':'unrelated'})
        with self.assertRaisesRegex(ExecutionError, 'fresh_carrier_required'): capture(b, read, **args)

    def test_reversed_question_order_keeps_explicit_primary_identity(self):
        b, read, args = self.prepare()
        args.update(questions=[('a.reverse', self.x.questions[1]), ('b.forward', self.x.questions[0])],
            primary_keys=['b.forward'], diagnostic_keys=['a.reverse'])
        result = capture(b, read, **args)
        self.assertEqual([q.key for q in result.scope.questions], ['a.reverse','b.forward'])
        self.assertEqual(result.scope.primary_keys, ('b.forward',))

    def test_existing_s4_canonical_universe_rule_is_preserved(self):
        b, read, args = self.prepare(); args['questions'].reverse(); before = set(b._records)
        with self.assertRaisesRegex(ExecutionError, 'noncanonical_set_order'): capture(b, read, **args)
        self.assertEqual(set(b._records), before)


if __name__ == '__main__': unittest.main()
