"""One-request component mechanics installed inside the existing S3 boundary.

Cooperative same-host counters/store/ledger are reused, not a new execution
coordinator. An installed transport must separately qualify physical-send/retry
behavior. No provider, credential, scientific input or authority is discovered.
"""
import base64
from copy import deepcopy
import json
from pathlib import Path

from crucis_causal.execution import api, codec
from crucis_causal.execution.drivers import NativeDriver, NativeMechanics, NativeReply
from crucis_causal.execution.model import canonical, digest, known, qualified, unknown
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.execution.store import ArtifactStore
from crucis_causal.q1_study.runtime import Counter, Envelope
from crucis_causal.q1_study.budget import Ledger
from .accounts import key, resolve_ref
from .contracts import fields, link, read_captured, require, loads_json
from .boundaries import Component, no_credentials
from .storage import Retention


class NativeParseError(ValueError):
    """Installed source parser's explicitly classified invalid Native response."""


class NeedsExternalResponse(RuntimeError):
    """The selected component cutoff ends before an additional external call."""


def binding(branch, request, component, *, counter_path):
    key(branch); require(isinstance(component,Component), 'installed_component'); no_credentials(request)
    require(type(request) is dict and len(canonical(request)) <= 131072, 'component_request')
    return digest(canonical({'branch':branch,'request':request,'product':component.product,
                             'question':component.question,'source_digest':component.source_digest,
                             'counter_path':str(Path(counter_path).resolve())}))['value']


def purpose_mapping(value, assessment, read):
    """Verify a scoped adoption claim, not live execution authority."""
    raw = read_captured(value, read)
    body = loads_json(raw)
    fields(body, ('format','runtime_purpose','study_purpose','original_population_member','text_unknown_limit_microUSD'))
    require(body['format'] == {'name':'crucis.qda.runtime_purpose','version':'1.0.0'}
            and body['runtime_purpose'] == 'main_study' and body['study_purpose'] == 'diagnostic_addendum'
            and body['original_population_member'] is False, 'runtime_purpose_mapping')
    require(type(body['text_unknown_limit_microUSD']) is int and 0 <= body['text_unknown_limit_microUSD'] <= 2_000_000,
            'runtime_uncertainty_policy')
    record = resolve_ref(assessment, 's3.assessment', read)['payload']
    require(record['question'] == {'name':'qda.runtime_purpose_adoption','version':'1.0.0'}
            and record['result'] == known(True) and value['artifact'] in record['basis']['members'], 'runtime_purpose_adoption')
    return body


