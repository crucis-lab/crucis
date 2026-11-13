"""Pure construction of the accepted premeasurement S4 scope bridge (DLV-09).

All identities, masks, supplied snapshots and both read grants are explicit.
This builds bytes in memory; it does not register a study, grant permissions,
read locators, change cutoffs, store artifacts or publish a package.
"""
from dataclasses import dataclass, replace
from hashlib import sha256

from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.execution import api, codec, stage_records as records
from crucis_causal.execution.model import ExecutionError, canonical, qualified
from .codec import FORMAT, VERSION, dumps, inspect, Limits, WireError
from .declared_scope import CAPTURE_FORMAT, CROSSWALK, QUANTITY, ScopeContext, read_scope


@dataclass(frozen=True, slots=True)
class ScopeCapture:
    anchor_bytes: bytes
    raw: bytes
    artifact_view: object
    context: ScopeContext
    scope: object

    @property
    def anchor(self): return codec.loads(self.anchor_bytes, api.Limits())


def capture(builder, read, *, snapshot_id, account_id, domain, questions, primary_keys,
            diagnostic_keys, audience, observer, inner_access, limits=Limits()):
    """`questions` is an ordered (key, external S1 proposition ref) sequence.

    `builder` is a fresh S1 builder owned by the caller. Existing grants are
    checked; neither an inner nor an outer grant is minted by this function.
    """
    try:
        with builder.transaction():
            return _capture(builder, read, snapshot_id=snapshot_id, account_id=account_id, domain=domain, questions=questions,
                primary_keys=primary_keys, diagnostic_keys=diagnostic_keys, audience=audience, observer=observer,
                inner_access=inner_access, limits=limits)
    except WireError as exc:
        raise ExecutionError('crucis.scope_capture_'+exc.code.replace('.', '_')) from exc


def _capture(builder, read, *, snapshot_id, account_id, domain, questions, primary_keys,
             diagnostic_keys, audience, observer, inner_access, limits):
    if not isinstance(read, api.PinnedReadContext) or not isinstance(inner_access, api.ReadCapability):
        raise ExecutionError('crucis.scope_explicit_read_grants_required')
    if not isinstance(questions, (list, tuple)) or not 1 <= len(questions) <= 4032 or any(not isinstance(q, (tuple, list)) or len(q) != 2 for q in questions):
        raise ExecutionError('crucis.scope_question_crosswalk')
    producer = builder.get(builder.producer)
    implementation = producer['payload']['implementation']['value']['artifact']
    # A fresh S1 builder owns its observer and code-identity artifact. No
    # previously staged data/results are accepted in the capture carrier.
    if builder.package_id in {v.package_id for v in read.views} or set(builder._records) != {builder.producer['target'], implementation['target']}:
        raise ExecutionError('crucis.scope_fresh_carrier_required')
    if not read.access.permits(builder.package_id): raise ExecutionError('crucis.scope_outer_read_denied')
    resolver = records.resolver_for(read); by_id = {v.package_id: v for v in read.views}
    source_refs = [domain, audience, observer, *[r for _, r in questions]]
    packages = sorted({r['package_id'] for r in source_refs})
    aliases = {pid: f'dependency.{i}' for i, pid in enumerate(packages)}
    def external(ref):
        if ref.get('binding') != 'external': raise ExecutionError('crucis.qualified_reference_required')
        value, pid = resolver.record(ref, ref['package_id']); resolver.closure(pid)
        return {'ref_kind': 'external', 'dependency_key': aliases[pid], 'target_id': value['id'], 'expected_contract': value['contract']}
    def local(key, kind): return {'ref_kind': 'local', 'target_id': key, 'expected_contract': {'name': kind, 'version': VERSION}}
    crosswalk = {'contract': CROSSWALK, 'domain': external(domain),
        'questions': [{'key': key, 'question': external(ref)} for key, ref in questions],
        'primary_keys': list(primary_keys), 'diagnostic_keys': list(diagnostic_keys)}
    def record(key, kind, payload): return {'id': key, 'kind': kind, 'contract': {'name': kind, 'version': VERSION}, 'payload': payload}
    observations = sorted([crosswalk['domain'], *[q['question'] for q in crosswalk['questions']]], key=canonical)
    package = {'format': {'name': FORMAT, 'version': VERSION}, 'snapshot_id': snapshot_id, 'account_id': account_id,
        'audience': external(audience), 'dependencies': [{'key': aliases[pid], 'package_id': pid, 'format': by_id[pid].format,
            'pin': {'algorithm': 'sha256', 'digest': sha256(by_id[pid].source_bytes).hexdigest(),
                'length': str(len(by_id[pid].source_bytes)), 'extent': {'extent_kind': 'whole'}}} for pid in packages],
        'frontier': [{'key': 'predeclared-domain', 'position': crosswalk['domain']}],
        'roots': [local('account', 's4.account')], 'records': [
            record('account', 's4.account', {'observer': external(observer), 'sources': [local('source', 's4.source')]}),
            record('source', 's4.source', {'subject': 'crucis.declared_direct_scope', 'attribution': external(observer),
                'extent': 'complete', 'observations': observations, 'basis': [], 'verbatim': canonical(crosswalk).decode('utf-8')}),
            record('scope.direct', 's4.scope', {'subject': local('source', 's4.source'), 'scope_kind': 'judgment',
                'quantity': QUANTITY, 'units': {'name': 'crucis.question', 'version': records.SCOPE_VERSION},
                'universe': [key for key, _ in questions], 'mask': list(primary_keys), 'basis': [local('source', 's4.source')]})]}
    package['records'].sort(key=lambda r: r['id'])
    package['dependencies'].sort(key=lambda r: r['key'])
    raw = dumps(package, limits); snapshot = inspect(raw, limits)
    if not inner_access.permits(snapshot.snapshot_id): raise ExecutionError('crucis.scope_read_denied')
    artifact = capture_bytes(builder, raw, format_contract=CAPTURE_FORMAT)
    envelope = builder.package([artifact])
    from crucis_causal.connections.codec import dumps as s1dumps
    view = codec.parse_snapshot(s1dumps(envelope), read.limits)
    selected = replace(read, views=(*read.views, view))
    context = ScopeContext(selected, inner_access, {}, limits)
    anchor = {'snapshot': qualified(artifact, view.package_id), 'format': snapshot.package['format'], 'record': local('scope.direct', 's4.scope')}
    expected_primary = [ref for key, ref in questions if key in primary_keys]
    scoped = read_scope(anchor, context, expected_domain=domain, expected_questions=[ref for _, ref in questions],
        expected_primary=expected_primary, expected_audience=audience)
    return ScopeCapture(canonical(anchor), raw, view, context, scoped)
