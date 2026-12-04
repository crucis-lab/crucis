# Bounded freeze: continuous v3, T00 and controlled fixtures

DLV-08, DLV-09, DLV-10. Freeze candidate for review, not implementation or
execution authority. The user asked to finish these design details and explicitly
retained no implementation. Existing accepted scientific choices remain accepted;
the new concrete choices below are recommendations, not attributed acceptance.

This closes the open T00/fixture/ownership entries in the
[RC review](q1-continuous-profile-v3-review-rc-gates-2026-11-13.md).
Read with the [v3 contract](q1-continuous-profile-contract-v3-2026-11-13.md),
[v3 field tables](q1-continuous-profile-design-catalog-v3-2026-11-13.json), and
[T00 exact field tables and fixture catalog](q1-local-timing-receipt-design-v1-2026-11-13.json).
These are documents, not installed schemas or a policy registry.

## Frozen candidate boundaries

- Keep v3's 15 record forms, Plan/Schedule/AnalyticRecord proposal versions,
  PCG64 reservation, source/class/coordinate scope, Q and native parse-check
  candidates unchanged. Adopt C01-C09 only explicitly with this review.
- First numerical recovery uses complete recomputation from qualified original
  material, new producer_run and continuation links. Cached numerical continuation
  stays unsupported. S3 checkpoint evidence/history is not removed or redefined.
- A restarted calculation reproduces tape/CSV bytes for the same intent. CellTable
  and ProducerCertificate contain producer execution identity, so their bytes may
  change. Reconciliation of an earlier publication uses its original package,
  command and bytes; substituting a new certificate under an old key is forbidden.
- Fixed public test fixtures exercise the implementation. No development/study
  seed assignment, collection admission or native input follows from fixture use.
- T00 is a local pilot-driver correction. S1-S7 core formats, scientific outcomes,
  policies, scheduler, worker and frozen paper/evidence remain outside its edits.

## T00 receipt: exact dispatch and bounded encoding

Two independent format names are proposed at exact version **1.0.0**:

```
crucis.q1_pilot.local_deadline_receipt
crucis.q1_pilot.timing_rehearsal
```

The first is embedded as `timing_receipt` in the existing local worker reply.
The second adds an exact `contract` to the rehearsal summary. Existing scientific
body fields and journal meaning remain unchanged. The catalog specifies every
local receipt field, nested form, event variant and scalar bound.

| Block | Required contents |
|---|---|
| Identity | Contract, execution UUID, existing attempt SHA256, stage and exact dispatched-input SHA256 |
| Implementation | Runtime, runner and timing source hashes; trusted program kind/source/command hashes |
| Clock | Scope UUID, perf_counter_ns, actual implementation, monotonic/adjustable properties and conservative reported resolution in ns |
| Limits and collection | Frozen work/settlement offsets, wait/capture/receipt caps; separately supplied collection-policy binding |
| Process/history | Creation state and 1..256 ordered events with explicit timestamp knowledge |
| Output | Exact bounded stdout/stderr captures, or a retained prefix/unavailability with its reason |
| Assessment | Derived disposition, reason and settled/unconfirmed state; these assertions are checked against the trace |

All objects and variants are closed. Decode at most 65,536 UTF-8 bytes, depth 12
and 4,096 JSON values. Quantities are canonical integer text, not JSON floats or
coerced booleans. Signed offsets retain an actually regressing sample; such a
sample invalidates timing qualification rather than being silently normalized.
Unknown versions, duplicate keys and malformed quantities reject. No null is
missingness inside the new receipt.

The local `Stamp` form is exactly one of:

```
{state: known, value: OffsetNs}
{state: unknown, reason: Code}
{state: unavailable, reason: Code}
{state: not_applicable, reason: Code}
```

These are explicitly new local wire forms, not aliases for S3's differently
shaped O<T>. They preserve the same knowledge distinctions without changing
that core format. A known sample's offset is relative to this invocation's
qualified starting sample; compare only within its clock scope.

