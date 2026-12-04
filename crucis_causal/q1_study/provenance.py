"""Source identities are content checks, not scientific qualification (ST01)."""
from dataclasses import dataclass
import hashlib
import re
from crucis_causal.execution.model import ExecutionError


@dataclass(frozen=True)
class SourcePin:
    repository: str
    path: str
    commit: str
    git_blob: str
    sha256: str

    def verify(self, raw):
        if (not isinstance(raw, bytes) or not re.fullmatch('[0-9a-f]{40}', self.commit)
            or not re.fullmatch('[0-9a-f]{40}', self.git_blob)
            or not re.fullmatch('[0-9a-f]{64}', self.sha256)):
            raise ExecutionError('study.source_pin')
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        if blob != self.git_blob or hashlib.sha256(raw).hexdigest() != self.sha256:
            raise ExecutionError('study.source_changed')
        return self
