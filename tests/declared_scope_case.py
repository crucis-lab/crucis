"""Valid native-format S4 scope captured as S1 bytes; no native experiment."""
from dataclasses import replace
from hashlib import sha256
import json
from types import SimpleNamespace

from crucis_causal.execution import api, codec, stage_records as records
from crucis_causal.execution.model import canonical, identity
from crucis_causal.connections.model import Builder, contract as c1
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.measurement.codec import dumps, inspect, FORMAT, VERSION
from crucis_causal.measurement.declared_scope import CAPTURE_FORMAT, CROSSWALK, QUANTITY, ScopeContext
import declared_stage_case as case


def capture(x, *, edit=None, raw=None, capture_format=CAPTURE_FORMAT, artifact_package_id=None):
    native = x.initial
    execution = x.all_views[x.launch_requirements['package_id']]
    def local(target, kind):
        return {'ref_kind': 'local', 'target_id': target, 'expected_contract': {'name': kind, 'version': VERSION}}
    def external(ref, key):
        source = native if key == 'native' else execution
        record = next(r for r in source.records if r['id'] == ref['target'])
        return {'ref_kind': 'external', 'dependency_key': key, 'target_id': ref['target'], 'expected_contract': record['contract']}
    keys = ['forward', 'reverse']
    crosswalk = {'contract': CROSSWALK, 'domain': external(x.domain['variables'], 'native'),
        'questions': [{'key': k, 'question': external(q, 'native')} for k, q in zip(keys, x.questions)],
        'primary_keys': ['forward'], 'diagnostic_keys': ['reverse']}
    def record(key, kind, payload):
        return {'id': key, 'kind': kind, 'contract': {'name': kind, 'version': VERSION}, 'payload': payload}
    package = {'format': {'name': FORMAT, 'version': VERSION}, 'snapshot_id': 'snapshot.declared-scope.' + identity(),
        'account_id': 'account.declared-scope', 'audience': external(x.plan['recipients']['audience'], 'execution'),
        'dependencies': [{'key': key, 'package_id': view.package_id, 'format': view.format,
            'pin': {'algorithm': 'sha256', 'digest': sha256(view.source_bytes).hexdigest(), 'length': str(len(view.source_bytes)), 'extent': {'extent_kind': 'whole'}}}
            for key, view in (('native', native), ('execution', execution))],
        'frontier': [{'key': 'predeclared-domain', 'position': crosswalk['domain']}], 'roots': [local('account', 's4.account')], 'records': [
            record('account', 's4.account', {'observer': external(x.bridge, 'native'), 'sources': [local('source', 's4.source')]}),
            record('source', 's4.source', {'subject': 'crucis.declared_direct_scope', 'attribution': external(x.bridge, 'native'),
                'extent': 'complete', 'observations': [crosswalk['domain'], *[q['question'] for q in crosswalk['questions']]],
                'basis': [], 'verbatim': canonical(crosswalk).decode('utf-8')}),
            record('scope.direct', 's4.scope', {'subject': local('source', 's4.source'), 'scope_kind': 'judgment',
                'quantity': QUANTITY, 'units': {'name': 'crucis.question', 'version': records.SCOPE_VERSION},
                'universe': keys, 'mask': ['forward'], 'basis': [local('source', 's4.source')]})]}
    if edit: edit(package)
    package['records'].sort(key=lambda r: r['id'])
    package['dependencies'].sort(key=lambda r: r['key'])
    for r in package['records']:
        if r['kind'] == 's4.source': r['payload']['observations'].sort(key=canonical)
    raw = dumps(package) if raw is None else raw
    b = Builder('Exact S4 scope capture; no S3 reinterpretation', package_id=artifact_package_id)
    artifact = capture_bytes(b, raw, format_contract=capture_format)
    view = case.frame1(b, [artifact])
    from crucis_causal.execution.model import qualified
    anchor = {'snapshot': qualified(artifact, view.package_id), 'format': {'name': FORMAT, 'version': VERSION},
        'record': local('scope.direct', 's4.scope')}
    views = (*x.read().views, view)
    read = replace(x.read(), views=views, access=api.supplied_read(v.package_id for v in views))
    snap = inspect(raw)
    access = api.supplied_read([v.package_id for v in views] + [snap.snapshot_id])
    context = ScopeContext(read, access, {})
    expectations = {'expected_domain': x.domain['variables'], 'expected_questions': x.questions,
        'expected_primary': x.questions[:1], 'expected_audience': x.plan['recipients']['audience']}
    return SimpleNamespace(anchor=anchor, context=context, snapshot=snap, raw=raw, artifact_view=view,
        expectations=expectations, crosswalk=crosswalk)
