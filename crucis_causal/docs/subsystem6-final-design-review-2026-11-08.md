# S6 final design review

DLV-08, DLV-09, DLV-10. 8 November 2026. Candidate for design acceptance.
The [bundle DAG](subsystem6-candidate-build-dag-2026-11-08.json) is the
implementation plan. B00 requires explicit acceptance and implementation
authorization. This milestone reviews and documents the design.

## Contract at the handoff

The [minimum account](subsystem6-minimum-account-support-profiles-design-2026-11-08.md)
separates preserved source material, a request and its disposition, and an
authorized selected report view. The view pins its own cutoff and scope,
accounts for its roles, and owns its exact claims and limitations.
Presentation maps link occurrences to that view. A certificate declares
scoped checks. Receipts record actual observations. An immutable release,
a correction notice, and an observed current selection are separate subjects.
The [wire design](subsystem6-bounded-serialization-design-2026-11-08.md) and
[operation proposal](subsystem6-operations-recovery-legacy-design-2026-11-08.md)
define the candidate grammar and ownership boundaries.

Use the operation review's explicit `disputed` and `denied` publication
variants and separate `s6.pointer_effect` record in the first wire bundle.
An established pre-issue denial has a decision basis. A lost reply after
possible entry remains unknown until evidence supports a stronger outcome.
Keep observed pointer state separate from the write effect. Use detached
plans or receipts for checks of finished releases and destination effects.
The delivered inventory cannot include proof about its own final commit.

## Four cases through the complete contract

### A. Full private review at A2

1. Freeze the authorized request, six-pair comparison frame, A2 frontier,
   and roles for result, verdict, and registration. Resolve the selected
   S4 contrast `3/25`, the S5 meet under the inclusive `1/10` threshold,
   and the S5 account of unresolved registration.
2. Build a single view with separate exact claims. Render controlled
   Markdown and exact JSON as distinct artifacts with distinct maps.
   A missing required map holds fidelity for that artifact and any release
   profile that requires it. An exact `0.0996` in a boundary fixture can
   display approximately `0.10` only with the original miss and its
   necessary rounding context preserved.
3. Verify integrity, plan coverage, presentation, and scoped lineage.
   Replaying R1 on supplied `3/25` can establish decision replay with
   actual S5 work. A measurement replay needs its own qualified S4
   occurrence and comparison. An unavailable operand or denied read is
   a scoped blocker. Unresolved registration remains a verified status
   when its exact basis supports that status.
4. Record receipts independently. An interrupted receipt write can be
   reconciled by original transaction and binding. A successful lookup
   recovers the record without re-running R1. A prepared private review
   has no destination claim until a matching commit is established.

### B. Dated public A2 summary

1. Select a separate outward view. Pin the approved issuer statement that
   the audit team reported `0.12` and a meet under R1, the permitted scope,
   and the public cutoff and limits. The public roster is independently
   scoped. Its proof closure contains no private role, case ID, digest,
   receipt, or replay dependency.
2. Qualify the summary, map, and certificate against that outward view.
   A reader can check exact bytes, presentation fidelity, and authorized
   attribution. The profile supplies no issuer authentication. If an
   authorized private check is described publicly, it travels as a
   separately approved scoped statement. The reader can verify that
   statement at its outward scope.
3. Freeze the required inventory and verify both S6 and S3 carrier
   closures. An inaccessible required public dependency holds the claimed
   release profile. A matching commit receipt establishes dated delivery
   at that destination. The dated profile requires no pointer update.

### C. Public correction notice with restricted replacement

1. Privately, the corrected alignment supports `9/100` on the same six
   paired cases and the same R1 now misses. This requires the new qualified
   S4/S5 basis. The authorized public view can instead state only that A2
   has been superseded. It binds the exact public A2 release and affected
   outward scope, using the approved statement as its basis.
2. Give the notice its own view, artifact, map, certificate, and release
   identity. Use `superseded` with no replacement field. Inspect the
   complete outward bytes and closures for private identifiers, pins,
   reason text, or even existence disclosures beyond that statement.
3. Preserve A2's exact bytes and authored cutoff. A status-aware reader can
   check the new notice separately. A status-only target can be current
   under a policy that admits it. It supports the current public status,
   with the new scientific value and verdict outside its scope. If even
   supersession is restricted, a surviving dated A2 archive carries no
   implied currentness and the outward route must respect that boundary.

### D. Interrupted C release and pointer update

1. Prepare exact authorized C bytes and bind the original destination and
   operation. Inject a lost reply after commit and recover by that original
   binding. Verify the inner release, outer carrier, and matching commit.
   Member bytes alone cannot establish the commit. An unavailable or
   non-fencing lookup leaves possible in-flight effects visible.
2. After C commit is established, issue an independently authorized
   revision-checked pointer update with expected revision `7`. Preserve
   a lost reply as an unknown pointer effect. A qualified owner read may
   observe revision `8` at C. It can establish a current-selection
   observation with the required status evidence. It leaves the original
   writer's effect unknown without an exact operation receipt.
3. If the owner reads D instead, record D at that boundary and retain C as
   a dated commit. This observation alone leaves open whether C was ever
   selected. A stale revision or new adjudication requires a new qualified
   intent and current precondition before another update. An unavailable
   or stale read withholds currentness while dated integrity can still pass.

