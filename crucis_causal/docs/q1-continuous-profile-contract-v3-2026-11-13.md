# Continuous input profile v3: planned package and bounded records

DLV-08, DLV-09, DLV-10. **Design-only review candidate, unimplemented.** This
revision specifies the package requested in the continuing design discussion.
It is not an installed schema, protocol adoption, generation grant, native window,
paid-run approval, main-study registration or publication authorization.

The user has accepted the underlying-continuous-variable target with explicit
numerical observations, and requested the strong emission/population walkthrough.
The RC1-RC5 build request was answered with further review before implementation.
Do not infer implementation permission from this document or its local commit.

The [design catalog](q1-continuous-profile-design-catalog-v3-2026-11-13.json)
contains the closed field tables, exact allocation constants, result variants,
constraints and methodology links. It is documentation under `docs/`, not a runtime
codec. v2 and its custom-hash proposal remain unchanged historical proposals.

## What changes in v3

1. Separate the scientific observation policy from the computational generation
   specification. The former defines Q and raw-unit meaning; the latter fixes
   pseudorandom bits, precision and resources. Equal ideal observation laws do
   not become equal bounded generation-and-release laws by assertion.
2. Recommend an explicit pinned PCG64 raw bit source with interval certification,
   replacing the unadopted bespoke SHA256 generator recommendation. Cryptographic
   hashes still identify artifacts; they are not the proposed random source.
3. Separate the logical realization intent from producer execution identity.
   Restarted computation is a new execution history under the same intended input.
4. Separate producer assertions, independent verification and observed publication.
   A correct candidate and a released input have different evidence requirements.
5. Add input-supply accounting and an immutable cohort binding. Native comparisons
   retain existing S2/S4 unit, matching, missingness and outcome contracts.

No S1-S7 core wire format, source model, causal threshold, score, historical
certificate or frozen paper file is changed. Default categorical behavior remains
unchanged. No decoder or policy registration is installed by this review.

## Scientific and numerical scope

The source is the qualified ideal family X=U_X, M=X+U_M, Y=M+U_Y, Z=U_Z,
W=U_W. U_X is Uniform[-2,2]; the other four independent noises are Uniform[-1,1].
The generating graph is X->M->Y, with Z,W isolated. The broad warrant class does
not add faithfulness, linearity or additivity simply because this source is linear.

R_B still means ideal do(X=+1/2) versus do(X=-1/2), with Y,Z,W clamped to raw
zero, event M>0, probabilities 3/4 and 1/4. R_H still leaves other mechanisms
natural, event Y>0, probabilities 23/32 and 9/32. The source/fork and
source/triangle proof scopes and record incompatibilities remain as qualified in
the [source review](q1-continuous-scm-qualification-2026-11-13.md).

The first profile proposes delta=2^-40 and final-value observation
Q(t)=delta*(floor(t/delta)+1/2). Mechanisms are evaluated before Q. Rounded
columns need not satisfy the unrounded equations exactly. Ideal raw clamps do
not become interventions on rounded variables. These remain prospective profile
constants pending adoption, not a new experiment or a change to the 0.001 gate.

Each emitted input must have all 1,000 rows and all five columns. Conditional on
the declared model, bit-prefix interpretation and independently qualified checker,
all joint noise completions consistent with the certified prefixes yield the
emitted values under Q; actual CSV decoding must recover those exact values.
This numerical claim does not certify iid randomness, ideal population sampling,
release-law equivalence, native parsing or native causal correctness.

## Complete planned package: one development input

The symbols below are role labels, not actual UUIDs, artifact bytes, seed values
or populated runtime records. A complete planned package assigns every required
role and gate; it is not an already admissible invocation.

