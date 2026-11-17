"""Trusted host preparation and per-slot guards. No physical execution ports."""
from dataclasses import dataclass
from crucis_causal.continuous import multi_input_records as wire,proof_set_admission as admission
from crucis_causal.execution.model import ExecutionError,canonical
from . import multi_input_manifest as manifests


@dataclass(frozen=True)
class PreparedWindow:
    manifest_bytes:bytes
    manifest_pin_bytes:bytes
    rows:tuple
    scope:str


def prepare(manifest_pin,read):
    import json
    m=wire.validate('WindowManifest',wire.resolver(read).artifact(manifest_pin,'WindowManifest'))
    rows=manifests.validate(m,read)
    u=wire.resolver(read).artifact(m['proof_set'],'ProofSetSpec')
    c=wire.resolver(read).artifact(u['population'],'PopulationAssessment')
    t=wire.resolver(read).artifact(c['tranche'],'TrancheSpec')
    return PreparedWindow(canonical(m),canonical(manifest_pin),rows,t['scope'])


class HostBinding:
    def __init__(self,prepared,readiness,control):
        if not isinstance(prepared,PreparedWindow) or not admission.is_readiness(readiness):raise ExecutionError('proof.installed_host_binding')
        if canonical(readiness.payload['manifest'])!=prepared.manifest_pin_bytes:raise ExecutionError('proof.host_manifest_mismatch')
        self.prepared=prepared;self.readiness=readiness;self.control=control

    def input_qualifier(self,emission,*,native=False):return admission.exact_emission(self.readiness,self.control,emission,native=native)

    def before_slot(self,slot,*,read,current_qualification,native=False):
        rows=manifests.validate(__import__('json').loads(self.prepared.manifest_bytes),read)
        selected=[x for x in rows if x[4]==slot]
        if len(selected)!=1:raise ExecutionError('proof.unknown_workflow_slot')
        if current_qualification() is not True:raise ExecutionError('proof.live_qualification_unavailable')
        for member in self.readiness.binding['selected']:
            self.input_qualifier(member['emission'],native=native)
        self.control.begin_slot(slot)
        return selected[0]
