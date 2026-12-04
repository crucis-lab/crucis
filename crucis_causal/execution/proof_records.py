"""Closed proof payload primitives and explicit captured-byte resolution.

DLV-08/09/10. No import, path lookup, worker or authority is selected by a record.
Profile codecs compose these primitives with their own closed role declarations.
"""
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction
import json
from pathlib import Path
import re
import weakref

from jsonschema import Draft202012Validator

from . import api, codec, stage_records as stage
from .model import ExecutionError, canonical, digest, walk
from .schema import object_schema as obj

VERSION = '0.1.0-design.2'
LIMITS = api.Limits(max_manifest_bytes='1048576', max_depth='32',
    max_collection_items='4096', max_total_reference_nodes='8192',
    max_scalar_utf8_bytes='16384', max_external_packages='512',
    max_external_bytes='67108864', max_reference_depth='64')

_READY_KEY=object();_READY=weakref.WeakSet()


class Readiness:
    """Opaque generic join result; only installed profile code issues one."""
    __slots__=('payload_bytes','binding_bytes','__weakref__')
    def __init__(self,key,payload,binding):
        if key is not _READY_KEY:raise ExecutionError('proof.installed_readiness_required')
        object.__setattr__(self,'payload_bytes',canonical(payload));object.__setattr__(self,'binding_bytes',canonical(binding));_READY.add(self)
    def __setattr__(self,*args):raise AttributeError('immutable readiness')
    @property
    def payload(self):return json.loads(self.payload_bytes)
    @property
    def binding(self):return json.loads(self.binding_bytes)
    @property
    def ready(self):return self in _READY and all_verified(self.payload['facets'])


def is_readiness(value):return isinstance(value,Readiness) and value in _READY


def _issue_readiness(payload,binding):
    """Internal mint for installed trusted joins; never used by a wire decoder."""
    return Readiness(_READY_KEY,payload,binding)


def catalog():
    return json.loads(Path(__file__).with_suffix('.catalog.json').read_bytes())


def selected(shape):
    suffix=re.sub(r'(?<!^)(?=[A-Z])','_',shape).lower()
    return {'name': 'crucis.multi_input.' + suffix, 'version': VERSION}


def _split(value):
    level, start, parts = 0, 0, []
    for i, char in enumerate(value):
        if char == '<': level += 1
        elif char == '>': level -= 1
        elif char == '|' and level == 0:
            parts.append(value[start:i]); start = i + 1
    return parts + [value[start:]]


