"""CF01/CF02 only; per-process counted fixture effects, not study inputs."""
from functools import lru_cache
from crucis_causal.continuous import bit_source,numeric,checker

counts={'derivations':0,'full_checks':0}
_derive=bit_source.derive
_check=checker.check

def _counted_derive(seed,pin):
    # Test-only entry guard delegates unchanged to the actual implementation.
    # Count even a valid-length request that subsequently fails pin checks.
    if type(seed) is bytes and len(seed)==32:
        if int.from_bytes(seed,'big') not in (0,0xdeadbeaf):raise AssertionError('fixture seed not admitted')
        counts['derivations']+=1
        if counts['derivations']>64:raise AssertionError('fixture derivation cap')
    return _derive(seed,pin)

def _counted_check(*args,**kwargs):
    counts['full_checks']+=1
    if counts['full_checks']>128:raise AssertionError('fixture check cap')
    return _check(*args,**kwargs)

# Instrumentation counts entry only; it does not alter a word, cell or verdict.
# These are private test-module bindings, never installed by Crucis runtime.
bit_source.derive=_counted_derive
checker.check=_counted_check

def tape(seed,pin):
    if seed not in (0,0xdeadbeaf):raise ValueError('fixture seed not admitted')
    return bit_source.derive(seed.to_bytes(32,'big'),pin)

def check(t,rows,data,**kwargs):
    return checker.check(t,rows,data,**kwargs)

@lru_cache(maxsize=2)
def fixture(seed):
    pin=bit_source.actual_pin();t=tape(seed,pin);result=numeric.produce(t)
    return pin,t,result
