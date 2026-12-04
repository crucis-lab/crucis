"""Explicit S1-byte/S4-scope bridge; neither existing format is widened.

DLV-08/09/10. The outer artifact and inner snapshot have separate read checks.
Only exact caller-supplied bytes are resolved; no URI, path or decoder import is
derived from a record. This first profile admits premeasurement scope snapshots.
"""
from dataclasses import dataclass
import json
from collections.abc import Mapping

from crucis_causal.execution import api, stage_records as records
from crucis_causal.execution.model import ExecutionError, canonical, qualified, reference
from .codec import FORMAT, VERSION, Limits, WireError, inspect
from .resolution import ResolutionError, resolve

CAPTURE_FORMAT = {'name': 'crucis.direct_claim_assessment.captured_scope_snapshot', 'version': records.SCOPE_VERSION}
CROSSWALK = {'name': 'crucis.direct_claim_assessment.scope_crosswalk', 'version': records.SCOPE_VERSION}
QUANTITY = {'name': 'crucis.direct_claim_assessment.predeclared_direct_questions', 'version': records.SCOPE_VERSION}
_PREMEASUREMENT = frozenset(('s4.account', 's4.source', 's4.scope'))


@dataclass(frozen=True, slots=True)
class ScopeContext:
    read: api.PinnedReadContext
    access: api.ReadCapability
    supplied: Mapping
    limits: Limits = Limits()


@dataclass(frozen=True, slots=True)
class DirectQuestion:
    key: str
    proposition_bytes: bytes
    cause: str
    outcome: str

    @property
    def proposition(self): return json.loads(self.proposition_bytes)


@dataclass(frozen=True, slots=True)
class ScopeView:
    anchor_bytes: bytes
    snapshot_id: str
    snapshot_digest: str
    record_id: str
    domain_bytes: bytes
    questions: tuple
    primary_keys: tuple
    diagnostic_keys: tuple
    verified_packages: frozenset

    @property
    def anchor(self): return json.loads(self.anchor_bytes)

    @property
    def domain(self): return json.loads(self.domain_bytes)


def _native_ref(record):
    return reference(record.record_id, record.contract['name'], record.package_id)


def _crosswalk(value):
    if not isinstance(value, dict) or set(value) != {'contract', 'domain', 'questions', 'primary_keys', 'diagnostic_keys'} or value['contract'] != CROSSWALK:
        raise ExecutionError('crucis.scope_crosswalk_grammar')
    questions = value['questions']
    if not isinstance(questions, list) or not 1 <= len(questions) <= 4032 or any(not isinstance(q, dict) or set(q) != {'key', 'question'} or not isinstance(q['key'], str) or not q['key'] or '\x00' in q['key'] for q in questions):
        raise ExecutionError('crucis.scope_question_crosswalk')
    keys = [q['key'] for q in questions]
    primary, diagnostic = value['primary_keys'], value['diagnostic_keys']
    if not isinstance(primary, list) or not isinstance(diagnostic, list) or not primary or any(not isinstance(k, str) for k in primary + diagnostic):
        raise ExecutionError('crucis.scope_primary_mask')
    if len(keys) != len(set(keys)) or len(primary) != len(set(primary)) or len(diagnostic) != len(set(diagnostic)) or set(primary) & set(diagnostic) or set(primary) | set(diagnostic) != set(keys):
        raise ExecutionError('crucis.scope_question_mask_partition')
    for r in [value['domain'], *[q['question'] for q in questions]]:
        if not isinstance(r, dict) or r.get('ref_kind') != 'external' or set(r) != {'ref_kind', 'dependency_key', 'target_id', 'expected_contract'}:
            raise ExecutionError('crucis.scope_native_external_reference_required')
    return value


def _check_unwrapped(identities, snapshot, supplied, outer_package):
    """Reject dependencies on the capture/carrier and future measurement results."""
    if outer_package in identities: raise ExecutionError('crucis.scope_capture_dependency_cycle')
    names = {records.selected(k)['name'] for k in records.SCOPE_PAYLOADS}
    for identity in identities:
        raw = snapshot.source_bytes if identity == snapshot.snapshot_id else supplied[identity]
        value = json.loads(raw)
        name = value['format']['name']
        if name == FORMAT and any(r['kind'] not in _PREMEASUREMENT for r in value['records']):
            raise ExecutionError('crucis.scope_future_measurement_dependency')
        if name == 's3.account_package' and any(r['record_type'] == 's3.typed_payload' and r['payload']['payload_contract']['name'] in names for r in value['records']):
            raise ExecutionError('crucis.scope_assessment_carrier_dependency')


