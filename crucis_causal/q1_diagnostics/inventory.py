"""Bounded explicit-stream intake and content/selection keyed caches.

No artifact locator is opened, no timestamp is an identity, and a cache confers
no current read authority or scientific qualification.
"""
from collections import OrderedDict
from hashlib import sha256
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.execution.model import canonical,digest
from .contracts import require, captured_link, loads_json


class ContentCache:
    def __init__(self, *, entries=64, bytes=67108864):
        require(type(entries) is int and 1 <= entries <= 512 and type(bytes) is int
                and 0 < bytes <= 67108864,'cache_bounds')
        self.entries,self.maximum=entries,bytes;self.used=0;self._values=OrderedDict()

    def _key(self,pin,selection):
        from crucis_causal.execution.schema import validate_value
        validate_value(pin,'Digest')
        require(type(pin) is dict and pin.get('algorithm') == 'sha256' and pin.get('scope') == {'kind':'full_content'}, 'cache_identity')
        return canonical([pin,selection])

    def put(self,pin,selection,raw):
        require(type(raw) is bytes and len(raw) <= self.maximum,'cache_value')
        key=self._key(pin,selection)
        if key in self._values:
            require(self._values[key] == raw,'cache_conflict');self._values.move_to_end(key);return
        while self._values and (len(self._values) >= self.entries or self.used+len(raw) > self.maximum):
            _,old=self._values.popitem(last=False);self.used-=len(old)
        self._values[key]=raw;self.used+=len(raw)

    def get(self,pin,selection):
        key=self._key(pin,selection)
        if key not in self._values:return None
        self._values.move_to_end(key);return self._values[key]


def capture_stream(builder, stream, expected, *, maximum=16777216):
    """The owner opens the explicit stream. Full expected digest must match."""
    require(type(maximum) is int and 0 < maximum <= 16777216,'capture_bound')
    blocks=[];total=0;h=sha256()
    while True:
        block=stream.read(min(65536,maximum-total+1))
        require(type(block) is bytes,'capture_stream_bytes')
        if not block:break
        total+=len(block);require(total <= maximum,'capture_stream_limit');h.update(block);blocks.append(block)
    actual={'algorithm':'sha256','value':h.hexdigest(),'byte_length':str(total),'scope':{'kind':'full_content'}}
    require(actual == expected,'capture_stream_digest')
    raw=b''.join(blocks)
    ref=capture_bytes(builder,raw,basis='observed')
    return captured_link({**ref,'binding':'external','package_id':builder.package_id},raw)


def opportunities(stream):
    from .accounts import opportunity
    seen=set()
    while True:
        line=stream.readline(131073)
        require(type(line) is bytes and len(line) <= 131072,'inventory_line_bound')
        if not line:break
        require(len(seen) < 512,'inventory_limit')
        value=opportunity(loads_json(line))
        require(value['key'] not in seen,'duplicate_opportunity');seen.add(value['key']);yield value
