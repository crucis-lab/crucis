"""Explicit trusted PCG64 effect; never invoked by decoding a document."""
from dataclasses import dataclass
from hashlib import sha256
import platform
import sys

from crucis_causal.execution.model import ExecutionError,canonical


@dataclass(frozen=True)
class Pcg64Pin:
    version: str
    implementation_sha256: str
    environment_sha256: str


def evidence():
    import numpy as np
    from pathlib import Path
    # Pin the installed random binaries (including SeedSequence in
    # bit_generator) and ndarray/core binary dependencies. A version string or
    # _pcg64 alone does not identify the initialization implementation.
    root=Path(np.__file__).resolve().parent
    paths=sorted(p for directory in ('random','_core') for p in (root/directory).iterdir()
        if p.is_file() and p.suffix in ('.pyd','.so','.dll'))
    names={p.name.split('.')[0] for p in paths}
    if not {'_pcg64','bit_generator','_common','_multiarray_umath'}<=names:
        raise ExecutionError('crucis.real_bit_source_binary_closure_unavailable')
    implementation=canonical({'profile':'numpy.PCG64_seedsequence_binary_closure/v1',
        'numpy':np.__version__,'files':[{'path':p.relative_to(root).as_posix(),
            'bytes':str(p.stat().st_size),'sha256':sha256(p.read_bytes()).hexdigest()} for p in paths]})
    environment=canonical({'python':sys.version,'implementation':platform.python_implementation(),
        'platform':platform.platform(),'byteorder':sys.byteorder,'numpy':np.__version__})
    return Pcg64Pin(np.__version__,sha256(implementation).hexdigest(),sha256(environment).hexdigest()),implementation,environment


def actual_pin():return evidence()[0]


def derive(seed,pinned):
    if type(seed) is not bytes or len(seed)!=32:raise ExecutionError('crucis.real_seed_32_bytes_required')
    if not isinstance(pinned,Pcg64Pin) or actual_pin()!=pinned:
        raise ExecutionError('crucis.real_bit_source_pin_mismatch')
    import numpy as np
    # No prior draw, spawn, advance, distribution transform or absent seed.
    generator=np.random.PCG64(int.from_bytes(seed,'big'))
    words=generator.random_raw(20000,output=True)
    return b''.join(int(word).to_bytes(8,'big') for word in words)
