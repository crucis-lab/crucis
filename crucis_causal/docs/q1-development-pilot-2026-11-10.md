# Q1 controlled development pilot

DLV-08, DLV-09, DLV-10. This pilot exercises the controlled knowledge, override, and seeking comparisons in the [Q1 sizing worksheet](q1-development-sizing-worksheet-2026-11-10.md). Its generated cases use exact toy models. The development reserve supplies additional cases from those models. Transfer, native integrations, and estimates for a deployment population require their own evidence.

| Milestone | Build and acceptance evidence |
|---|---|
| Manifest and independent expectations | The public version enumerates 14 known-answer blocks, 16 initial development blocks, and 16 preordered development spares. Validation checks case roles, unique lineage, the two passes, balanced arm order, and exact packet fields. The answer key and late evidence are evaluator inputs. |
| Policies, simulator, and assessment | The local worker receives a narrow input view. The independent assessor checks correct and warranted answers and useful requests from the available evidence. The known-answer cases cover cue scope, justified correction, harmful reversal, conflicting evidence, useful and uninformative tests, owner denial, missing evidence, and late return. |
| Scheduling and recovery | A durable local journal assigns whole blocks, spends at most one dispatch per arm and one follow-up slot where allowed, and preserves the original deadline and attempt IDs. A verified denial remains a request outcome. Unknown effects hold admission and can be reconciled from the same attempt. Two preordered spares can enter only after one adjudicable block and one settled, recoverable delivery gap. |
| Report and timed qualification | The report recomputes judgments from recorded inputs and receipts. It preserves the original cutoff when showing a later replay. Verification rejects a changed scope, count, or input fingerprint. The rehearsal times the three-arm seeking block, forces an owned subprocess timeout, and recovers an unconfirmed reply. The admission receipt binds the exact build and interpreter environment. |

Use a local scratch directory outside the checkout for outputs. `prepare` emits the manifest and `rehearse` executes the known-answer lane. The deliberate timeout runs against the actual one-minute follow-up allowance. The first sampled wave requires a passing `verify-rehearsal` on the same manifest and build.

```sh
python -B -m crucis_causal.q1_pilot prepare --out ../q1-pilot-manifest.json
python -B -m crucis_causal.q1_pilot rehearse --manifest ../q1-pilot-manifest.json --out ../q1-pilot-rehearsal
python -B -m crucis_causal.q1_pilot verify-rehearsal --manifest ../q1-pilot-manifest.json --rehearsal ../q1-pilot-rehearsal
```

When the sampled local wave is authorized, use the same manifest, rehearsal directory, and interpreter. Reuse the same output directory to inspect or resume the existing journal. The command returns a nonzero status for a held or stopped wave and prints the immutable report path. On restart the scheduler checks for a durable worker reply under the original attempt ID. An attempt whose reply was never durably captured stays held.

```sh
python -B -m crucis_causal.q1_pilot run --manifest ../q1-pilot-manifest.json --rehearsal ../q1-pilot-rehearsal --out ../q1-pilot-development
python -B -m crucis_causal.q1_pilot verify --manifest ../q1-pilot-manifest.json --journal ../q1-pilot-development/development.sqlite --report ../q1-pilot-development/report-SHA256.json
```

The scheduler allows 44 policy runs and up to 20 follow-up attempts in the initial three-hour wave, including interruptions and a protected 15-minute settlement window. Every eligible extension adds a whole pair of development spares to the reserve wave. With all spares, the combined ceiling is 32 blocks, 88 runs, 40 follow-up attempts, and six hours over both waves. Timing receipts report actual elapsed times from the owned local route. The report accounts for assigned arms and paired disagreements, including gaps in the intended comparison. Qualification measures exact controlled behavior. Development counts supply planning evidence for the later scored study.
