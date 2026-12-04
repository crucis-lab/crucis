# T00 implemented scope and evidence

DLV-08, DLV-09, DLV-10. The user approved the bounded T00-RC5 build with
controlled fixtures on 2026-11-13, excluding study inputs, native causal-discovery
execution and paid/provider runs. The separately reviewed 1.0.1 legacy identity
correction was explicitly adopted in call_b93dd465d6134a73984a28116bee584d.

## Implemented support

The local deadline receipt and rehearsal summary use exact version 1.0.1.
The receipt preserves the existing collector's hash/later-evidence key only for
collect_late; ordinary attempt keys remain hashes. Version 1.0.0 is read-only
decodable under its original rule and cannot qualify new build admission.
Original 1.0.0 design docs/failed receipts are retained, not rewritten.

The local pilot now uses a qualified high-resolution counter, fixed work and
collection bounds, one owned child, bounded threaded input/output capture,
separate deadline/cancellation/exit/reap/closure observations and pure cold checks.
It rejects duplicate fields, non-UTF8 JSON, unsupported versions, noncanonical
quantities, malformed captures, wrong bindings and false settlement/completion.
Legacy display booleans cannot pass as integer durations. Unknown timing or
cleanup remains unconfirmed; the receipt grants no authority.

The caller's bounded collection context and entry reservations do not change
scientific debits, policies, evidence/scoring, manifest, worker, scheduler, CLI,
core wire formats or commit/test gates. Physical child settlement does not prove
descendant termination, comprehension, universal OS quotas or hard real time.
Invalid preflight allowance/context may leave only the coordinator's original
unconfirmed/error history; no valid complete receipt is fabricated from it.

## Validation observations

| Check | Result and scope |
|---|---|
| pure controls | 11 tests, zero failures/errors; controlled component check |
| real processes | 4 tests, zero failures/errors; controlled component check |
| short rehearsal | 4 tests, zero failures/errors; controlled component check |
| scheduler | 11 tests, zero failures/errors; controlled component check |
| policies | 10 tests, zero failures/errors; controlled component check |
| manifest | 10 tests, zero failures/errors; controlled component check |
| Final-build TQ01 | 39/39 known answers, two expected action debits, original attempt/wave reconciled; cold verified |
| TQ01 window | 112 entry reservations; 73945346000 ns total, within 256/900 seconds |
| Forced deadline | Work 59995933771 ns; final receipt 60005559400 ns; qualified deadline observed and child/resources settled |

The helper tests covered max-size input, a backpressured input timeout, bounded
output prefix and invalid JSON. They are owned Python helpers, not causal
discovery systems. Short rehearsals still fail development-clock admission.
TQ01's development_admission=true qualifies this local timing mechanism only;
it does not authorize a study/development wave, native Main or model requests.

The prior 47/50 ms full-hook failure remains recorded. The first new integration
failure exposed the collector-key wire mismatch and was fixed by the adopted
1.0.1 amendment. Earlier successful full rehearsals remain scoped to earlier
build pins; the final UTF8/type-strict build has its own TQ01 receipt. No historical
scientific hash, threshold, score, data file or certificate was rebaselined.

## Methodology and limits

| Rule | Implementation | Evidence | Supported claim / limitation |
|---|---|---|---|
| Exact receipt identity | timing.decode_timing_receipt / verify_timing_receipt | TF06-TF08 and identity amendment | Scoped wire integrity, not external authenticity |
| Deadline before timeout | timing.run_owned | TF01-TF05, TP02, final TQ01 | Counter-scoped observed deadline; no padded elapsed time |
| Separate settlement | timing.run_owned and pure verifier | TF05/TF08, TP01-TP04, TQ01 | Owned child/collection only; uncertainty retained |
| Bounded caller permission | pilot.rehearse / CollectionContext | Full collection-window and journal receipts | Caller context remains required; policy hash grants no authority |
| Faithful scientific regression | unchanged policies/manifest/evidence/scheduler | Existing regression suite and 39-answer rehearsal | Controlled known answers, not empirical model efficacy |

Component logs, original failed attempts and TQ01 raw journals/receipts are
retained in external scratch. Private local-history availability is not a claim
of public independent replay. The final release index must link actual validated
commit/gate receipts and keep their scope separate from the component observations.

## Commit and next gates

A successful full exact staged-tree check and enabled hook remain mandatory
before a local milestone commit. Their actual receipts belong to the committed
tree, not to an earlier two/five-document tree. No focused result, fake clock,
short rehearsal or timing metadata replaces those checks.

RC1-RC5 are separate downstream continuous-profile gates. No scientific input,
native-system compatibility or provider performance has been established by T00.
