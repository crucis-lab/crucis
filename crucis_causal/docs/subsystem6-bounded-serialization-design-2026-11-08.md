# S6 bounded serialization

DLV-08, DLV-09, DLV-10. 8 November 2026. Candidate wire design following
[role cardinalities and typed references](subsystem6-role-cardinality-references-design-2026-11-08.md).
The cases and format version are design specimens. The scope is the eight
[proposed profiles](subsystem6-minimum-account-support-profiles-design-2026-11-08.md)
with controlled Markdown, exact JSON and local S3 storage as the worked
qualification boundary.

## Envelope and primitive forms

The envelope has exactly `format`, `account_id`, `snapshot_id`, `audience`,
`root`, `records` and `dependencies`. `format` is
`{"name":"s6.report_package","version":"0.1.0-proposal.1"}`. `root`
is one whole local `s6.account` reference. Its `account_id` equals the
envelope's. `audience` is an exact reference to an admitted S3 audience
record. A snapshot has one outward audience and `records` is nonempty.
Evidence frontiers belong to the selection or view. A receipt or effect
observation has its own observation boundary. This lets a later snapshot
carry a receipt about an earlier view without moving its evidence cutoff.

Each record has exactly `id`, `kind`, `contract`, `payload`. The
`contract.name` equals `kind`, and core records use the exact S6 proposal
version. `payload` is the closed shape for that kind. New S6 IDs and
collection keys match `[a-z][a-z0-9._-]{0,127}`. Existing external IDs
retain the pinned reader's grammar and the S6 string ceiling. A `Contract`
is exactly `name` and `version`, both nonempty ASCII strings at most 128
bytes. A definition that is not supplied by the pinned implementation
also requires an exact typed reference to its admitted definition. Supply
that binding in a reachable `s6.definition_binding` record. Each contract
pair resolves to at most one exact definition in the admitted context.

Use the strict UTF-8 canonical JSON convention shared with
[S5](subsystem5-cardinality-wire-design-2026-11-06.md). Use sorted object
keys in Unicode scalar order, compact separators, unescaped non-ASCII
scalars and standard JSON escapes for quotes, backslashes and controls.
For controls use the short JSON escapes where provided and lowercase
`\u00xx` otherwise. No BOM, surrounding whitespace, trailing newline,
duplicate keys, unpaired surrogates, `null` or bare JSON numbers in
the S6 envelope. Canonical S6 bytes must re-encode exactly. Preserve
source artifact and upstream package bytes as received. `records` are
sorted by `id` and keyed collections by `key`, each unique. Declared
sets are sorted by canonical element bytes and unique. Sequences retain
their declared order. Human-readable text is never a lookup key or an
evidence disposition by itself.

Exact integers are `{"number_kind":"int","text":"6"}`. Exact rationals
are `{"number_kind":"rational","numerator":"3","denominator":"25"}`.
Decimal strings are canonical with no plus sign, leading zeros or minus
zero. Rationals are reduced with positive denominator and zero `0/1`.
Byte lengths, byte offsets and local pointer revisions use unsigned
canonical decimal strings. An observation boundary is a typed source
position or an explicit UTC timestamp with a named observation basis.
Where an observation uses a timestamp, the form is
`{"boundary_kind":"observed_time","utc":"2026-11-08T19:00:00Z","basis":Ref}`.
Use whole UTC seconds in that form. When a finer boundary matters,
use `{"boundary_kind":"source_position","position":Ref}` to the
actual position or receipt. Time text by itself establishes no event,
trust or ordering assurance.

## References, byte pins and locators

