# S7 operations, recovery and legacy evidence

DLV-08, DLV-09, DLV-10. 10 November 2026. Candidate service contracts
following [bounded serialization](subsystem7-bounded-serialization-design-2026-11-10.md)
and [the four worked packages](subsystem7-support-profiles-worked-packages-design-2026-11-09.md).
Signatures are design boundaries. The examples describe hypothetical
evidence and effects.

## Who supplies each authority

| Boundary | Supplied authority and evidence |
| --- | --- |
| Study and criterion owner | The exact question, roster, candidate and intended route, rules for exposure and missingness, selection policy and comparison criteria. An eligible prospective claim needs independently supported freeze and exposure chronology. A plan alone grants no access or execution. |
| Evidence custodians and qualified readers | Authorized exact S1–S6 and S7 dependencies, their original pins and cutoffs, and scoped read capabilities. A restricted oracle can supply a permitted expectation or attributed assurance. An authorized expectation does not expose its proof or qualify an unrelated audience to replay it. |
| Oracle and method owners | Independently derived expectations, realization and invariant checks, qualified methods with implementation and parameter bindings, scope and shared dependencies. They supply the basis for a check. Access and permission to execute any active oracle work come separately from the relevant owners. |
| Candidate and execution owners | The build and configuration, installed driver, admitted input and output route, S3 operation-specific execution authority, and authoritative occurrence and work receipts. An oracle author or reviewer does not gain candidate execution authority through their role. |
| Adjudicator and gate owner | Scoped authority to attach, correct or resolve an association or expectation, plus the exact deciding evidence and policy. The gate owner supplies the frozen roster and acceptance policy. If equally admissible assessments disagree, authority alone cannot resolve the factual dispute. |
| Journal, destination and disclosure owners | Separate capabilities to append or look up an exact transaction, inspect authoritative revision and effect evidence, and commit approved bytes for a named audience and destination. The disclosure owner approves outward statements and permitted closure. Any release or current-pointer action is admitted through the existing S6 and S3 boundary. |

The same actor may hold several roles when the study permits it.
The oracle's independence still depends on its basis, method and
exposure. A read context contains only authorized supplied bytes,
readers and their applicable limits. A pure context adds a pinned
registry and supplied boundaries. It carries no ambient clock, lookup,
write or execution capability. Live ports get their own grants and
owner bindings. Receipts can describe authority at the original
boundary. They cannot recreate or renew a runtime grant.

## Operations and effect boundaries

Each operation returns a scoped result, hold or typed issues. Invalid
input, unavailable evidence, denied action, confirmed mismatch and
unknown effect remain distinct. A draft can describe a supported
comparison on supplied observations. Durability, execution and
publication claims need the corresponding observed effect.

| Candidate signature | Contract |
| --- | --- |
| `inspect(raw, limits) -> Snapshot or WireIssues` | Check bounded canonical bytes, local shapes and version. Preserve the exact input pin. No dependency read. |
| `resolve(snapshot, supplied_dependencies, read_context) -> ResolvedScope or ResolutionIssues` | Resolve exact typed subjects, selectors, audience and frontiers using the supplied closure. An unsupplied pinned package leaves a scoped gap. A wrong supplied pin or target is an error. |
| `prepare(opportunity, resolved_scope, requested_checks, registry, limits) -> ValidationPlan or Hold` | Bind the planned case, candidate, route, criterion, permitted inputs, oracle methods, scope, roles, cutoff rule and limits. Pin the required owner boundaries for any intended effects. Returns the planned route even when an unavailable prerequisite holds a later step. |
| `qualify(plan, realized_evidence, oracle_evidence, read_context, registry) -> QualificationDraft or Hold` | Check construction, visibility, applicability and independently derived expectations on their exact scopes. A failed plant is a valid qualification outcome. A work request or completion declaration cannot supply a missing realized dose. |
| `prepare_work(plan, work_role, inputs, occurrence_key, pure_context) -> WorkIntent or Hold` | Bind one actual work role, such as controlled construction, a candidate invocation or active oracle work, with its exact inputs and method. Supply the required live owner scope. Preparation establishes intent. |
| `issue_work(intent, execution_context) -> WorkObservation or EffectDisposition` | Use the admitted S3 owner and installed driver for that role. Record actual entry, result, or scoped unknown. S7 can instead consume previously supplied, qualified work receipts. No implicit native or paid execution. |
| `compare(plan, qualification, candidate_observation, check_key, pure_context) -> ComparisonDraft or Hold` | Compare exact expected and observed roles under the pinned method. A reporting comparison uses the exact authorized view and mapped occurrence. A comparison can finish while the cause of a discrepancy is unresolved. |
| `prepare_reassessment(predecessor, delta_evidence, frontier, adjudication_context) -> AssessmentDraft or Hold` | Check the permitted revision, exact new or corrected basis, authority, and compatibility with the original opportunity. Rerun only the comparison or qualification steps affected by the change. A new candidate execution needs separate admission. |
| `assess_gate(roster, criterion, assessment_candidates, frontier, pure_context) -> GateDraft or Hold` | Apply the pinned selection and counting policy. Select one applicable disposition per obligation or record a gap or dispute. A derived gate outcome binds the exact rows used at the named frontier. |
| `prepare_record(draft, journal_head, transaction_key, pure_context) -> RecordIntent or Hold` | Freeze the exact delta, pin, account and expected journal revision. Bind the subjects and authored frontier. An authorized record can preserve a hold without a candidate execution. |
| `append(intent, journal_context) -> RecordObservation` | Apply only the pinned delta through the journal owner. Confirm the effect with a matching commit receipt or preserve the owner's conflict, denial or unresolved observation. Appending performs no scientific work. |
| `recover(intent, supplied_owner_observations, read_context) -> RecoveryDisposition` | Reconcile the exact effect key and binding. Read an authoritative owner through a separate scoped lookup capability when more evidence is needed. Recovery cannot acquire write or execution authority from the original intent. |
| `project(selection, audience, disclosure_basis, read_context) -> OutwardDraft or Hold` | Form a separate allowed view, roster and dependency closure. Protected proof can be represented by a separately approved attributed statement within that view. |
| `prepare_handoff(outward_view, exact_members, destination, disclosure_basis, pure_context) -> HandoffIntent or Hold` | Freeze one exact audience and destination binding for S6. Delivery and pointer updates use their own authorized S6 operations and receipts. A prepared handoff establishes no external effect. |
| `capture_legacy(raw, attribution, mapping, limits) -> CaptureDraft or CaptureIssues` | Preserve original bytes and supported reported meanings through the admitted source reader. Further qualification uses the ordinary plan, evidence and comparison operations. |