def read_scope(anchor, context, *, expected_domain, expected_questions, expected_primary, expected_audience):
    """Resolve exact declared domain/questions/mask through original S4 encodings."""
    if not isinstance(context, ScopeContext) or not isinstance(context.supplied, Mapping):
        raise ExecutionError('crucis.scope_context_required')
    anchor = records.validate('CapturedScope', anchor)
    resolver = records.resolver_for(context.read)
    outer, outer_pid = resolver.record(anchor['snapshot'], anchor['snapshot']['package_id'])
    if outer['payload']['format'].get('state') != 'known' or outer['payload']['format']['value'] != CAPTURE_FORMAT:
        raise ExecutionError('crucis.scope_capture_format')
    raw = records.artifact(anchor['snapshot'], context.read)
    try:
        snapshot = inspect(raw, context.limits)
        if snapshot.package['format'] != anchor['format']:
            raise ExecutionError('crucis.scope_format_mismatch')
        if not isinstance(context.access, api.ReadCapability) or not context.access.permits(snapshot.snapshot_id):
            raise ExecutionError('crucis.scope_read_denied')
        if any(d['package_id'] == outer_pid for d in snapshot.package['dependencies']):
            raise ExecutionError('crucis.scope_capture_dependency_cycle')
        supplied = {v.package_id: v.source_bytes for v in context.read.views}
        for identity, data in context.supplied.items():
            if not isinstance(identity, str) or type(data) is not bytes: raise ExecutionError('crucis.scope_supplied_bytes_required')
            if identity in supplied and supplied[identity] != data: raise ExecutionError('crucis.scope_source_identity_conflict')
            supplied[identity] = data
        reader = resolve(snapshot, supplied, context.access, context.limits).reader()
        # Pins, permissions, reference closure and graph cycles are checked by
        # the existing S4 reader, then the explicit unwrapped boundary is checked.
        identities = reader.verified_closure()
        _check_unwrapped(identities, snapshot, supplied, outer_pid)
        scope_record = reader.read(anchor['record'])
        scope = scope_record.value['payload']
        if scope['scope_kind'] != 'judgment' or scope['quantity'] != QUANTITY or 'numerator' in scope or 'denominator' in scope:
            raise ExecutionError('crucis.predeclared_scope_profile_required')
        audience = reader.read(snapshot.package['audience'])
        if _native_ref(audience) != expected_audience: raise ExecutionError('crucis.scope_audience_mismatch')
        subject = reader.read(scope['subject'])
        if subject.contract != {'name': 's4.source', 'version': VERSION}: raise ExecutionError('crucis.scope_crosswalk_source_required')
        body = subject.value['payload']
        if body['extent'] != 'complete' or body['subject'] != 'crucis.declared_direct_scope':
            raise ExecutionError('crucis.scope_crosswalk_source_unestablished')
        value = _crosswalk(records.codec.loads(body['verbatim'].encode('utf-8'), context.limits.execution_limits()))
        if body['observations'] != sorted([value['domain'], *[q['question'] for q in value['questions']]], key=canonical):
            raise ExecutionError('crucis.scope_source_observation_mismatch')
        if scope['universe'] != [q['key'] for q in value['questions']] or scope['mask'] != value['primary_keys']:
            raise ExecutionError('crucis.scope_mask_mismatch')
        domain = reader.read(value['domain'], subject.package_id)
        if domain.contract['name'] != 's1.domain' or _native_ref(domain) != expected_domain:
            raise ExecutionError('crucis.scope_domain_mismatch')
        dp = domain.value['payload']
        if dp['domain_kind'] != 'finite' or dp['extent'] != 's1.full_for_interface' or not 1 <= len(dp['members']) <= 64:
            raise ExecutionError('crucis.scope_domain_profile')
        members = {m['key'] for m in dp['members']}
        if len(members) != len(dp['members']) or len({canonical(qualified(m['variable'], domain.package_id)) for m in dp['members']}) != len(dp['members']):
            raise ExecutionError('crucis.scope_domain_identity_collision')
        actual, questions = [], []
        from crucis_causal.connections.model import contract as c1
        for entry in value['questions']:
            resolved = reader.read(entry['question'], subject.package_id)
            if resolved.contract['name'] != 's1.proposition': raise ExecutionError('crucis.scope_proposition_required')
            p = resolved.value['payload']
            if p['predicate'] != c1('direct_cause') or p['conditioning'] or len(p['arguments']) != 2:
                raise ExecutionError('crucis.scope_direct_predicate_unqualified')
            if p['scope']['qualifiers'] or [qualified(r, resolved.package_id) for r in p['scope']['subjects']] != [expected_domain]:
                raise ExecutionError('crucis.scope_proposition_qualifiers_unqualified')
            args = {a['role']: a['value'] for a in p['arguments']}
            if set(args) != {'s1.cause', 's1.effect'}: raise ExecutionError('crucis.scope_direct_arguments')
            for v in args.values():
                if not isinstance(v, dict) or set(v) != {'domain', 'key'} or v['key'] not in members or qualified(v['domain'], resolved.package_id) != expected_domain:
                    raise ExecutionError('crucis.scope_proposition_domain_mismatch')
            cause, outcome = args['s1.cause']['key'], args['s1.effect']['key']
            if cause == outcome: raise ExecutionError('crucis.scope_diagonal_question')
            ref = _native_ref(resolved); actual.append(ref)
            questions.append(DirectQuestion(entry['key'], canonical(ref), cause, outcome))
        if actual != list(expected_questions) or [q.proposition for q in questions if q.key in value['primary_keys']] != list(expected_primary):
            raise ExecutionError('crucis.scope_question_binding_mismatch')
        return ScopeView(canonical(anchor), snapshot.snapshot_id, snapshot.digest, scope_record.record_id,
            canonical(expected_domain), tuple(questions), tuple(value['primary_keys']), tuple(value['diagnostic_keys']), frozenset(identities))
    except (WireError, ResolutionError, ExecutionError) as exc:
        if isinstance(exc, ExecutionError): raise
        raise ExecutionError('crucis.scope_' + (exc.code if isinstance(exc, WireError) else exc.issue.code).replace('.', '_')) from exc
