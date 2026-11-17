"""Direct-claim qualification roster, dependency-sensitive reuse and coverage."""
from dataclasses import dataclass
from hashlib import sha256
from crucis_causal.execution.model import canonical

CONTROLS=tuple('CP'+str(i).zfill(2) for i in range(1,17))


@dataclass(frozen=True)
class ClaimReceipt:
    control:str
    cutoff:str
    evidence:tuple
    construction:str
    oracle:str
    measurement:str
    decision:str
    reporting:str
    @property
    def pin(self):return sha256(canonical(self.__dict__)).hexdigest()


def coverage(receipts,*,cutoff=None):
    rows={key:[] for key in CONTROLS}
    for r in receipts:
        if not isinstance(r,ClaimReceipt) or r.control not in rows:raise ValueError('claim_control_scope')
        if cutoff is None or r.cutoff==cutoff:rows[r.control].append(r)
    # Competing heads never resolve by iteration order or apparent recency.
    return {key:'unresolved' if not values or len({r.cutoff for r in values})!=1 else 'disputed' if len({r.pin for r in values})!=1 else
        'passed' if all(getattr(values[0],n)=='passed' for n in ('construction','oracle','measurement','decision','reporting')) else
        'failed' if any(getattr(values[0],n)=='failed' for n in ('construction','oracle','measurement','decision','reporting')) else 'unresolved'
        for key,values in rows.items()}


def affected(receipts,changed):
    changed=set(changed)
    return {r.pin:('reassess' if changed.intersection(r.evidence) else 'unaffected_exact_dependencies') for r in receipts}


def units(occurrences,arms):
    if len(set(occurrences))!=len(occurrences) or len(set(arms))!=len(arms):raise ValueError('duplicate_population_member')
    return {'input_occurrences':len(occurrences),'workflow_arms_per_input':len(arms),
        'workflow_slots':len(occurrences)*len(arms),'independence_across_mechanisms':'not_established_by_slot_count'}
