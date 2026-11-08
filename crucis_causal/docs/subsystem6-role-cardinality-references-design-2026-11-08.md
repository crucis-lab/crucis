# S6 role cardinalities and typed references

DLV-08, DLV-09, DLV-10. 8 November 2026. Design proposal following the
[minimum account and support profiles](subsystem6-minimum-account-support-profiles-design-2026-11-08.md).
The role names and cardinalities are conceptual. The four examples are
specimens for the serialization review.

## Reference forms

Count cardinalities per owning record, within a named role. `1` means
exactly one, `0..1` means at most one, `1+` means nonempty, and `0+`
allows an empty collection. A condition can make an optional role
required. Repeating roles use unique keys. Use explicit order where
the role has an ordering meaning. Several records may refer to the
same exact upstream object. Counts of records, presentation occurrences
and scientific units remain distinct.

| Form | What it resolves |
|---|---|
| Local record | One target identity and exact expected contract in the referring frozen package. An identically named target elsewhere cannot satisfy it. |
| External record | One declared dependency plus target identity and exact expected contract. The dependency pins package identity, format and the original bytes. Resolve against the authorized supplied package with that pin. |
| Selected member | One record reference and one role-approved keyed selector, with the expected member semantics. For example, select the paired-contrast role of one S4 result. Whole-record use needs no selector. |
| Artifact content | One exact artifact identity and byte pin, with extent where the role admits it. Delivery inventory uses whole artifacts. A presentation occurrence can select a typed location inside those already pinned bytes. |
| Contract or policy | One exact versioned definition, with an exact content binding when supplied externally. A type or profile label has no instance identity or evidence authority. |

Validate the target kind and version against the role, then validate the
resolved meaning, scope, audience and dependency boundary. Compare resolved
identities and selected members when two references must agree. A digest
match alone cannot qualify an S4 measurement or authorize a public view.
The resolver consumes a bounded, caller-supplied closure. A path, URL,
display title or current pointer is a locator or selection mechanism.
It cannot stand in for the exact target or grant access to it.

Reuse the [S5 pinned reference model](subsystem5-cardinality-wire-design-2026-11-06.md)
and the [S3 finite resolver boundary](../execution/codec.py). Keep authored
cutoffs and original pins when reusing upstream objects. Role-specific
selectors are bounded. Arbitrary recursive lookups or loosely typed
JSON paths into scientific evidence are outside the proposed profiles.

## Request, selection and claim roles

| Record | Required roles | Conditional or repeating roles |
|---|---|---|
| Account root | `1` attributed account owner or observer, `1` audience context, `1+` keyed local entry references. An entry can root a capture, request with its account, or a later scoped verification or lifecycle observation. | `0+` navigation links to prior accounts or an editorial series. Each package exposes only its permitted entries. |
| Preserved capture | `1` attributed origin, `1` capture boundary, `1` scoped extent and availability disposition. | `0+` captured artifact or source references. A claim of captured bytes requires `1+` exact content pins. A missing capture carries its scoped reason or observation. |
| Request | `1` origin, subject, purpose, intended audience, selection policy, cutoff requirement and expected-role boundary. | `0+` requested profile keys. A release request names its release profile. `0..1` exact predecessor request when expressly revised. `0..1` series reference. |
| Selection assessment | `1` exact request and selection disposition. `1` examined-basis account and `1` frontier account, which can explicitly identify known gaps. | `0..1` selected view reference. A completed selection that produces a view requires `1`. A preflight hold can have zero views and states the blocked scope and reason. Later selections are separate assessments. |
| Frontier account | `1` declared coverage boundary and `1+` keyed source-scope entries when sources are required. Each entry names `1` exact authored source position or `1` allowed scoped gap. | An explicitly source-free scope may have zero entries with a basis. A claim requiring evidence from a particular source needs its actual applicable position. |
| Selected view | `1` request, `1` audience and permitted scope, `1` selection policy or exact derivation of its effective policy, `1` actual frontier account and `1` disclosure basis. | `0+` keyed role dispositions. A closed roster has exactly one disposition per expected role. An explicitly empty roster needs an established empty scope. An unresolved roster limits the coverage claim. |
| Role disposition | `1` role key in the view and `1` disposition. | A selected claim role has `1+` claim references. A gap or permitted exclusion has one scoped reason or approved outward account of the limit, with the actual basis where available and disclosable. A protected role can be absent from the public roster. |
| Claim | `1` exact identity within its view, `1` claim kind, subject and scoped value or disposition, and `1` typed basis. The claim uses its view's context and retains exact source cutoff and qualifiers where different. | A direct measurement names `1` selected result role plus required qualification evidence. A verdict names `1` selected S5 assessment and `1` decisive trace or decision member. An attributed claim names `1` exact authorized statement and issuer. A coverage derivation names `1` roster, `1` counting policy and `0+` counted keys. A gap claim binds its scoped gap account. Other required support references follow the claim kind. |

