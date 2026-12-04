# Multi-input build release review

DLV-08 / DLV-09 / DLV-10. Implementation authorized 17 November 2026.
Contract: `crucis.multi_input` / `0.1.0-design.2`.

Status: controlled qualification passed. Local commit acceptance additionally
requires the configured full staged-tree and enabled-hook gates. This document
is not a package release or an execution authorization.

## Result and intended use

The build separates three questions: whether each input's material is justified,
whether the complete intended population is accounted for, and whether a
particular execution window has freshly checked every selected input. It supplies
an explicit multi-input profile alongside the existing singleton profile.

The six-slot development design keeps all six intended occurrences visible.
A free-window shape selects three of them and prepares eight diagnostic workflow
slots. A paid-window shape selects one and prepares eight automatic workflow
slots. Neither a manifest nor a passing controlled fixture grants permission to
run a native application or contact a provider.

This split is useful for sizing: the complete population account can cover all
six intended cases while a bounded window checks only its selected inputs. The
eight workflow arms reuse the admitted proof through exact callbacks, rather
than independently replaying material checks for every arm. That is an
implementation reuse guarantee, not a measured native runtime or dollar saving.
Actual costs, arm completion and between-case variation still need later pilots.

## Bundle acceptance account

| Bundle | Implemented boundary | Decisive controlled checks | Recovery boundary |
| --- | --- | --- | --- |
| MI00 | Adopted contract, ownership, fixture identity and expectations | Explicit controlled-only profile; public fixed tapes; sanitized design catalogue | Historical design/receipts retained; no private authority copied into the repository |
| MI01 | Nine closed records, full package/content pins and explicit missingness | Round trips; wrong version/type/format; duplicate fields and occurrences; numeric/decoding limits; altered package/content pins | Unknown, unavailable and disputed states remain distinct; wire data cannot issue readiness |
| MI02 | Durable phase/check history and new-profile counters | Atomic reservations, competing reservations, original owner/clock/caps, reopen and acknowledgement loss | Original entered-unknown and consumed capacity survive; no deadline renewal or repeated entry |
| MI03 | Single actual material assessment with separate facets | Actual captured material/publication/checker; old tuple API compatibility; partial checks and source attribution | Capture and lookup cause no mathematical replay; unavailable evidence does not become rejected arithmetic |
| MI04 | Complete six-occurrence population and independent order checks | Actual cohort/supply joins; missing/conflicting/wrong-source controls; all 40,320 orders independently enumerated | Rejected tail and missing rows remain visible; no replacement or inferred independence |
| MI05 | Owned isolated aggregate cold worker | Actual pipe handshake, three sequential checks, bounded capture and original 110/120-second cutoffs | Original process/operation, durable result packages, unknown entry/cleanup and lost acknowledgements; no reconstructed PID authority |
| MI06 | Pure all-selected readiness and exact input binding | Actual cold results and dependency context; opaque owner/store/epoch binding; changed context and incomplete selection hold | Original barrier lookup; takeover cannot inherit old readiness; fixture input cannot enter native port |
| MI07 | Neutral v4 CSV boundary and explicit worker opt-in | Exact five-column/1,000-row decimal grid; valid values above four; wrong helper/profile and legacy rejection controls | No source law/reference/evaluator exposed to native input; old v3/default behavior retained |
| MI08 | Realization and manifest/host adapters | Exact six-PC/two-FGES diagnostic roster; single-input automatic eight-arm shape; product/task/document/order joins | Wrong/stale bindings and fake readiness hold before slot entry; no physical provider/native port installed by tests |
| MI09 | Direct-claim path through S4–S7 | Actual S4 sidecars, exact S5 reader/decision, S6 verdict lineage/fidelity, independent literal expectations and generic S7 packets | Construction, truth, warrant, output strength, recording loss, competing heads, correction and restricted access remain separate |
| MI10 | Joined packages and recovery | Six-account/three-selected window; single-selected paid-plan shape; cold restore and readiness acknowledgement loss | Reopening consumes original evidence without replay; takeover and native-fixture substitution hold |
| MI11 | Installed isolation and methodology handoff | Built wheel, offline target installation, resource bytes and import isolation; full staged-tree gate | Failed checks block commit; no historical repin, tolerance change, skip inflation or remote publication |

## What the checks do and do not establish

These fixtures use actual local numerical checking, immutable storage, SQLite
history, subprocess execution, S4 calculations, S5 decisions and S6 presentation
verification. Their scientific inputs reuse two public fixed tapes. Their release
and assignment histories are explicitly simulated. Their native environment,
provider and account metadata are placeholders on a non-dispatchable fixture
profile. They provide no new independent scientific observations, native fits,
model responses, paid sizing estimates or main-study sample size.

The new direct-claim controls have a deliberately narrow oracle: fixed three-source
direct-benefit and path-overreach cases. Truth and evidential warrant qualify
separately. The generic S7 packets expose unresolved coverage; they do not modify
the legacy K10/K12 executable grid or issue a framework-wide correctness rate.