Captures use `complete`, `prefix` or `unavailable` variants. Available captures
bind canonical base64, exact retained byte count and SHA256. Each retains at most
8,192 bytes. A prefix hash is a hash of that prefix, not a full-output digest;
complete requires observed EOF. A capture-size limit is not proof of an OS quota
or of how many total bytes the child produced. This profile covers a trusted
bounded worker and controlled helpers, not arbitrary untrusted processes.

The exact event vocabulary is creation_started, creation_finished, input_started,
input_finished, wait_started, wait_finished, deadline_observed, cancel_requested,
exit_observed, reaped, streams_closed, guard and finished. Each has only its
catalogued fields. seq equals its zero-based position; finished occurs once last.
Repeated wait pairs are bounded at 64. Other effect/terminal observations have
the stated at-most-one cardinalities. Reserve trace capacity for cleanup; trace
exhaustion cannot be hidden by truncating into a passing history.
Input completion may be observed during a work wait; it establishes local writing
only. It does not establish child reading or comprehension. The controller records
when it observes a background completion and does not backdate it.

## T00 timing, collection and settlement semantics

The selected counter is perf_counter_ns, qualified in the actual environment.
Require reported monotonic=true, adjustable=false and positive resolution at most
1,000 ns. Compute resolution_ns by conservatively ceiling the exact float ratio
returned by get_clock_info; do not round down. This is an operational support
restriction, not a 1 microsecond grace or proof of absolute physical accuracy.
Integer units alone cannot qualify a coarse clock. The current reported QPC
100 ns passes the metadata restriction; it still needs actual tests.

Use one starting sample immediately before process entry and a fixed work
deadline at work_ns. Convert the caller's positive finite allowance downward
to integer ns, taking any declared shorter test limit. A value below one ns,
nonfinite/bool allowance or invalid context holds before entry. simulate is at
most 60 seconds; other local stages are at most 120 seconds. No repeated wait
extends that deadline.

Keep LocalRunner.__call__(stage,payload,timeout_seconds). The exact constructor
extension is:

```
LocalRunner(*, slow_step=None, timeout_limit=None, collection_context=None)
```

CollectionContext is trusted injection with basis_sha256 and a live
remaining_ns callback. No callable/command is resolved from receipt data. The
context hash binds the catalogued canonical policy definition; it does not grant
authority or identify a process owner. Cold verification computes the expected
policy hash independently from that definition. The caller must
already own the applicable collection window. A missing context provides only
the work allowance, with no extra cleanup capacity. With a context freeze
settlement_ns=min(120 seconds, initial remaining collection allowance). If that
cannot cover work_ns, hold before launch. Recheck the live smaller allowance
before further blocking or cleanup; never extend the frozen cap when it grows.

The bounded rehearsal supplies an owned 900-second test collection context to
its runner instances. Its caller reserves at most 256 potential child entries
before runner callbacks, sharing one count across those instances; a preflight
hold may conservatively consume an entry. Repeated waits and reconciliation
do not reserve another. Exhaustion stops before driver entry. This local test
controller does not change scientific debits or add a durable admission engine.
Existing scheduler/UTC deadlines remain independent and
binding. This local context does not extend a wave, replace a live permission
check or qualify Windows wall-clock synchronization.

Own one child and send input at most once. An early communicate timeout is an
event; if the qualified counter has not reached the deadline, block again only
for its remaining allowance on the same handle. No resend, relaunch, extra debit,
global monkeypatch or busy-wait. Exhausted wait/trace/input/output guards have
their own abort reasons and cannot masquerade as deadline timeouts.
Input writing and output collection must leave the controller responsive to the
deadline. Blocked I/O is not a reason to use an unbounded synchronous operation.