| Form | Exact keys and conditions |
|---|---|
| Local reference | `ref_kind:"local"`, `target_id`, `expected_contract`. Target is in the referring snapshot. Optional `selector` only where allowed. |
| External reference | `ref_kind:"external"`, `dependency_key`, `target_id`, `expected_contract`. Optional role-approved `selector`. |
| External descriptor | `key`, `package_id`, `format`, `pin`. `pin` is a whole-byte pin to the originally supplied package, including its length. Same package ID with different bytes is a conflict. The external reader must also confirm the package identity and format. |
| Member selector | `selector_kind:"member"`, `key`, `expected_member`. `expected_member` is a contract for the role-specific selected object. Exactly one selector can attach to a reference. A scientific member needs a qualified reader for that upstream contract. |
| Whole-byte pin | `algorithm:"sha256"`, `value` (64 lowercase hex characters), `length` (unsigned decimal string). The pinned subject defines the byte domain. Package and release manifest pins hash whole original bytes. |
| Artifact reference | `ref_kind:"artifact"`, `artifact_record` (whole local or external typed record), `content_pin` (whole artifact pin). The artifact record and supplied bytes must agree with this pin. Delivered members use this reference for artifacts. |
| Markdown locator | `locator_kind:"utf8_span"`, `start`, `end_exclusive`. Bounds are zero-based byte offsets in the pinned artifact with `0 <= start < end_exclusive <= length`. Both ends fall on UTF-8 boundaries and the span must resolve to a permitted structured occurrence. |
| Exact JSON locator | `locator_kind:"json_member_path"`, `keys` (nonempty sequence of at most 16 keys). Traverse only objects in the controlled JSON representation. Arrays, wildcards and arbitrary expressions are outside this grammar. |

`Ref` below is a typed local or external record reference. `ArtifactRef`
uses the artifact form. Match target kind and version before interpreting
its selected semantics. Pin and validate the S3 carrier and any embedded
S6 snapshot independently where a carrier is used. Scope and audience
are checked after resolution. A `locator` never authorizes retrieval.
Proof and package dependency graphs are acyclic. Navigation indexes may
locate an owned record without creating a proof edge back from that record.

## Record payload field inventory

These are closed required fields. A field suffixed `?` is conditionally
allowed according to the role and tagged variants below. Collections shown
with `[]` are required arrays unless marked `?`. Keys inside structured
groups are given in the next section. References must meet the approved
target roles and cardinalities, even where the field shape alone would
permit a different target.

| Record kind | Payload fields |
|---|---|
| `s6.account` | `account_id`, `origin`, `entries[]` (keyed local `entry` refs), `navigation[]` (ref set) |
| `s6.definition_binding` | `definition_contract`, `definition` (exact admitted ref) |
| `s6.capture` | `origin`, `boundary`, `scope`, `availability`, `artifacts[]` (artifact ref set), `sources[]` (ref set) |
| `s6.scope` | `scope_contract`, `subjects[]` (ref set), `description` (authorized text) |
| `s6.frontier` | `scope`, `entries[]` (keyed `position` or `gap`), `empty_basis?` (ref, required only for a supported empty scope) |
| `s6.disclosure` | `audience`, `scope`, `policy`, `basis[]` (qualified ref set), `destination?` and `effect?` (required for the named destination effect) |
| `s6.request` | `origin`, `scope`, `purpose`, `audience`, `selection_policy`, `cutoff_requirement`, `roster`, `requested_profiles[]` (contract set), `release_profile?`, `predecessor?`, `series?` |
| `s6.selection` | `request`, `frontier`, `examined[]` (ref set), `result` |
| `s6.view` | `request`, `audience`, `scope`, `selection_policy`, `frontier`, `disclosure`, `roles[]` (keyed dispositions) |
| `s6.claim` | `subject`, `scope`, `claim_kind`, `value`, `basis`, `qualifiers[]` (ref set), `source_frontier?` (required when different from view) |
| `s6.statement` | `issuer`, `scope`, `frontier`, `disclosure`, `text`, `assurance` |
| `s6.presentation_fact` | `scope`, `fact_contract`, `code`, `basis` (exact source or selected view role) |
| `s6.render_plan` | `view`, `scope`, `representation`, `renderer`, `occurrences[]` (keyed), `omissions[]` (keyed) |
| `s6.artifact` | `plan`, `media_type`, `pin` |
| `s6.presentation_map` | `plan`, `artifact`, `realizations[]` (keyed by occurrence) |
| `s6.check_plan` | `view`, `checks[]` (nonempty keyed) |
| `s6.certificate` | `view`, `audience`, `check_plan`, `bindings[]` (keyed artifact and optional map) |
| `s6.verification` | `certificate`, `check_key`, `subject`, `verifier`, `method`, `boundary`, `access_scope`, `inputs[]` (keyed dependency refs), `outcome` |
| `s6.profile_assessment` | `profile`, `target`, `audience`, `boundary`, `requirements[]` (keyed assessment outcomes) |
| `s6.release` | `view`, `audience`, `profile`, `members[]` (nonempty keyed) |
| `s6.publication_intent` | `release` (exact pinned external reference to the frozen manifest), `destination`, `operation_id`, `authority`, `readiness[]` (ref set) |
| `s6.publication_observation` | `intent`, `boundary`, `outcome`, `observed_effects[]` (ref set) |
| `s6.status` | `relation` (closed variant), `affected` (exact subject), `affected_keys[]` (nonempty set), `basis` |
| `s6.pointer_intent` | `destination`, `pointer`, `expected_revision`, `target`, `commit`, `operation_id`, `authority`, `selection_policy` |
| `s6.pointer_observation` | `destination`, `pointer`, `boundary`, `outcome` |