| Step | Known material created or bound | Evidence gate |
|---|---|---|
| 1 | S1 real-variable domains and components; S2 independent case/class requirements | Real spaces, exact source roles and finite variable-identity map; no fabricated finite value levels |
| 2 | Observation policy O; source model M; coordinate basis C; reference class K | Antecedent coordinate checks precede C; class admission follows K; no assessment/self-digest cycle |
| 3 | Generation specification G; S2 source definition, case slot S and intended-frame rule F0 | Source/column commutation, fixed allocation/limits and intended population are fixed before bits are read |
| 4 | A future authorized seed binding B; realization intent I | Explicit seed material/assignment and known implementation pins; no entropy defaults or access granted by metadata |
| 5 | Producer run U and started observation; raw tape T | Exactly one fresh PCG64 stream, fixed word reservation, actual captured tape bytes |
| 6 | Candidate CSV D, cell table H, producer certificate P | All cells certified or whole input held; P does not claim independent validation |
| 7 | Independent validation V | All required facets verified using accessible bytes and qualified checker; no producer-pass shortcut |
| 8 | S2 case revision R binding D and source evidence; material package J | No reference to a future emission receipt; all source/role/policy/data joins close |
| 9 | Existing S3 publication receipt and actual-store checks; emission record E | J and dependencies verified committed under the exact digest/audience; lost ACK stays uncertain until reconciled |
| 10 | Input-supply account A1 at a qualified frontier | Every F0 slot has exactly one accounted-for state; intended and released populations remain distinct |
| 11 | Release-selection rule F1; S2 collection L and local membership records | Selection is based on A1 before native outcomes; same-snapshot local references do not require a digest cycle |
| 12 | Cohort binding B1; later account A2 referring to B1 | L equals the released set selected from A1; B1 never points to the future comparison that will consume it |
| 13 | Existing S2 comparison/task bindings and later native plans | Reference B1 and the same D across matched arms; live authority, actual parser/cutoff/output meaning remain separate gates |

The source/reference objects have no dependency on the future realized dataset.
A case slot exists before generation; a completed case revision exists only after
its captured evidence exists. A material package does not contain the receipt for
its own publication. A1 exists before L/B1; A2 can refer to B1 without editing A1.

The native input bundle contains only admitted CSV and permitted task/information
payloads. Seed, tape, cell proof, source equations, graph and witnesses remain
evaluator-side. Public verification of restricted evidence is separately scoped.
Source family names must not leak through native filenames or metadata as priors.

## Exact bit allocation

Seed material is exactly 32 supplied bytes, interpreted as an unsigned big-endian
integer. Initialize an explicitly pinned `numpy.random.PCG64` with that integer;
its documented SeedSequence initialization is part of the pinned implementation.
No `default_rng` default, absent-seed OS entropy, advance/jump, spawn or distribution
call is implicit in this profile. NumPy version/build, Python/environment evidence
and the raw-bit implementation are bound before generation; actual values are
not assigned by this document.

Draw the first 20,000 raw unsigned 64-bit words, with no preceding draws, and
serialize each word as eight big-endian bytes. The complete tape is 160,000 bytes.
For zero-based row r, noise j, word w:

```
r = 0..999
j = 0..4 in order U_X,U_M,U_Y,U_Z,U_W
w = 0..3
word_index = 20*r + 4*j + w
byte_offset = 8*word_index
```

Each noise reserves 32 bytes, each row 160 bytes. Row 0 X uses words 0..3;
row 0 M-noise uses 4..7; row 1 X uses 20..23; the last noise uses 19996..19999.
The first 64/128/256 bits mean the first 1/2/4 words of that same block,
most-significant word and bit first. Unused words remain reserved. Refinement,
thread order or an earlier hold never shifts subsequent noise or row allocations.