To qualify deadline_timeout, observe the deadline on the qualified clock and the
owned child still active, with no earlier completed work. Cancellation then has
its own event; record actual exit code, reap and collection closure separately.
If the child exits during the race, preserve that evidence without claiming
cancellation caused its exit. If completion is first observed late, record a
late completion rather than inventing an earlier alive-at-deadline observation.
An on-time q1 success requires completion and final collection/receipt timestamp
within work_ns. Body arrival alone cannot hide parsing/collection overhead.

Process creation may be uninterruptible. A return after the work deadline holds
admission and triggers owned cleanup without sending new work. A failure during
entry without a returned handle remains effect-uncertain unless separately
qualified evidence resolves it. A descriptive PID is never permission to find
or terminate a reused process after restart. This driver claims owned-child
settlement only, not descendant termination or universal hard real-time control.

Every cleanup wait is bounded by the existing collection authority and frozen
settlement cap. No implicit unbounded Popen context-manager exit or communicate
is allowed. Settled means no process entry, or actual child exit/reap plus closure
of owned collection resources. Unknown cleanup stays unconfirmed. A cancel request,
exception or closed observation is insufficient.

### Compatibility and cold verification

Normal old fields remain: input_sha256, status/body/reason, settled, elapsed_ms,
timeout_ms and test_delay_seconds. elapsed_ms is the ceiling of a known final
nonnegative offset; timeout_ms is the floor of work_ns. If elapsed is unknown,
the legacy envelope uses null; the new consumer holds before arithmetic. The
new receipt itself never uses null.

The new rehearsal dispatch validates each relevant receipt and its expected
attempt/stage/input/build/runtime/program/context before deriving timing. It
retains 39 known answers, exactly two expected action debits, one original recovery
attempt/wave, original manifest/selection and cold journal recomputation.

Preserve all current upper bounds: 120-second policy allowance, 60-second follow-up,
540-second block and 60-second receipt phase. Add exact receipt-duration checks;
do not use rounding to relax the old displays. Preserve end-to-end journal wall
clock checks and regression holds; summing local durations cannot hide pauses.

A full timeout qualification still requires 59..60 seconds of work allowance,
actual qualified deadline evidence, known settlement and final offset at most
120 seconds, within actual authority. The 50 ms rehearsal still cannot qualify
development admission. Failed/held qualification is a legitimate test result,
not permission to run a development wave.

Missing/versionless historical receipts remain legacy evidence. Preserve bytes,
hashes and limitations; do not manufacture ns values or promote them into new
qualification. The new summary uses the exact new contract; existing return
fields retain their shapes, with the collection binding specified in the catalog.
Adding timing.py to build identity requires fresh qualification. Source/run
identity factoring must preserve the old runtime-hash algorithm's meaning.

Pure decode/verification signatures and result forms are in the catalog.
Verification is evidence assessment, not an execution authorization API.

## Exact T00 edit scope

| Action | Owned path | Permitted purpose |
|---|---|---|
| Modify | crucis_causal/q1_pilot/runner.py | Deadline/clock/handle/capture mechanism and new receipt; preserve dispatched request semantics |
| Modify | crucis_causal/q1_pilot/pilot.py | New timing dispatch, live rehearsal collection context, build identity and cold timing checks |
| Modify | tests/test_audit_q1_pilot_integration.py | Stronger version/deadline/recovery assertions; retain scientific/count/admission assertions |
| Add | crucis_causal/q1_pilot/timing.py | Narrow receipt codec, clock/deadline helpers and pure verification |
| Add | tests/test_audit_q1_pilot_timing.py | Deterministic clocks/handles, boundaries and malformed/tampered receipts |
| Add | tests/test_audit_q1_pilot_timing_process.py | Actual controlled owned-process checks |
| Add | crucis_causal/docs/q1-local-timing-implemented-scope.md | Implementation-to-receipt support account after the build, with actual receipt dates |

Do not edit the worker, scientific policies, manifest, evidence/scoring logic,
scheduler, CLI, core S1-S7 catalogs, test discovery, hook, gate or commit policy.
No dependency upgrade, OS timer/time-service configuration or native-source patch.
If the design cannot be implemented in this allowlist, stop and version-review
the precise additional need rather than broadening scope silently.

