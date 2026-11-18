# Free-three proof timing — adopted amendment and implementation

DLV-08/09/10; FT00–FT07. Adopted 18 November 2026. This amendment concerns
operational proof timing, not a change to a causal reference or a scientific
measurement. The independent reader prerequisite was committed separately as
`fdfb259a9dddccb5b9b259ce21cfef9bd7c6c58a`.

## Accepted scope

The exact installed selector is
`{"name":"crucis.multi_input.free_three_timing","version":"1.0.0"}`.
It permits one aggregate worker over exactly three original inputs for free
native qualification: 240 seconds of work and 270 seconds total. Preparation,
source restoration, transfer, decoding, replay, independent checking, validation
and durable capture all consume the original anchor. Equality at a deadline
fails. Closure and physical settlement are separate from mathematical success.

Legacy and paid single-input paths retain 110/120 seconds. A longer phase does
not renew an owner grant, reset an operation, create new inputs or authorize
provider use. The existing outer-window, memory, storage, arithmetic, process,
workflow and native-fit limits remain in force. There is no arbitrary-duration
selector or ambient switch.

## Wire and identity rules

Six canonical record names gain **distinct** `0.1.0-design.3` formats:
ProofSetSpec, WindowManifest, VerificationIntent, MaterialAssessment,
VerificationObservation and ReadinessAssessment. The default version remains
`0.1.0-design.2`. Old catalogs, original input records, release proofs, population
records and their hashes are preserved. An old release proof and a new cold
result have different evidence roles.

| New format | Required dependencies |
|---|---|
| ProofSetSpec | PopulationAssessment2; three MaterialSpec2/release2 selections; literal 1/240/270 phase |
| WindowManifest | ProofSetSpec3; exact free-three counters; zero-provider envelope |
| VerificationIntent | WindowManifest3/ProofSetSpec3; three original checks; literal 240/270 |
| MaterialAssessment | MaterialSpec2; VerificationIntent3; original nine material facets |
| VerificationObservation | VerificationIntent3; three observations with cold results3 |
| ReadinessAssessment | Manifest3, Population2, Observation3, cold results3; all ten facets |

Header predecessors and competing assessments retain their own exact version.
Unknown tags, extra fields, wrong cardinalities, mixed operational references,
and claimed-versus-captured format disagreement reject. Existing explicit
missingness and evidence/access forms remain. No decoder issues live permission
or reconstructs an opaque readiness/phase/owner witness.

The installed codec compiles separate shape aliases, preserving old grammars.
One bound resolver carries package, content, byte and logical-identity accounting
through mixed-version traversal. A new version cannot restart a read budget.
Caller-supplied narrower package/byte bounds remain binding. Context digests use
the original framing for old records and explicit version3 framing for new ones.

## Policy, control and qualification

`selected(shape, *, profile=None)`, `limits(purpose, n, *, profile=None)` and
`manifest_check(*, profile=None)` preserve old defaults. Only the exact installed
selector is supported. New timing qualification cannot substitute a positive
legacy manifest qualification.

The durable controller also requires an explicit selector at creation. Source
inspection showed that host policy alone would otherwise leave its actual
deadlines hardcoded to 110/120. Its stored profile selects the installed pair;
reopening and reservation reconciliation preserve the original anchor, deadline
and single opportunity. Free-three creation requires three selections and zero
provider counters before creating the store. Readiness reconciles declared
policy with the original store, receipt, outer-window limits and all selected
results. A timely finish cannot excuse an excessive actual allowance.

The process primitive independently enforced the old maxima as well. The
coordinator now forwards the stored installed profile to that primitive;
`OwnedProofProcess.run(..., timing_profile=None)` retains old maxima by default.
The added controller creation keyword is likewise explicit and defaults to old
behavior. Actual receipt, stream, stop/reap and settlement checks are retained.
The closed selector and integer bounds live in generic execution policy.
Controller/process calls do not import continuous or Q1 profiles; the continuous
record layer delegates to that shared policy.

Pinned checker, numeric, bit-source, package, material formatter and verifier
implementations remain unchanged. They consume new operational carriers through
the common record layer. Private host capture selects actual S1 formats explicitly;
the original input-host ports and source envelope remain unchanged. Updated source
inventories and fresh affected qualifications are required before native use.

Bound resolution checks the body's contract against both the S1 label and the
supplied pin. Raw decoding's version dispatch cannot mask a body saved under a
legacy label. Original-store reconciliation uses a read-only SQLite connection;
assessment does not open a controller write port or reconstruct a live grant.

## Validation and recovery plan

FT01/02 check six roundtrips, preserved old defaults, exact reference affinity,
digest/access/source failures, logical conflicts and shared read budgets. FT03
checks all ten readiness facets, actual original deadlines, counter/owner/epoch
joins, and rejection of legacy qualification substitution. FT04 qualifies exact
host capture, installed callback and source inventory paths. FT05 exercises the
actual controlled child and pinned verifier/formatter, partial or late evidence,
unresolved settlement, duplicate opportunities and owner loss. Controlled
materials remain non-dispatchable test fixtures.

Existing fixture helpers gain an explicit optional selector solely to reuse the
same complete package builders for old and new tests. Their defaults remain old;
the complete MI isolated process retains its unchanged 64-derivation/128-check
account. A family-count assertion now distinguishes nine canonical old families
from six installed version aliases rather than asserting that aliases do not
exist. Scientific assertions and time limits are not weakened.

FT06 requires focused checks, the complete staged-tree gate, enabled commit hook
and an actual local commit. FT07 then needs a fresh original-input proof with
actual accounting/collection closure, followed by the eight-workflow free native
qualification and its 40 retained gates. Missing/uncertain evidence holds paid
admission. An offline or controlled pass is not native-study acceptance.

Installed-wheel isolation checks catalog bytes, nine canonical families plus
six version aliases, and both legacy/free controller creation and denied process
entry while scientific-profile imports are blocked. This covers call-time
independence as well as imports. The first full gate exposed a stale nine-total-
shapes assertion in that wheel smoke test; its failed receipt is preserved.

## Where we're going

Complete scoped validation and native qualification, then use eligible original
inputs in separately admitted single-input sizing windows. Those pilot cases
inform availability, cost and between-case variability; eight workflows on one
input are not eight independent datasets. Main-study population, coverage,
precision and uncertainty choices still require the pilot evidence. Other
systems retain their own eligibility and qualification lanes.