The [specimens](subsystem6-wire-specimens-2026-11-08.md) fix the logical
inventories for these cases. Implementation qualification needs full
canonical packages with actual predecessor readers, owner effects, and
independent negative controls. The design excerpts supply no such receipt.

## First qualification scope

### Pointer read and status

Qualify one **local owner read** as an explicit first-release dependency
for the current-selection profile. Use a narrow read capability beside
the existing S3 storage interface. A destination without that capability
can still support dated delivery and an acknowledged mutation at its
actual boundary. This keeps archive and reporting useful without turning
the test oracle into a runtime reader or broadening the existing writer
port for all owners. See the [current S3 port](../execution/api.py) and
[local owner](../execution/publication.py).

The owner read takes one exact destination instance and pointer key under
live read authority. It returns the committed target and revision from a
coherent read, an established empty pointer, or a scoped unavailable
result. It binds an actual observation boundary. Denial must not reveal
target, revision, or existence beyond the read policy. Qualify revision
monotonicity within the exact destination instance and namespace. Replaced
or reset owner instances cannot satisfy that same revision history.

For the initial local current claim, bracket the qualified status
observation with owner reads of the same destination, key, revision, and
target. The status observation must cover that target and the exact
boundary, with no unresolved contradiction and within the declared
freshness policy. Stable monotonic revision supports the target at the
bracketed observation. Changed revision, stale status, incomplete status
coverage or access denial withholds currentness. A future owner can
qualify an equivalent coherent snapshot. An authorized status source
must establish any negative result at its own declared coverage. There
is no general public status feed or cross-owner atomicity claim.

Operation attribution uses the matching acknowledged receipt or other
explicitly qualified correlation evidence. The initial profile has no
general durable lookup for pointer writes. After a lost reply a cold read
can resolve current selection while leaving writer attribution unknown.
Pointer and status capabilities are required gates for releasing this
current profile. A failure of that gate does not invalidate the scoped
dated profile or its receipts.

### Verification methods and legacy

| Method | First supported claim and boundary |
|---|---|
| Integrity | Whole-byte SHA-256 and length against the separately pinned artifact, carrier, or release inventory. Label the actual trust anchor. Matching bytes and an authenticated issuer are separate claims. |
| Presentation fidelity | Controlled Markdown and exact JSON under pinned deterministic rendering. Qualify `canonical_rebuild` for these formats, with independent plan and map coverage and qualifier checks. The `qualified_structure` strategy and arbitrary prose, charts, and slides remain outside this first qualification. |
| Scoped lineage | Selected typed S4 results and S5 decision, registration status and supported qualifications. Use S1–S3 readers where required by these bindings. A resolved reference alone supplies no measurement or decision premise. |
| Attributed statement | Authorized attribution to an exact outward statement, declared issuer, scope and limits. Issuer authentication and independent replay of inaccessible proof remain outside the public assurance. |
| Decision replay | Exact trace comparison for qualified S5 rules and declared decisive roles on actual separately recorded work. S6 delegates evaluation. |
| Measurement replay | S4 `selected_roles` exact comparison with qualified plan, named output and declared diagnostics on actual separately recorded work. The first S6 profile leaves `score_only`, `mask_derivation`, and undefined-result comparison outside qualification. Native reruns are a separate scientific activity. |
| Legacy compatibility | Preserve exact original report and certificate bytes, historical labels, and any separately established legacy receipt. Record the actual environment, tolerance, comparison extent, and outcome. A conflict holds the asserted compatibility result while preserving both observations. Legacy tolerance and paired verdict checks supply no S6 fidelity or exact-replay claim. |

Claims of support are per method, artifact format, evidence combination,
and destination. A check declaration supplies no pass. Where a proof is
denied, unavailable or unperformed, preserve that distinction at the
permitted scope. Use separate check receipts to keep one pass from
upgrading an unrelated claim. Keep the historical verifier and paper
contract at their existing scopes.

## Bundle gates and release accounting

The DAG separates bounded wire, evidence and projection, rendering,
certificate checks, receipts and replay, storage, current status, legacy
compatibility, and final integration. A bundle advances only with its
scoped acceptance and recovery evidence, owned-path review, exact
staged-tree and enabled-hook validation, and a local commit. Required
checks can be held. A fixture pass establishes the qualified exercised
boundary, with native campaigns and independent S7 validation separate.

The final gate retains three separate receipts. Offline package and
integration conformance tests the owned fixtures. Historical parity uses
the authorized recorded evidence root, the unchanged tolerance of
`0.001` for the existing comparison, and the known baseline of 1,298
comparisons plus 14 stored and 14 freshly computed certificate checks.
Recheck the frozen research and checkpoint pins at their own scope and
diagnose any drift without repinning. Historical availability failures
leave that required qualification open. The methodology index then maps
each accepted rule to code, checked evidence, supported claim and limit.
No local milestone receipt supplies remote publication or release evidence.

## Where we’re going

Review this scope and the DAG together. After explicit implementation
approval, B00 will pin the accepted design and source baseline. The first
build gate then requires four full canonical S6 packages, including the
protected omission, unknown effect, and malformed reference controls.