RC1-RC5 keep the ownership boundaries in their review. Their exact new leaf
filenames can be routine implementation choices after approval; all scientific
core/workstream restrictions still apply. T00 has the strict file allowlist
because it is the independently reviewable prerequisite for committing that work.

## Controlled fixture plan and what each can establish

### T00 deterministic and real-process fixtures

The catalog fixes TF01-TF08 for deadline equality and either side, early wakeups,
wait caps, completion/cancellation races, clock failures, cleanup/entry uncertainty,
serialization/capture caps, forged bindings and recovery. Fake clocks/handles
establish state-machine and verifier behavior only. Negative controls must reject
a padded 47 ms value, shifted deadline, prefix treated as complete, duplicate
launch/send/debit, false settled flag and unknown version. Do not weaken or
delete the original short-timeout assertion's semantic requirements.

Real helper fixtures TP01-TP04 use at most four child launches, one 30-second
collection window and no retry. Each helper is a fixed trusted Python source
string with source/command hash, never a command obtained from a receipt:

| Fixture | Work allowance | Fixed behavior | Required observation |
|---|---:|---|---|
| TP01 | 2 seconds | Read all stdin, then emit bounded valid JSON | Actual normal completion/exit/closure; if late, report the actual hold |
| TP02 | 50 ms | Sleep 3 seconds before reading stdin/output | Deadline remains observable under input backpressure; owned cancellation/settlement |
| TP03 | 2 seconds | Emit exactly 8,193 stdout bytes then exit | Bounded prefix/output-limit hold; no complete-output claim |
| TP04 | 2 seconds | Emit malformed JSON then exit | Known settlement and invalid-response disposition |

TP01/TP02 each use exactly 262,144 public input bytes: an ASCII double quote,
262,142 ASCII a bytes, and a closing double quote. This is a deliberate bounded
I/O fixture, not sampled data. TP02 must retain actual partial/unknown input-write
evidence rather than claiming full delivery after a blocked write. Actual helper
source/command hashes are captured before future execution; the behavior and
expected classifications above are fixed now.

Controlled-helper receipts cannot grant development-clock admission. The existing
owned-worker integration rehearsal must also exercise real short timeout and
lost-durable-reply recovery. A successful focused run never substitutes for a
failed full gate. A failed fixture is retained and stops its gate; do not repeat
it until a changed source/environment or new evidence justifies a reviewed rerun.

TQ01 is one separately identified full-duration owned local rehearsal using
the existing 14-block qualification manifest and timeout/recovery branches.
Its forced work allowance is 60 seconds, bounded at 256 actual owned-child
launches and 900 seconds including collection/cleanup, with no automatic retry.
It uses no Copilot, external model, new benchmark cases or provider requests.
Cold verification must pass. Record TQ01 for its exact environment/build; do not
add a 60-second sleep to every ordinary unit test. A new relevant runtime/build
requires new qualification, preserving the previous receipt and its cutoff.

These are future bounded test windows proposed as part of a T00 build/test go;
none is executed or authorized by the current design-only request. Existing full
legacy gate runs have their own validation scope and do not inherit a new test
window or get silently shortened to fit it.

### RC numerical fixtures and independent expectations

NumPy's public PCG64 vectors are pinned in the catalog from release v2.3.5:

- testset 1: seed 0xdeadbeaf, 1,000 independently published raw words;
- testset 2: seed 0, 1,000 independently published raw words.

The actual downloaded byte counts/digests and upstream test-source digest are
recorded. Those source files were read, not imported/executed. No new RNG call
was made. Cite and retain NumPy attribution/third-party notices when future test
assets are vendored; never rebaseline a vector to match the new implementation.

