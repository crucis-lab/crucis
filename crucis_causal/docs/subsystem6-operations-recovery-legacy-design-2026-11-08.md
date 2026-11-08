# S6 operations, recovery and legacy mapping

DLV-08, DLV-09, DLV-10. 8 November 2026. Candidate service contracts
following [bounded serialization](subsystem6-bounded-serialization-design-2026-11-08.md)
and the [four wire specimens](subsystem6-wire-specimens-2026-11-08.md).
The signatures specify ownership and evidence boundaries for design review.

## Supplied context and authority

| Boundary | Supplies |
|---|---|
| Report requester and selection owner | Exact request, subject, expected roles, profile, selection and cutoff rules. The selection owner supplies the authority and qualified basis to characterize a correction or adjudicate a dispute. |
| Upstream custodians and qualified readers | Authorized S1 identity and native meaning, S2 frame and experimental conditions, S3 execution and closure, S4 measurement and replay, S5 decision and registration status. Preserve each source's authored cutoff and reference context. |
| Disclosure owner | Audience, allowed statements, public scope, dependency closure, and explicit authorization for each outward effect. An approved issuer supplies the exact attributed statement or assurance. |
| Renderer and method owners | Installed, pinned representation and method contracts, implementation identities, closed parameter rules, and qualification for the requested scope. Untrusted inputs never select an executable by import name or command text. |
| Verifier and execution coordinator | Actual access and method context, qualified observations, and the observation boundary. An active replay uses separately admitted S3 work and the qualified S4 or S5 evaluator. |
| Journal and destination owners | Transaction and revision observations, commit and lookup evidence, write or read capabilities, and any operation correlation and freshness guarantees. S6 interprets these observations under its policy. |

`ReadContext` holds only authorized supplied bytes and pinned readers.
`PureContext` adds registries, limits and caller-supplied identities or
boundaries. It confers no filesystem, clock, network or execution effect.
Live contexts carry operation-specific S3 authority, owner bindings and
runtime capabilities. No context or capability token is published as a
report record. Recorded policy and authority evidence describe the scope
of a grant. They cannot mint or renew it.

## Pure operations

Each operation returns a typed value, hold or issues at its own scope.
An invalid reference, an unsupported profile and unavailable evidence
remain distinguishable. Preparations return exact subjects and plans.
They do not claim an effect or an observed pass.

| Candidate signature | Boundary and result |
|---|---|
| `inspect(raw, limits) -> Snapshot or WireIssues` | Check bounded canonical bytes, exact version and local shapes. Preserve the original pin. No dependency reads. |
| `resolve(snapshot, supplied_views, read_context) -> ResolvedAccount or ResolutionIssues` | Resolve typed references under caller-supplied pins and access. Account for absent, denied or conflicting evidence. No ambient fetch. |
| `select(request, supplied_frontiers, read_context, selection_registry) -> SelectionDraft or Hold` | Apply the exact policy to the examined evidence. Return selected claims, typed gaps and actual cutoff, or a hold without a view. Current selection policy uses explicit status observations. |
| `project(selection, audience, disclosure_basis, read_context) -> OutwardView or Hold` | Form and validate the permitted roster, claims and closure. A protected basis can become an authorized attributed statement. The result is a separately pinned view with no private references. |
| `plan_render(view, format, renderer_registry, limits) -> RenderPlan or Hold` | Bind representation, implementation, material occurrences, transforms, context and permitted omissions. Verify coverage against the view. |
| `render(plan, renderer, pure_context) -> RenderedArtifact or RenderIssues` | Render the supplied plan to bounded bytes and a typed occurrence map. Return pins and actual realized content. Writing or delivering files is separate. |
| `prepare_certificate(view, render_bindings, requested_checks, method_registry, limits) -> CertificateDraft or Hold` | Bind check subjects, methods, criteria, dependencies and permitted limits. Check the finite prerequisite graph. Do not infer outcomes from a declaration. |
| `verify_supplied(certificate, check_key, observations, verifier_identity, boundary, read_context, method_registry) -> VerificationDraft or CheckIssues` | Compare only qualified supplied subjects and observations, including previously recorded replay when applicable. Verify actual input identities and scope before comparing. A returned result can be recorded separately. An unsupported check or missing observation cannot pass. |
| `prepare_replay(certificate, check_key, read_context, method_registry) -> ReplayPlan or Hold` | Freeze the original basis, comparison roles, evaluator and procedure, required work observations, limits and authority requirements. This grants no execution. |
| `prepare_record(draft, journal_head, transaction_id, pure_context) -> RecordIntent or Hold` | Pin exact delta, account, expected revision and transaction binding. Preparation uses the supplied head. |
| `prepare_release(view, members, profile, destination, disclosure_basis, readiness, pure_context) -> ReleaseDraft or Hold` | Validate required inventory, exact bytes, requested checks and inner and outer audience closure. Freeze one destination-bound intent with its release and carrier pins. Readiness checks concern the prepared subject. Commit evidence comes later. |
| `prepare_pointer(pointer, expected_revision, committed_target, selection_policy, status_basis, authority_basis, pure_context) -> PointerIntent or Hold` | Validate a matching commit, eligible target, exact expected revision and operation scope. A status-only target requires a policy that admits it. |
| `assess_current(pointer_observation, status_observations, selection_policy, read_context) -> CurrentAssessment or Hold` | Require evidence about the same target and the policy's observation boundary. Keep a fresh selected target distinct from an earlier successful mutation. Check correlation only for a writer-effect assertion. |
| `capture_legacy(supplied_bytes, attribution, mapping_contract, limits) -> CaptureDraft or CaptureIssues` | Preserve original content and map only qualified reported meaning. Importing a certificate or command string does not execute anything. |

