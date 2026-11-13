"""Actual local mutation with synthetic launch metadata and explicit qualification."""
import copy
from pathlib import Path
import tempfile
from types import SimpleNamespace

from declared_controlled_reference_case import Fixture
import declared_stage_case as case
from test_audit_declared_stage_receiver import Memory
from test_audit_execution_wire import implementation
from crucis_causal.execution import stage_records as records
from crucis_causal.execution.model import Builder, canonical, contract, identity, index, known, not_applicable, qualified, reference, scope, unknown
from crucis_causal.execution.registry import supplied_callable
from crucis_causal.execution.stage_receiver import StageReceiver, StageAccessor, PROFILE
from crucis_causal.measurement import delivery_evidence as delivery


class EvidenceFixture:
    def __init__(self, fixture=None):
        self.f = f = fixture if fixture is not None else Fixture(); x = f.x
        self.pin = implementation(Path(delivery.__file__).read_bytes()); f.add(self.pin.source_view)
        resolver = records.resolver_for(x.read()); launch, lpid = resolver.record(x.plan['native']['launch_intent'], x.plan['native']['launch_intent']['package_id'])
        b = Builder('Synthetic delivery command for actual cooperative mutation')
        command = b.add('effect_command', {'account': qualified(launch['payload']['account'], lpid), 'operation': contract('s3.op.deliver'),
            'binding': reference(x.binding.record['id'],'s3.operation_binding',x.binding.context['package_id']),
            'targets': scope(x.attempt), 'dependencies': index(), 'admission': unknown(), 'frontier': x.launch_frontier})
        view = f.add(case.frame3(b, f.projection(b,[command]), tuple(x.all_views.values())))
        self.command = qualified(command, view.package_id)
        self.memory = Memory(x.before)
        with tempfile.TemporaryDirectory(prefix='crucis-observed-delivery-') as tmp:
            m = self.memory
            receiver = StageReceiver(Path(tmp)/'receiver.sqlite', x.before, x.schedule['bounds'], 'one_by_policy',
                StageAccessor(self.pin, supplied_callable(m.read), supplied_callable(m.append), supplied_callable(m.advance)),
                supplied_callable(m.guard), supplied_callable(m.clock), create=True)
            text = records.artifact(x.plan['document']['condition_document']['rendered_document'], x.read()).decode('utf-8')
            self.receipt = receiver.insert_document_once(receiver.open_channel(), self.command, text)
        self.receipt_ref = f.capture(self.receipt, PROFILE)
        self.before_ref = f.capture(self.receipt['before'], self.receipt['before']['contract'])
        self.after_ref = f.capture(self.receipt['after'], self.receipt['after']['contract'])
        self.value = {'id':identity(),'contract':records.selected('DeliveryObservation'),'source':x.source,
            'plan':x.plan_ref,'stage_binding':x.stage_ref,'command':{'state':'known','value':self.command,'basis':[self.receipt_ref]},
            'facet':'mutation','result':{'state':'known','value':'one_append_observed','basis':[self.receipt_ref]},
            'before_state':{'state':'known','value':self.before_ref,'basis':[self.receipt_ref]},
            'after_state':{'state':'known','value':self.after_ref,'basis':[self.receipt_ref]},
            'receiver_receipt':{'state':'known','value':self.receipt_ref,'basis':[self.receipt_ref]},
            'observed_frontier':f.frontier,'observed_at':case.time_at(8),
            'occurrence_time':{'state':'unknown','reason':'fixture','basis':[self.receipt_ref]},'revises':[]}

    def qualify(self, *, edit=None, qualified_result=True, include_qualification=True, extra_result=None):
        f = self.f; value = copy.deepcopy(self.value)
        if edit: edit(value)
        observation = f.typed('DeliveryObservation', value)
        stage = records.typed(value['stage_binding'],'StageBinding',f.x.read())
        evidence = [value['receiver_receipt']['value'], value['command']['value'], value['source']['implementation'],
            f.x.plan['stage']['native_source'], stage['before_state']]
        members = list({canonical(r):r for r in [observation,*evidence]}.values())
        b = Builder('Observed mutation prequalification cutoff')
        frontier = b.add('frontier',{'local_records':index(members),'source_positions':index(),
            'selection_rule':contract('crucis.fixture.observed_effect_cutoff')})
        v = f.add(case.frame3(b,f.projection(b,[frontier]),tuple(f.x.all_views.values())))
        old_frontier = qualified(frontier,v.package_id)
        b = Builder('Explicit scoped cooperative receipt qualification',implementation=known({'artifact':self.pin.reference,'selector':not_applicable()}))
        checks = []
        for answer in ([qualified_result] if extra_result is None else [qualified_result,extra_result]):
            checks.append(b.add('assessment',{'question':delivery.QUALIFICATION,
                'scope':scope(f.x.plan_ref,value['stage_binding'],observation),'result':known(answer),'basis':index(evidence),
                'frontier':old_frontier,'procedure':delivery.QUALIFICATION,'revises':[],'conflicts_with':[]}))
        v = f.add(case.frame3(b,f.projection(b,checks),tuple(f.x.all_views.values())))
        assessor = qualified(b.producer,v.package_id); checks = [qualified(r,v.package_id) for r in checks]
        cutoff = Builder('Later selected cutoff with qualification')
        frontier = cutoff.add('frontier',{'local_records':index([*members,*checks]),'source_positions':index(),
            'selection_rule':contract('crucis.fixture.qualified_effect_cutoff')})
        v = f.add(case.frame3(cutoff,f.projection(cutoff,[frontier]),tuple(f.x.all_views.values())))
        source = {'producer':assessor,'implementation':self.pin.reference,'basis':[observation],'basis_kind':'derived'}
        context = SimpleNamespace(read=f.x.read(),plan=f.x.plan_ref,frontier=qualified(frontier,v.package_id),
            source=source,checks=tuple(checks) if include_qualification else ())
        known_at = {canonical(r) for r in [*members,*checks]}
        return observation,value,context,known_at
