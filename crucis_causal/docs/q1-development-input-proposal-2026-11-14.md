# One continuous development input: bounded proposal v1

DLV-08, DLV-09, DLV-10. 14 November 2026, America/Los_Angeles.
**Planning for review, not adopted execution authority. No seed assignment,
input generation, native invocation or provider request is authorized by this
document.** The user requested a concrete proposal before any of those effects.
The companion [six-step milestone plan](q1-study-six-step-plan-2026-11-14.md)
places this one-input proposal on the path to larger Q1 studies.

The accepted continuous v3 contract and T00--RC5 implementation remain intact.
The new assignment procedure and execution ceilings below are recommendations.
They do not amend the scientific profile, install a new schema or reopen the
completed implementation. Prior build receipt: local commit
`da396edc5bc47656554f9460557ba22118907879`; each final full gate ran 950 tests,
zero failures/errors, with 26 availability skips. These are prior receipts.

## Purpose and limits of the result

Produce at most one verified, locally published **development_input**, suitable
for requesting the next free native qualification. This tests whether the
implemented generation/publication chain works on one newly assigned seed.
It estimates no causal-discovery benefit, generation failure rate or population
effect. Native readability and causal-discovery success remain unobserved.

Use the qualified five-variable continuous chain source, exactly 1,000 rows,
neutral columns V1--V5, the existing broad warrant class and the existing R_B/R_H
premises. There is no search over source models, parameters, row counts or seeds.
This source was chosen for compatibility after a retained categorical native
preprocessing failure; it is a separate development population, not a repair or
a representative sample of all discovery tasks.

## Seed assignment before generation

Recommend a deliberately **exposed development seed**, with raw bytes retained
in the owned development evidence root outside Git. Its audience is the local
development reviewers; exposed does not mean uploaded to a public service.
The native worker receives neither the seed nor evaluator material. This is
an information-staging requirement, not proof of an isolation boundary.

1. Before reading any new seed, freeze this proposal's adopted revision, one
   intended frame slot, source/profile/coordinate versions, runtime and checker
   pins, assignment owner, resource ceilings, audience and evidence destination.
   The slot says how the seed will be assigned; it contains no invented seed.
2. After a separate bounded go and live preflight, the assignment owner makes
   **one 32-byte OS cryptographic-entropy draw** through an explicit assignment
   operation. Record the actual API, owner, time/clock basis and assignment
   operation identity. This entropy draw is separate from the numerical producer.
3. Retain exactly 32 bytes, a 64-character lowercase hexadecimal display, byte
   count, SHA-256 and the original assignment receipt. Bind exact bytes to the
   one slot and SeedBinding before realization intent or PCG entry. Never use
   a timestamp, case-name hash, convenient literal or an earlier public fixture.
4. Reject the two fixture seed identities (integer 0 and 0xdeadbeaf, each encoded
   in 32-byte big-endian form). If the draw collides, is malformed, is lost before
   durable capture, or has uncertain identity, **stop**. This proposal permits no
   replacement entropy draw. Reconcile the original assignment where possible;
   an unavailable original stays unknown and requires a separately reviewed next
   action. An entropy call's intent is not proof that its bytes were retained.
5. Create one realization intent with the original assignment and one fresh
   producer-run identity. No tape derivation precedes the durable started history
   and live effect admission. No seal or main-study reserve is accessed.

The strongest alternative is a private/sealed development seed. That would need
qualified private custody/access outside the shared workspace and could support
a different blinding claim. It adds no useful unseen-test claim to an input we
will inspect repeatedly during development. Exposed development assignment is
the smaller proposal. Main-study seeds need their own custody design and must
not be derived from this exposed seed.

The entropy source supplies a seed; it does not prove the resulting finite
PCG stream is iid or representative of an ideal continuous population. The
implemented numerical guarantee remains conditional on the declared source,
prefix interpretation, pinned implementation and qualified checker.

## Four seed roles, four separate accounts

| Role | This proposal | Later requirement |
|---|---|---|
| Input/noise seed | One newly assigned 32-byte value | Same exact CSV across matched conditions; new draws remain nested in their source model |
| Native algorithm RNG | No assignment or native call here | Capture native default/state and seed support; prescribe only through an explicitly adopted native configuration |
| Condition order | No native/paid order realized here | Freeze an assignment rule before the relevant results; account for time/order and variant effects |
| Model repetition/backend RNG | No provider use here | Record supported settings and actual response identity; unavailable seed control stays unknown |

The same numerical seed, an identical prompt or a provider seed does not prove
identical model sampling. One input tested eight ways is still one development
input, not eight independent source cases. Multiple draws from this one SCM do
not create multiple source families.

