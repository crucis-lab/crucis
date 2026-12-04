"""DLV-08/09/10: reader reuse must not reuse authority or mutable namespaces."""
import copy
import gc
from dataclasses import replace
from pathlib import Path
import sys
import unittest
import weakref
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from crucis_causal.connections.model import Builder, contract
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.connections.codec import dumps
from crucis_causal.execution import api, codec, stage_records
from crucis_causal.execution.model import ExecutionError, qualified


def specimen(value=b'original'):
    b = Builder('Reader reuse control')
    artifact = capture_bytes(b, value, format_contract=contract('text'))
    view = codec.parse_snapshot(dumps(b.package([artifact])), api.Limits())
    return view, qualified(artifact, view.package_id)


class ResolverReuse(unittest.TestCase):
    def setUp(self):
        with codec._MERGED_LOCK:
            codec._MERGED_INDEXES.clear()
            codec._MERGED_BYTES = 0

    def test_reused_and_uncached_reads_return_identical_records_and_closures(self):
        view, ref = specimen()
        views = (view,)
        with patch.object(codec, '_MERGED_MAX_BYTES', 0):
            ordinary = codec.Resolver(views, limits=api.Limits())
        first = codec.Resolver(views, limits=api.Limits())
        again = codec.Resolver(views, limits=api.Limits())
        self.assertIsNot(first, again)
        self.assertEqual(ordinary.record(ref, view.package_id), again.record(ref, view.package_id))
        self.assertEqual([v.source_bytes for v in ordinary.closure(view.package_id)],
                         [v.source_bytes for v in again.closure(view.package_id)])

    def test_public_record_mutation_and_added_packages_do_not_leak_to_next_reader(self):
        view, ref = specimen()
        codec.Resolver((view,), limits=api.Limits())
        reader = codec.Resolver((view,), limits=api.Limits())
        record, _ = reader.record(ref, view.package_id)
        record['id'] = 'caller-mutated-copy'
        extra, _ = specimen(b'new package')
        reader.add(extra)
        cold = codec.Resolver((view,), limits=api.Limits())
        self.assertEqual(cold.record(ref, view.package_id)[0]['id'], ref['target'])
        with self.assertRaisesRegex(ExecutionError, 'dependency_unresolved'):
            cold.view(extra.package_id)

    def test_cached_bytes_still_require_current_view_and_context_access(self):
        view, _ = specimen()
        codec.Resolver((view,), limits=api.Limits())
        denied = replace(view, read_scope=api.supplied_read([]))
        with self.assertRaisesRegex(ExecutionError, 'read_denied'):
            codec.Resolver((denied,), limits=api.Limits())
        context = api.PinnedReadContext((view,), api.supplied_read([]), None, api.Limits())
        with self.assertRaisesRegex(ExecutionError, 'read_denied'):
            stage_records.resolver_for(context)
        fresh_cap = api.supplied_read([view.package_id])
        current = codec.Resolver((replace(view, read_scope=fresh_cap),), limits=api.Limits())
        self.assertIs(current.view(view.package_id).read_scope, fresh_cap)

    def test_cached_validation_rejects_changed_identity_format_or_digest_claims(self):
        view, _ = specimen()
        codec.Resolver((view,), limits=api.Limits())
        changes = ({'package_id': 'false identity'}, {'format': {'name': 'wrong', 'version': '1'}},
                   {'digest': {**view.digest, 'value': '0' * 64}})
        for fields in changes:
            with self.subTest(fields=fields), self.assertRaisesRegex(ExecutionError, 'pinned_view_mismatch'):
                codec.Resolver((replace(view, **fields),), limits=api.Limits())

    def test_new_limits_are_validated_before_reuse_and_never_inherit_a_looser_pass(self):
        first, _ = specimen(); second, _ = specimen(b'second')
        views = (first, second)
        codec.Resolver(views, limits=api.Limits())
        for limits in (replace(api.Limits(), max_external_packages='1'),
                       replace(api.Limits(), max_external_bytes=str(len(first.source_bytes))),
                       replace(api.Limits(), max_manifest_bytes='1')):
            with self.subTest(limits=limits), self.assertRaises(ExecutionError):
                codec.Resolver(views, limits=limits)
        codec.Resolver(views, limits=replace(api.Limits(), max_external_packages='2'))
        with self.assertRaises(ExecutionError):
            codec.Resolver(views, limits=replace(api.Limits(), max_external_packages='1'))

    def test_returned_view_metadata_mutation_does_not_change_cached_pins(self):
        view, _ = specimen()
        reader = codec.Resolver((view,), limits=api.Limits())
        leaked = reader.view(view.package_id)
        leaked.format['name'] = 'caller mutation'; leaked.digest['value'] = '0' * 64
        again = codec.Resolver((view,), limits=api.Limits()).view(view.package_id)
        self.assertEqual(again.format, view.format)
        self.assertEqual(again.digest, view.digest)

    def test_duplicate_views_use_current_last_cap_and_do_not_reuse_a_denied_first_cap(self):
        view, _ = specimen()
        views = (view, view)
        codec.Resolver(views, limits=api.Limits())
        last = api.supplied_read([view.package_id])
        cached = codec.Resolver((view, replace(view, read_scope=last)), limits=api.Limits())
        self.assertIs(cached.view(view.package_id).read_scope, last)
        with self.assertRaisesRegex(ExecutionError, 'read_denied'):
            codec.Resolver((replace(view, read_scope=api.supplied_read([])), view), limits=api.Limits())

    def test_eviction_and_limit_variant_bounds_do_not_change_results(self):
        original, ref = specimen()
        for n in range(codec._MERGED_LIMIT_VARIANTS + 3):
            codec.Resolver((original,), limits=replace(api.Limits(), max_reference_depth=str(n + 1)))
        with codec._MERGED_LOCK:
            self.assertTrue(all(len(v['limits']) <= codec._MERGED_LIMIT_VARIANTS for v in codec._MERGED_INDEXES.values()))
        for n in range(codec._MERGED_MAX_ENTRIES + 3):
            view, _ = specimen(str(n).encode())
            codec.Resolver((view,), limits=api.Limits())
        with codec._MERGED_LOCK:
            self.assertLessEqual(len(codec._MERGED_INDEXES), codec._MERGED_MAX_ENTRIES)
            self.assertLessEqual(codec._MERGED_BYTES, codec._MERGED_MAX_BYTES)
        self.assertEqual(codec.Resolver((original,), limits=api.Limits()).record(ref, original.package_id)[0]['id'], ref['target'])

    def test_subclass_and_lazy_input_cannot_poison_shared_base_indexes(self):
        view, ref = specimen()
        class Custom(codec.Resolver):
            def add(self, supplied):
                return supplied
        Custom((view,), limits=api.Limits())
        normal = codec.Resolver((view,), limits=api.Limits())
        self.assertEqual(normal.record(ref, view.package_id)[0]['id'], ref['target'])
        lazy = codec.Resolver((v for v in (view,)), limits=api.Limits())
        self.assertEqual(normal.record(ref, view.package_id), lazy.record(ref, view.package_id))

    def test_cached_indexes_do_not_keep_live_read_capabilities_alive(self):
        original, _ = specimen()
        cap = api.supplied_read([original.package_id]); observer = weakref.ref(cap)
        supplied = replace(original, read_scope=cap)
        reader = codec.Resolver((supplied,), limits=api.Limits())
        del reader, supplied, cap
        gc.collect()
        self.assertIsNone(observer())
        self.assertTrue(codec._MERGED_INDEXES)

    def test_changed_bytes_with_same_package_identity_are_still_conflicting(self):
        original, _ = specimen()
        codec.Resolver((original,), limits=api.Limits())
        changed = codec.parse_snapshot(b' ' + original.source_bytes, api.Limits())
        with self.assertRaisesRegex(ExecutionError, 'package_identity_conflict'):
            codec.Resolver((original, changed), limits=api.Limits())


if __name__ == '__main__':
    unittest.main()
