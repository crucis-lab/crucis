# S6 worked wire specimens

DLV-08, DLV-09, DLV-10. 8 November 2026. Companion to
[S6 bounded serialization](subsystem6-bounded-serialization-design-2026-11-08.md).
These are complete logical package inventories with exact wire excerpts.
The external inputs are hypothetical. Names in the inventory stand for
the exact typed references and pins defined by the wire design. The JSON
excerpts show local shapes before canonical re-encoding. No invented
digest in this note is offered as a verification pin.

Each snapshot has the `s6.report_package` format pair, account ID, unique
snapshot ID, exact audience, one local account root, its local records and
the external descriptors named below. Root entries index the associated
selection or lifecycle observations. The evidence frontier is part of the
view or selection, rather than inherited from the time the envelope was
assembled. Observations about frozen subjects are recorded in companion
snapshots. Their dependencies point backward to those exact subjects.

## A. Private A2 review

| Inventory | Specimen |
|---|---|
| Account and context | `review.a2` with snapshot `review.a2.prepared`, private reviewer audience, account, private scope, frontier, disclosure basis, request, selected view and selection assessment. The closed roster has measurement, decision and registration roles. |
| Claims | The view selects `claim.contrast`, `claim.verdict`, and `claim.registration`. They carry the same six-pair real-minus-swapped directed-F1 scope. The registration value is `unresolved` and the basis selects the actual S5 assessment and scoped gap. |
| Presentation and certificate | Two plans, two byte-pinned artifacts, two maps, one check plan and one certificate. The Markdown and JSON bindings have separate fidelity entries. The check plan can also name a decision-basis check and optional decision and measurement replay checks. |
| Supplied dependencies | Audience, actor, scope and authority evidence, exact S4 result and qualification, and exact S5 assessment and decision trace. Private qualification resolves the scope and underlying evidence under its own readers. |
| Later verification snapshot | The verifier's account links to the exact prepared certificate and scoped observations. If it only recomputes R1 on the supplied value, a decision-replay receipt cites that occurrence. The measurement-replay entry is `unperformed`. This specimen makes no delivery or currentness claim. |

The measurement basis selects this exact member of a pinned S4 dependency.
The descriptor keyed `measurement` fixes the entire originally supplied
S4 package, including its format, identity, digest and length.

~~~json
{"ref_kind":"external","dependency_key":"measurement","target_id":"result.a2","expected_contract":{"name":"s4.result","version":"0.1.0-proposal.1"},"selector":{"selector_kind":"member","key":"paired-contrast","expected_member":{"name":"s4.result.paired_contrast","version":"0.1.0-proposal.1"}}}
~~~

The candidate member contract above is a named S6 reader binding for that
specific S4 role. It needs qualification against the actual upstream role
and version. The value uses the exact number form. The Markdown slot may
display `0.12`, while the JSON slot can carry the rational.

~~~json
{"number_kind":"rational","numerator":"3","denominator":"25"}
~~~

Use `{"locator_kind":"json_member_path","keys":["claims","contrast","value"]}`
for the corresponding key in the controlled JSON object. A verifier checks
the realized member against the claim and the required context. Using a
locator from the Markdown map on this JSON artifact fails the binding.

## B. Dated public A2 summary

| Inventory | Specimen |
|---|---|
| Account and context | `summary.a2`, snapshot `summary.a2.release`, public audience, account, approved public scope and cutoff, frontier, disclosure basis, request, selection and view. The outward roster has the attributed report role. |
| Statement and claim | One `s6.statement` with approved text that the audit team reported a 0.12 difference and a meet under R1. One `s6.claim` uses the statement under attributed mode. The outward qualifiers state the permitted scope and cutoff. |
| Presentation and release | One Markdown plan, artifact and map. A check plan and certificate bind integrity and fidelity for the outward view. The `s6.release` pins the required delivered summary, map and certificate. |
| Supplied dependencies | Public audience and issuer identity, authorized wording, scope, cutoff and disclosure proof. The public frontier pins the authorized outward evidence position. The private case records, private provenance or verifier receipt are absent. |
| Destination companion | An authorized publication intent references the frozen public release. A matching commit observation can establish dated delivery. No pointer intent is needed for this profile. |