## Numerical contract retained without modification

| Item | Exact existing requirement |
|---|---|
| Source | X=U_X; M=X+U_M; Y=M+U_Y; Z=U_Z; W=U_W; U_X uniform [-2,2], other noises uniform [-1,1], ideal independent |
| Target | Underlying continuous variables; numerical observation and later normalization recorded separately |
| Stream | Explicit pinned NumPy PCG64 plus SeedSequence/random-and-core binary/environment evidence; supplied seed interpreted unsigned big-endian |
| Tape | First 20,000 raw uint64 words, eight big-endian bytes each; exactly 160,000 bytes; no preceding draw, jump, spawn or default entropy |
| Allocation | word_index=20*r+4*j+w; r=0..999, j=0..4 in U_X,U_M,U_Y,U_Z,U_W order, w=0..3; byte_offset=8*word_index |
| Refinement | Each row tries 64,128,256 prefix bits synchronously for all five noises; reserved blocks never shift; first certifying stage only |
| Observation | Q(t)=2^-40*(floor(t/2^-40)+1/2), after source mechanisms; not a claim about interventions on rounded variables |
| Arithmetic | At most 250,000 counted rational operations and 4,096 intermediate decimal digits per producer/check calculation |
| H | Exactly 1,000 entries [bits,k_X,k_M,k_Y,k_Z,k_W], canonical integer text; at most 262,144 bytes |
| CSV | 1,000 rows, V1..V5, exact fixed41 midpoint dyadics, ASCII UTF-8, commas/LF/final LF, no BOM/quotes/spaces/exponents/signed zero; canonical maximum 225,015 bytes, profile cap 262,144 |
| Qualification | Binding, tape derivation, cell agreement, serialization and profile conformance all verified by the accepted separately constructed checker; source/coordinate/class qualification also required |

If a row is unresolved at 256 bits or an arithmetic limit is exhausted, retain
the actual progress and hold the whole input. No row deletion, jitter, rounding
change, seed replacement or larger precision budget is allowed. Unavailable
replay material/environment is unresolved, not evidence that the tape is false.
An actual mismatch under qualified replay is a rejection.

## Proposed execution envelope (requires adoption and a separate go)

| Resource/effect | Proposed maximum and interpretation |
|---|---|
| Assignment and production | One frame slot, one entropy draw, one assigned seed, one intent, one producer execution; no automatic restart/replacement |
| Raw stream entries | Four complete derivations, each at most 20,000 words: producer tape; prepublication validation replay; fresh emission verification; cohort verification replay |
| Full numeric checks | Three: prepublication, fresh emission, cohort; each <=250,000 counted operations; producer plus three checks <=1,000,000 counted rational operations in total |
| Other work | One serial worker; bounded current source/environment/authority/closure reads; no benchmark search or unbounded directory scan |
| Captured evidence | <=512 retained artifacts/snapshots, <=16 MiB per retained item and <=64 MiB total retained bytes, counting separately retained copies; existing stricter codec/closure caps still bind |
| Clock | One 15-minute monotonic execution/settlement window; no new production/publication work after minute 10; remaining time only original-effect reconciliation and collection/settlement; no extension |
| Material publication | One original material-publication command/key/package; <=3 same-key lookup/readback operations, including initial committed lookup; no retransmission/republication after uncertain acknowledgement |
| Scope/spend | Local development evidence only; zero Copilot Main calls, causal fits, provider requests, sealed-store access, remote writes or dollars |

These are ceilings, not promises that all phases fit. The retained larger
eight-emission fixture has 200 snapshots totalling 7,666,008 bytes, largest
358,036 bytes; that prior observation makes a 64 MiB one-input capture allowance
plausible, not a proof of prospective storage size. The retained-byte allowance
is not an OS disk quota, physical I/O limit or guarantee about SQLite overhead.
Check available disk before entry, retain bounded logs, and observe storage
errors faithfully. Do not delete evidence to make the budget appear satisfied.

Four derivations are repeated checks of one tape, not four input realizations.
The current verify_emission recomputes assess_captured; verify_cohort calls the
supplied emission qualifier. Do not accidentally add a separate supply.inspect
replay and exceed the fourth entry. If exact orchestration needs more entries,
hold before effect and revise the envelope, rather than silently recycling counts
or treating a test-only counter as runtime authority. A trusted pre-effect
reservation must own these ceilings and carry consumed/uncertain work forward.

The 15-minute allowance is a new operational recommendation, not T00's 120-second
per-call ceiling or proof of a universal hard process kill. Use existing S3
admission/owners and bounded calls; no individual call may enlarge its native
limit to fill this window. Qualify actual process/collection ownership and stop
entry when insufficient settlement remains. Record monotonic deadlines and the
separate UTC authority evidence. Prior clock receipts do not establish current
UTC alignment; do not repeat a system-clock adjustment without new authority.