`origin`, `issuer` and `verifier` resolve to a named attributable actor
under their admitted contracts. Identity of an attributed actor does not
authenticate a statement. `subject`, `scope`, `audience`, `position`,
`destination`, `authority` and `commit` are typed references in their
respective roles. `purpose` and `text` are bounded text. Policies,
representations, renderer, verifier method, profile, scope contract,
counting policy and transform are `Contract` values. An installed
definition or the applicable pinned dependency supplies their meaning.
`pointer` is exactly `namespace` and `name` under the admitted destination
contract. `operation_id` identifies the original effect at that owner.
`definition_contract` and `fact_contract` are `Contract` values. A
presentation fact uses an approved `code`, such as a permitted gap label,
and cannot stand in for a scientific measurement, verdict or attribution.

### Closed groups and missingness

The notation `tag=value` means a string field, with the other fields
listed for that alternative. Do not use a generic free-form payload for
method parameters or unknown variants. Any method-specific group is
selected by the exact method contract and has its own closed grammar.

| Group | Closed shapes |
|---|---|
| Evidence role and gap | `{state:"resolved", ref}` or `{state:"gap", reason, scope, basis?}`. `reason` is a bounded code from the role's policy. `basis` is a qualified ref when it can be established and disclosed. A conflict uses `{state:"disputed", scope, alternatives}` with two or more competing refs. |
| Cutoff and roster | `cutoff_requirement` is `{kind:"at_frontier", frontier}` or `{kind:"select_under_policy"}` with the request's policy. `roster` is `{extent:"closed", keys, basis}` or `{extent:"limited", known_keys, gap}`. Keys are sets. A closed empty set requires a basis. Frontier entries are `{key, position}` or `{key, gap}`. |
| Selection and view role | Selection `result` is `{state:"selected", view}` or `{state:"held", gap}`. Each role is `{key, state:"claims", claims}` with a nonempty ref set, `{key, state:"gap", gap}`, or `{key, state:"excluded", basis, reason}`. |
| Claim and value | `claim_kind` selects `measurement`, `verdict`, `registration`, `attributed`, `coverage` or `status`. Measurement `value` is `{kind:"point", number, quantity, unit}` or `{kind:"interval", lower, upper, quantity, unit, interpretation}`. Quantity, unit and interval interpretation are versioned contracts. The basis is `{result, qualification}` with a selected result ref and qualified support refs. Verdict has `value` `met`, `missed` or `inconclusive` and `basis` `{assessment, decision}`. Registration has `value` `unresolved`, `confirmatory` or `exploratory` with `basis` `{assessment, support}` where `support` is the evidence-role form. Attributed uses `value` `reported` and `basis` `{statement}`. Coverage uses `{kind:"count", number}` with `basis` `{roster, counting_policy, counted_keys}` where `roster` selects the exact scoped request roster. Status uses `value` from its exact related status record and `basis` `{status}`. |
| Statement and capture | Statement `assurance` is `{kind:"attributed", limits}` or `{kind:"attested", evidence, limits}`, with unique versioned limit codes and exact authorized evidence in the second form. Capture `availability` is `{state:"captured"}` with artifact pins or `{state:"unavailable", gap}`. |
| Render plan and map | Occurrence `{key, bindings, context}`. Binding `{key, target, transform}` selects a material claim or approved presentation fact. `context` is the set of occurrence keys needed to interpret it. Allowed omission `{key, basis, reason}` names a permitted omitted slot. Realization `{key, locator}` resolves a planned occurrence against one pinned artifact and inherits its exact bindings. Coverage is checked against the plan and independently against the view. |
| Check and binding | Check `{key, subject, method, criterion, required, dependencies, prerequisites}`. `subject` is `{kind:"record", ref}`, `{kind:"artifact", ref}` with an artifact ref, or `{kind:"comparison", operands}` with named typed subject refs admitted by the method. `required` is a boolean. Each dependency is `{key, evidence}` using the evidence-role form. Prerequisites are check-key sets. Criterion is `{contract, parameters}` with method-qualified closed parameters. Certificate binding `{key, artifact, map?}` requires `map` for fidelity. |
| Verification | `outcome` is `{state:"passed", observations}` or `{state:"failed", observations}`, with keyed `{key, ref}` observations qualified by the criterion, including the actual occurrence for a replay. Or `{state:"unavailable", gap}`, `{state:"unperformed", reason}`, `{state:"unfinished", execution}`, with an exact execution ref in the last form. A public account can omit a protected check under a separate public profile. If disclosure permits acknowledging a limit, use `{state:"withheld", reason}` in the outward assessment, with no assertion about a private outcome. Profile requirement entries are `{key, outcome, basis?}` and use those outcomes, with an exact basis for an established requirement. |
| Release member and commit | Member `{key, role, subject}` with `subject` a whole `ArtifactRef` or `{kind:"record_bytes", ref, pin}`. In `record_bytes`, `pin` covers the exact separately delivered canonical record bytes. The record reference fixes the interpreted identity. Publication observation `outcome` is `{state:"committed", receipt}`, `{state:"not_committed", evidence}` or `{state:"unknown", gap}`. Receipt and evidence are exact refs. A negative observation is bounded to its source and time. |
| Status relation | `relation` is `{kind:"replaces", replacement, change}`, `{kind:"superseded"}`, `{kind:"withdrawn"}` or `{kind:"disputed", alternatives}`. Replacement `change` is `scientific_correction`, `registration_update` or `presentation_fix` and `replacement` is an exact ref with the corresponding semantics. The dispute form has at least two comparable refs. `superseded` can use an authorized outward statement as `basis` and has no replacement field. |
| Pointer observation | `outcome` is `{state:"observed", revision, target?, status?, correlation?}` or `{state:"unavailable", gap}`. Revision is the owner's unsigned decimal string in the local profile. Target is an exact release ref, omitted only when the pointer is observed empty. A current assertion needs an applicable fresh `status` ref. A writer-effect assertion needs an exact `correlation` ref. Unavailability carries no revision or target. |

