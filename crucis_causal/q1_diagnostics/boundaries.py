"""Native boundaries use installed source callables, not metadata code loading."""
from copy import deepcopy
from dataclasses import dataclass
from .contracts import require
from .accounts import key
from .forks import request_difference
from crucis_causal.execution.model import canonical, digest

E3_INSTRUCTION = ('Distinguish insufficient information from evidence of no relationship. '
    'State what the supplied evidence permits about this relationship. '
    "Keep any existing graph assertion's separate evidence basis explicit.")


@dataclass(frozen=True)
class Component:
    product: str
    question: str
    source_digest: dict
    build_request: object
    parse_response: object

    def __post_init__(self):
        key(self.product)
        require(self.question in ('E1','E2','E3','E4') and callable(self.build_request)
                and callable(self.parse_response), 'installed_component')
        # A digest binds supplied source; it does not install/qualify a callable.
        from crucis_causal.execution.schema import validate_value
        validate_value(self.source_digest, 'Digest')

    def request(self, state, packet):
        value = self.build_request(deepcopy(state), packet)
        require(type(value) is dict and len(canonical(value)) <= 131072, 'component_request')
        no_credentials(value)
        return deepcopy(value)

    def parse(self, raw):
        require(type(raw) is bytes and len(raw) <= 131072, 'component_reply')
        value = self.parse_response(raw)
        require(type(value) is dict and len(canonical(value)) <= 131072, 'component_parse')
        return deepcopy(value)


def no_credentials(value):
    if type(value) is dict:
        require(not {str(k).lower() for k in value} & {'authorization','api_key','api-key','access_token','password'}, 'credential_in_capture')
        for item in value.values(): no_credentials(item)
    elif type(value) in (list,tuple):
        for item in value: no_credentials(item)


def pair(component, state, control, test, *, path, control_text, test_text):
    require(isinstance(component,Component), 'installed_component')
    a,b = component.request(state,control),component.request(state,test)
    result = request_difference(a,b,path=path,control_text=control_text,test_text=test_text)
    return {'requests':(a,b),'check':result,'source_digest':component.source_digest,
            'component_product':component.product,'full_workflow_restoration_established':False}


def e3_request(*, native_request, path, supports_abstention):
    """Explicit reminder variant; inability to express abstention remains held."""
    require(type(supports_abstention) is bool, 'response_capability')
    if not supports_abstention:
        return {'state':'held','reason':'native_interface_cannot_express_abstention','request':None}
    value = deepcopy(native_request); parent = value
    require(type(path) is list and 1 <= len(path) <= 12, 'slot_path')
    try:
        for item in path[:-1]:
            require((type(parent) is dict and type(item) is str and item in parent) or
                    (type(parent) is list and type(item) is int and 0 <= item < len(parent)), 'instruction_slot')
            parent = parent[item]
        last = path[-1]
        require((type(parent) is dict and type(last) is str and last in parent) or
                (type(parent) is list and type(last) is int and 0 <= last < len(parent)), 'instruction_slot')
        require(type(parent[last]) is str, 'instruction_slot')
        parent[last] += '\n' + E3_INSTRUCTION
    except (KeyError,IndexError,TypeError): require(False, 'instruction_slot')
    no_credentials(value)
    return {'state':'constructed_not_qualified','request':value,'variant':'explicit_insufficiency_instruction',
            'actual_interface_qualification_required':True}


def e4_observation_pair(control, test):
    """Bind actual Native world/action receipts; never construct a substitute sampler."""
    from .contracts import fields, link
    for value in (control,test):
        fields(value,('world','prefix','question','action','observation','receipt'))
        for name in ('world','prefix','action','observation','receipt'): link(value[name])
        key(value['question'])
    require(all(control[k] == test[k] for k in ('world','prefix','question')), 'e4_common_world')
    require(control['action'] != test['action'], 'e4_distinct_actions')
    return {'state':'receipt_bindings_only','control':deepcopy(control),'test':deepcopy(test),
            'finite_sample_warrant_established':False,'autonomous_seeking_effect_established':False}
