"""Fixed private proof protocol. The installed entry point supplies the verifier.

No wire-selected imports, commands, callables, native routes or provider access.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
from .model import canonical


def send(value):
    sys.stdout.buffer.write(canonical(value)+b'\n');sys.stdout.buffer.flush()


def receive():
    raw=sys.stdin.buffer.readline(262145)
    if not raw.endswith(b'\n') or len(raw)>262144:raise ValueError('bounded_protocol')
    return json.loads(raw)


def load_source_bundle(root,descriptor):
    """Bounded hash-joined shards preserve the existing 16-MiB item ceiling."""
    if descriptor['bundle']!='source.json':raise ValueError('fixed_source_name')
    path=root/'source.json'
    if path.is_symlink() or path.stat().st_size>1048576:raise ValueError('source_manifest_limit')
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=descriptor['bundle_sha256']:raise ValueError('source_manifest_changed')
    manifest=json.loads(raw)
    if set(manifest)!={'contract','sha256','bytes','parts'} or manifest['contract']!='crucis.proof_source_bundle/v1':raise ValueError('source_manifest_shape')
    if not 1<=len(manifest['parts'])<=4:raise ValueError('source_parts_limit')
    parts=[];size=0
    for ordinal,part in enumerate(manifest['parts']):
        if set(part)!={'name','sha256','bytes'} or part['name']!='source-'+str(ordinal)+'.bin':raise ValueError('source_part_identity')
        path=root/part['name']
        if path.is_symlink() or path.stat().st_size>16*1048576:raise ValueError('source_part_limit')
        data=path.read_bytes();size+=len(data)
        if size>64*1048576 or str(len(data))!=part['bytes'] or hashlib.sha256(data).hexdigest()!=part['sha256']:
            raise ValueError('source_part_changed')
        parts.append(data)
    data=b''.join(parts)
    if str(size)!=manifest['bytes'] or hashlib.sha256(data).hexdigest()!=manifest['sha256']:raise ValueError('source_join_changed')
    return data


def serve(installed_factory):
    descriptor=receive()
    if set(descriptor)!={'root','bundle','bundle_sha256','checks','scope'}:raise ValueError('descriptor_shape')
    root=Path(descriptor['root'])
    if not root.is_absolute() or root.is_symlink() or not root.is_dir():raise ValueError('owned_root')
    raw=load_source_bundle(root,descriptor)
    checks=descriptor['checks']
    if not 1<=len(checks)<=3 or len(set(c['check_key'] for c in checks))!=len(checks):raise ValueError('check_set')
    verifier=installed_factory(raw,descriptor['scope'])
    for ordinal,check in enumerate(checks):
        send({'kind':'request','ordinal':ordinal,'check_key':check['check_key']})
        if receive()!={'permit':check['check_key']}:raise ValueError('entry_unconfirmed')
        result=verifier(check)
        data=canonical(result)
        if len(data)>1048576:raise ValueError('result_limit')
        name='result-'+str(ordinal)+'.json'
        # Exclusive creation, exact raw result durability before the next ACK.
        with (root/name).open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
        send({'kind':'result','ordinal':ordinal,'check_key':check['check_key'],
              'name':name,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
        if receive()!={'saved':check['check_key']}:raise ValueError('result_unconfirmed')
    send({'kind':'done'})
