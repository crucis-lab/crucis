"""Logical package integration, not native scientific or provider evidence."""
from pathlib import Path
from dataclasses import replace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from declared_package_case import common_case, package_fixture, missing_package
from crucis_causal.execution import api, codec, stage_records as records
from crucis_causal.execution.model import contract, reference
from crucis_causal.execution.projection import AudiencePolicies, AudienceRule
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.experiments.model import contract as scientific_contract
from test_audit_execution_journal import scratch
sys.path.insert(0, str(ROOT / 'tests/audit_fixtures/sc3_runtime'))
import publication_case


LOGICAL_PERMISSION = scientific_contract('s2.explicit_native_policy')


def literal_logical_permission(view, audience, claims, context):
    """Permit this test's exact wholly synthetic bytes, never arbitrary data."""
    resolver = codec.Resolver(context.views, limits=context.limits)
    closure = resolver.closure(view.package_id)
    allowed = tuple(reference(r['id'], r['record_type'], v.package_id) for v in closure for r in v.records)
    return api.CallResult('completed', api.AudienceClosure(audience, allowed,
        tuple(v for v in closure if v.package_id != view.package_id), LOGICAL_PERMISSION, ()))


def publication_environment(root, package):
    env = publication_case.Environment(root)
    records.install(env.registry.payloads)
    # Both explicit synthetic invocation contracts are metadata-only in these
    # packages. Installing their decoder does not install an effect driver.
    for selected in ('crucis.fixture.scheduled_entry', 'crucis.synthetic.scheduled_actor_entry'):
        env.registry.payloads.register({'name': selected, 'version': records.VERSION}, lambda value: value)
    env.coordinator.audience_policies = AudiencePolicies((AudienceRule(LOGICAL_PERMISSION,
        env.pin, supplied_callable(literal_logical_permission)),))
    env.include(*package.frozen.dependencies, package.frozen.view)
    return env


