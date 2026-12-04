# S7 evidence roles, cardinalities and typed references

DLV-08, DLV-09, DLV-10. 9 November 2026. Design proposal following
[the support profiles and worked packages](subsystem7-support-profiles-worked-packages-design-2026-11-09.md)
and the [minimum assessment](subsystem7-minimum-assessment-acceptance-design-2026-11-09.md).
These are semantic role names and counts. The byte forms and decoding
limits follow in the bounded serialization review.

## Counting roles and resolving references

Count per owning record, within the named role. `1` means exactly one,
`0..1` means at most one, `1+` means one or more, and `0+` permits an
empty collection. Repeated roles use unique semantic keys. Order a
collection only when its role requires order, such as the two endpoints
of a transition. A shared reference may satisfy several roles only when
its meaning and evidence relationship are checked separately for each.

| Reference form | Exact target |
| --- | --- |
| Local record | One record identity and expected kind and contract version in the same frozen package. |
| External record | One declared dependency pinning the exact package identity, format and bytes, plus the target record identity, kind and version. Use authorized supplied dependencies. |
| Selected member | One local or external record reference and one role-approved typed key. Examples are a frozen roster entry, a measurement result member, a decision branch or a mapped report occurrence. Validate member kind and scope as well as the parent. |
| Artifact content | One exact artifact identity, representation and byte pin. A role-approved extent can select part of those pinned bytes. A report occurrence also requires its typed map and view binding. |
| Contract or policy | One exact versioned rule, method, profile, comparison, roster-selection or disclosure policy, with a content pin for an external definition. |