class OneRequest:
    def __init__(self, *, branch, request, component, counter, envelope, store,
                 ledger, financial_key, physical_send, elapsed_ns, quote, retention,
                 runtime_mapping=None, read=None, uncertainty_limit_microUSD=0):
        require(isinstance(component,Component) and isinstance(counter,Counter)
                and isinstance(envelope,Envelope) and isinstance(store,ArtifactStore)
                and isinstance(ledger,Ledger) and callable(physical_send) and callable(elapsed_ns)
                and callable(quote), 'installed_runtime_objects')
        self.branch = key(branch); self.component = component
        self.request = deepcopy(request)
        self.binding = binding(branch, request, component,counter_path=counter.path)
        require(envelope.profile == 'qda.component.1.' + self.binding
                and envelope.requests == 1 and envelope.fits == 0
                and envelope.completion_tokens <= 25000 and envelope.bytes <= 33554432,
                'component_envelope')
        if envelope.purpose == 'main_study':
            require(runtime_mapping is not None and read is not None, 'live_purpose_mapping_required')
            fields(runtime_mapping, ('mapping','assessment'))
            mapped = purpose_mapping(runtime_mapping['mapping'],runtime_mapping['assessment'],read)
            require(uncertainty_limit_microUSD == mapped['text_unknown_limit_microUSD'], 'runtime_uncertainty_policy')
            require(any(k in request for k in ('max_tokens','max_completion_tokens')), 'live_wire_completion_cap_required')
        for field in ('max_tokens','max_completion_tokens'):
            if field in request:
                require(type(request[field]) is int and 0 < request[field] <= envelope.completion_tokens, 'completion_cap')
        require(type(uncertainty_limit_microUSD) is int and 0 <= uncertainty_limit_microUSD <= 2_000_000, 'runtime_uncertainty_policy')
        self.uncertainty_limit = uncertainty_limit_microUSD
        self.counter, self.envelope, self.store = counter, envelope, store
        self.ledger, self.financial_key = ledger, key(financial_key)
        self.physical_send, self.elapsed_ns = physical_send, elapsed_ns
        self.quote = quote
        require(isinstance(retention,Retention) and retention.store is store, 'shared_retention_required')
        self.retention = retention

    def _reservation(self):
        all_rows = self.ledger.inspect()['runs']
        require(not any(type(r[6]) is str and r[6].startswith('qda.auditor_fault.') for r in all_rows), 'campaign_auditor_fault')
        potential = sum(r[2] if r[5] == 'reserved' else r[4] for r in all_rows)
        require(potential <= self.uncertainty_limit, 'unresolved_text_cover')
        rows = [r for r in all_rows if r[0] == self.financial_key]
        require(len(rows) == 1 and rows[0][1] == self.binding and rows[0][5] == 'reserved', 'actual_financial_reservation_required')
        require(0 < rows[0][2] <= 3_000_000, 'branch_financial_cap')
        return rows[0][2]

    def _retain(self, value):
        raw = canonical(value); require(len(raw) <= 1048576, 'outcome_byte_limit')
        d = digest(raw)
        # Possible retained bytes are charged before the actual content install.
        self.counter.enter('result.' + d['value'], 'bytes', len(raw), self.elapsed_ns(), envelope=self.envelope)
        require(self.retention.put({'key':self.binding,'maximum':1048576},raw) == d, 'outcome_retention')
        return raw, d

    def execute(self):
        """Called by installed S3 mechanics only after DriverBoundary.enter.

        Calling this ordinary Python object is not a hostile-code security model.
        The S3 installation/owner remains the authority boundary.
        """
        cap = self._reservation()
        require(binding(self.branch,self.request,self.component,counter_path=self.counter.path) == self.binding, 'component_changed_after_binding')
        maximum = self.quote(deepcopy(self.request),self.envelope)
        require(type(maximum) is int and 0 <= maximum <= cap, 'request_quote_exceeds_reservation')
        self.retention.reserve(self.binding,1048576)
        self.counter.enter('request.' + self.binding, 'requests', 1, self.elapsed_ns(), envelope=self.envelope)
        state = 'reply_unobserved'; response = None; parsed = None; reported_cost = None; unvalidated_cost = None
        try:
            reply = self.physical_send(deepcopy(self.request))
        except (OSError,TimeoutError):
            reply = None
        if reply is not None:
            fields(reply, ('raw','reported_cost_microUSD'))
            response = reply['raw']; reported_cost = reply['reported_cost_microUSD']
            require(type(response) is bytes and len(response) <= 131072, 'physical_reply_bound')
            if reported_cost is not None and not (type(reported_cost) is int and 0 <= reported_cost <= cap):
                unvalidated_cost = str(reported_cost) if type(reported_cost) is int and len(str(reported_cost)) <= 32 else 'invalid_cost_type_or_extent'
                reported_cost = None; state = 'auditor_fault'
            elif reported_cost is not None and reported_cost > maximum:
                state = 'auditor_fault'
            else:
                try:
                    parsed = self.component.parse(response); state = 'parsed'
                except NativeParseError: state = 'parse_failure'
                except NeedsExternalResponse: state = 'needs_external_response'
                except Exception: state = 'auditor_fault'
        value = {'format':{'name':'crucis.qda.outcome','version':'1.0.0'},
                 'branch':self.branch,'binding':self.binding,'product':self.component.product,
                 'question':self.component.question,'request_digest':digest(canonical(self.request)),
                 'source_digest':self.component.source_digest,'maximum_request_microUSD':maximum,
                 'state':state,'response_base64':None if response is None else base64.b64encode(response).decode('ascii'),
                 'parsed':parsed,'reported_cost_microUSD':reported_cost,
                 'unvalidated_cost':unvalidated_cost,
                 'provider_job_identity':'not_established','scope':'request_boundary_component',
                 'full_workflow_result_established':False}
        raw, pin = self._retain(value)
        evidence = 'qda.auditor_fault.' if state == 'auditor_fault' else 'qda.outcome.'
        self.ledger.settle(self.financial_key, self.binding, reported_cost or 0,
                           cap if reported_cost is None else 0, evidence + 'sha256.' + pin['value'])
        return raw

    def recover(self):
        """Read only a retained matching result; no physical send or new entry."""
        require(binding(self.branch,self.request,self.component,counter_path=self.counter.path) == self.binding, 'component_changed_after_binding')
        found = []
        for name,kind,size,_ in self.counter.snapshot():
            if kind != 'bytes' or not name.startswith('result.'): continue
            d = {'algorithm':'sha256','value':name[7:],'byte_length':str(size),'scope':{'kind':'full_content'}}
            try: raw = self.store.read(d)
            except OSError: continue
            from .documents import loads
            value = loads(raw)
            require(value['binding'] == self.binding and value['branch'] == self.branch
                    and value['request_digest'] == digest(canonical(self.request)), 'recovered_result_subject')
            found.append((value,d))
        require(len(found) <= 1, 'conflicting_component_results')
        return {'state':'retained_result' if found else 'unresolved','result':found[0] if found else None,
                'resubmission_authorized':False}

    def reconcile_settlement(self):
        recovered = self.recover()
        require(recovered['state'] == 'retained_result', 'settlement_without_result')
        value,pin = recovered['result']
        rows = [r for r in self.ledger.inspect()['runs'] if r[0] == self.financial_key]
        require(len(rows) == 1 and rows[0][1] == self.binding, 'settlement_subject')
        cap = rows[0][2]; cost = value['reported_cost_microUSD']
        evidence = 'qda.auditor_fault.' if value['state'] == 'auditor_fault' else 'qda.outcome.'
        self.ledger.settle(self.financial_key,self.binding,cost or 0,cap if cost is None else 0,
                           evidence + 'sha256.' + pin['value'])
        return {'state':'settled_at_reported_cost_scope','provider_invoice_verified':False}


