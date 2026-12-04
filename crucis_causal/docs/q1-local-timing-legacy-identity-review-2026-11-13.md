# T00 wire correction: legacy later-evidence identity

DLV-08, DLV-09, DLV-10. Versioned correction adopted by the user on 2026-11-13
in response to question call_b93dd465d6134a73984a28116bee584d.
The bounded T00-RC5 implementation and controlled fixtures are approved. This
document does not silently adopt a different frozen wire contract.

## Observed incompatibility

TP01-TP04 passed their real owned-process checks. The first short integration
rehearsal then failed at collection of later evidence. The source is
`q1_pilot/evidence.py::_late_gate_input`: it appends `/later-evidence` to the
original finish attempt ID. Its key is therefore 79 ASCII bytes, not a SHA256.
The frozen local timing version 1.0.0 restricts attempt_id to exactly 64 hex
characters, while explicitly including collect_late among its supported stages.
The installed 1.0.0 decoder correctly rejected that incompatible value.

The failure is a receipt-encoding defect, not evidence of a causal discovery
failure, lost debit or a child still running. The process had completed and its
streams were collected before the decoder rejected the receipt. Preserve the
failed integration log and the four-process pass at their actual versions.

## Recommended amendment

Use exact version **1.0.1** for both
`crucis.q1_pilot.local_deadline_receipt` and
`crucis.q1_pilot.timing_rehearsal`. Retain every field and all timing, budget,
capture, authority, debit, recovery and scientific requirements.

Only the attempt_id scalar rule changes:

- plan/simulate/finish: `[0-9a-f]{64}`;
- collect_late: `[0-9a-f]{64}/later-evidence`.

Use complete-string matching and exact equality to the actual existing caller
key; no coercion, truncation, hashing or invented replacement ID. Other digest
fields remain SHA256. The expected_attempt_id verification argument retains the
original legacy string. This is a scoped legacy operation key, not a claim that
later collection is another independent native attempt or scientific repetition.

The new rehearsal writes/expects 1.0.1. Retain explicit read-only decoding of
1.0.0 under its original hash-only rule; never promote that earlier version into
new build admission or rewrite its evidence. Unknown versions remain unsupported.

No change to evidence.py, worker, policies, scheduler, scoring, core formats,
limits, native choices, API budget or test expectations is required. The change
fits the approved T00 runner/timing/verifier/test ownership. Add controls for
ordinary IDs with a forbidden suffix, later-collection IDs without the suffix,
another suffix and an altered parent hash; retain exact expected-key binding.
Repeat the affected controlled checks only after adoption and implementation;
retain the failed prior attempt, with no automatic unchanged-source retry.

## Strongest alternative

Represent the parent attempt and collection operation as two separately typed
fields in a larger 1.1.0 receipt revision. That is more expressive for future
collection varieties but introduces new fields/cardinality and compatibility work
for this one existing fixed legacy key. It is unnecessary to preserve the current
semantics and could be added as a future explicit profile.

Changing the existing collector key would alter a protected scientific/evidence
workstream; hashing or truncating it in place would hide the native identity.
Neither is part of the adopted amendment. Adoption covers this scoped 1.0.1
correction within the already authorized build, with no study/native/paid grant.
