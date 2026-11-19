# Paid provider record profile v4

AP00–AP02. The versioned review was adopted on 18 November 2026. This
milestone adds record capacity for separately qualified paid integrations.
It does not admit a provider, execute a study, establish billing coverage or
change a scientific endpoint.

## Contract and implemented boundary

`continuous/multi_input_paid_provider_v4.catalog.json` defines six operational
aliases at `0.1.0-design.4`: ProofSetSpec, WindowManifest, VerificationIntent,
MaterialAssessment, VerificationObservation and ReadinessAssessment. Select
them with `multi_input_records.PAID_PROVIDER`. Original material, population,
generation, emission and certificate formats retain their identities. Release
proofs remain original records; new cold results reference new intents.

The closed paid descriptor retains explicit account selection, transport,
pricing and pricing checks. Its bounded model identifier, positive canonical
per-attempt reservation, integration contract, pinned integration evidence
and completion-budget meaning are mandatory. Reservations above 625,000
microUSD reject. The output ceiling remains 4,096 tokens and the I/O ceiling
60 seconds. A representable integration can remain unsupported: its concrete
driver must independently qualify the endpoint, served version, wire changes,
rates, evidence, permissions and financial reservation.

The profile permits exactly one selected original input and paid development
sizing. It retains 110 seconds of cold work and 120 seconds total.
`physical_timing_profile` maps this operational profile to the existing default
physical timing policy; only the free-three profile maps to 240/270 seconds.
The physical proof-control registry is unchanged. Proof-set admission checks
the declared record version and actual stored physical policy separately.

The old v2 catalog and free v3 catalog are unchanged. Their literal provider
and free-only policies remain strict. New records reject mixed typed parents,
unknown versions, changed cardinalities and mismatched S1 format/body labels.
External read budgets remain shared across format dispatch.

## Traceable validation and claim limits

The rule-to-implementation map is:

| Accepted rule | Implementation | Scoped controls |
| --- | --- | --- |
| New bounded descriptor without rewriting old formats | `continuous/multi_input_records.py`, new v4 catalog | `tests/test_audit_multi_input_paid_v4.py`: round trips, old/free rejection, required fields, canonical amounts, unknown integration remains metadata |
| Operational version is separate from physical timing | Same codec; `q1_pilot/multi_input_manifest.py`; `continuous/proof_set_admission.py` | Exact counters, physical registry rejection, 110/120 bounds, durable reopen and deadline equality |
| Original release identity plus new cold-result identity | Typed catalog roles and shared resolver | Parent/history affinity, S1 carrier labels, shared read-byte budget, complete controlled one-input phase/readiness join |
| Historical encodings remain readable and strict | Original catalogs and default selectors | Existing v3 legacy byte hashes and original record tests |
| Installed distribution carries all declared variants | Package data and installed codec | `tests/test_audit_multi_input_distribution.py`: isolated installed package, 9 original plus 6 free and 6 paid aliases |

The connected test uses explicitly public, fixed controlled materials and an
owned proof child. It is not a new study input, native discovery run, provider
request, independent scientific case or evidence of model efficacy. Missing
cold evidence keeps readiness unresolved; fixture readiness cannot authorize
native study dispatch. Private account credentials, funding records and
operational run receipts are outside this public methodology note.

The focused run passed nine new v4 tests, including the actual owned proof
child and common readiness join. Eleven existing v3 timing tests and seven
original record tests also passed, including the historical byte hashes.
These counts describe controlled checks, not native scientific runs.

Remaining route work is AP03–AP06: bind and qualify the actual coordinator,
provider, finances and retained audit, then execute separately authorized
bounded windows only after their current gates pass. Record-format support
alone does not establish completion of that work or main-study sample size.