This uses the standard raw interface, not a distribution transformation. NumPy
documents raw unsigned-64 output and PCG64's fixed-seed integer-stream guarantee
([raw interface](https://numpy.org/doc/stable/reference/random/bit_generators/generated/numpy.random.BitGenerator.random_raw.html),
[PCG64](https://numpy.org/doc/stable/reference/random/bit_generators/pcg64.html)).
Those are reproducibility properties, not proofs of true independence. Actual
library/environment identity and replay against archived tape remain required.

## Interval and file certificate

Rows are evaluated in order. For each row, try b=64,128,256, refining all five
noise prefixes together. Prefix integer k represents the conservative closed
range [k/2^b,(k+1)/2^b]. Transform it to the declared noise interval and propagate
exact bounds through the source equations using the same noise bounds throughout.

The row qualifies at the first stage where floor(L/delta)=floor(U/delta) for
each of the five final-value enclosures. Store those five cell indices and that
stage. A later stage cannot masquerade as the prescribed first qualifying stage.
If unresolved at 256 bits, retain a hold; do not guess an endpoint, replace a row,
increase the cap or draw a different seed. The proposed exact-arithmetic caps
are 250,000 rational operations and 4,096 intermediate decimal digits, inherited
from existing S4 defaults; exhaustion is unresolved computation, not causal evidence.

The cell-table artifact has exactly 1,000 ordered entries. Each entry is the
six-element array [prefix_bits,k_X,k_M,k_Y,k_Z,k_W], all canonical integer text.
Position identifies the row; repeated data values are allowed. The checker
reconstructs bounds from the tape and model, so huge interval transcripts need
not be stored as if they were independent proof.

For the proposed delta, cell k represents (2*k+1)/2^41. CSV is ASCII UTF-8 with
header `V1,V2,V3,V4,V5`, comma separators, LF including the final newline, no BOM,
quotes, spaces, exponents or extra rows. Each number has one integer digit and
exactly 41 fractional decimal digits; a minus sign occurs exactly for a negative
value. Exact rational decode must equal the certified dyadic value. This rules
out signed zero and alternate spellings. Maximum canonical output is 225,015
bytes, below the profile cap of 262,144. Native parsing is checked later against
the proposed delta/4 cell-interior bound; that result is not presumed here.

The producer certificate binds I,U,G,D,T,H and their exact byte identities. An
independent validation receipt has five mandatory facets: binding, tape derivation,
cell agreement, serialization and profile conformance. Every facet is verified,
rejected or unresolved with its basis. Release requires all verified and an
accepted checker qualification. A schema pass or a producer's own pass flag is
insufficient. Numeric checking from supplied tape can succeed while seed-stream
verification remains unresolved for a recipient without seed access; that is
partial verification, not a fully verified release under this profile.

## Holds, interruption, publication and correction

| Branch | Required record | Effect on input/population |
|---|---|---|
| Row 417 cannot be resolved at cap | Held observation, exact reason, completed-row count, blocked row/stage and available evidence | No full certificate/emission; intended slot remains present; no 999-row replacement |
| Arithmetic/access/environment problem prevents a check | Unresolved check or interrupted observation, distinct from a proven contradiction | No claim of numerical falsity or no side effects; recover original intent |
| Producer makes candidate; validator rejects it | Candidate plus rejection retained | No emission; disclose source/certificate defect instead of quietly regenerating |
| Store may have committed J but reply is lost | Publication-uncertain observation with original operation and J pin | Reconcile the same operation/key/bytes; no emitted membership inferred |
| Exact stored J later verified | New publication observation and E, preserving earlier uncertainty | A later account can mark released; no overwrite of the earlier cutoff |
| A later checker conflicts with a previously verified E | New conflicting receipt/account | Preserve frozen collection identity; hold affected new judgments; do not silently remove the case from past denominators |

Restarts use a new producer_run identity and continuation evidence under the same
realization intent. A fresh seed, different model, allocation, quantum or cap is
a new intent. No automatic replacement is allowed under the first profile.
Partial artifacts retain their actual availability in existing S1/S3 history;
they are not complete cell tables or released inputs. Closing observation is not
proof that a process, storage operation or disclosure had no effect.

## Exact population account and freeze

Use an existing S2 selection_rule with the new documented fixed-input-frame
predicate. Its ordered inputs are the complete intended case-slot list, with
unit/cluster/weight/selection policy in its existing parameter sets. Those policies
are not inferred from row counts and no new main-study N or weights are adopted.

The InputSupplyAccount has a row for every intended case slot, exactly once and
in frame order, at a specified S3 frontier and audience. It binds any known intent,
all known observation heads and a resolution: pending, candidate, held, interrupted,
publication_uncertain, released or disputed. Its closure assessment establishes
what history is exhaustive within the declared ledger scope. No global-negative
claim follows from an empty local list. Conflicting heads do not use last-write-wins.

Counts are derived, not editable summary fields. Without qualified frame/ledger
closure, report the available evidence counts and unresolved/disputed coverage;
do not assert an exhaustive released total or automatically call an observed
receipt count a lower bound on currently valid releases. Any such bound needs
its own qualified premises. A numerical hold is an input-supply outcome, not a
wrong native answer. A valid emitted input can later fail native preprocessing.

For this closed-cohort profile, freeze requires every intended slot resolved as
released or held, qualified ledger closure and any prespecified family-coverage
requirements. Pending/interrupted/publication-uncertain/disputed slots hold that
freeze. A separately predeclared development frame can be small; it does not
silently inherit a broad-population claim from a larger unfinished frame.

The CohortBinding names the intended frame, source supply account A1, exact S2
collection L, release-selection rule, target requirement and analysis-population
policy. L's memberships equal precisely A1's released set. The S2 comparison
references the already existing binding; the binding has no future comparison
reference. The first qualified use is development_input; released_benchmark
scope additionally needs its separately qualified study population policy.

A later account may attach B1, or revise current validity after a correction, but
B1 continues to bind A1 and L. New releases are not silently added to frozen L;
later disputes are not silently removed. A new collection edition is explicit,
with a new selection basis and claim scope. Existing S2 comparison, S4 SlotAccount
and S6 cutoff rules handle native eligibility, delivery, missing outputs and
paired bounds. Input-supply rows never manufacture native outcome zeros.

Hypothetically, ten intended input slots, eight released and two held yield 8/10
input supply at that cutoff. If six of those eight have assessable packages for
one pairwise native comparison, evidence coverage is 6/8. A six-pair estimate
does not automatically represent eight offered inputs, ten intended slots or an
ideal population. These numbers are examples, not N, independence or weighting
decisions. Recording holds does not restore missing family coverage or prove
that conditional release preserves the ideal probability law.

## Gates and remaining authority boundary

1. Static design closure: all required roles typed; no future-artifact digest
   cycle; bit/byte allocation complete and nonoverlapping; population branches
   keep every slot and cutoff. These are design checks, not runtime support.
2. After explicit implementation go: codec/registry/version tests, independent
   mathematical and numeric checks, adversarial role/tape/cell/byte faults,
   source-profile regression, bounded resource and access controls.
3. Recovery/publication: actual local-store and lost-ACK tests, exact retries,
   competing receipts, incomplete closure and frozen-membership correction.
4. Only after a separately authorized input realization: actual complete file,
   tape, independent checks and qualified emission/cohort evidence. No input is
   realized by this document or its symbolic examples.
5. Separately authorized native window: observed parse/normalization, variable
   meaning, stage/absence evidence, output cutoff, resource/exposure settlement
   and cleanup. No native success follows from source plausibility.
6. Separately authorized paid sizing and later main-study freeze: qualified
   case/system supply, units/clusters, missingness, population/weight rules,
   uncertainty, stopping and registration. No old paid/free grant is reopened.

The ideal-fair-bit precision bound remains conditional mathematical background,
not a measured PRNG failure rate, full release-law theorem or causal-error bound.
Source linearity/noise law, seeds and oracle recipes remain evaluator-only unless
the study explicitly changes its information policy and reference qualification.
