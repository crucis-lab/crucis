"""Bounded archive inspection; never executes members or selects main rows."""
from dataclasses import dataclass
import csv
import hashlib
import io
import re
import stat
from pathlib import Path, PurePosixPath
import zipfile
from crucis_causal.execution.model import ExecutionError


@dataclass(frozen=True)
class IntakeLimits:
    compressed: int = 64 * 1048576
    expanded: int = 512 * 1048576
    entry: int = 384 * 1048576
    members: int = 512
    buffer: int = 32 * 1048576
    row_bytes: int = 65536
    rows: int = 1000000

    def __post_init__(self):
        if any(type(getattr(self, k)) is not int or getattr(self, k) <= 0 for k in self.__dataclass_fields__):
            raise ExecutionError('study.intake_limit')


@dataclass(frozen=True)
class ArchiveReceipt:
    md5: str
    sha256: str
    bytes: int
    members: tuple


class Archive:
    """Keeps the validated file descriptor open, avoiding path-swap reuse."""
    def __init__(self, path, expected_md5, *, limits=IntakeLimits()):
        self.limits = limits
        if not re.fullmatch('[0-9a-f]{32}', expected_md5): raise ExecutionError('study.archive_digest')
        self.file = Path(path).open('rb')
        try:
            md5, sha, count = hashlib.md5(), hashlib.sha256(), 0
            while True:
                block = self.file.read(min(limits.buffer, 1048576))
                if not block: break
                count += len(block)
                if count > limits.compressed: raise ExecutionError('study.archive_bytes')
                md5.update(block); sha.update(block)
            if md5.hexdigest() != expected_md5: raise ExecutionError('study.archive_changed')
            self.file.seek(0); self.zip = zipfile.ZipFile(self.file)
            members = self.zip.infolist()
            if len(members) > limits.members or sum(i.file_size for i in members) > limits.expanded:
                raise ExecutionError('study.archive_limits')
            names = set()
            for i in members:
                p = PurePosixPath(i.filename)
                mode = i.external_attr >> 16
                if (not i.filename or i.orig_filename != i.filename or '\\' in i.orig_filename or p.is_absolute() or '..' in p.parts or
                    ':' in i.filename or i.filename in names or i.flag_bits & 1 or
                    stat.S_ISLNK(mode) or (stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR)) or
                    i.file_size > limits.entry or i.filename.lower().endswith(('.zip', '.tar', '.gz', '.7z'))):
                    raise ExecutionError('study.unsafe_archive_member')
                names.add(i.filename)
            self.receipt = ArchiveReceipt(md5.hexdigest(), sha.hexdigest(), count,
                tuple((i.filename, i.file_size, i.CRC) for i in members))
            self._expanded_read = 0
        except BaseException:
            self.file.close()
            raise

    def __enter__(self): return self
    def __exit__(self, *args): self.zip.close(); self.file.close()

    def member(self, basename):
        if PurePosixPath(basename).name != basename: raise ExecutionError('study.basename_only')
        matches = [i for i in self.zip.infolist() if not i.is_dir() and PurePosixPath(i.filename).name == basename]
        if len(matches) != 1: raise ExecutionError('study.ambiguous_archive_member')
        return matches[0]

    def rows(self, basename):
        """Read bounded UTF-8 CSV lines; full source order and raw fields survive."""
        item = self.member(basename)
        consumed = 0
        with self.zip.open(item) as stream:
            line = stream.readline(self.limits.row_bytes + 1)
            consumed += len(line); self._charge(line)
            header = self._line(line)
            if not header or len(set(header)) != len(header): raise ExecutionError('study.csv_header')
            yield tuple(header)
            count = 0
            while True:
                line = stream.readline(self.limits.row_bytes + 1)
                if not line: break
                consumed += len(line); self._charge(line); count += 1
                if count > self.limits.rows: raise ExecutionError('study.csv_rows')
                row = self._line(line)
                if len(row) != len(header): raise ExecutionError('study.csv_width')
                yield tuple(row)
        if consumed != item.file_size: raise ExecutionError('study.archive_short_read')

    def _charge(self, line):
        self._expanded_read += len(line)
        if len(line) > self.limits.row_bytes or self._expanded_read > self.limits.expanded:
            raise ExecutionError('study.intake_read_budget')

    @staticmethod
    def _line(raw):
        try:
            text = raw.decode('utf-8')
            if '\x00' in text or text.startswith('\ufeff'): raise ValueError('invalid text')
            rows = list(csv.reader(io.StringIO(text), strict=True))
            if len(rows) != 1: raise ValueError('multiline CSV unsupported')
            return rows[0]
        except (UnicodeError, csv.Error, ValueError) as e:
            raise ExecutionError('study.csv_encoding') from e