The prepared binding pins resolved dependency identities, effective
limits, actor and audience scope and applicable implementation contracts.
Caller-provided IDs and observation boundaries keep preparation
repeatable without hidden clock or identity effects. Selecting a later
frontier or changing a material profile makes a new preparation. A
re-render under a new renderer can share the exact view, with separate
artifact and fidelity identities.

## Effect ports and recovery

| Candidate signature | Authorized effect and evidence |
|---|---|
| `record(intent, journal_write_context) -> RecordDisposition` | Append the exact prepared delta through S3. Return a matching receipt or a typed conflict, denial or unknown effect. No re-evaluation or re-render. |
| `lookup_record(intent, journal_read_context) -> RecordObservation` | Use the original transaction, account and binding. Read established evidence of commit, noncommit at that boundary, conflict or unresolved state. |
| `execute_replay(plan, invocation_id, execution_context) -> ReplayObservation` | Admit and record the actual occurrence through S3, with the applicable S4 or S5 coordinator. Return observed work and its basis. S6 checks it separately against the original. |
| `publish(intent, storage_context) -> PublicationObservation` | Revalidate the exact draft, closure, owner and authority at issue. Use S3 publication for the pinned carrier. Return a disposition and actual known effects. |
| `lookup_publication(intent, lookup_context) -> PublicationObservation` | Reconcile original operation, destination, package ID and pin through the qualified owner. Verify a returned commit and target binding. No write or rerender. |
| `advance_pointer(intent, storage_context) -> PointerEffectObservation` | Issue one authorized revision-checked update of a committed target. Use S3 `cas_pointer`. Record returned previous and new revision with the target and operation evidence. |
| `observe_pointer(pointer, destination, observation_context) -> PointerObservation` | Read an owner-supplied revision, exact selected target and observation boundary, or a typed unavailable result. This proposed read capability is required for independent current observation and read-based recovery. |
| `observe_status(target, status_source, observation_context) -> StatusObservation` | Read a qualified, authorized status source for that exact target and boundary. A permitted notice can itself be a separately published release. A failed read leaves current status unestablished. |

Reuse [S3 journal and storage ports](../execution/api.py),
[the local S3 publication owner](../execution/publication.py) and the
[S5 carrier pattern](../finding/publication.py). Bind both the S6
release manifest and S3 carrier identity and digest. A matching carrier
commit supports the named S6 release only after the qualified inner
binding and its required inventory are established.
The prepared release and carrier can be frozen before the publisher
records its intent. The intent and post-commit observations stay outside
the exact carrier bytes they reference.

**Pointer read gap.** The existing S3 port exposes revision-checked
`cas_pointer` and a mutation receipt. It has no public pointer-read or
pointer-operation lookup method. Its local test oracle reads the backing
database to assert fixture state. That oracle does not supply an
authorized runtime observation. Acknowledged mutation can establish
selection at its own boundary. Independent observation and lost-reply
reconciliation need the destination's admitted read capability. Either
qualify that capability explicitly or hold the corresponding current
assurance. The proposed read does not automatically attribute the effect
to the original writer. A status source also needs its own freshness
and authority contract. S6 should consume those owner observations
through a port rather than inspect storage internals.