The view carries the basis and scoped selection needed to read it. The
selection assessment can index the view without a reverse proof dependency
from that view to the assessment. A claim's owning view scopes its key.
Ownership is established by the view's claim index or package context,
with no reverse proof edge from the claim to its owning bytes. A view can
share one exact claim across several dispositions only when their scope
and meaning agree. An unresolved registration claim can trace to its
status and basis without a completed registration determination.

## Presentation, certificate and verification roles

| Record | Required roles | Conditional or repeating roles |
|---|---|---|
| Render plan | `1` view, projection scope, representation profile and renderer or template contract. | `0+` keyed occurrences and allowed omission declarations. A material occurrence binds `1+` typed claim or approved presentation-fact roles. Each role has an exact target and its allowed transform and required context. The planned coverage must agree with the view. |
| Artifact | `1` render plan, `1` representation identity and `1` pin for the realized bytes. | Separate artifacts for separately delivered formats or excerpts. An imported unqualified artifact can remain a preservation capture. |
| Presentation map | `1` plan and `1` exact artifact. | `0+` keyed realization entries. Each entry has `1` planned occurrence, `1` typed locator in the artifact and its role bindings. Repeating the same claim at different locations requires separate planned occurrences. An omitted occurrence uses the plan's explicit allowed omission, with no fabricated locator. |
| Certificate | `1` view, `1` audience scope, `1` exact check plan. | `0+` keyed artifact/map bindings for a claim-only certificate or `1+` when certifying rendered output. Each included rendered binding names `1` artifact and, where fidelity is claimed, `1` map for that artifact. A narrower integrity check may bind only the artifact. |
| Check plan and check entry | The plan has `1+` keyed check entries. Each entry has `1` typed subject, `1` method and version, `1` criterion and its required or optional disposition for the profile. A comparison subject can itself be a typed group with named operands. | `0+` keyed dependency roles and prerequisite check keys. Each established required input is an exact reference. A blocked input uses a declared scoped gap where allowed and cannot support a pass. Replay requires `1` frozen original basis and the declared comparison roles and settings. |
| Verification receipt | `1` exact certificate and check entry, `1` evaluated subject, `1` verifier and method context, `1` observation boundary and outcome. | `0+` actual dependency, result and diagnostic references as the outcome allows. A replay pass or failure requires `1` actual qualified replay occurrence and the observations required by its criterion. A blocked or unfinished attempt records the applicable reason or execution evidence. Authentication binds the exact assertion and actual trust evidence. |
| Profile assessment | `1` versioned profile, `1` exact target, `1` audience and cutoff or observation context, and `1` disposition. | One assessment entry for each named requirement of the profile. Each established requirement names its qualified basis. An unavailable or unfinished requirement names its permitted reason. Later assessments retain the prior result at its own scope. |

A certificate points to a plan that declares the checks. Its entries
must not need the finished certificate as a proof dependency. An issuer
assertion or verification receipt about finished certificate bytes can
reference them from a detached object. A check that needs the exact
finished release or its commit must likewise use a plan outside that
release's pinned inventory. A map points to its artifact and
plan. The artifact has no required proof backlink to that map. Selectors
address material occurrences and never enlarge the audience allowed to
read those bytes. An observed result can cite a narrower subset of inputs
only when the pinned check criterion allows it.

## Delivery, history and current status roles

