"""Accepted CapturedScope correction: original S4 IDs, bytes, rights and pins."""
from dataclasses import replace
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/'tests'))
import declared_stage_case as case
import declared_scope_case as scope_case
from crucis_causal.execution import api, codec, stage_records as records
from crucis_causal.execution.model import ExecutionError, canonical, contract, identity
from crucis_causal.measurement.codec import dumps, inspect
from crucis_causal.measurement.declared_scope import read_scope


class CapturedScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = case.bind_stage(case.build())
        cls.captured = scope_case.capture(cls.case)

    def test_real_S4_scope_keeps_its_original_non_UUID_identity_and_exact_bytes(self):
        x = self.captured
        self.assertEqual(inspect(x.raw).source_bytes, x.raw)
        with self.assertRaisesRegex(ExecutionError, 'unsupported_package_contract'):
            codec.parse_snapshot(x.raw, case.L)
        got = read_scope(x.anchor, x.context, **x.expectations)
        self.assertEqual(got.snapshot_id, x.snapshot.snapshot_id)
        self.assertEqual(got.snapshot_digest, x.snapshot.digest)
        self.assertEqual(got.record_id, 'scope.direct')
        self.assertEqual(got.primary_keys, ('forward',))
        self.assertEqual(got.diagnostic_keys, ('reverse',))
        self.assertEqual([(q.cause, q.outcome) for q in got.questions], [('V1', 'V5'), ('V5', 'V1')])
        self.assertEqual(records.artifact(x.anchor['snapshot'], x.context.read), x.raw)

    def test_inner_semantic_access_is_not_minted_by_outer_artifact_access(self):
        x = self.captured
        denied = replace(x.context, access=api.supplied_read(v.package_id for v in x.context.read.views))
        with self.assertRaisesRegex(ExecutionError, 'scope_read_denied'):
            read_scope(x.anchor, denied, **x.expectations)

    def test_denied_outer_bytes_and_denied_inner_dependency_are_distinct_holds(self):
        x = self.captured
        outer_denied = replace(x.context, read=replace(x.context.read, access=api.supplied_read(())))
        with self.assertRaisesRegex(ExecutionError, 'read_denied'):
            read_scope(x.anchor, outer_denied, **x.expectations)
        inner_denied = replace(x.context, access=api.supplied_read([x.snapshot.snapshot_id]))
        with self.assertRaises(ExecutionError): read_scope(x.anchor, inner_denied, **x.expectations)

    def test_wrong_scope_kind_version_ID_extra_fields_and_selector_reject(self):
        x = self.captured
        variants = []
        a = copy.deepcopy(x.anchor); a['record']['expected_contract']['name'] = 's4.source'; variants.append(a)
        a = copy.deepcopy(x.anchor); a['record']['expected_contract']['version'] = 'future'; variants.append(a)
        a = copy.deepcopy(x.anchor); a['record']['target_id'] = 'scope.absent'; variants.append(a)
        a = copy.deepcopy(x.anchor); a['record']['selector'] = {'selector_kind': 'json_pointer', 'pointer': ''}; variants.append(a)
        a = copy.deepcopy(x.anchor); a['additional'] = True; variants.append(a)
        a = copy.deepcopy(x.anchor); a['format']['version'] = 'future'; variants.append(a)
        for a in variants:
            with self.subTest(anchor=a), self.assertRaises(ExecutionError): read_scope(a, x.context, **x.expectations)

    def test_inner_dependency_pin_mismatch_is_not_rebased(self):
        def edit(p): p['dependencies'][0]['pin']['digest'] = '0' * 64
        x = scope_case.capture(self.case, edit=edit)
        with self.assertRaisesRegex(ExecutionError, 'integrity_mismatch'):
            read_scope(x.anchor, x.context, **x.expectations)

    def test_missing_inner_dependency_does_not_use_a_copied_record_elsewhere(self):
        x = self.captured
        missing = self.case.initial.package_id
        read = replace(x.context.read, views=tuple(v for v in x.context.read.views if v.package_id != missing))
        with self.assertRaisesRegex(ExecutionError, 'dependency_unavailable'):
            read_scope(x.anchor, replace(x.context, read=read), **x.expectations)

    def test_unwrapped_dependency_on_its_own_capture_is_rejected_before_use(self):
        capture_id = identity()
        def edit(p):
            p['dependencies'].append({'key': 'self-capture', 'package_id': capture_id,
                'format': {'name': 's1.connection_package', 'version': '0.1.0-proposal.1'},
                'pin': {'algorithm': 'sha256', 'digest': '0' * 64, 'length': '1', 'extent': {'extent_kind': 'whole'}}})
        x = scope_case.capture(self.case, edit=edit, artifact_package_id=capture_id)
        with self.assertRaisesRegex(ExecutionError, 'scope_capture_dependency_cycle'):
            read_scope(x.anchor, x.context, **x.expectations)

    def test_counted_measurement_scope_is_not_admitted_as_predeclared_scope(self):
        def edit(p):
            s = next(r for r in p['records'] if r['kind'] == 's4.scope')['payload']
            s.update(numerator={'number_kind': 'int', 'text': '1'}, denominator={'number_kind': 'int', 'text': '2'})
        x = scope_case.capture(self.case, edit=edit)
        with self.assertRaisesRegex(ExecutionError, 'predeclared_scope_profile_required'):
            read_scope(x.anchor, x.context, **x.expectations)

    def test_wrong_domain_questions_primary_mask_and_audience_are_held(self):
        x = self.captured
        for key, value in [('expected_domain', self.case.questions[0]), ('expected_questions', list(reversed(self.case.questions))),
                ('expected_primary', self.case.questions[1:]), ('expected_audience', self.case.policy)]:
            expectations = {**x.expectations, key: value}
            with self.subTest(key=key), self.assertRaises(ExecutionError): read_scope(x.anchor, x.context, **expectations)

    def test_changed_native_S4_mask_requires_new_matching_scope(self):
        def edit(p):
            scope = next(r for r in p['records'] if r['kind'] == 's4.scope')
            scope['payload']['mask'] = ['reverse']
        x = scope_case.capture(self.case, edit=edit)
        with self.assertRaisesRegex(ExecutionError, 'scope_mask_mismatch'):
            read_scope(x.anchor, x.context, **x.expectations)

    def test_original_artifact_identity_and_claimed_hash_must_match(self):
        x = self.captured
        package = x.artifact_view.package
        artifact = next(r for r in package['records'] if r['id'] == x.anchor['snapshot']['target'])
        artifact['payload']['content']['text'] += ' '
        from crucis_causal.connections.codec import dumps as d1
        changed = codec.parse_snapshot(d1(package), case.L)
        read = replace(x.context.read, views=tuple(changed if v.package_id == changed.package_id else v for v in x.context.read.views))
        with self.assertRaisesRegex(ExecutionError, 'artifact_digest_mismatch'):
            read_scope(x.anchor, replace(x.context, read=read), **x.expectations)

    def test_four_measurement_payloads_have_explicit_new_versions_only(self):
        self.assertEqual(records.selected('Plan')['version'], '0.1.0-design.2')
        for shape in records.SCOPE_PAYLOADS:
            self.assertEqual(records.selected(shape)['version'], '0.1.0-design.3')
        self.assertEqual(records._catalog()['shapes']['Interpretation']['question_scope'], 'CapturedScope')
        self.assertEqual(records._catalog()['shapes']['Warrant']['question_scope'], 'CapturedScope')
        self.assertEqual(records._catalog()['shapes']['SlotAccount']['question_scope'], 'CapturedScope')


if __name__ == '__main__': unittest.main()
