"""Bounded native JSON artifacts, distinct from strict S3 package encodings.

DLV-09/10. Callers choose exact nullable paths and whether native numbers are
permitted. Original bytes remain the custody identity. Parsing supplies no
scientific interpretation or authority; no S3 decoder is changed.
"""
import copy
from decimal import Decimal
import json

from crucis_causal.execution import codec
from crucis_causal.execution.model import ExecutionError, walk


def loads(raw, limits, *, nullable=(), numbers=False):
    """`nullable=None` admits null in a generic native JSON artifact only.

    Decimal lexemes remain exact Decimals; this is not a numeric measurement
    import or conversion to the S4 number algebra. Closed native profiles must
    additionally validate their own fields and types after decoding.
    """
    if type(raw) is not bytes: raise ExecutionError('crucis.native_json_bytes_required')
    if len(raw)>int(limits.max_manifest_bytes): raise ExecutionError('crucis.native_json_byte_limit')
    if nullable is not None and (not isinstance(nullable,(tuple,list,set,frozenset)) or len(nullable)>64 or any(type(p) is not str or not p.startswith('/') for p in nullable)):
        raise ExecutionError('crucis.native_json_null_policy')
    def integer(text):
        if not numbers: return codec._numeric(text)
        if len(text.removeprefix('-'))>256: raise ExecutionError('crucis.native_json_numeric_limit')
        return int(text)
    def decimal(text):
        if not numbers: return codec._numeric(text)
        if len(text)>256: raise ExecutionError('crucis.native_json_numeric_limit')
        value=Decimal(text)
        if not value.is_finite() or abs(value.adjusted())>1000000: raise ExecutionError('crucis.native_json_numeric_limit')
        return value
    try:
        text=raw.decode('utf-8','strict'); codec._depth(text,int(limits.max_depth))
        value=json.loads(text,object_pairs_hook=codec._pairs,parse_int=integer,parse_float=decimal,parse_constant=codec._numeric)
    except (UnicodeError,json.JSONDecodeError,RecursionError) as exc:
        raise ExecutionError('crucis.native_json_invalid') from exc
    for path,item,_ in walk(value):
        if item is None and nullable is not None and path not in nullable: raise ExecutionError('crucis.native_json_null_unqualified',path)
    # Apply the unchanged S3 scalar/collection/reference/depth controls to a
    # validation-only tree. The returned value and original bytes are untouched.
    def shadow(item):
        if item is None: return 'native:null'
        if type(item) is int or isinstance(item,Decimal): return str(item)
        if isinstance(item,dict): return {k:shadow(v) for k,v in item.items()}
        if isinstance(item,list): return [shadow(v) for v in item]
        return item
    codec.check_tree(shadow(value),limits)
    return value
