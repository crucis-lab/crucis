"""In-memory custody of explicitly supplied Copilot outputs (DLV-08/09/10).

This adapter never opens a file, imports Copilot, chooses an endpoint, selects a
reply, repairs native output or grants scientific meaning. Call-site/selection
qualification remains explicit. Malformed captured bytes remain evidence.
"""
import copy
from dataclasses import dataclass

from crucis_causal.connections.codec import dumps
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.connections.model import contract as c1, unresolved
from crucis_causal.execution import codec, stage_records as records
from crucis_causal.execution.model import ExecutionError, canonical, known, not_applicable, qualified
from .copilot_interpretation import CONVERTED, RAW_FCI
from .copilot_objects import MATRIX_METADATA, SELECTED_LOCAL, matrix_bytes


@dataclass(frozen=True, slots=True)
class NativeCapture:
    view: object
    object_bytes: bytes
    holds: tuple

    @property
    def native_object(self): return codec.loads(self.object_bytes, records.api.Limits())


def _finish(builder, read, artifact, metadata, *, object_id, source, attempt, native_producer,
            stage, domain, mapping, native_family, capture, capture_basis, derived_from, family_assurance, holds):
    records.validate('Source', source)
    resolver = records.resolver_for(read)
    for ref in (attempt, native_producer, domain, mapping, *capture_basis, *derived_from, *source['basis'], source['producer'], source['implementation']):
        _, pid = resolver.record(ref, ref['package_id']); resolver.closure(pid)
    if not source['basis']: raise ExecutionError('crucis.native_capture_scientific_lineage_required')
    output = builder.output('native_report', {'type_claim': known(native_family),
        'payload': {'artifact': artifact, 'selector': not_applicable()}, 'interpretation_gap': []},
        subjects=[attempt], evidence=[artifact, *capture_basis, *derived_from], native_producer=native_producer)
    dependencies = [{'package_id': v.package_id, 'locator': unresolved(),
        'expected_digest': known(v.digest), 'access':'s1.supplied_metadata'} for v in read.views]
    view = codec.parse_snapshot(dumps(builder.package([output], dependencies)), read.limits)
    codec.Resolver((*read.views,view),limits=read.limits).closure(view.package_id)
    value = {'id':object_id,'contract':records.selected('NativeObject'),'source':copy.deepcopy(source),
        'output':qualified(output,view.package_id),'artifact':qualified(artifact,view.package_id),
        'attempt':attempt,'stage':stage,'domain':domain,'mapping':mapping,'native_family':native_family,
        'capture':capture,'capture_basis':[*[qualified(r,view.package_id) for r in metadata],*capture_basis],
        'derived_from':list(derived_from),'family_assurance':family_assurance}
    records.validate('NativeObject',value)
    return NativeCapture(view,canonical(value),tuple(holds))


def matrix(builder, read, raw, *, order, decoder, **bindings):
    """Capture original NPY bytes; unsupported syntax stays captured and held."""
    if type(raw) is not bytes or len(raw)>16777216: raise ExecutionError('crucis.native_matrix_byte_limit')
    if decoder not in (CONVERTED,RAW_FCI): raise ExecutionError('crucis.native_matrix_decoder_unqualified')
    if not isinstance(order,(list,tuple)) or not 1<=len(order)<=64 or any(type(k) is not str or not k or '\x00' in k for k in order) or len(set(order))!=len(order):
        raise ExecutionError('crucis.native_capture_order_unestablished')
    with builder.transaction():
        artifact=capture_bytes(builder,raw,format_contract=c1('npy')); metadata=[]; holds=[]
        try:
            array=matrix_bytes(raw)
            if len(order)!=len(array): raise ExecutionError('crucis.native_capture_order_cardinality')
        except ExecutionError as exc: holds.append(exc.code)
        else:
            body={'contract':MATRIX_METADATA,'artifact':qualified(artifact,builder.package_id),
                'decoder':decoder,'order':list(order),'dtype':str(array.dtype)}
            metadata.append(capture_bytes(builder,canonical(body),format_contract=MATRIX_METADATA))
        return _finish(builder,read,artifact,metadata,native_family=decoder,holds=holds,**bindings)


def local(builder, read, *, left, right, token, request, response, parsed, **bindings):
    """Preserve one explicitly selected native parser answer, with all originals."""
    if type(left) is not str or type(right) is not str or not left or not right or left==right or (token is not None and type(token) is not str):
        raise ExecutionError('crucis.native_selected_local_grammar')
    for ref in (request,response,parsed): records.artifact(ref,read)
    derived=list(bindings.pop('derived_from',()))
    for ref in (request,response,parsed):
        if ref not in derived: derived.append(ref)
    with builder.transaction():
        body={'contract':SELECTED_LOCAL,'left':left,'right':right,'token':token,'request':request,'response':response,'parsed':parsed}
        artifact=capture_bytes(builder,canonical(body),format_contract=SELECTED_LOCAL)
        return _finish(builder,read,artifact,[],native_family=SELECTED_LOCAL,holds=(),derived_from=derived,**bindings)