The claim has `claim_kind:"attributed"`, `value:"reported"`, and the
following `basis`. Any issuer authentication assertion would require
separate evidence and a check. Statement integrity alone covers the
outward bytes and pin.

~~~json
{"statement":{"ref_kind":"local","target_id":"statement.a2.public","expected_contract":{"name":"s6.statement","version":"0.1.0-proposal.1"}}}
~~~

If the profile requires the public map, a manifest omitting that member
holds readiness. A map reference to a nonexistent local record fails
reference validation. The intentionally absent private evidence is
neither condition.

## C. Public correction notice with restricted replacement

| Inventory | Specimen |
|---|---|
| Account and context | `notice.a2` with snapshot `notice.a2.release`, public audience, account, safe scope and frontier, disclosure basis, request, selection and view. The sole outward role is the status of public A2. |
| Statement, relation and claim | The approved statement says the public A2 summary has been superseded. One status record binds the exact public A2 release and its affected outward role. One status claim selects that record. |
| Presentation and release | A notice plan, pinned notice artifact, map, check plan, certificate and release manifest. A separate committed release and a fresh status-qualified pointer observation are needed to call the notice current. |
| Supplied dependencies | The prior public A2 package and its public release, public audience and issuer, and approved outward disclosure basis. The correction from 0.12 to 0.09 exists in the private account. This package has no dependency descriptor or other pin for it. |

This is the entire `s6.status` payload. `affected_keys` selects the
prior release's outward reporting scope through its view. `superseded`
requires no replacement reference. A `replaces` record would require one.

~~~json
{"relation":{"kind":"superseded"},"affected":{"ref_kind":"external","dependency_key":"public-a2","target_id":"release.a2.public","expected_contract":{"name":"s6.release","version":"0.1.0-proposal.1"}},"affected_keys":["attributed-report"],"basis":{"ref_kind":"local","target_id":"statement.superseded","expected_contract":{"name":"s6.statement","version":"0.1.0-proposal.1"}}}
~~~

An external descriptor with the private target's digest would cross the
audience boundary even if no visible sentence mentioned it. The omission
is structural and also applies to the map, certificate and check plan.

## D. Interrupted C release and pointer update

| Inventory | Specimen |
|---|---|
| Frozen release subject | `review.c.prepared` contains the authorized corrected view, roster, 0.09 measurement, R1 miss, scope, frontier, disclosure basis and their exact S4/S5 dependencies. The controlled artifact and map, check plan, certificate and `release.c` fix what is ready for delivery. |
| Original effect snapshot | A separate account root indexes one publication intent naming the frozen release, actual destination, authority, readiness and operation identity. After issue, the original timeout observation references that same intent. |
| Reconciliation snapshot | A later observation names the original intent and matching S3 commit receipt or qualified reconciled equivalent. The timeout observation remains intact. Any observed staging or exposure has its own evidence. |
| Pointer snapshot | One authorized pointer intent selects committed C with expected revision `"7"`. A later read observes revision `"8"` selecting C. The current claim needs that observation and the applicable fresh status basis. Without qualified operation correlation it leaves the writer's effect unresolved. |
| Supplied dependencies | The prepared release and its permitted closure, original intent when referenced across snapshots, actual destination/authority evidence and the matching commit and status evidence. If the read finds D, bind D as observed. No success receipt for selecting C follows. |

The original publication observation has this `outcome`. Its parent
record also carries the exact intent, actual observation boundary and
any established effects.

~~~json
{"state":"unknown","gap":{"state":"gap","reason":"lost_acknowledgement","scope":{"ref_kind":"local","target_id":"scope.delivery.c","expected_contract":{"name":"s6.scope","version":"0.1.0-proposal.1"}}}}
~~~

The reconciled observation changes `outcome` to the `committed` variant
with a matching receipt reference in a new record. The pointer read uses
`state:"observed"`, `revision:"8"`, and the exact `target` and qualified
`status` references. The `correlation` field is absent. An unavailable
read would carry `state:"unavailable"` and a gap, with neither revision
nor target. These distinctions survive serialization even if all cases
show the same outward message about the release being checked.