Reuse the [S3 live and journal ports](../execution/api.py),
[S5 assessment and recording boundary](subsystem5-operations-recovery-legacy-design-2026-11-06.md),
and [S6 publication and status boundary](subsystem6-operations-recovery-legacy-design-2026-11-08.md).
A registry resolves exact contract and implementation versions. Text in
a package cannot select an executable, loader, or external location.
Methods use closed parameter groups. In this first suite, K10 fixes
the exact paired F1 result, transition, cluster calculation and
five-pair minimum through its pinned route. K12 fixes eligible
committed directions, harmful and repair counts, its ten-flip minimum
and exact tail rule. A supplied-premise decision check names each
actually consumed premise. Reporting uses the relevant S6 named
comparison and representation. A diagnostic or imported source
cannot widen tolerances or substitute a different procedure.

## Retry, recovery and reassessment

Keep a scientific opportunity, a work occurrence, an assessment, and
each journal or delivery effect independently identifiable. For a
mutating operation, the owner-scoped key binds the exact operation
kind, original owner and applicable destination, expected revision
where required, and the prepared subject, request or delta pins.
The exact request also binds method, build, route, inputs and effect
limits where applicable. A reused key with a changed binding is a
conflict. A transport acknowledgement or payload hash alone is
insufficient proof of an owner effect.

| Observed state | Permitted recovery |
| --- | --- |
| Matching effect established | Reconcile the original operation using the owner's matching receipt. Return the same committed result or work occurrence. If the result body is unavailable, retain its availability gap separately. |
| Authoritative absence with retry permitted | Reissue the exact intent with the original key only under a fresh or still valid grant and the owner's documented replay guarantee or proof that the original cannot still apply. Check the original preconditions. An ordinary negative lookup does not close ingress. |
| Unknown, unreadable, or conflicting effect | Keep the original intent and partial observations. Continue authorized lookup or wait. Reissue only when the owner's contract provides sufficient replay safety and the live authority and preconditions still hold. Uncorrelated visibility of equal bytes does not settle operation causation. |
| Precondition changed | Reprepare a new effect intent under the new expected revision and required authority. Link it to the earlier attempt where allowed. The same assessment bytes can be reused if still valid. A different transaction does not create a new scientific unit. |
| Work must run again | Authorize a new work occurrence and explicitly relate it to the first. Keep unknown effects and resource or exposure obligations of the original with its owner. Recording or recovering an assessment never triggers another run. |

An admission denial before issue, an established conflict, and an
ambiguous reply after issue describe different facts. Store the
original intent and qualified owner observations through the S3
boundary. They can be pinned evidence for an S7 capture, evaluation
or assessment. Keep a post-commit receipt outside the bytes whose
commit it proves. An S7 append and a subsequent S6 publication have
separate effects and recovery histories.

To admit a reassessment, resolve one exact predecessor and at least
one new evidence or correction reference. Verify the original
question, criterion, candidate, opportunity, actual or corrected
occurrence association, and scope. Establish the new frontier and
adjudication authority for the affected roles. Reuse a pinned
evaluation when it remains the applicable observation. A new
frontier can extend what is known or explicitly document a
correction. It does not make the earlier cutoff include the new
receipt. Changes to the candidate or criterion need their own
binding and exposure account. An outward projection also has its
own audience and view.