Reuse [S6's typed reference forms](subsystem6-role-cardinality-references-design-2026-11-08.md)
and keep upstream source cutoffs and meanings. Compare resolved identity
and scope as well as kind, version, pin and selector. A digest match,
filename, same number, current pointer or stage label cannot stand in
for a scientific binding. Resolution uses a bounded authorized closure
and does not fetch locators or follow arbitrary paths. Proof references
point to frozen dependencies. Navigation and discovery can index those
objects without becoming reverse proof links.

## Planning, observation and assessment

| Record | Required roles | Conditional or repeated roles |
| --- | --- | --- |
| Validation question | `1` exact target contract or check, `1` comparison criterion revision, `1` route and guarantee scope, `1` applicable case and control scope. | `0..1` versioned parent question when revised. A question fixes rule meaning independently of the candidate build. |
| Assigned case | `1` base case or declared panel, `1` condition or control recipe, `1` assigned strength or explicit boundary role, `1` reference account, `1` planned visibility account. | `0+` keyed randomization roles. A deterministic recipe can have none. Reference-free tests state that in the reference account. |
| Study roster | `1` study and selection policy, `1` freeze and exposure account, `1+` keyed planned opportunities for the first fixed suite. | A broader inventory may preserve unsupported families separately. A roster used by a gate must be closed for the gate's declared scope. |
| Planned opportunity | `1` question, `1` assigned case, `1` role and cluster binding, `1` candidate and configuration pin, `1` intended route, `1` expectation policy. | `0+` keyed matched counterparts. A paired comparison requires `1` counterpart per declared paired role. Case reuse across builds or questions retains the shared case or cluster and uses distinct opportunity keys. |
| Realization account | `1` assigned case, `1` realization disposition and frontier, `1` examined scope. | `0+` exact evidence refs by role. Established realized dose or invariants require `1+` checked realized sources. A missing output can leave realization unresolved. A failed plant can have exact realized artifacts and a verified mismatch. |
| Candidate evaluation | `1` opportunity, `1` actual candidate and configuration, `1` observed route, `1` attributable occurrence and observation frontier. | `0..1` realization account for this evaluation, required where the occurrence claims that realized case as its input. `0+` actual input, output and availability evidence roles. A comparable response needs the required actual input or output binding for its profile. A completion event may establish an occurrence while its result remains missing. |
| Preserved capture | `1` capture or import identity, `1` origin or attribution disposition, `1` capture frontier and scoped extent. | `0+` exact source or artifact refs. A claim of captured bytes requires `1+` content pins. A historical summary can have zero opportunity and evaluation links while association is unresolved. |
| Independent expectation | `1` exact question and applicable basis scope, `1` method and independence account, `1` expected-response object, `1` qualification frontier. | `1+` checked basis refs, including realized evidence or an exact supplied premise where used. A response object is one exact result, one allowed set or bound, or one supported hold with its criterion. Exposure evidence is required for a prospective or blind assertion. |
| Assessment | `1` exact opportunity, `1` frontier account and audience, `1` adjudication policy, `1` construction/applicability account, `1` expected and `1` observed response disposition, `1` comparison and coverage disposition. | `0..1` selected candidate evaluation and `0..1` selected qualified expectation for the comparison target. A completed M or D comparison requires both. `0+` supporting or conflicting observations, `0+` keyed profile dispositions, and `0..1` direct predecessor assessment. An assessed gate row names the exact profile result or gap used. |

A question can define several required checks, but each selected response
and expectation above belongs to one comparison target. A compound
response uses a typed payload fixed by its criterion. Independently
checkable targets can use separate opportunities on the same panel.
Do not collapse M, D and R evidence into a single verdict role. For a
comparison about a report, the candidate evaluation may bind an actual
S6 presentation or verifier occurrence. This does not create a new
scientific evaluation upstream. A report preserved without such a
binding can still support P.

## Profile evidence slots

An instantiated role has one disposition. If its policy requires a
slot, the account carries either its allowed evidence binding or an
explicit scoped gap. Cardinalities below count concrete references for
the supported conclusion. A gap records that the slot exists and cannot
satisfy the evidentiary minimum. Extra evidence in a related role does
not fill that slot.

| Profile or check | Required concrete references for an established result |
| --- | --- |
| P — Preservation | `1` capture account. For a byte claim, `1+` pinned artifacts in scope. A claim of attribution uses `1` qualified origin basis for that assertion. |
| C — Realized dose and invariants | `1` assignment, `1` realization account, `1+` independently examined source refs. In a stage-pair check, each included pair has `1` input and `1` output selector, and the checked roster accounts for omitted pairs separately. |
| C — Delivered scope | `1` exact delivered-view or availability scope, `1+` matching authoritative observations for the asserted delivery or withholding, and `1` consumer binding when claiming availability for a particular occurrence. Deliberate withholding can be established with zero references to the hidden artifact. |
| O — Independent expectation | `1` qualified expectation ref for this target. Scope-matching C is required if that expectation depends on realized dose or delivered scope. Competing or partial oracle material can be retained outside the selected expectation. |
| M — Measurement | `1` scoped O expectation, `1` bound evaluation, `1` selected candidate measurement or typed disposition, `1` eligibility and scope binding. The declared comparison pins quantity, units, tolerance and aggregation where applicable. |
| D — Decision | `1` scoped O expectation, `1` bound evaluation, `1` selected candidate verdict or typed hold, `1` exact rule and selection scope. Isolated application additionally needs `1+` keyed premise bindings for all premises the rule requires and evidence of actual consumption for each. |
| R — Fidelity | `1` exact authorized S6 semantic view, `1` presentation plan, `1` delivered representation pin, `1` map-selected occurrence for the target, `1` independently justified presentation expectation and `1` check observation. Use multiple checked occurrences for an inventory through its roster, never one headline as proof of full-report coverage. |
| R — Other named assurance | Each check binds `1` exact check criterion, subject and observed result. Integrity needs the applicable exact byte pin. Lineage needs `1+` typed links along the required path. Replay or delivery needs its actual occurrence or effect receipt under the relevant S6 contract. |
| G — Gate and coverage | `1` gate criterion, `1` frozen roster scope, `1` counting/grouping policy, `1` assessed frontier and audience, and exactly `1` keyed disposition per in-scope roster obligation. Each row selects `1` applicable assessment result or `1` scoped gap. All obligations must be accounted for before claiming a complete gate account. |

A single assessment may support several gates. A gate counts by its
declared obligation and scientific unit keys, not by the number of
citations, profile records or revision receipts. Reuse one upstream
S5 decision by pointing to the same exact decision member. Each report
variant has its own R target and delivered occurrence. A composite
claim that the checked decision reached the reader needs the exact
decision-to-view binding as well as its R check. A fidelity check on
an outward attributed view can instead bind the authorized attributed
claim, without an exposed link to the private decision.

## Missingness, restriction and reassessment

- A role outside the declared scope can be absent. An applicable role
  whose evidence is missing, unavailable, uninspected, access-restricted
  or disputed has one explicit scoped gap where its disclosure is
  permitted. Bind the affected role and scope, reason, cutoff and
  `0+` available observations. A known but unsupplied external pin
  may remain a reference with an unresolved resolution status.
  A nonexistent local target, wrong kind or mismatched pin fails
  reference validation.
- A dispute needs `2+` comparable competing claims in the private scope
  where their conflict is recorded. Preserve them with their respective
  origins and frontiers. If policy cannot resolve the conflict, the
  selected role remains unresolved. Multiple claims can disagree even
  when their exact content pins all verify.
- A role's existence may be restricted. Build a separate authorized
  outward view with its own roster and dependency closure. Use `1`
  exact approved statement and attribution/disclosure basis for each
  outward attributed claim. Do not use private IDs, digests, withheld
  role placeholders or private denominators where they would disclose
  protected information. Scope limits visible to that reader carry
  only permitted detail. A private check receipt does not become a
  public direct proof by being mentioned.
- A reassessment of one opportunity uses `1` exact predecessor and
  `1+` changed-evidence or correction-basis refs, plus its own frontier.
  It retains the question, criterion and candidate binding. It can
  attach the first established evaluation, extend evidence for that
  same occurrence, or explicitly correct an earlier association. An
  association correction identifies the affected binding and provides
  its supported replacement or gap. A diagnostic rerun has a new
  occurrence even on the same case. A new criterion, candidate or
  outward view has its own binding.
- Several successor assessments can reference the same predecessor.
  A gate selects one supported row result per obligation under its
  policy and cutoff. If admissible results conflict and the policy
  cannot select, use a gap and retain the competing evidence. Order
  of arrival or a timestamp alone supplies no precedence. Keep
  earlier gate and assessment snapshots unchanged.

## Check the four packages

| Package | Concrete links and counts | Gap, reuse or rejection |
| --- | --- | --- |
| **A. Failed plant** | The strong assignment has `1` realization account with paired source selectors and checked nine/zero dose. If no intended-dose evaluation occurred, its assessment has zero selected evaluation refs. A separately planned realized-dose question can bind `1` nine-flip expectation and `1` actual evaluation for its own M or D check. | The mutation completion is a construction receipt and cannot fill a candidate occurrence slot. The nine-flip evaluation cannot fill the intended ten-flip row. The roster counts the failed plant. |
| **B. Correct hold** | The boundary binding has `1` delivered scope and matching receipts, four keyed complete pairs with two stage refs each, and a withheld fifth role. The D assessment binds `1` hold expectation and `1` bound evaluation reporting `inconclusive`. | No output-stage pin is required for the hidden fifth stage. Removing the delivery proof leaves the deliberate-withholding check unresolved. The same four pinned rows can still support a separate M check. |
| **C. Apparent false alarm** | At the first cutoff, P has `1` summary capture, D has `1` qualified balanced expectation and zero selected evaluation refs. A later assessment binds `1` predecessor and `1+` new association receipts. If they bind the balanced `fires`, D gains `1` selected evaluation and G can count one false alarm. | If the receipts instead bind the strong arm, the balanced row still has no verified verdict. Consumed premises remain a separate gap until established. Neither revision adds a verdict opportunity. |
| **D. Shared decision, restricted report** | Private text and JSON can each bind their own view/plan/artifact/map-selected occurrence and reference the same `1` checked decision member. The text label can fail fidelity while a faithful JSON representation passes. The outward R check binds its own authorized view, attributed claim and occurrence. | The reporting variants add R checks and no extra detection. The outward representation carries zero private decision, roster or oracle refs where those are protected. With only the outward headline and no authorized semantic binding, fidelity remains unresolved. |

The narrower alternative is one bag of evidence per assessment and a
single latest result per opportunity. Typed slots and pinned predecessor
relations add explicit joins. They let a reader see which proof is
missing, prevent a shared decision from being counted twice, and let
a gate state exactly which result it used at its cutoff.

## Where we’re going

Set the bounded serialization forms for each reference and disposition.
Walk these four packages through exact encodings, including an omitted
private role, an unresolved external pin, two reports sharing a decision,
and competing reassessments. Fix version and decoding limits before the
operation signatures and recovery review.