The owned proof receipt is a new versioned format. T00 and its legacy timing
receipts are unchanged. Unknown process creation, partially observed input
transmission, late cleanup and unavailable cleanup are preserved as uncertainty;
none can qualify as timely completed work. A serialized receipt alone is not
trusted capture provenance.

The existing immutable store requires filesystem hardlinks. The Windows sandbox
denied that operation during initial validation; the same storage diagnostic
passed outside it. Process/storage gates therefore use the normal Windows
filesystem outside that sandbox. No store or scientific check was weakened.

## Verification receipts

The current stable-source controlled run passed **70 tests, zero failures, zero
errors and zero skips** through an actual separate ordinary test process. Its
before/after source manifests match, and the actual started test identities match
the expected set. The child test process recorded 17 derivations and 16 full
checks against its unchanged 64/128 caps. Parent counters stayed unchanged.
The index pins the qualification, child reply and host accounting receipts.

The 70 include the installed-wheel control, actual owned subprocess controls,
six SQLite persistence controls, two storage controls and three test-isolation
controls. Earlier passing 65-test, two-storage-test and three-isolation-test
receipts overlap this current run and are not added to its denominator. Tests
are not scientific cases or sixteen independent CP observations.

The corrected nine-test claim-path run also passed. It overlaps the 65-test
run and is not added to its denominator. The first complete 59-test attempt had
one fixture error: the final S6 record used the old journal's authority context
after reopening. S3 correctly rejected that context; S6 then rejected the
missing journal head. The fixture now uses the reopened journal's control,
explicitly verifies stale-context rejection and passes the complete recovery
path. No runtime authority check changed.

The retained foundation full gate reported 1,017 tests, one failure and 26
availability skips. The trace identifies the second actual legacy-tuple
compatibility call in `test_audit_multi_input_material.py`: it attempted
derivation 65 in the earlier fixture process's existing 64-derivation account.
The guard at `tests/continuous_numeric_case.py:15` correctly rejected it. This
was a fixture-account aggregation failure, not a numerical disagreement.

The new test-only isolation gives the complete MI batch its own ordinary
regression process, retaining the original 64/128 guard unchanged. The full
runner and gate remain unchanged; proxies preserve all original test identities
and pass/failure/error/skip results. Failed attempts are not restarted, and a
new discovery cannot reuse a previous passing batch. A revised exact-foundation
trial passed 20 tests with child counters 4/4 and parent counters unchanged.
Focused commands retain their direct scope. Cold proof workers retain their
own phase/check receipts, separate from these local CF test counters.

An earlier ephemeral 1,017-test failure has no retained individual trace; the
later reproduced cap failure is not retrospectively assigned to that receipt.
A separate interrupted diagnostic reproduced two S1 alias failures from long
Windows scratch paths at `connections/store.py`'s exclusive temporary-file open.
Those controls pass with short paths. These failed and interrupted receipts
remain distinct from successful acceptance.

Subsequent gates use a shorter external scratch path and retain the complete
test log and isolated test-process accounting. Final commit acceptance requires fresh successful **full** exact-index
and enabled-hook runs, without changing the storage checks, test selection or
tolerances. Their external receipts record the staged tree, actual full-suite
counts and availability skips. The controlled 70-test receipt does not replace
those gates or historical data-backed scientific acceptance.

An unchanged full-hook repeat also recorded one TP02 backpressured-input
failure at the existing `deadline == reached` assertion (`not_reached` was
observed). Its raw timing receipt was not retained, so its specific underlying
guard remains unresolved. A fresh unchanged four-helper/30-second diagnostic
passed all four TP controls: TP02 creation was observed at about 14.5 ms,
deadline at 54.3 ms and settled completion at 57.4 ms, against the original
50-ms work bound. Neither T00 nor TP02 code, assertions or limits changed.
The failed repeat remains a separate receipt; a later passing gate does not
retroactively qualify that failed occurrence.

## What follows this build

1. Separately admit the six actual development input/assignment realizations,
   keeping each material proof and every held occurrence in the complete account.
2. Qualify the actual native environment and the three-input, eight-workflow free
   route against those exact inputs and delivery/output/reference boundaries.
3. Admit a bounded single-input, eight-workflow paid sizing window only against
   current account authority, remaining cumulative spending and window limits.
4. Extend sizing across the admitted development cases. Estimate paired benefit,
   harm, costs, failures and between-case variability without treating workflow
   arms or repeated fixture tapes as independent cases.
5. Freeze the main-study population, comparison eligibility, precision, stopping
   and budget. Other systems and datasets retain their own qualification lanes;
   this Copilot bridge does not narrow the study to Copilot or qualify all systems.

This build does not change the research evidence, frozen paper contract, scoring,
historical certificates, shared tracker, sites or publication state. Local commits
are distinct from a push, merge, package release or study execution.
