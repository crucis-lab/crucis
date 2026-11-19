"""Actual owned cold phase with original manifest/intent/history bindings."""
from pathlib import Path
from types import SimpleNamespace
from contextlib import closing
from uuid import uuid4
import time
from multi_input_case import sample,capture,verification_source
from multi_input_window_case import window
from multi_input_population_case import simulated_effect
from continuous_release_case import raw_capture
from crucis_causal.execution.model import canonical,qualified
from crucis_causal.execution import proof_process,proof_records as core
from crucis_causal.execution.proof_phase import PhaseCoordinator,CapturedResult,PhaseHold
from crucis_causal.execution.proof_control import ProofSetControl
from crucis_causal.continuous import multi_input_records as wire,proof_verifier,proof_set_admission as admission,packages
from crucis_causal.q1_pilot import multi_input_manifest as manifests
from crucis_causal.connections.model import contract


def complete(root,w=None,*,profile=None):
    w=w or window(profile=profile);x=w.x;f=x.f;root=Path(root);operation=str(uuid4())
    command,pid=packages.record(x.r.lookup_issue.value.token.command,f.read())
    owner=qualified(command['producer'],pid)
    checks=[{'input_key':s['input_key'],'material_spec':s['material_spec'],'release_proof':s['release_proof'],'check_key':str(uuid4())} for s in w.selected]
    c=ProofSetControl.create(root/'control.sqlite',w.manifest_pin['content_digest']['value'],[s['slot_key'] for s in w.manifest['workflow_slots']],
        manifests.limits(w.proof_set['purpose'],len(checks),profile=profile),selection=[{'input_key':s['input_key']} for s in w.selected],
        scope='test_fixture',clock=time.perf_counter_ns,live_gate=lambda:True,owner=canonical(owner).decode(),clock_identity='perf_counter',timing_profile=wire.physical_timing_profile(profile))
    coordinator=PhaseCoordinator(c);intent_pin=[]
    def prepare():
        snap=coordinator.lookup(operation)
        with closing(c._db()) as db:meta=c._meta(db)
        i=sample('VerificationIntent','cold-intent-'+operation,profile=profile);i.update(operation_id=operation,source=x.specs[0]['source'],executor=owner)
        at={'domain':'perf_counter','epoch':meta['proof_store_id'],'tick_ns':str(snap['anchor']),'evidence':[x.freeze]}
        i.update(anchor=at,purpose={'kind':'window_cold_phase','manifest':w.manifest_pin,'proof_set':w.proof_set_pin,
            'window_id':w.manifest['window_id'],'control_store_id':meta['proof_store_id'],'owner':owner,'owner_epoch':str(meta['epoch']),'checks':checks})
        i['outer_window'].update(operation=x.r.lookup_issue.value.token.command,anchor={**at,'tick_ns':str(meta['start'])})
        intent_pin.append(capture(f,'VerificationIntent',i,profile=profile));headers={}
        for j,check in enumerate(checks):
            p=sample('MaterialAssessment',check['check_key'],profile=profile)
            headers[check['check_key']]={k:p[k] for k in ('id','contract','source','predecessors','change_basis','conflicts_with')}
            headers[check['check_key']]['source']=verification_source(f,x.specs[j])
        return proof_verifier.export_sources(f.read(),x.r.lookup_issue,x.r.commit.bytes,
            specs={check['check_key']:x.specs[j] for j,check in enumerate(checks)},headers=headers,intent_pin=intent_pin[0],
            procedure=x.specs[0]['verification_policy']['implementation'],frontier=w.manifest['frontier'],audience=w.manifest['audience'])
    def validate(raw,check):
        p=wire.loads('MaterialAssessment',raw)
        if p['check_key']!=check['check_key'] or p['material_spec']!=check['material_spec'] or p['verification_intent']!=intent_pin[0]:raise ValueError('result_binding')
        return p
    def seal(p):
        pin=capture(f,'MaterialAssessment',p,profile=profile);return CapturedResult(pin,f.views[pin['artifact']['package_id']].source_bytes)
    try:
        phase=coordinator.run(operation,checks,program=proof_process.install_program(Path(proof_verifier.__file__),scope='test_fixture'),
            root=root/'retained',prepare_sources=prepare,capture_result=seal,validate_result=validate)
    except PhaseHold as exc:
        import base64
        raise AssertionError(str(exc)+'\n'+base64.b64decode(exc.receipt['stderr']['data_base64']).decode('utf8',errors='replace')) from exc
    receipt=core.bound_blob(raw_capture(f,canonical(phase.body['receipt']),contract('json')),f.read())
    effect=simulated_effect(f,x.r,[receipt['artifact']])
    # This S3 capture explicitly has not_applicable boundary: it records an
    # owned fixture proof receipt, never a native/provider-effect assertion.
    h=sample('VerificationObservation',operation,profile=profile)
    header={k:h[k] for k in ('id','contract','source','predecessors','change_basis')};header['source']=x.specs[0]['source']
    observation=admission.observation(phase,intent_pin[0],header=header,receipt_pin=receipt,effect_evidence=effect,read=f.read())
    hp=capture(f,'VerificationObservation',observation,profile=profile)
    procedure=core.bound_blob(raw_capture(f,Path(admission.__file__).read_bytes(),contract('source_text')),f.read())
    a=sample('ReadinessAssessment',operation,profile=profile);header={k:a[k] for k in ('id','contract','source','predecessors','change_basis','conflicts_with')}
    header['source']=verification_source(f,{'verification_policy':{'implementation':procedure},'emission':x.specs[0]['emission']})
    ready=admission.assess(w.manifest_pin,population=x.population,phase=phase,observation_pin=hp,header=header,
        procedure=procedure,read=f.read(),manifest_validator=manifests.qualify)
    return SimpleNamespace(window=w,control=c,coordinator=coordinator,phase=phase,intent=intent_pin[0],observation=hp,readiness=ready,header=header,procedure=procedure)