class Mechanics:
    """A thin adapter; S3 still owns preparation, guarded issue and capture."""
    def __init__(self, runner, *, prepare_arguments, subject):
        require(isinstance(runner,OneRequest) and callable(prepare_arguments), 'component_mechanics')
        self.runner, self.prepare_arguments = runner, prepare_arguments
        fields(subject, ('request','attempt','scientific_binding'))
        from .accounts import typed_ref
        for role,kind in (('request','s1.request'),('attempt','s1.attempt'),('scientific_binding','s2.run_binding')):
            typed_ref(subject[role],kind)
        self.subject = deepcopy(subject)

    def prepare(self, binding, inputs, context):
        for role,expected in self.subject.items():
            rows = [qualified(e.reference,e.source_package) for e in inputs.entries if e.role == 's3.role.' + role]
            require(rows == [expected], 's3_component_subject_mismatch')
        args = self.prepare_arguments(binding,inputs,context)
        fields(args, ('component_binding',))
        require(args['component_binding'] == self.runner.binding, 's3_component_binding')
        return args

    def invoke(self, call):
        require(call.invocation == {'component_binding':self.runner.binding}, 's3_component_binding')
        raw = self.runner.execute(); result = json.loads(raw)
        attempts = [qualified(e.reference,e.source_package) for e in call.request.inputs.entries if e.role == 's3.role.attempt']
        require(len(attempts) == 1, 's3_component_attempt')
        return NativeReply(raw,{'name':'s1.json','version':'0.1.0-proposal.1'},
            unknown('qda.provider_reply_unobserved') if result['state'] == 'reply_unobserved' else known(True),
            origin_attempt=attempts[0])


def install(*, registry, component, implementation, boundary, receiver, channel, mechanics):
    require(isinstance(mechanics,Mechanics), 'component_mechanics')
    from crucis_causal.execution.model import contract
    supplied = NativeMechanics(receiver,channel,supplied_callable(mechanics.prepare),
        ((contract('s3.op.launch'),supplied_callable(mechanics.invoke)),))
    driver = NativeDriver(component,implementation,boundary,supplied)
    driver.install(registry)
    return driver