`assess_current` uses a qualified coherent owner snapshot or a policy
whose observations establish the selection and status together at the
claimed boundary. Two individually fresh reads can still disagree about
the target during a concurrent update. In that case pin the dated subject
for verification and withhold the broader current assertion.

| Event | Recovery rule |
|---|---|
| Record or release reply lost | Reconcile the exact original binding. A matching receipt establishes that effect. A key with a changed subject or bytes is a conflict. An unavailable lookup leaves the effect unknown. Preserve the original attempt and any known exposure. |
| Owner lookup returns no commit | Treat the result at its actual boundary. Retry only with live authority and a supported same-effect or no-late-write guarantee. A lookup that does not fence an in-flight original does not establish that a new write is safe. S3 forwarding permits cannot be reconstructed from receipts. |
| Replay entry was recorded but result was lost | Reconcile the original occurrence before considering another execution. A new authorized replay has its own invocation and actual result. It remains a replay of the frozen computation rather than a new native scientific trial. |
| C committed, pointer reply lost | Keep the commit separate. Read the actual pointer if the owner supports it. At revision 8, C supports the observed selection with the required status evidence. Operation causation needs correlation. D at revision 8 is a conflict with the intended selection. A further update requires a freshly authorized intent and precondition. |
| Release or scope changes | A changed view, profile, destination or bytes gets its applicable new binding. A changed scientific result requires the qualified upstream correction. Recovery of the old operation can never install the replacement. |

### Wire refinements exposed by the operations

The publication observation also needs `{state:"disputed", evidence}`
with exact conflict evidence, and `{state:"denied", decision}` for
established pre-issue denial. The observation retains its boundary.
A rejected reply after
crossing the issue boundary can still leave the outcome `unknown`.
Keep the earlier observation when either state is later reconciled.

Distinguish a proposed `s6.pointer_effect` record from a pointer read.
Its fields are `intent`, `boundary` and `outcome`. The closed outcomes
are `{state:"applied", receipt}`, `{state:"conflict", evidence}`,
`{state:"denied", decision}` for established pre-issue denial, and
`{state:"unknown", gap}`. References pin actual owner evidence. A
later `s6.pointer_observation` can establish what is selected. It
fills the effect's correlation role only when its qualified evidence
identifies the original operation. An observed D establishes that C
is not selected at that boundary. It does not alone prove that C was
never selected or that the original C write lost its revision race.

## Initial method parameter grammars

These are closed `criterion.parameters` candidates under their named
S6 method contracts at `0.1.0-proposal.1`. Parameters name comparison
conventions. Exact subjects and named dependencies belong to the check
entry, and actual evidence belongs to the receipt. A method rejects
undeclared keys, parameters inappropriate to its check, and a different
qualified implementation or scope.

| Method | Exact parameter group and criterion |
|---|---|
| `s6.check.integrity` | `{extent:"whole"}`. Compare exact SHA-256 and length for the named artifact, or every required member and the manifest pin for a release. Pin the expected subject outside the bytes it describes. |
| `s6.check.fidelity` | `{representation, strategy}`. `representation` is the exact admitted controlled Markdown or exact JSON contract. `strategy` is `canonical_rebuild` or `qualified_structure`. Strategy must be qualified for that representation. Compare coverage, material bindings, realized values and qualifiers using the named plan, map and artifact. |
| `s6.check.lineage` | `{scope:"selected_claim"}`. Resolve the selected claim, exact upstream members and required qualification. Check audience, source frontier, roles and scoped meaning. A verdict's trace and decisive basis are required when the method checks a verdict. |
| `s6.check.attributed_statement` | `{mode:"authorized_attribution"}`. Check the exact outward statement, approved issuer, scope, authority and limits. This method carries no claim of issuer authentication or public scientific replay. A future authentication method needs an explicit trust policy and separate qualification. |
| `s6.check.decision_replay` | `{comparison:"exact_trace", roles}`. `roles` is a nonempty set of approved S5 result-role keys and must include the outcome. `exact_trace` also requires the declared decisive clause and operand roles. Compare separately observed S5 work against the same frozen rule, scope and basis. An already recorded value is an input, and measurement replay is separate. |
| `s6.check.measurement_replay` | `{comparison:"s4_exact", boundary, output, diagnostics, compare_undefined}`. `boundary` is `selected_roles`, `mask_derivation` or `score_only`. `output` is one role key, `diagnostics` is a unique ordered list of additional role keys, and `compare_undefined` is boolean. Match the [S4 exact comparator](../measurement/reproduction.py) and its pinned plan and inputs. |