Optional fields are absent when the active variant does not admit them.
An unknown required value uses an allowed gap variant. An unsupplied
external dependency with a valid descriptor can remain unresolved;
authorization, byte and semantic checks are still outstanding. A concrete
local link to a nonexistent record, wrong type or version, wrong digest,
or invalid selector is a reference error. Replacing these errors with
null, a gap, an equal value or a lookup at the current pointer changes
the contract. A public notice has no private replacement reference even
in its dependencies, metadata, diagnostics, or safe-looking digest.

## Version and resource rules

Match the whole format pair and every interpreted record and method
contract. Unknown fields, tags and versions cannot silently participate in
qualification, rendering, replay or release. A safe bounded import may
preserve opaque bytes with capture provenance. A qualified conversion
creates a new snapshot with an explicit conversion basis and original
byte pin. It carries forward only supported meanings. S4/S5 and native
source readers retain their own wire versions and pins. Versions of the
report codec, renderer, assurance method and storage profile advance
independently. A version upgrade never upgrades an old receipt's scope.

| Resource | Candidate maximum |
|---|---:|
| S6 snapshot bytes and structural depth | 524,288 bytes and 48 levels |
| Records and entries per collection | 4,096 and 8,192 |
| UTF-8 string bytes and decimal component digits | 32,768 bytes and 256 digits |
| Reference nodes and resolution/check-graph visits | 32,768 and 131,072 |
| External packages, dependency depth and aggregate package bytes | 64, 16 levels, and 33,554,432 bytes |
| Artifact bytes per member and aggregate checked artifact bytes | 8,388,608 and 33,554,432 bytes |
| Selected JSON path components and total occurrence checks | 16 and 32,768 |

