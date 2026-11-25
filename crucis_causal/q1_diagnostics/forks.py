"""QDA-03: plan exact content forks; verify observed request-slot differences."""
from copy import deepcopy
from crucis_causal.execution.model import canonical, digest
from .contracts import prefix, require
from .packets import validate, candidate_text


def branch_plan(common, control, test):
    common = prefix(common); a, b = validate(control), validate(test)
    require(a['question'] == b['question'] == common['question'] and
            a['domain'] == b['domain'] == common['domain'], 'fork_subject')
    if common['question'] == 'E1':
        require(a['observed_record'] == b['observed_record'] and a['basis'] == b['basis']
                and a['comment'] != b['comment'], 'E1_only_comment')
    else:
        require(a['input'] == b['input'] == common['components']['input'] and
                a['delivered'] is False and b['delivered'] is True, 'E2_delivery_pair')
    return {'question': common['question'], 'prefix': digest(canonical(common)),
        'control_packet': digest(canonical(a)), 'test_packet': digest(canonical(b)),
        'control_text': candidate_text(a), 'test_text': candidate_text(b),
        'scope': 'planned_information_fork_only', 'native_restoration_established': False,
        'dispatch_authorized': False}


def request_difference(control_request, test_request, *, path, control_text, test_text):
    """Compare complete supplied Native/provider request objects at one exact slot.

    Establishes the observed content difference only, never delivery, use,
    hidden-provider state equality or a full Native object-state checkpoint.
    """
    require(type(path) is list and 1 <= len(path) <= 12 and
            all(type(k) in (int, str) for k in path), 'slot_path')
    require(type(control_text) is str and type(test_text) is str and
            control_text and test_text and control_text != test_text, 'slot_text')
    normalized = []
    for request, text in ((control_request, control_text), (test_request, test_text)):
        raw = canonical(request); require(len(raw) <= 131072, 'request_byte_limit')
        value = deepcopy(request); parent = value
        try:
            for key in path[:-1]:
                require((type(parent) is list and type(key) is int and 0 <= key < len(parent)) or
                        (type(parent) is dict and type(key) is str and key in parent), 'slot_path')
                parent = parent[key]
            key = path[-1]
            require((type(parent) is list and type(key) is int and 0 <= key < len(parent)) or
                    (type(parent) is dict and type(key) is str and key in parent), 'slot_path')
            slot = parent[key]
            require(type(slot) is str and slot.count(text) == 1, 'unique_packet_slot')
            # A structured sentinel cannot collide with an ordinary string.
            before, after = slot.split(text)
            parent[key] = {'qda_slot_prefix': before, 'qda_slot_suffix': after}
        except (KeyError, IndexError, TypeError) as exc:
            from crucis_causal.execution.model import ExecutionError
            raise ExecutionError('qda.slot_path') from exc
        normalized.append(canonical(value))
    require(normalized[0] == normalized[1], 'request_changed_outside_packet')
    return {'scope': 'observed_request_slot_difference', 'same_outside_packet': True,
            'control_request': digest(canonical(control_request)),
            'test_request': digest(canonical(test_request)), 'path': list(path),
            'delivery_or_model_cause_established': False}