| Record | Required roles | Conditional or repeating roles |
|---|---|---|
| Release manifest | `1` selected view, audience and release profile, and `1+` exact keyed delivered members for that profile. Every member has one delivery role and exact content pin. | Certificates, maps, allowed assurance records and other members according to profile. A missing required member holds readiness. A commit receipt about this manifest lives outside the manifest it pins. |
| Disclosure and effect basis | `1` audience and scoped permission, and `1` policy or authority basis for the named effect. | Delivery or pointer effects bind `1` actual destination and the relevant exact subject or operation scope. Runtime capabilities remain outside the released records. Disclosed authority evidence must itself satisfy audience closure. |
| Publication intent | `1` exact frozen release, `1` actual destination, `1` operation identity and `1` authority and readiness basis. | Each destination uses a separate intent. A retry or lookup binds the original exact operation and subject where the recovery contract permits it. |
| Publication observation | `1` original intent, `1` observation scope or boundary, and `1` outcome. | A verified commit binds `1` matching commit receipt or qualified reconciled equivalent for the exact destination and release. Unknown carries a reason and known effects. Observed exposure can have separate evidence when commit is unknown. `0+` later observations can coexist. |
| Correction or status | `1` relation or status kind, `1` exact affected public or private subject, `1+` affected claim or scope keys, and `1` qualified basis. | A direct replacement names `1` replacement view, claim, or release as required by the selected relation. A notice about supersession can have zero disclosed replacement references and use `1` authorized outward statement as basis. An open dispute binds `2+` comparable competing subjects within the permitted scope. |
| Pointer update intent | `1` destination and namespace/name, `1` expected revision or qualified equivalent, `1` eligible exact target and its matching commit evidence, `1` operation identity and authority basis. | A status-only target is eligible only under a profile that admits it. Selection policy identifies the required status checks. |
| Pointer or status observation | `1` observed source and boundary, `1` disposition. An established pointer read binds `1` revision and at most `1` selected target for that pointer. | An established current assertion needs `1` eligible pinned target and the required fresh status evidence for it. A claim that this operation advanced the pointer needs `1` exact operation binding and qualified correlation evidence. An unavailable read has no invented revision or target. |

The dependency order runs from upstream sources through view, plan,
artifact, map and certificate to release, then through destination
observations and later verification where applicable. Status notices can
bind a prior exact release without requiring that release to link back.
Navigation, account indexing and mutable status lookup use separate
relationships. They do not add proof cycles or change the earlier bytes.

## Absence and resolution

- A condition that does not apply can leave the role absent. For example,
  a dated archive needs no pointer intent.
- A required role whose evidence is not established can be represented
  as an explicit gap in an account that permits holds. It cannot satisfy
  a profile that requires the resolved evidence. A concrete local link
  to a nonexistent member is invalid. An unsupplied but properly pinned
  external dependency may be retained as unresolved; full verification
  waits for its authorized bytes.
- Disclose a restricted role or limitation only where authorized. A
  public status-only record can omit the replacement by design. A private
  target ID or pin is unnecessary even as a placeholder. A public reader
  should not infer a missing required replacement from the outward shape.
- Wrong type, version, pin, selector or scope fails the corresponding
  reference check. Do not substitute the latest available result, another
  audience's view, an equal number, or a similarly named file.

## Apply the roles to the four packages

| Case | Exact links that do the work | Deliberate gap or rejected substitution |
|---|---|---|
| Private A2 | One request and view. The **0.12** claim selects one exact S4 contrast role. The R1 meet selects one S5 assessment and its decision trace. Unresolved registration gets its own claim basis. Two artifacts and two maps can share a view and use separate fidelity checks. | Decision replay on the supplied value cannot fill the measurement replay occurrence role. One artifact's map cannot support the other artifact. |
| Dated public A2 | One outward view selects one approved issuer statement for the attributed claim. The release pins its summary, map and certificate as the profile requires. | A private S5 assessment is not a required public dependency. Public authentication needs separate issuer evidence if claimed. An absent required map holds that release. |
| Public correction | One outward status relationship binds the exact public A2 release, affected scope and authorized supersession statement. The notice has its own view and release. An optional observed pointer can select it as status. | No public replacement reference is required. A private C pin would expose a protected subject. Selecting the notice cannot supply C's **0.09** or its R1 miss. |
| Interrupted C | One frozen release and original intent per destination. A timeout observation can coexist with a later matching commit observation. A pointer attempt references the committed C and expected revision 7. An observed revision 8 at C can support current selection with matching status evidence. | A read that finds C cannot fill the operation-correlation role. A read that finds D cannot be used as C's selection receipt. Rebuilding different bytes under C's release identity would fail the exact match. |

## Where we’re going

Turn these roles into bounded serialized forms. Specify the envelope,
record tags, exact reference and selector grammars, keyed ordering,
missingness forms, version compatibility and decoding limits. Encode
the four packages as worked specimens and check that their allowed
gaps remain distinguishable from invalid references or widened claims.
