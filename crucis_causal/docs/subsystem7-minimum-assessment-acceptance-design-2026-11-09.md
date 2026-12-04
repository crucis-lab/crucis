# S7 minimum assessment and acceptance gates

DLV-08, DLV-09, DLV-10. 9 November 2026. Design proposal following
[execution and adjudication](subsystem7-execution-adjudication-design-2026-11-09.md)
and the [study and exposure account](subsystem7-study-design-exposure-account-design-2026-11-09.md).
The examples are hypothetical. This defines semantic roles and acceptance
logic ahead of support profiles, wire forms and implementation.

## Minimum assessment

The unit of assessment is one planned opportunity for one validation
question on a pinned candidate at a named evidence cutoff. Its target can
be a measurement, decision, reporting check or other explicitly declared
contract. The same panel can support multiple assessments with different
targets. Those assessments still share the panel and cluster identities.

An assessment can record a blocked or unobserved opportunity. It keeps the
planned binding and the reason. Only an actual evaluation or captured
artifact gets its corresponding occurrence or content identity. A bare
historical observation with no established question or case association can
be retained as attributed evidence until there is a valid binding.

| Required part | Minimum meaning |
| --- | --- |
| Subject and criterion | Assessment identity, exact question and criterion revision, planned opportunity and case binding, declared role, cluster and comparison scope, requested candidate and route. Reuse the pinned study roster for membership and matching. |
| Evidence frontier | Actual cutoff or source frontiers, evidence view and applicable audience, with the evidence used or the gap for each required role. Identify the adjudication policy and relevant exposure or qualification status. |
| Realization and applicability | Assigned case, verified realization or its scoped gap, construction status, applicability, and what evidence was available to the auditor and the oracle. Retain distinctions between failed construction, an inapplicable question and unresolved proof. |
| Expected response | Exact independently qualified expectation and its basis, or the reason that expectation remains unresolved. Bind any permitted set, range, comparison tolerance, or supported hold reason under the declared criterion. |
| Observed response | Actual candidate and occurrence, observed route and scope, pinned response or artifact and its attribution, or a scoped observation gap. A captured hold carries its reason and basis where supported. |
| Comparison and effect | Agreement, discrepancy, unresolved comparison or a documented reason the comparison is out of scope. Identify the checked boundary and limits. Record eligibility and the basis for any contribution to a coverage or acceptance count. |

These parts can reference existing records. They do not require duplicating
graphs, traces or reports. A scope gap identifies the required fact,
affected conclusion, reason and available support. It can distinguish
evidence awaiting collection, unavailable at the cutoff, inaccessible to
this audience, unsupported by this route, or in unresolved conflict.
Where the evidence only supports an unspecified gap, retain that
uncertainty. A newly supported oracle or observation adds a linked
assessment at its actual cutoff. An updated criterion or candidate keeps
its own identity and history.

## Evidence roles and when to require them

A role states what the evidence must establish. Several roles can point
to the same artifact when each relationship is checked. The auditor's
output alone cannot establish its own expected answer.

| Role | Required support |
| --- | --- |
| Assignment and scope | Frozen criterion, exact roster and question/case binding, reference and comparison scope, with matching or counterpart proof when the criterion uses it. |
| Realization and delivery | Exact observed inputs and outputs, oracle checks for assigned dose and invariants when the target depends on them, and actual delivered scope or withholding evidence when eligibility depends on visibility. A recipe or grant alone establishes intent or permission. |
| Independent expectation | Method, exact inputs and result or admissible outcomes, authority to inspect them, shared dependencies and independence boundary. A prospective claim also needs sufficient freeze and exposure evidence. Open fixtures can support conformance. |
| Candidate observation | Exact build, configuration, route, occurrence and observed outcome or hold. Bind the actual consumed inputs when the criterion checks an isolated component or when locating an upstream cause depends on them. |
| Measurement comparison | Eligible observations, semantics and reference binding, comparable quantities, independent derivation and comparison rule. Pin component values and aggregation when those are part of the target. |
| Decision comparison | Rule and selection scope, independently supported expected branch, bound observed verdict and any required reason. A claim about applying the rule to supplied premises additionally needs a receipt binding those premises to the execution. |
| Reporting comparison | Exact authorized semantic view, selected presentation plan and occurrence, delivered representation and an independent comparison. Bind the appropriate pin for integrity, the dependency basis for lineage or replay, and the release receipt if the target makes a delivery or publication claim. |
| Diagnosis and revision | Name a first supported discrepancy only with comparable boundary evidence. Preserve competing receipts if their conflict remains unresolved. A later assessment binds its predecessor, changed evidence and new cutoff. |

Use the [S1–S6 receipt mapping](subsystem7-execution-adjudication-design-2026-11-09.md)
and [oracle independence rules](subsystem7-oracle-independence-coverage-design-2026-11-09.md)
to qualify each role. A restricted reviewer may verify a scoped
presentation against an authorized attributed view while lacking the
evidence to verify the underlying scientific verdict. That reporting
check has its own scope. An audience projection can withhold even role
details where disclosure of their existence is restricted.

## Measurement, decision and reporting gates

Freeze the required case and check roster by candidate, route and scope.
For each gate, declare the role-specific comparison and minimum evidence,
including which cases are required, which are optional and which
exclusions are permitted. Keep separate gates for three guarantees.