For `canonical_rebuild`, a qualified deterministic renderer must reproduce
the pinned bytes under the declared environment. For `qualified_structure`,
the supported parser or checker compares the material representation and
its context. A status or profile summary still names the exact method
used. Decision replay delegates S5 evaluation and checks its recorded
scope and declared roles. It does not introduce a second scientific
evaluator. Replay comparisons accept no ambient tolerance override.

## Map legacy reports and certificates by source

Use read-only, explicit version mappings. Preserve the original report
JSON, Markdown, certificate bytes and any detached receipt separately.
Pin the actual source, format, attribution, known cutoff and selected
locator. Reuse the [S4 legacy reader](../measurement/legacy.py) and
[S5 finding mapping](../finding/legacy.py) where their routes apply.

| Source | Carry forward at its original scope |
|---|---|
| Legacy `report.json` | Source-reported system, battery, protocol, regimes, metrics and findings where the versioned reader establishes meaning. Preserve decimal spelling in the original bytes, direction, units, scope, interval kind and historical labels. A reported rate or metric gets no stronger population or eligibility claim. |
| Legacy `report.md` | Capture the exact presentation and attributable text separately. A modern S6 fidelity claim needs a qualified rendering check and explicit bindings. A legacy report and certificate with conflicting fields remain distinct observations. |
| Legacy `audit-certificate/1` | Retain original certificate bytes and its canonical-body hash as distinct identities. Preserve its numerical pointer entries, reported verdicts, labels and recorded manifest and environment fields. Stored commands are inert text. A body pin alone supplies no authenticated issuer, modern fidelity or observed replay. |
| Actual legacy verify receipt | Preserve the actual method, checked subject, outcome, environment comparison, input hash observations and comparison extent. The [legacy verifier](../report/certificate.py) compares stored integers by numeric equality and other numbers at `1e-9` or `0.001` according to its environment comparison. It compares verdicts on paired list entries using `zip`. A pass alone cannot supply an independent claim that both finding lists are complete or that labels and Markdown were verified. |
| Unknown version, mismatch or missing receipt | Keep the captured bytes and actual discrepancy or scope gap. An opaque or held capture remains useful preservation evidence. Rechecking requires a separate qualified procedure and authority. |

The legacy command retains its own behavior. S6 import neither runs it
nor resolves paths from a supplied certificate through ambient access.
If an authorized legacy recomputation is later supported, use a pinned
reader and explicit historical data scope. Record its comparison as
legacy compatibility under the original rule and tolerance. A modern
exact replay requires the applicable frozen basis, qualified work and
modern comparison evidence separately.

## Apply the operation boundaries

| Case | Evidence flow and recovery boundary |
|---|---|
| Private A2 | Select the exact S4 contrast of `3/25` and S5 verdict, prepare and render two artifacts, and check them separately. A qualified R1 replay on supplied `3/25` supplies a decision occurrence. A lost journal reply is recovered against the original transaction without replaying R1 again. |
| Dated public A2 | Project the authorized statement into its own view. Check public fidelity and attributed scope before publishing the closed inventory. Resolve a lost reply against the same frozen carrier and manifest. A private replay does not become a public dependency through certificate preparation. |
| Public correction | Prepare a status-only view binding public A2 and the approved supersession statement. Publish it separately. A new notice can be independently verifiable without a private replacement. Current status needs a qualified destination observation when claimed. |
| Interrupted C | Reconcile original release and commit first. Then separately reconcile pointer observations and operation correlation. Keep unknown effects when the owner cannot resolve them. Changed evidence or bytes initiate a new preparation. |

## Where we’re going

Review the complete S6 contract against these four cases and adverse
variants, including an inaccessible proof, stale or unavailable pointer
read, missing required member and a conflicting legacy receipt. Resolve
the first support boundary for owner pointer reads and method
qualification. Then define the implementation DAG and acceptance and
recovery gates for each bundle before requesting implementation approval.