Apply stricter authorized caller, carrier or upstream reader limits.
Check byte and lexical depth budgets before unrestricted materialization,
and check decimal text before arithmetic. Charge repeated traversals,
lookups and occurrence checks. Charge artifact bytes before decoding or
render comparison. Methods that allocate more memory or do more work
need separate bounded contracts. No archive expansion, arbitrary remote
fetch, dynamic code execution, or native replay follows from decoding.
Validate syntax, shape and canonical form, then references and integrity,
then scope, coverage and authority, then any claimed assurance. An unmet
limit can be recorded as a scoped blocker when safe to report.

## Worked packages

These are logical inventories with exact discriminating payload forms.
The [worked specimens](subsystem6-wire-specimens-2026-11-08.md) identify
the roots, dependency closure and effect records for all four cases.
External scientific and authority sources are named hypothetical inputs.

1. **Private A2.** The exact value is `3/25`. Its measurement role selects
   one S4 contrast. R1's `met` claim has its own S5 decision basis.
   Markdown and JSON need separate artifact and map bindings. The
   registration claim can be unresolved while its source assessment is
   exact. A replay of R1 on the supplied value leaves measurement replay
   unperformed.
2. **Public A2.** The attributed claim resolves to an approved outward
   statement. Its certificate can check public presentation and integrity.
   The public profile omits the private replay dependency. Removing its
   required public map, on the other hand, holds release readiness.
3. **Public correction.** `relation.kind` is `superseded`, with the public
   A2 manifest as `affected` and an authorized outward statement as
   `basis`. This record carries no replacement field. A private `replaces`
   relation would need one exact replacement. Those variants have
   different authority and interpretation.
4. **Interrupted C.** An `unknown` publication observation and a later
   `committed` observation both refer to the original frozen intent.
   The pointer intent can use revision `"7"` once commit is established.
   Seeing C at revision `"8"` can support a status-qualified current
   observation without a correlation field. It leaves the writer's
   effect unresolved. Keep post-commit evidence outside the committed
   manifest so the package never has to hash its own receipt.

## Where we’re going

Define the operation contracts and recovery guarantees on these shapes.
Specify who supplies each dependency and authority, which operations are
pure, how retries reconcile existing effects, and how the legacy report
and certificate map into the scoped account. Review the closed method
parameter grammars and profile compatibility before final design review
and implementation bundle planning.
