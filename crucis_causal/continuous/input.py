"""RC3 bounded native-facing projections and pure captured-parser checks.

No native call, fit, entropy, seed lookup or filesystem dispatch lives here.
Fixture projections cannot be admitted as development/benchmark input.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
import math

from crucis_causal.execution.model import ExecutionError,canonical
from . import records,checker
from .recipes import LEGACY, DIVERSE, version, cell_limit, csv_limit

PROFILE='controlled-continuous-five-variable/v3'
PROFILES={LEGACY:PROFILE,DIVERSE:'controlled-continuous-five-variable/v4'}


def guard_csv(raw,*,profile=LEGACY):
    version(profile)
    if profile==DIVERSE:
        from crucis_causal._support.continuous_wire import guard,WireError
        try:return guard(raw)
        except WireError as exc:raise ExecutionError(exc.code) from exc
    if type(raw) is not bytes or len(raw)>csv_limit(profile):raise ExecutionError('crucis.real_csv_bound')
    lines=raw.split(b'\n')
    if len(lines)!=1002 or lines[0]!=b'V1,V2,V3,V4,V5' or lines[-1]!=b'':
        raise ExecutionError('crucis.real_csv_rows_or_header')
    values=[]
    for line in lines[1:-1]:
        cells=line.split(b',')
        if len(cells)!=5 or any(not checker.CELL.fullmatch(c) for c in cells):
            raise ExecutionError('crucis.real_csv_decimal_spelling')
        row=tuple(F(c.decode('ascii')) for c in cells)
        if any(x.denominator!=2**41 or abs(x)>=(5 if profile==LEGACY else 6) for x in row):
            raise ExecutionError('crucis.real_csv_quantized_value')
        if profile==DIVERSE and any(abs(x*2**40-F(1,2))>cell_limit(profile) for x in row):
            raise ExecutionError('crucis.real_csv_quantized_value')
        values.append(row)
    return tuple(values)


@dataclass(frozen=True)
class NativeBundle:
    files: tuple
    metadata: bytes
    scope: str


def compose(raw,*,scope,emission=None,admit_emission=None,profile=LEGACY):
    guard_csv(raw,profile=profile)
    if scope not in ('test_fixture','development_input','released_benchmark'):
        raise ExecutionError('crucis.real_input_scope')
    if scope!='test_fixture':
        if emission is None or admit_emission is None:raise ExecutionError('crucis.real_emission_admission_required')
        # Trusted host-supplied actual publication/population qualifier. Never
        # retrieve a callable from a record, and require exact data/scope result.
        admitted=admit_emission(emission)
        if admitted!=(sha256(raw).hexdigest(),scope):raise ExecutionError('crucis.real_emission_input_binding')
    metadata=canonical({'input_profile':PROFILES[profile],'rows':1000,'columns':list(records.COLUMNS)})
    return NativeBundle((('input.csv',raw),),metadata,scope)


def require_dispatchable(bundle,expected_scope,*,emission=None,admit_emission=None,profile=LEGACY):
    version(profile)
    if not isinstance(bundle,NativeBundle) or bundle.scope=='test_fixture' or bundle.scope!=expected_scope:
        raise ExecutionError('crucis.real_fixture_or_scope_not_dispatchable')
    if len(bundle.files)!=1 or bundle.files[0][0]!='input.csv':raise ExecutionError('crucis.real_native_bundle_files')
    guard_csv(bundle.files[0][1],profile=profile)
    expected=canonical({'input_profile':PROFILES[profile],'rows':1000,'columns':list(records.COLUMNS)})
    if bundle.metadata!=expected:raise ExecutionError('crucis.real_native_metadata')
    # A dataclass scope label is not evidence or a capability. Recheck the exact
    # emission through the trusted caller's qualifier at the selected cutoff;
    # actual S3 execution permission remains a separate gate.
    if emission is None or admit_emission is None:raise ExecutionError('crucis.real_emission_admission_required')
    if admit_emission(emission)!=(sha256(bundle.files[0][1]).hexdigest(),expected_scope):
        raise ExecutionError('crucis.real_emission_input_binding')
    return bundle


def check_parser(raw,captured,*,input_sha256,normal_return,complete,profile=LEGACY):
    exact=guard_csv(raw,profile=profile)
    if input_sha256!=sha256(raw).hexdigest():return 'rejected'
    if normal_return is not True or complete is not True:return 'unresolved'
    if type(captured) not in (list,tuple) or len(captured)!=1000:return 'rejected'
    for expected,row in zip(exact,captured):
        if type(row) not in (list,tuple) or len(row)!=5:return 'rejected'
        for a,b in zip(expected,row):
            if type(b) is not float or not math.isfinite(b) or abs(F.from_float(b)-a)>records.PARSE_BOUND:
                return 'rejected'
    return 'verified'


def check_normalization(before,after,*,normal_return,complete,bound_input,bound_parser):
    """Availability/binding only. Does not prove an unspecified transform.

    Actual algorithm/source/parameters and causal interpretation still need the
    separately qualified native observer and explicit coordinate policy.
    """
    if normal_return is not True or complete is not True or not bound_input or not bound_parser:return 'unresolved'
    if any(type(a) not in (list,tuple) or len(a)!=1000 for a in (before,after)):return 'rejected'
    if any(type(row) not in (list,tuple) or len(row)!=5 or any(type(v) is not float or not math.isfinite(v) for v in row)
            for a in (before,after) for row in a):return 'rejected'
    return 'captured_not_transform_qualified'