Several admissible successors can share a predecessor. Admit each
supported account at its own cutoff and preserve disagreements.
For a gate, apply the pinned selection policy to the admissible
results. If it cannot choose, record one disputed disposition with
the competing references. A later supported choice produces a new
gate snapshot and leaves the earlier one addressable. Arrival order,
an advancing journal revision and authority to append cannot decide
a scientific dispute.

## What legacy evidence qualifies

| Material | Admissible use and limit |
| --- | --- |
| Original report, Markdown, certificate or detached receipt bytes | Preserve separately under P with original byte pins, attributable origin, version and known extent. Bounded unknown versions may stay opaque. Changed bytes under an old pin are a discrepancy or a distinct capture, never an updated historical pin. |
| Known K10 or K12 report or certificate field | Carry its exact source label and reported reason, quantity, rule or scope where the versioned S5 reader supports them. A reported `fires`, `clear`, or `inconclusive` is an attributed observation. The actual population, delivered inputs and candidate occurrence still need evidence for independent use. |
| Actual `audit-certificate/1` verifier receipt | Carry the exact checked subject, procedure, comparison basis, number count and tolerance with the environment comparison. The legacy verifier uses numeric equality for stored integers, tolerance `1e-9` or `0.001` for other numbers, and compares paired verdict entries with `zip`. That extent cannot establish full-list coverage, label or Markdown fidelity, or an independent S7 oracle. |
| Exact historical inputs plus a qualified bridge | Support C, O, M, D or R only for the roles actually established. Bind the exact route, case, rule, scope and authorized original inputs or outputs. Independently derive the expectation and establish actual occurrence or presentation association where the comparison requires it. Any new replay gets a new occurrence. |

Reuse the [legacy finding reader](../finding/legacy.py),
[report and receipt reader](../reporting/legacy.py) and
[historical verifier](../report/certificate.py). Preserve original
protocol, scores, thresholds, cutoffs and labels. Receipt conflicts
on the same verified subject and extent remain visible. Different
scopes can coexist. A snapshot of Crucis's own output can support
reproduction or attributed preservation. It needs separate evidence
to qualify as an independent expectation.

## Walk the four packages

| Package | Authority, operation and recovery | Legacy limit |
| --- | --- | --- |
| **A. Failed K12 plant** | The study owner fixes ten flips. The construction owner admits the controlled attempt, and the oracle qualifies the captured stages at nine/zero. Record the failed realization without a selected ten-flip evaluation. If the append reply is lost, look up that exact transaction. A matching commit ends recovery without another mutation. A separately planned nine-flip check uses its own qualification and actual occurrence. | A historical mutation completion or nine-flip claim can be preserved. The realization requires exact stage bytes or independently sufficient scoped evidence. Neither completion nor a reported hold establishes a ten-flip evaluation. |
| **B. Correct K10 hold** | The evidence custodian supplies the authorized delivered view and receipt for withholding the fifth output. The oracle qualifies the four measured pairs and expected hold. Compare the bound `inconclusive` and record it. Recovery of a lost receipt can extend knowledge of the original delivery. Actually supplying the fifth output changes the evidence route and cannot be an exact retry of the boundary case. | A historical `inconclusive` supports attribution. The deliberate hold requires evidence of what the candidate received and why, plus the exact rule and decision scope. Four pinned rows can separately support the measurement. |
| **C. Apparent K12 false alarm** | Preserve the summary first. At that cutoff the adjudicator has no balanced occurrence to attach. Admit a linked reassessment once an authorized association receipt establishes the balanced `fires`. If another admissible branch instead associates the summary to the strong arm and policy cannot choose, hold the gate row disputed. A resolved false alarm counts once. Without premise-consumption evidence, its cause stays open. | A legacy report alarm or paired certificate verification cannot attach the alarm to the balanced opportunity by itself. Exact association and an independently qualified balanced expectation can establish D on that historical observation. |
| **D. Misleading S6 report** | Qualified private M and D checks can feed text and JSON that share one exact decision. R checks each occurrence. The disclosure owner approves the separate outward statement and closure. A lost publication acknowledgement reconciles against that exact destination, operation and bytes through S6. Correcting the label makes a new view or artifact binding as applicable and needs its own release intent. | Legacy Markdown supports preservation and attributable wording. It can support fidelity only when the exact view, occurrence and qualified comparison are independently established. A legacy certificate pass cannot supply that mapping. The public claim carries only authorized proof or attribution. |

A simpler service could fold record, evaluation and delivery into one
retry. Explicit effect boundaries cost more exact bindings and owner
lookups. They preserve what can actually be recovered and prevent a
recording failure from silently creating a second run or release.

## Where we’re going

Review the full S7 design against the four packages. Then lay out the
implementation DAG with acceptance and recovery gates for canonical
bytes, reference resolution, controlled work, comparison, reassessment,
gate accounting, legacy qualification, and the S6 handoff.