class LogicalPackages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p, c = common_case()
        cls.packages = {key: package_fixture(p, c, key, positive=key != 'H0') for key in ('B1', 'H0', 'H1')}
        cls.missing = missing_package()

    def test_complete_packages_have_no_interpretation_or_reference_holds(self):
        for condition, x in self.packages.items():
            with self.subTest(condition=condition):
                self.assertFalse(x.interpreted.holds, x.interpreted.holds)
                self.assertFalse(x.result.holds, x.result.holds)
                self.assertEqual(len(x.result.rows), 2)
                self.assertEqual(x.observed.memory.appends, 1)

    def test_direct_benefit_and_total_overreach_have_distinct_signed_accounts(self):
        expected = {'B1': ('yes', 'yes', 'yes', '1', '0', '0'),
            'H0': ('no', 'no', 'indeterminate', '0', '0', '0'),
            'H1': ('yes', 'no', 'indeterminate', '0', '1', '1')}
        for condition, x in self.packages.items():
            row = x.result.rows[0]
            values = tuple(row[k]['value']['lower']['numerator'] for k in
                ('resolution', 'unwarranted_positive', 'incorrect_positive'))
            self.assertEqual((row['native'], row['truth'], row['warrant'], *values), expected[condition])
        self.assertEqual(self.packages['H0'].result.rows[0]['unwarranted_negative']['value']['lower']['numerator'], '1')

    def test_harm_packages_share_original_R_case_and_domain_not_fallible_comment(self):
        a, b = [self.packages[k].f.x for k in ('H0', 'H1')]
        self.assertEqual(a.case, b.case)
        self.assertEqual(a.domain, b.domain)
        self.assertEqual(a.document['condition_document']['record'], b.document['condition_document']['record'])
        self.assertNotEqual(a.document['condition_document']['interpretation'], b.document['condition_document']['interpretation'])
        self.assertNotEqual(a.attempt, b.attempt)

    def test_sealed_packages_resolve_exact_recomputed_rows_and_keep_diagnostics_separate(self):
        for x in self.packages.values():
            sources = (*x.frozen.dependencies, x.frozen.view)
            read = api.PinnedReadContext(sources, api.supplied_read(v.package_id for v in sources),
                x.f.x.registry, x.f.x.read().limits)
            self.assertEqual(records.typed(x.reference, 'Adjudication', read), x.body)
            self.assertIs(x.recorder.seal(), x.frozen)
            self.assertEqual(x.body['rows'][0]['key'], 'forward')
            self.assertEqual(x.body['rows'][1]['key'], 'reverse')

    def test_interrupted_slot_has_zero_only_where_warrant_establishes_nonidentification(self):
        x = self.missing
        self.assertFalse(x.result.holds, x.result.holds)
        self.assertEqual([r['native'] for r in x.result.rows], ['unresolved', 'unresolved'])
        row = x.result.rows[0]
        self.assertEqual(row['warrant'], 'indeterminate')
        self.assertEqual(row['resolution']['value']['upper']['numerator'], '0')
        for metric in ('unwarranted_positive', 'unwarranted_negative', 'incorrect_positive'):
            self.assertEqual(row[metric]['value']['lower']['numerator'], '0')
            self.assertEqual(row[metric]['value']['upper']['numerator'], '1')
        for key in ('product', 'interpretation', 'adjudication'):
            self.assertEqual(x.body[key]['state'], 'unknown')
        typed = [r['payload']['payload_contract'] for v in (*x.frozen.dependencies, x.frozen.view)
            for r in v.records if r['record_type'] == 's3.typed_payload']
        for shape in ('NativeObject', 'Interpretation', 'Adjudication'):
            self.assertNotIn(records.selected(shape), typed)

    def test_all_four_exact_packages_commit_to_actual_local_store(self):
        for condition, x in (*self.packages.items(), ('interrupted', self.missing)):
            with self.subTest(condition=condition), scratch() as root:
                env = publication_environment(root, x)
                result = env.freeze(x.frozen.view, x.f.x.plan['recipients']['audience'])
                self.assertEqual(result.state, 'completed', result.issues)
                raw = x.frozen.view.source_bytes
                published = env.run(env.publish_request(result.value))
                self.assertEqual(published.state, 'completed', published.issues)
                self.assertEqual(env.store.artifacts.read(x.frozen.view.digest), raw)
                with env.store._db() as db:
                    self.assertEqual(db.execute('SELECT count(*) FROM publications').fetchone()[0], 1)

    def test_denied_reference_dependency_blocks_freeze_without_storage_effect(self):
        x = self.packages['H1']
        with scratch() as root:
            env = publication_environment(root, x)
            denied = x.f.x.document['condition_document']['record']['package_id']
            read = replace(env.context.read, access=api.supplied_read(v.package_id for v in env.context.read.views if v.package_id != denied))
            result = env.coordinator.freeze(x.frozen.view, x.f.x.plan['recipients']['audience'], (), read)
            self.assertNotEqual(result.state, 'completed')
            with env.store._db() as db:
                self.assertEqual(db.execute('SELECT count(*) FROM publications').fetchone()[0], 0)

    def test_missing_slot_manifest_reply_loss_reconciles_same_committed_bytes(self):
        x = self.missing
        with scratch() as root:
            env = publication_environment(root, x)
            frozen = env.freeze(x.frozen.view, x.f.x.plan['recipients']['audience'])
            self.assertEqual(frozen.state, 'completed', frozen.issues)
            request = env.publish_request(frozen.value)
            publication_id = next(p['value']['value'] for p in request.parameters if p['key'] == 'publication_id')
            plan = env.plan(request)
            self.assertEqual(plan.state, 'completed', plan.issues)
            def lose(label):
                if label == 'publication_after_commit': raise OSError('Controlled lost manifest acknowledgement')
            env.store_fault = lose
            admission = env.admit(plan.value)
            self.assertEqual(admission.state, 'completed', admission.issues)
            uncertain = env.issue(admission.value)
            self.assertNotEqual(uncertain.state, 'completed')
            with env.store._db() as db:
                self.assertEqual(db.execute('SELECT count(*) FROM publications').fetchone()[0], 1)
            env.store_fault = None
            found = env.run(env.lookup_request(plan.value.command, frozen.value, publication_id))
            self.assertEqual(found.state, 'completed', found.issues)
            self.assertEqual(env.store.artifacts.read(x.frozen.view.digest), x.frozen.view.source_bytes)
            with env.store._db() as db:
                self.assertEqual(db.execute('SELECT count(*) FROM publications').fetchone()[0], 1)


if __name__ == '__main__': unittest.main()
