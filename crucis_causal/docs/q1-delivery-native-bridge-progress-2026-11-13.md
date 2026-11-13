# Owned native connection and canned-development bridge

13 November 2026. DLV-08, DLV-09, DLV-10. Intermediate D01–D08 implementation
milestone. **No native Copilot workflow is qualified by this milestone.**
Native execution, complete acceptance packages and release review remain open.

## What the common host owns

`execution/staged_process.py` supplies actual process mechanics behind the
existing guarded NativeDriver. The journal/owner/one-use boundary precedes its
launcher. A command is claimed before launch; failed readiness does not respawn
it. The actual process stays available for cleanup even when readiness is held.
Controller death does not reconstruct a private pipe or native process memory.

`execution/scheduled_launch.py` keeps the scientific ENTRY description separate
from the driver's guarded-native transport frame. It checks the exact schedule,
entry, request/attempt, ready S1 binding and ordered presentation membership.
It imports no callable or executable from metadata. Actual S2 scientific matching
and the installed scheduled-launch rule remain independently required.

`execution/private_actuator.py` is a bounded stdlib-only private stdio actor.
An actual Popen stream pair is supplied by its owner. Reads, one append and one
release are mechanical operations. Malformed or lost exchanges poison the
connection; there is no automatic resend, reconnect or launch. Observation
closure does not kill native work. Duplicating the private output descriptor
before redirecting OS stdout/stderr keeps library writes out of protocol frames.

`execution/actuator_accessor.py` binds that actual actor to the existing host
StageReceiver. The common durable applying/advancing fences, original clocks,
exact before/after checks and duplicate-command behavior remain in the host.
`execution/stage_owner_guard.py` checks actual issuer-owned grants at the final
callback boundary, including their exact command-to-binding link. A receiver
channel, epoch label or previously permitted receipt is not that live grant.

`execution/stage_connection.py` inspects the actual NativeDriver handle registry,
origin command/attempt, controller epoch, live owner and native state projection.
It preserves the original reported subject and emits a separate scoped witness.
That witness does not itself qualify input truth, callback source, scientific
meaning, a future effect or hostile isolation. Ownership timing can remain
unresolved while this narrower mechanical observation is valid.

## Native mechanics and bounded resources

`systems/copilot_live_list.py` retains the actual state/list identity and native
column order. Common scientific policy stays outside this native-specific class.
`systems/copilot_canned_worker.py` is an opt-in free-only worker: paid scopes
reject before native imports. It checks supplied source/helper pins and the
bounded five-variable binary input. Its precise knowledge-return pause and
post-Judge graph cutoff still need actual native qualification.

The prospective cutoff preserves raw NPY matrices, explicit order/dtype and
local parser observations linked to actual saved request occurrences. It retains
native bootstrap, LLM edits, KCI and cycle handling. Measurement-only copies of
the record and interpretation are excluded from its control plan; host analysis
uses saved raw requests for reach checks. Availability does not establish use.

`execution/canned_spool.py` has no provider/key/network implementation. It returns
fixed declared text to an exact captured request, commits raw body/metadata
before its marker, bounds replies and holds partial responses without retry.
Idle polling does not consume owner checks; a response still needs current
permission and the original clock before its effects.

`execution/fit_budget.py` reserves wrapper-fit entries in an actual local SQLite
ledger before a fit. An exception does not refund a slot. Atomic global and
per-workflow ceilings apply across processes. Captured interpreter identities
are distinct from outer launcher identities. Counts are entries, not completed
fits or independent cases.

`systems/copilot_bootstrap_observer.py` supplies an explicitly pickled audit
wrapper for children to call the original pinned bootstrap function. The native
function, arguments, data, random stream, bootstrap count and parallelism are
preserved. Actual native child coverage remains a D05 gate. Metadata cannot
choose an imported function or counter module.

`experiments/declared_case.py` drafts new S2 source/case/task records with exact
supplied evidence. It asserts no pass, independence, truth, collection membership
or run admission. Together with the preceding declared-trial constructor, it
supports constructing new experiments without relabeling an old request.

## Conditional operational clock evidence

The existing bounded-UTC policy and S3 wire formats are unchanged.
`systems/windows_time.py` is an explicitly installed local cached-status reader;
it never synchronizes, configures or contacts a time server. Its admitted
engineering envelope combines the reported root distance, phase offset, an
explicit 100ppm aging premise, measured read delay and a one-second reserve,
with a ten-second admissibility ceiling. Raw status is private evidence linked
to a separate normalized artifact. Reading history is bounded and retained.
Unknown, stale, unsynchronized, excessive or discontinuous evidence holds.

NTP's synchronization distance combines dispersion and half the round-trip delay;
its interpretation depends on the time-source assumptions. Timer precision is
not a measured accuracy guarantee. The relevant primary accounts are
[RFC 5905, section 4](https://www.rfc-editor.org/rfc/rfc5905.txt) and
[Microsoft's local status documentation](https://learn.microsoft.com/en-us/windows-server/networking/windows-time-service/windows-time-service-tools-and-settings).
The local preflight supplied a conditional envelope around nine seconds. It did
not independently calibrate UTC or establish protection against a hostile clock.
The original monotonic worker/qualification hard caps remain mandatory.

## Validation and limitations

The current-source focused gate ran **43 tests, with no failures, errors or
skips**, and verified unchanged source hashes across the run. Actual controlled
children exercised OS descriptor noise, lost read/append replies, death before
and after mutation, no-document continuation and observation closure. Actual S3
owners/journals exercised launch, one-use replay, revoked grants, scoped live
connection observation and revocation between applying fence and callback.
Atomic child reservations, pure clock/source guards and exact S1 presentation
projection supplied separate controls. These are synthetic native states and
protocol fixtures, not Copilot scientific executions or an S7 population result.

A separate literal-input author/runtime prepared B0/B1/H0/H1 through actual
S1 binding, S2 compiler/handoff and S3 scheduled planning without calling its
disabled launch factory. Its zero-error clock was a declared synthetic premise,
not evidence about the real wall clock. A distinct real cached-status preflight
retained private raw evidence and a nonzero conditional envelope. These receipts
are scoped separately in the JSON methodology companion.

The preceding exact reference/custody commit is
`017403592d6ff72654389aae6b01239c3d8f6e85`: both full staged-tree and enabled-hook
gates ran 829 tests, no failures/errors, and the same 26 data/dependency skips.
This milestone's full gates have separate receipts. No skip becomes a pass.

## Where we're going

Finish actual post-launch Plan/Stage/owner/association bindings and the complete
native capture path. Freeze the public source, maps, seed and at-most-1000-row
fixture before generation. Then use only the approved one-window, six-canned-
workflow/144-wrapper-entry/20-local-requests-per-workflow envelope, preserving
native behavior and holding unsupported or numerical cases.

Complete B0/B1/H0/H1 and interrupted packages, signed contrasts, denominator/
range accounts, restricted-audience checks and the scoped release review. Only
then propose a separately approved small paid sizing tranche, followed by case/
route qualification and a frozen main-study population, precision, missingness,
registration, stopping and budget plan. No new paid grant or main N follows here.