CF01/CF02 use only those two fixed public test seeds, encoded in the specified
32-byte big-endian form, for two full-size numerical test identities. Actual
implementation/environment bytes are pinned before future fixture calls. The
upstream release identifies expected-vector provenance; it does not force NumPy
2.3.5 onto Python 3.10 or claim that incompatible wheels are supported. Each
compatible package environment must qualify its actual pinned raw source.

The independent known-answer check covers the published first 1,000 words.
Conformity of the full 20,000-word tape is independently replayed through the
declared trusted pinned PCG64. This does not independently prove that library's
algorithm or ideal independence. Numeric checking is separately constructed from
exact prefix/coefficient arithmetic, not by calling the producer's certifier.

No golden full CSV hash or successful full-size output is claimed in advance.
The checker must derive and verify its cells from the fixed source/prefix
contract. If neither public seed produces a qualifying complete positive fixture,
retain that outcome and hold the gate for versioned review; do not search seeds.

CF03 fixes deliberate boundary/refinement/at-cap and duplicate-row controls.
Such tapes may qualify numeric facets but cannot acquire a PCG derivation pass
from a mock. CF04 plants one fault at a time with predeclared reject/hold
expectations. CF05 checks restart/publication/competing-receipt history and the
ten-slot, eight-release, six-assessable-pair population example.

Only CF01/CF02 are base seeded full-size fixtures. Replays retain those identities
and are counted; per test/gate run cap full tape derivations at 64 and full-file
checks at 128. Deliberately mutated fixtures retain explicit parent/fault labels.
No independent study repetitions, empirical seed-failure rate or coverage of
unseen causal families follows from these counts.

All these fixtures carry test_fixture scope. A future guard rejects their use
as development/benchmark membership or native inputs. Their S1-S4 publication
tests demonstrate mechanics. A separately authorized development realization
must supply its own case/frame/seed assignment and v3 emission/cohort evidence.

## Readiness, validation and remaining approval

| Item | Design readiness | Runtime/evidence readiness |
|---|---|---|
| Continuous v3 and C01-C09 | Bounded candidate complete for review | No new runtime codecs, numerical producer or continuous input |
| T00 receipt/summary and ownership | Exact names, versions, field forms, caps and allowed paths specified | Timing blocker remains; no fix executed |
| T00 controlled fixtures | Identities, expected semantics and bounded windows specified | No fixture/rehearsal executed here |
| RC1-RC5 | Acceptance/recovery gates and dependency order specified | Not implemented; future fixtures do not imply native support |
| Development/native/paid work | Separate downstream gates retained | No new authority or results |

Implementation can start only after explicit adoption/build approval. T00 goes
first, then RC1-RC5 in the reviewed DAG, making actual validated local commits.
A bounded build go must explicitly include the controlled fixture plan; it still
does not include a scientific development input, native Main or paid pilot.
Routine per-file/per-test choices inside this frozen scope need no new design
decision; changed semantics, authority, limits, files outside the T00 allowlist
or new scientific claims require versioned review.

The old timing failure remains evidence, not a flaky-test exception. Keep the
50 ms boundary, full-duration admission requirement, debit/reconciliation checks
and full staged/enabled-hook gates. Do not infer this five-document tree passed
from the earlier two-file tree's receipts. No new full gate is useful before
the approved timing repair; keep the commit blocked rather than bypassing it.

Current work is field/dependency/fixture-plan review and lightweight document
checks only. Existing source manifests, prior documents and frozen numerical
evidence remain unchanged. Under the milestone workflow all configured checks
must pass before an actual commit; its blocked-commit exception retains the
owned files, exact blocker and prepared message. No push/merge is implied.

Background sources: [Python subprocess](https://docs.python.org/3.12/library/subprocess.html#subprocess.Popen.communicate),
[Python clock properties](https://docs.python.org/3.12/library/time.html#time.perf_counter_ns),
[NumPy PCG64](https://numpy.org/doc/stable/reference/random/bit_generators/pcg64.html).
These explain APIs; they are not new local execution receipts.
