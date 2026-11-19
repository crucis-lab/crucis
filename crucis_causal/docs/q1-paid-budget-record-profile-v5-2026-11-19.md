# Bounded paid-budget records (V500–V505)

The separately adopted `crucis.multi_input.paid_budget/1.0.0` profile adds six
operational formats at `0.1.0-design.5`. V4's output allowance remains the literal
4096. It cannot truthfully describe a different allowance; changing a budget-kind
label does not repair that mismatch.

V5 represents `output_tokens` as canonical positive decimal text, bounded from
1 through 1,000,000. This is a representation ceiling, not provider capability,
spending authority, or qualification of any particular allowance. A supplied
integration must independently qualify its exact request, accounting and recovery
behavior. Provider identity, account and pricing evidence, integration pins,
fixed 60-second I/O declaration and the 625,000-microUSD reservation ceiling retain
their existing roles.

ProofSetSpec, WindowManifest, VerificationIntent, MaterialAssessment,
VerificationObservation and ReadinessAssessment have coupled V5 typed references.
Original material specifications, released proofs and populations retain their
earlier formats. A contract-tag change cannot convert an old context digest,
history link or captured result into a V5 record. Reader charging remains shared
across nested formats.

V5 admits only the paid development purpose with one selected input. Its physical
proof phase remains one worker, 110 seconds of work and 120 seconds total. V5 is
not a physical timing profile. Describing a window never grants permission to
launch it, and controlled fixture readiness cannot admit a native study input.

Implementation: `continuous/multi_input_paid_budget_v5.catalog.json`,
`continuous/multi_input_records.py`, and `q1_pilot/multi_input_manifest.py`.
Evidence: `tests/test_audit_multi_input_paid_budget_v5.py` checks exact formats,
canonical bounds, version isolation, an actual controlled proof child, held
missing/substituted results, late commits and unresolved settlement. Distribution
tests require the installed catalog and namespace isolation. These establish
scoped software behavior, not causal accuracy or universal system support.

Historical catalogs and scientific generation, references, scoring and numerical
tolerances are unchanged. Full staged-tree and enabled-hook receipts accompany
the local milestone; availability skips retain their separate meaning.
