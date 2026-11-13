"""Pinned Copilot knowledge-return mechanics, without scientific policy.

DLV-08/09/10. An owning worker supplies the actual state, function, callbacks
and source pins. This module imports no Copilot code and starts no workflow.
It never changes algorithm selection, pruning, prompts or native source files.
"""
import copy
import functools
import inspect
from pathlib import Path
import threading

from crucis_causal.execution.model import ExecutionError, canonical, identity
from crucis_causal.execution.registry import callable_value, _verify_implementation
from crucis_causal.execution.stage_boundary import decode_before

FIELD = 'global_state.user_data.knowledge_docs'


class KnowledgeAccessor:
    """Live object/list identity is checked, beyond serialized metadata labels."""
    def __init__(self, state, template, source_pin, advance_event):
        _verify_implementation(source_pin)
        if not isinstance(advance_event, threading.Event): raise ExecutionError('crucis.actual_native_advance_event_required')
        if advance_event.is_set(): raise ExecutionError('crucis.native_stage_already_advanced')
        self.state, self.user_data = state, state.user_data
        self.documents = self.user_data.knowledge_docs
        self.source_pin, self.advance_event = source_pin, advance_event
        self._state_identity = identity()
        self.template = copy.deepcopy(template)
        self.template.update(field_name=FIELD, field_type='list', state_identity=self._state_identity)
        if type(self.documents) is not list: raise ExecutionError('crucis.native_document_list_required')
        # Actual captured order must agree with the predeclared native map.
        self.order = list(self.user_data.processed_data.columns)
        if any(type(x) is not str for x in self.order) or self.order != template['domain_order']:
            raise ExecutionError('crucis.native_stage_domain_order_changed')
        self.read()

    def _current(self):
        _verify_implementation(self.source_pin)
        if self.state.user_data is not self.user_data or self.user_data.knowledge_docs is not self.documents:
            raise ExecutionError('crucis.native_stage_live_object_replaced')
        if list(self.user_data.processed_data.columns) != self.order:
            raise ExecutionError('crucis.native_stage_domain_order_changed')
        if type(self.documents) is not list or any(type(x) is not str for x in self.documents):
            raise ExecutionError('crucis.native_document_list_required')

    def read(self):
        self._current()
        return decode_before(canonical({**self.template, 'documents': list(self.documents)}), after=True)

    def append(self, document):
        self._current()
        # The owning common receiver admits bytes, bounds, timing and authority.
        # No conversion, normalization, splitting or replacement occurs here.
        if type(document) is not str: raise ExecutionError('crucis.native_whole_document_required')
        self.documents.append(document)

    def advance(self):
        self._current()
        self.advance_event.set()


def wrap_knowledge_info(original, source_pin, pause, *, callback='preprocess.dataset.knowledge_info'):
    """Install explicitly in an owned worker; one exact return boundary only.

    `pause` is an already supplied callable with signature (global_state). It
    owns bounded waiting/control. Native completion is not inferred from its
    return, an Event, or the wrapper's existence.
    """
    _verify_implementation(source_pin)
    if original.__module__ + '.' + original.__qualname__ != callback:
        raise ExecutionError('crucis.native_callback_identity_mismatch')
    if list(inspect.signature(original).parameters) != ['args', 'global_state'] or list(inspect.signature(callable_value(pause)).parameters) != ['global_state']:
        raise ExecutionError('crucis.native_knowledge_callback_signature')
    source_path = inspect.getsourcefile(original)
    if source_path is None: raise ExecutionError('crucis.native_callback_source_unavailable')
    from crucis_causal.connections.validation import content_bytes
    artifact = next(r for r in source_pin.source_view.records if r['id'] == source_pin.reference['target'])
    raw = content_bytes(artifact['payload']['content'])
    if Path(source_path).resolve().read_bytes() != raw:
        raise ExecutionError('crucis.native_callback_actual_source_mismatch')
    calls = 0
    lock = threading.Lock()
    @functools.wraps(original)
    def wrapped(args, global_state):
        nonlocal calls
        with lock:
            calls += 1
            if calls != 1: raise ExecutionError('crucis.native_boundary_repeated')
        result = original(args, global_state)
        if result is not global_state: raise ExecutionError('crucis.native_knowledge_state_replaced')
        callable_value(pause)(result)
        return result
    return wrapped
