"""Explicit bounded Copilot artifact readers; never import native code or pickle.

DLV-08/09/10. Source order/selection observations and original artifacts remain
distinct. These are syntax readers, not direct-causal qualification policies.
"""
from dataclasses import dataclass
import io
import json

import numpy as np

from crucis_causal.execution import stage_records as records
from crucis_causal._support.native_json import loads as native_json
from crucis_causal.execution.model import ExecutionError, canonical
from .copilot_interpretation import CONVERTED, RAW_FCI, decode_converted, decode_raw_fci

MATRIX_METADATA = {'name': 'crucis.copilot.matrix_metadata', 'version': records.SCOPE_VERSION}
SELECTED_LOCAL = {'name': 'crucis.copilot.selected_direct_response', 'version': records.SCOPE_VERSION}


def matrix_bytes(raw):
    """Validate header dimensions/dtype/length before creating any array view."""
    if type(raw) is not bytes or len(raw) > 16777216: raise ExecutionError('crucis.native_matrix_byte_limit')
    stream = io.BytesIO(raw)
    try:
        version = np.lib.format.read_magic(stream)
        if version == (1, 0): shape, fortran, dtype = np.lib.format.read_array_header_1_0(stream, max_header_size=16384)
        elif version == (2, 0): shape, fortran, dtype = np.lib.format.read_array_header_2_0(stream, max_header_size=16384)
        else: raise ExecutionError('crucis.native_npy_version_unqualified')
        if len(shape) != 2 or shape[0] != shape[1] or not 1 <= shape[0] <= 64 or dtype.kind not in ('i', 'u', 'f') or dtype.itemsize > 16 or dtype.hasobject:
            raise ExecutionError('crucis.native_matrix_header_unqualified')
        offset = stream.tell(); count = shape[0] * shape[1]
        if len(raw) != offset + count * dtype.itemsize: raise ExecutionError('crucis.native_matrix_extent_mismatch')
        return np.frombuffer(raw, dtype=dtype, count=count, offset=offset).reshape(shape, order='F' if fortran else 'C')
    except (ValueError, OSError, EOFError, TypeError) as exc:
        if isinstance(exc, ExecutionError): raise
        raise ExecutionError('crucis.native_matrix_bytes_unqualified') from exc


def _artifact_format(record):
    p = record['payload']['format']
    return p.get('value') if p.get('state') == 'known' else None


def read_matrix(native, context, decoder):
    resolver = records.resolver_for(context)
    candidates = []
    for ref in native['capture_basis']:
        record, _ = resolver.record(ref, ref['package_id'])
        if record['record_type'] == 's1.artifact_snapshot' and _artifact_format(record) == MATRIX_METADATA:
            candidates.append(ref)
    if len(candidates) != 1: raise ExecutionError('crucis.exact_native_order_capture_required')
    metadata = records.codec.loads(records.artifact(candidates[0], context), context.limits)
    if not isinstance(metadata, dict) or set(metadata) != {'contract', 'artifact', 'decoder', 'order', 'dtype'} or metadata['contract'] != MATRIX_METADATA or metadata['artifact'] != native['artifact'] or metadata['decoder'] != decoder:
        raise ExecutionError('crucis.native_matrix_metadata_binding')
    if not isinstance(metadata['order'], list) or not isinstance(metadata['dtype'], str):
        raise ExecutionError('crucis.native_matrix_metadata_grammar')
    if native['native_family'] != decoder: raise ExecutionError('crucis.native_matrix_family_mismatch')
    matrix = matrix_bytes(records.artifact(native['artifact'], context))
    if metadata['dtype'] != str(matrix.dtype): raise ExecutionError('crucis.native_matrix_dtype_mismatch')
    if decoder == CONVERTED: result = decode_converted(matrix, metadata['order'])
    elif decoder == RAW_FCI: result = decode_raw_fci(matrix, metadata['order'])
    else: raise ExecutionError('crucis.native_matrix_decoder_unqualified')
    return result, tuple(candidates)


def read_local(native, context):
    if native['native_family'] != SELECTED_LOCAL: raise ExecutionError('crucis.local_product_family_mismatch')
    value = native_json(records.artifact(native['artifact'], context), context.limits, nullable=('/token',))
    fields = {'contract', 'left', 'right', 'token', 'request', 'response', 'parsed'}
    if not isinstance(value, dict) or set(value) != fields or value['contract'] != SELECTED_LOCAL:
        raise ExecutionError('crucis.selected_local_object_grammar')
    if not isinstance(value['left'], str) or not isinstance(value['right'], str) or not value['left'] or not value['right'] or value['left'] == value['right']:
        raise ExecutionError('crucis.selected_local_pair_scope')
    if value['token'] is not None and not isinstance(value['token'], str): raise ExecutionError('crucis.selected_local_token_type')
    for field in ('request', 'response', 'parsed'):
        ref = value[field]
        if ref not in native['derived_from']: raise ExecutionError('crucis.selected_local_lineage_missing')
        records.artifact(ref, context)
    return value
