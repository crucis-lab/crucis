"""Controlled study presentation delegates fidelity and audience checks to S6."""
from crucis_causal.reporting.rendering import plan_render,render,check_fidelity
from crucis_causal.reporting.verification import prepare_certificate
from crucis_causal.execution.model import ExecutionError


def population(intended,observed):
    keys=tuple(intended)
    if len(keys)!=len(set(keys)) or not keys or not set(observed)<=set(keys):raise ExecutionError('study.reporting_population')
    allowed={'complete','partial','native_no_answer','auditor_censored','unrun','held'}
    if not set(observed.values())<=allowed:raise ExecutionError('study.reporting_state')
    ledger=tuple((key,observed.get(key,'unrun')) for key in keys)
    return {'intended':len(keys),'ledger':ledger,'counts':{s:sum(v==s for _,v in ledger) for s in sorted(allowed)},
            'denominator':'all intended assigned units','frequency_claim':'requires declared population and qualified uncertainty'}