## Milestones, gates and recovery

| Milestone | Required evidence/output | Failure/recovery gate |
|---|---|---|
| D0: preflight, no entropy | Clean owned scope; exact adopted proposal/grant; source/runtime/checker pins; actual bounded owner/counters/clock/access/disk evidence; one F0 slot; new evidence root | Missing permission, controller enforcement, closure or changed source -> no assignment/generation. Resolve only the named blocker; no speculative framework rebuild |
| D1: assignment and intent | Original captured assignment, SeedBinding, intent, run and started observation with exact audience/order | Lost acknowledgement -> reconcile original record; never redraw. Unknown original remains unresolved; one run cannot be relaunched under a reused ID |
| D2: candidate and independent check | T,H,D, producer certificate; three remaining replay/check reservations; prepublication five-facet receipt and source qualification | At-cap/resource hold -> no complete emission. Interruption -> partial history and counters, no automatic new run. Checker conflict -> retain both and hold |
| D3: actual publication | Immutable J with material-role and ordinary dependency closure, original operation/receipt, committed lookup and exact readback; E created only afterwards | Lost commit reply -> same-key lookup of original bytes. No result after three reads/window -> publication uncertain, no E/native admission. Known not_committed -> retain staged/orphan history, no automatic reissue |
| D4: supply/cohort closure | Every one intended slot accounted at frontier A1; if released, selection F1, S2 L, cohort B1; later A2; fresh-process emission and cohort checks within original budget | Pending/interrupted/uncertain/disputed cannot masquerade as held. Qualified zero release -> report 0/1 and no native-ready cohort; do not force an invalid empty collection or replace seed |
| D5: review and settlement | Original operation resolution, work/time/artifact ledger, exact data/cohort identities, qualification and limitations, source-linked receipt | Collection closure with outstanding effects reports them explicitly. Later corrections use a new cutoff/account; preserve old membership and receipts |

No J dependency may refer to its future E. Keep A1 -> F1/L -> B1 -> A2 ordering;
the later consumer comparison cannot be an antecedent of its input. Material-role
closure is stronger than a readable manifest. Native staging later receives
only the admitted CSV and allowed task/cue documents, never source equations,
generating graph, seed/tape/cell proof, alternate-model witnesses or evaluator
filenames. Public pins do not establish that the native process lacked access.

A hold can be a successfully observed development result. **Advancement**, however,
requires one qualified development emission and one closed one-member cohort,
actual settlement, current source identity and no unresolved release dispute.
That advances only to preparing a fresh free native window, not to its launch.

## Existing foundations and remaining preparation

| Rule | Implemented foundation / scoped prior evidence | What remains for this proposal |
|---|---|---|
| Explicit stream and finite cell guarantee | [bit_source.py](../continuous/bit_source.py), [numeric.py](../continuous/numeric.py), [checker.py](../continuous/checker.py), [RC2 scope](q1-continuous-RC2-implemented-scope.md) | Actual new assignment, runtime pins, counters and candidate/validation; no unseen-seed rate inferred |
| Captured source/class/coordinates | [packages.py](../continuous/packages.py), [coordinates.py](../continuous/coordinates.py), [RC1 scope](q1-continuous-RC1-implemented-scope.md) | Current actual artifact/reference closure under development scope |
| Intent/restart versus effect | [recovery.py](../continuous/recovery.py), existing [S3 review](subsystem3-release-review-2026-11-04.md) | Bind existing owners to this finite envelope; helper labels alone are not enforcement or authority |
| Actual committed material and five facets | [packages.py](../continuous/packages.py), [RC4 scope](q1-continuous-RC4-implemented-scope.md) | Original local publication, fresh readback, accepted checker and audience closure |
| Intended supply versus frozen releases | [supply.py](../continuous/supply.py), retained CF05 fixture | One actual slot/account/cohort; fixtures remain test_fixture and cannot be substituted |

This is a reviewable envelope, not an executable launch manifest. Before a go,
its preparation receipt must identify the exact existing entry points, immutable
source/tree, owner/driver commands, evidence root, current resource/clock evidence,
counter reservations and how each limit is enforced. Any necessary thin host
binding must be disclosed and validated before effect; this planning request
authorizes no such implementation. An impossible projection or changed scientific
rule requires review; routine assembly does not justify redesigning S1--S7.

The next decision is whether to adopt this assignment/envelope and authorize its
one-input execution after that preflight. Acceptance of the six-step roadmap alone
must not be mistaken for any entropy draw, native window, paid grant or release.
