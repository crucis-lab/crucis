"""Bounded native stage snapshots; metadata is not authority (DLV-08/09)."""
import copy

from jsonschema import Draft202012Validator

from . import stage_records as records
from .model import ExecutionError, canonical
from .schema import object_schema

BEFORE = {'name': 'crucis.declared_stage_document.before_state', 'version': records.VERSION}
CLOCK = {'name': 'crucis.declared_stage_document.bounded_utc', 'version': records.VERSION}
_SHAPE = {
    'contract': 'Contract', 'attempt': 'Ref<s1.attempt>', 'native_subject': 'Ref<s3.native_subject>',
    'stage_occurrence': 'UUID', 'boundary': 'Contract', 'ordinal': 'PositiveIntText',
    'captured_at': 'Time', 'native_source': 'ArtifactRef', 'field_name': 'String',
    'field_type': 'list', 'documents': 'String[0..65]', 'state_identity': 'String',
    'domain_order': 'ScopedKey[1..64]', 'owner_epoch': 'String',
    'ownership': 'Ref<s3.ownership_context>', 'original_launch': 'Ref<s3.effect_command>'}


def decode_before(raw, *, after=False):
    value = records.codec.loads(raw, records.api.Limits())
    validator = Draft202012Validator({'$defs': records._definitions(), **records._fields(_SHAPE)})
    error = next(validator.iter_errors(value), None)
    if error: raise ExecutionError('crucis.before_state_grammar', '/' + '/'.join(map(str, error.absolute_path)))
    records.codec._semantics({'records': [], 'payload': value})
    if value['contract'] != BEFORE or value['ordinal'] != '1' or not value['owner_epoch'] or not value['state_identity']:
        raise ExecutionError('crucis.before_state_contract')
    if len(set(value['domain_order'])) != len(value['domain_order']): raise ExecutionError('crucis.before_state_domain_order')
    if not after and len(value['documents']) > 64: raise ExecutionError('crucis.before_document_count')
    if sum(len(x.encode('utf-8')) for x in value['documents']) > 1048576 + (16384 if after else 0):
        raise ExecutionError('crucis.before_documents_byte_limit')
    if any('\x00' in x for x in value['documents']): raise ExecutionError('crucis.before_documents_nul')
    return copy.deepcopy(value)


def check_bounds(bounds):
    """Compare already captured clock evidence. This never reads a live clock."""
    from . import api
    from .clock import require_before
    from .model import known, unknown
    from decimal import Decimal
    if bounds['clock_policy'] != CLOCK: raise ExecutionError('crucis.clock_policy_unqualified')
    times = [bounds[k] for k in ('dispatch_deadline', 'execution_deadline', 'settlement_deadline')]
    for value in times:
        if value['time_type'] != 'utc_instant' or value['uncertainty_seconds']['state'] != 'known':
            raise ExecutionError('crucis.clock_bound_unestablished')
        if value['uncertainty_seconds']['value']['number_type'] == 'nonfinite' or Decimal(value['uncertainty_seconds']['value']['text']) < 0:
            raise ExecutionError('crucis.clock_bound_unestablished')
    for left, right in zip(times, times[1:]):
        if left == right: continue
        require_before(known(right), api.ClockReading(known(left), unknown(), api.RecordDelta()))


def appended(before, after, document):
    """Check exactly one append in the captured projection; no hidden-state claim."""
    first, second = decode_before(canonical(before)), decode_before(canonical(after), after=True)
    if not isinstance(document, str) or not document or '\x00' in document or len(document.encode('utf-8')) > 16384:
        raise ExecutionError('crucis.supplement_size_or_encoding')
    expected = {**first, 'documents': first['documents'] + [document]}
    if second != expected: raise ExecutionError('crucis.not_exactly_one_append')
    return True