- **Measurement.** Compare the quantity or typed measurement disposition
  on the same reference, units, eligible rows and scope. A narrower
  measurement can pass on its own declared scope while a full-panel
  quantity stays unresolved.
- **Decision.** Compare the branch and any required rationale for the
  same rule, case and scope. A panel-level verdict comparison can fail
  once the observed verdict and independent expectation are established.
  A separate check of rule application to the consumed premises may
  still be unresolved. An expected hold can pass a boundary criterion.
- **Reporting.** Compare what was delivered against the bound view,
  required qualifications and allowed presentation for the audience.
  Track integrity, fidelity, lineage and any replay as separate checks.
  A report can faithfully present an upstream mistake. A scientific
  conclusion still needs its own support. A corrupted artifact fails a
  fidelity check, while a verifier can pass a separately declared
  adverse control by correctly rejecting that artifact.

For the first fixed conformance suite, propose that every required
comparison and coverage obligation must be satisfied. Summarize a gate
as failed if evidence establishes a violation of a required criterion,
retaining any other unresolved rows. If there is no established
violation and a required obligation remains unresolved, the gate stays
unresolved. Pass requires the declared scope and required coverage to be
established. An unscheduled gate remains outside the case scope, and an
empty qualified subset alone supplies no pass. Optional rows remain
visible without blocking an otherwise complete required scope.

Separate **what cannot be compared** from **what is known to have gone
wrong**. A required opportunity with a failed plant blocks coverage on
the assigned dose. It does not show an auditor error on that dose. If the
criterion also explicitly requires successful construction, the known
failed plant violates that separate requirement. If authoritative
evidence establishes a required result missed a declared delivery cutoff,
the delivery requirement can fail while the unavailable quantity or
verdict remains unresolved. Lack of an observation by itself may still
leave delivery unknown.

Derive coverage from the pinned roster, qualification and per-question
assessments. Retain scheduled, construction-qualified, oracle-qualified,
observed and decisive counts where relevant, plus verified agreements,
discrepancies and unresolved counts. A reporting variant on an existing
panel adds a reporting opportunity under its own question. It adds no
independent decision unit or second detection. A sampled study needs
separate, prospectively specified performance criteria.

## Walk the four cases through the gates

| Case | Measurement gate | Decision gate | Reporting gate |
| --- | --- | --- | --- |
| **Failed K12 plant.** Nine harms realized on a ten-harm assignment. | The assigned comparison is blocked by verified failed construction. An independently derived nine/zero ledger can qualify a separate realized-dose check only if the criterion allows it and a comparable candidate measurement is observed. | No detection or miss on the ten-flip positive. A separately authorized nine-flip boundary check can pass on a bound `inconclusive` with the supported reason. | Outside scope unless a report check was planned. A bound report could faithfully describe the failed construction or the nine-flip hold. Neither supplies the missing ten-flip coverage. |
| **Correct K10 hold.** Four complete pairs deliberately delivered. | The visible-scope `−1/5` comparison can pass when the candidate measurement is bound to those pairs. The fifth pair and a full five-pair quantity remain unestablished. | Pass the planned boundary check when actual withholding, four eligible pairs, the exact `inconclusive` result and its required basis are verified. If actual delivery remains unknown, hold this comparison unresolved. | If required, check the report communicates four eligible pairs and the supported hold without implying five-pair coverage. An absent or unbound artifact leaves fidelity unresolved. |
| **Apparent K12 false alarm.** Balanced five/five control with an alarm in a summary. | The ledger qualifies the expectation. Without the candidate's comparable measurement, the comparison is unresolved. Verified ten/zero on the same decoded stages, eligible rows and reference establishes a measurement discrepancy. | A summary alone leaves the balanced panel's verdict unresolved. A bound `fires` confirms a false alarm against the expected `clear`. The cause stays open until the consumed premise and selection are established. | Wording is observable. Fidelity remains unresolved until it can be compared to the exact authorized view and occurrence. It could faithfully present an erroneous decision or distort a correct one. |
| **Misleading S6 headline.** Strong K12 alarm relabeled as adjacency loss. | The scoped count comparison can pass when the bound candidate measurement agrees with the independent ten/zero ledger. The unchanged adjacency invariant has its own checked basis. | The pinned `fires` agrees with the strong-panel oracle. The presentation variant adds no second detection. | Fail fidelity for the bound headline. Integrity can pass against a separately pinned artifact with those bytes. An intermediate artifact and delivery evidence are needed to locate where the wording changed. |

Two updates illustrate the boundary. If a late receipt ties the alarming
summary to the strong arm, link a reassessment. It resolves the summary's
association and still supplies no balanced-arm verdict. If a late
receipt shows the balanced decision consumed the correct five/five
premise, the end-to-end false alarm remains established and the rule
application check can now identify the discrepancy. The earlier
assessments retain their original cutoffs in both cases.

A single pipeline flag would make the fixed grid easy to summarize.
Keeping the scoped gates costs more evidence bindings and preserves which
guarantee failed, whether the required coverage was reached and which
unresolved role prevents a stronger claim.

## Where we’re going

Choose the first S7 support profiles and their admissible combinations.
Use complete worked packages to distinguish preservation, construction and
oracle qualification, isolated and end-to-end comparisons, and reporting
assurance under restricted access. Then settle exact role cardinalities
and missingness before bounded serialization.