def definitions(shapes, formats):
    """Compile only installed declarations, never declarations read from input."""
    defs = deepcopy(stage._definitions())
    nat = {'type':'string', 'pattern':r'^(0|[1-9][0-9]*)\Z', 'maxLength':32}
    defs.update(NatText=nat, PositiveIntText={**nat,'pattern':r'^[1-9][0-9]*\Z'},
        ScopedKey={'type':'string','pattern':r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z'},
        Code={'type':'string','pattern':r'^[a-z][a-z0-9_]{0,63}\Z'})
    defs['FullDigest'] = obj({'algorithm':{'const':'sha256'},
        'value':{'type':'string','pattern':r'^[0-9a-f]{64}\Z'},
        'byte_length':nat, 'scope':obj({'kind':{'const':'full_content'}})})
    defs['BoundBlob'] = obj({'artifact':stage._ref(['s1.artifact_snapshot']),
        'package_digest':{'$ref':'#/$defs/FullDigest'},
        'content_digest':{'$ref':'#/$defs/FullDigest'}})

    def expr(value):
        if isinstance(value, dict): return obj({k:expr(v) for k,v in value.items()})
        if isinstance(value, list): return {'oneOf':[expr(v) for v in value]}
        array = re.fullmatch(r'(.+)\[(\d+)\.\.(\d+)\]', value)
        if array:
            item, low, high = array.groups()
            return {'type':'array','items':expr(item),'minItems':int(low),'maxItems':int(high)}
        if value.startswith('Literal<'): return {'const':value[8:-1]}
        if value.startswith('Enum<'): return {'enum':value[5:-1].split('|')}
        if value == 'Bool': return {'type':'boolean'}
        if value == 'Ref': return stage._ref()
        if value.startswith('Ref<'): return stage._ref(value[4:-1].split('|'))
        if value.startswith('BoundArtifact<'):
            name = value[14:-1]
            if name not in formats: raise ExecutionError('proof.unregistered_payload_format')
            return obj({**defs['BoundBlob']['properties'], 'payload_format':{'const':formats[name]}})
        if value.startswith('O<'):
            t = value[2:-1]
            return {'oneOf':[
                obj({'state':{'const':'known'},'value':expr(t),'basis':expr('Ref[1..64]')}),
                obj({'state':{'const':'unknown'},'reason':expr('Code'),'basis':expr('Ref[0..64]')}),
                obj({'state':{'const':'unavailable'},'reason':expr('Code'),'basis':expr('Ref[1..64]')})]}
        return {'$ref':'#/$defs/'+value}

    for name, fields in shapes.items(): defs[name] = expr(fields)
    return defs


class PayloadCodec:
    def __init__(self, shapes, formats, *, record_shapes=()):
        self.shapes = deepcopy(shapes); self.formats = deepcopy(formats)
        self.record_shapes = frozenset(record_shapes)
        defs = definitions(self.shapes, self.formats)
        self.validators = {name:Draft202012Validator({'$defs':defs,'$ref':'#/$defs/'+name})
            for name in set(shapes)|{'BoundBlob','FullDigest'}}

    def validate(self, shape, value):
        if shape not in self.validators: raise ExecutionError('proof.unknown_shape')
        codec.check_tree(value, LIMITS)
        nodes = 0
        for path,item,_ in walk(value):
            nodes += 1
            if nodes > 65536: raise ExecutionError('proof.node_limit', path)
            if isinstance(item,dict) and item.get('number_kind') in ('int','rational'):
                n=stage.exact(item)
                texts=[item['text']] if item['number_kind']=='int' else [item['numerator'],item['denominator']]
                if any(len(t.lstrip('-'))>256 for t in texts): raise ExecutionError('proof.integer_limit',path)
                if item['number_kind']=='rational' and (str(n.numerator)!=item['numerator'] or str(n.denominator)!=item['denominator']):
                    raise ExecutionError('proof.noncanonical_rational',path)
        errors = sorted(self.validators[shape].iter_errors(value),key=lambda e:str(list(e.path)))
        if errors: raise ExecutionError('proof.invalid_shape', '/'.join(map(str,errors[0].path)))
        if shape in self.record_shapes and value['contract'] != self.formats[shape]:
            raise ExecutionError('proof.contract_mismatch')
        return deepcopy(value)

    def loads(self, shape, raw): return self.validate(shape,codec.loads(raw,LIMITS))
    def dumps(self, shape, value):
        raw=canonical(self.validate(shape,value))
        if len(raw)>int(LIMITS.max_manifest_bytes):raise ExecutionError('proof.payload_limit')
        return raw


def bound_blob(ref, read):
    resolver=stage.resolver_for(read)
    view=resolver.view(ref['package_id'])
    return {'artifact':deepcopy(ref),'package_digest':digest(view.source_bytes),
        'content_digest':digest(stage.artifact(ref,read))}


def bound_artifact(ref, shape, read, formats):
    pin=bound_blob(ref,read)
    record,_=stage.resolver_for(read).record(ref,ref['package_id'])
    if record['payload']['format']!={'state':'known','value':formats[shape]}:
        # S1 known format may carry additional positive basis fields.
        fmt=record['payload']['format']
        if fmt.get('state')!='known' or fmt.get('value')!=formats[shape]:
            raise ExecutionError('proof.semantic_format_mismatch')
    pin['payload_format']=deepcopy(formats[shape]);return pin


class BoundResolver:
    """One explicit assessment read budget; no URI/path discovery or replay."""
    def __init__(self, read, payload_codec):
        if not isinstance(read,api.PinnedReadContext):raise ExecutionError('proof.pinned_read_required')
        # Never widen a caller's imported snapshot limits.
        limits=replace(read.limits, **{k:str(min(int(getattr(read.limits,k)),int(getattr(LIMITS,k))))
            for k in ('max_external_packages','max_external_bytes','max_reference_depth')})
        self.read=replace(read,limits=limits);self.codec=payload_codec
        self.packages={};self.contents={};self.bytes=0
        self.logical_ids={}

    def _charge(self, key, raw, table):
        if key in table:
            if table[key]!=raw:raise ExecutionError('proof.identity_conflict')
            return
        if self.bytes+len(raw)>67108864:raise ExecutionError('proof.read_byte_limit')
        self.bytes+=len(raw);table[key]=raw

    def blob(self, pin):
        self.codec.validate('BoundBlob',{k:v for k,v in pin.items() if k!='payload_format'})
        ref=pin['artifact'];resolver=stage.resolver_for(self.read)
        view=resolver.view(ref['package_id'])
        closure=resolver.closure(view.package_id)
        for v in closure:
            if v.package_id not in self.packages and len(self.packages)>=512:
                raise ExecutionError('proof.package_limit')
            self._charge(v.package_id,v.source_bytes,self.packages)
        if digest(view.source_bytes)!=pin['package_digest']:raise ExecutionError('proof.package_digest_mismatch')
        if int(pin['content_digest']['byte_length'])>16777216:raise ExecutionError('proof.artifact_limit')
        raw=stage.artifact(ref,self.read,pin['content_digest'])
        self._charge(canonical(ref),raw,self.contents)
        return raw

    def artifact(self, pin, shape):
        if pin.get('payload_format')!=self.codec.formats.get(shape):
            raise ExecutionError('proof.semantic_format_mismatch')
        ref=pin['artifact'];record,_=stage.resolver_for(self.read).record(ref,ref['package_id'])
        if record['payload']['format'].get('state')!='known' or record['payload']['format'].get('value')!=pin['payload_format']:
            raise ExecutionError('proof.semantic_format_mismatch')
        raw=self.blob(pin)
        if shape in self.codec.record_shapes:
            value=self.codec.loads(shape,raw)
            identity=(self.codec.formats[shape]['name'],value['id'])
            body=canonical(value)
            if identity in self.logical_ids and self.logical_ids[identity]!=body:
                raise ExecutionError('proof.logical_identity_conflict')
            self.logical_ids[identity]=body
            resolver=stage.resolver_for(self.read)
            for _,item,_ in walk(value['source']):
                if isinstance(item,dict) and item.get('binding')=='external':
                    resolver.record(item,item['package_id'])
                    for view in resolver.closure(item['package_id']):
                        if view.package_id not in self.packages and len(self.packages)>=512:
                            raise ExecutionError('proof.package_limit')
                        self._charge(view.package_id,view.source_bytes,self.packages)
            return value
        return raw

    def closure(self,pin,shape):
        """Resolve the bounded captured-artifact graph, including history pins.

        Foreign payloads retain their own grammar; this traversal never parses
        their bytes as a new record or performs numerical/source execution.
        """
        active=set();done={};formats={canonical(v):k for k,v in self.codec.formats.items()}
        def visit(p,s,depth):
            if depth>64:raise ExecutionError('proof.reference_depth_limit')
            key=canonical((p['artifact'],p.get('payload_format')))
            if key in active:raise ExecutionError('proof.artifact_cycle')
            if key in done:return done[key]
            active.add(key)
            value=self.artifact(p,s)
            if isinstance(value,dict):
                for _,item,_ in walk(value):
                    if isinstance(item,dict) and {'artifact','package_digest','content_digest'}<=set(item):
                        if 'payload_format' in item:
                            child=formats.get(canonical(item['payload_format']))
                            if child is None:raise ExecutionError('proof.semantic_format_mismatch')
                            visit(item,child,depth+1)
                        else:self.blob(item)
            active.remove(key);done[key]=value
            return value
        return visit(pin,shape,0)


def facet(state, reason, basis):
    if state not in ('verified','rejected','unresolved','disputed') or not basis:
        raise ExecutionError('proof.facet_evidence_required')
    return {'state':state,'reasons':[reason],'basis':deepcopy(list(basis))}


def all_verified(facets):
    return bool(facets) and all(f['state']=='verified' for f in facets.values())
