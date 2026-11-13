"""Owned local stage receiver with durable uncertainty fences (DLV-08/09/10).

An explicitly installed broker must pass the existing S3 DriverBoundary before
forwarding effects. This receiver's private channel capability is not an S3
grant. No wire value installs an accessor, authenticates a channel or grants
authority. This is a cooperative local process profile, not hostile-code
isolation, power-loss certification or distributed exactly-once delivery.
"""
import copy
from contextlib import contextmanager
from dataclasses import dataclass
import inspect
import json
from pathlib import Path
import sqlite3
import threading

from . import api, stage_records as records
from .authority import Authority
from .clock import require_before
from .model import ExecutionError, canonical, digest, identity, known
from .registry import callable_value, _verify_implementation
from .stage_boundary import decode_before, appended, check_bounds

PROFILE = {'name': 'crucis.declared_stage_document.local_receiver', 'version': records.VERSION}
_APPLICATION = 1129464659


@dataclass(frozen=True, slots=True)
class StageAccessor:
    implementation: api.PinnedArtifactIdentity
    read: api.SuppliedCallable
    append: api.SuppliedCallable
    advance: api.SuppliedCallable


class StageReceiver:
    """One immutable stage in an explicitly owned SQLite ledger.

    The actual accessor remains in the native owner process. Read/append/advance
    are mechanical callbacks, not generic scientific policy. Guard and clock
    are live supplied services. Reopening never invokes a callback to reconstruct
    a missing receipt or a destroyed process memory image.
    """
    def __init__(self, ledger, before, bounds, disposition, accessor, guard, clock, *, create=False):
        if not isinstance(accessor, StageAccessor): raise ExecutionError('crucis.actual_stage_accessor_required')
        _verify_implementation(accessor.implementation)
        for method, signature in ((accessor.read, []), (accessor.append, ['document']),
                (accessor.advance, []), (guard, ['operation', 'command', 'before']), (clock, [])):
            if list(inspect.signature(callable_value(method)).parameters) != signature:
                raise ExecutionError('crucis.stage_runtime_signature')
        self.before = decode_before(canonical(before))
        check_bounds(bounds)
        if disposition not in ('none_by_condition', 'forbidden_by_route', 'one_by_policy'):
            raise ExecutionError('crucis.receiver_document_disposition')
        self.bounds, self.disposition = copy.deepcopy(bounds), disposition
        self.accessor, self.guard, self.clock = accessor, guard, clock
        self.path = Path(ledger).resolve()
        if str(self.path).startswith('\\\\'): raise ExecutionError('crucis.receiver_network_store_unqualified')
        self.authority, self.lock = Authority(), threading.RLock()
        self.stage = digest(canonical({'attempt': before['attempt'], 'stage_occurrence': before['stage_occurrence'],
            'original_launch': before['original_launch']}))['value']
        self.binding = canonical({'contract': PROFILE, 'before': self.before, 'bounds': self.bounds,
            'disposition': disposition, 'accessor': accessor.implementation.content_digest}).decode('utf-8')
        if type(create) is not bool: raise ExecutionError('crucis.receiver_explicit_open_mode_required')
        self._creating = create
        if create:
            try:
                # Explicit fresh-stage creation cannot replace an old ledger or
                # infer from its absence that no earlier effect occurred.
                with self.path.open('xb'): pass
            except FileExistsError as exc: raise ExecutionError('crucis.receiver_ledger_already_exists') from exc
        elif not self.path.is_file(): raise ExecutionError('crucis.receiver_ledger_unavailable')
        with self._db() as db:
            if create:
                db.execute('PRAGMA application_id=' + str(_APPLICATION))
                db.execute('CREATE TABLE stage (id TEXT PRIMARY KEY, binding TEXT NOT NULL, epoch TEXT NOT NULL, phase TEXT NOT NULL, delivery TEXT, advancement TEXT)')
                db.execute('CREATE TABLE command (id TEXT PRIMARY KEY, stage TEXT NOT NULL, kind TEXT NOT NULL, fingerprint TEXT NOT NULL, phase TEXT NOT NULL, receipt TEXT)')
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT binding FROM stage WHERE id=?', (self.stage,)).fetchone()
            if row is None:
                if not create: raise ExecutionError('crucis.receiver_stage_history_unavailable')
                # One ledger cannot silently be repurposed for another stage.
                if db.execute('SELECT COUNT(*) FROM stage').fetchone()[0]:
                    raise ExecutionError('crucis.receiver_stage_identity_mismatch')
                db.execute('INSERT INTO stage VALUES (?,?,?,?,NULL,NULL)', (self.stage, self.binding, identity(), 'paused'))
            elif row[0] != self.binding: raise ExecutionError('crucis.receiver_stage_binding_mismatch')
            db.execute('COMMIT')
        self._creating = False

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.path.as_uri() + '?mode=rw', uri=True, timeout=1, isolation_level=None)
        try:
            application = db.execute('PRAGMA application_id').fetchone()[0]
            if application != _APPLICATION and not (self._creating and application == 0):
                raise ExecutionError('crucis.receiver_ledger_not_owned')
            mode = db.execute('PRAGMA journal_mode=DELETE').fetchone()[0]
            db.execute('PRAGMA synchronous=FULL')
            if mode.lower() != 'delete' or db.execute('PRAGMA synchronous').fetchone()[0] != 2:
                raise ExecutionError('crucis.receiver_sqlite_profile_unestablished')
            yield db
        finally:
            if db.in_transaction: db.rollback()
            db.close()

    def _stage(self, db):
        row = db.execute('SELECT epoch,phase,delivery,advancement FROM stage WHERE id=? AND binding=?',
            (self.stage, self.binding)).fetchone()
        if row is None: raise ExecutionError('crucis.receiver_stage_identity_mismatch')
        return row

    def _live(self, operation, command, *, settlement=False):
        reading = callable_value(self.clock)()
        if not isinstance(reading, api.ClockReading): raise ExecutionError('crucis.live_receiver_clock_required')
        require_before(known(self.bounds['settlement_deadline' if settlement else 'execution_deadline']), reading)
        if callable_value(self.guard)(operation, copy.deepcopy(command), copy.deepcopy(self.before)) is not True:
            raise ExecutionError('crucis.live_receiver_owner_denied')
        _verify_implementation(self.accessor.implementation)
        return reading

    def _channel(self, db, channel):
        row = self._stage(db)
        self.authority.check(channel, {'contract': PROFILE, 'stage': self.stage, 'epoch': row[0]})
        return row

    def open_channel(self):
        """Actual in-process issuance; never call this from a metadata decoder."""
        with self.lock, self._db() as db:
            self._live('attach_control', None, settlement=True)
            row = self._stage(db)
            return self.authority.issue({'contract': PROFILE, 'stage': self.stage, 'epoch': row[0]}, control=True)

    def takeover(self, channel):
        """A surviving receiver fences old sessions only after quiescence."""
        with self.lock, self._db() as db:
            self._live('takeover', None, settlement=True)
            db.execute('BEGIN IMMEDIATE'); row = self._channel(db, channel)
            if row[1] in ('applying', 'advancing'):
                raise ExecutionError('crucis.receiver_inflight_effect_unsettled')
            epoch = identity()
            db.execute('UPDATE stage SET epoch=? WHERE id=?', (epoch, self.stage)); db.execute('COMMIT')
            return self.authority.issue({'contract': PROFILE, 'stage': self.stage, 'epoch': epoch}, control=True)

    def observe_stage(self, channel):
        with self.lock, self._db() as db:
            self._channel(db, channel); self._live('observe_stage', None)
            value = decode_before(canonical(callable_value(self.accessor.read)()), after=True)
            # A snapshot describes only this pinned projection, not hidden state.
            return copy.deepcopy(value)

    def _command(self, command):
        records.validate_value(command, 'KnownRef(effect_command)')
        if command['binding'] != 'external': raise ExecutionError('crucis.qualified_receiver_command_required')
        return canonical(command).decode('utf-8')

    def lookup_insertion(self, channel, command):
        """Read only. A durable applying fence remains unknown after reopen."""
        command_id = self._command(command)
        with self.lock, self._db() as db:
            self._channel(db, channel); self._live('lookup_insertion', command, settlement=True)
            row = db.execute('SELECT kind,phase,receipt FROM command WHERE id=? AND stage=?', (command_id, self.stage)).fetchone()
            if row is None: return {'classification': 'unknown', 'command': command, 'reason': 'no_receipt'}
            if row[0] != 'insert': raise ExecutionError('crucis.receiver_command_kind_mismatch')
            return json.loads(row[2]) if row[1] == 'committed' else {
                'classification': 'unknown', 'command': command, 'reason': 'applying_fence_without_receipt'}

    def insert_document_once(self, channel, command, document):
        command_id = self._command(command)
        expected = {**copy.deepcopy(self.before), 'documents': self.before['documents'] + [document]}
        appended(self.before, expected, document)
        fingerprint = canonical({'command': command, 'stage': self.stage, 'before': self.before,
            'document': document, 'kind': 'insert'}).decode('utf-8')
        with self.lock, self._db() as db:
            db.execute('BEGIN IMMEDIATE'); stage = self._channel(db, channel)
            self._live('insert_document_once', command)
            if self.disposition != 'one_by_policy': raise ExecutionError('crucis.receiver_document_forbidden')
            previous = db.execute('SELECT fingerprint,phase,receipt FROM command WHERE id=?', (command_id,)).fetchone()
            if previous is not None:
                if previous[0] != fingerprint: raise ExecutionError('crucis.receiver_command_bytes_changed')
                if previous[1] == 'committed': return json.loads(previous[2])
                raise ExecutionError('crucis.receiver_insertion_unresolved_no_reapply')
            if stage[1] != 'paused' or stage[2] is not None:
                raise ExecutionError('crucis.receiver_stage_already_claimed')
            before = decode_before(canonical(callable_value(self.accessor.read)()))
            if before != self.before: raise ExecutionError('crucis.receiver_before_state_changed')
            db.execute('INSERT INTO command VALUES (?,?,?,?,?,NULL)', (command_id, self.stage, 'insert', fingerprint, 'applying'))
            db.execute('UPDATE stage SET phase=?,delivery=? WHERE id=?', ('applying', command_id, self.stage))
            db.execute('COMMIT')
            # No retry or rollback around this uncertainty window. An exception
            # or process death leaves applying durable and prevents a new apply.
            self._live('insert_document_once', command)
            callable_value(self.accessor.append)(document)
            after = decode_before(canonical(callable_value(self.accessor.read)()), after=True)
            appended(before, after, document)
            receipt = {'contract': PROFILE, 'classification': 'positive', 'command': command,
                'stage_occurrence': before['stage_occurrence'], 'mutation': 'one_append_observed',
                'before': before, 'after': after, 'advancement': 'still_paused'}
            db.execute('BEGIN IMMEDIATE')
            row = self._stage(db)
            if row[0] != stage[0] or row[1:3] != ('applying', command_id):
                raise ExecutionError('crucis.receiver_fence_changed_after_possible_effect')
            db.execute('UPDATE command SET phase=?,receipt=? WHERE id=?', ('committed', canonical(receipt).decode('utf-8'), command_id))
            db.execute('UPDATE stage SET phase=? WHERE id=?', ('inserted', self.stage)); db.execute('COMMIT')
            return copy.deepcopy(receipt)

    def advance_without_document(self, channel, command):
        if self.disposition == 'one_by_policy': raise ExecutionError('crucis.receiver_document_required_before_advance')
        return self._advance(channel, command, None)

    def advance_after_delivery(self, channel, command, delivery_command):
        if self.disposition != 'one_by_policy': raise ExecutionError('crucis.receiver_addition_not_declared')
        return self._advance(channel, command, self._command(delivery_command))

    def _advance(self, channel, command, delivery):
        command_id = self._command(command)
        fingerprint = canonical({'command': command, 'stage': self.stage, 'delivery': delivery, 'kind': 'advance'}).decode('utf-8')
        with self.lock, self._db() as db:
            db.execute('BEGIN IMMEDIATE'); stage = self._channel(db, channel); self._live('advance', command)
            previous = db.execute('SELECT fingerprint,phase,receipt FROM command WHERE id=?', (command_id,)).fetchone()
            if previous:
                if previous[0] != fingerprint: raise ExecutionError('crucis.receiver_command_bytes_changed')
                if previous[1] == 'committed': return json.loads(previous[2])
                raise ExecutionError('crucis.receiver_advancement_unresolved_no_reapply')
            required_phase = 'paused' if delivery is None else 'inserted'
            if stage[1] != required_phase or stage[2] != delivery or stage[3] is not None:
                raise ExecutionError('crucis.receiver_advance_not_settled')
            if delivery is None:
                boundary_state = decode_before(canonical(callable_value(self.accessor.read)()))
                if boundary_state != self.before:
                    raise ExecutionError('crucis.receiver_before_state_changed')
            else:
                result = db.execute('SELECT receipt FROM command WHERE id=? AND phase=?', (delivery, 'committed')).fetchone()
                if result is None: raise ExecutionError('crucis.receiver_delivery_not_committed')
                expected = json.loads(result[0])['after']
                boundary_state = decode_before(canonical(callable_value(self.accessor.read)()), after=True)
                if boundary_state != expected:
                    raise ExecutionError('crucis.receiver_after_state_changed')
            db.execute('INSERT INTO command VALUES (?,?,?,?,?,NULL)', (command_id, self.stage, 'advance', fingerprint, 'applying'))
            db.execute('UPDATE stage SET phase=?,advancement=? WHERE id=?', ('advancing', command_id, self.stage)); db.execute('COMMIT')
            self._live('advance', command)
            callable_value(self.accessor.advance)()
            receipt = {'contract': PROFILE, 'classification': 'positive', 'command': command,
                'stage_occurrence': self.before['stage_occurrence'], 'advancement': 'callback_returned',
                'native_completion': 'not_established', 'before_advance': boundary_state,
                'document_disposition': self.disposition,
                'delivery_command': json.loads(delivery) if delivery is not None else None}
            db.execute('BEGIN IMMEDIATE')
            row = self._stage(db)
            if row[0] != stage[0] or row[1] != 'advancing' or row[3] != command_id:
                raise ExecutionError('crucis.receiver_fence_changed_after_possible_effect')
            db.execute('UPDATE command SET phase=?,receipt=? WHERE id=?', ('committed', canonical(receipt).decode('utf-8'), command_id))
            db.execute('UPDATE stage SET phase=? WHERE id=?', ('advanced', self.stage)); db.execute('COMMIT')
            return copy.deepcopy(receipt)
