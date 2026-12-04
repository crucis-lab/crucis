# S7 validation question and case identity

DLV-08, DLV-09, DLV-10. 9 November 2026. Design proposal following the
[S7 opening review](subsystem7-auditor-validation-structure-design-2026-11-09.md).
The stage cases below are hypothetical controls. Their role names describe
the proposed account before exact record or interface design.

## What gets its own identity

| Object | What it fixes | What changes it |
|---|---|---|
| Validation question | The exact finding, procedure or safeguard under test, its contract and rule revision, the claimed evidence route and assurance boundary, and the intended case and control scope. | Changing the measured quantity, threshold, applicable case class, report format under test, or the guarantee being tested changes the question. A family name can group related questions. |
| Assigned case | The exact base inputs and reference scope, intervention or control recipe, assigned strength, randomization roles and evidence intended to be visible to the auditor. | A new base input, assigned perturbation, reference interpretation, or planned evidence boundary changes the case. An identical fixture can be reused under several validation questions. |
| Realized case | What was actually constructed or captured for that assignment. Pin the realized artifacts, eligible dose, checks of changed and preserved properties, and the observation boundary. | Changed realized bytes or newly established construction evidence require a separately pinned realization or evidence update. A failed construction can be recorded without inventing a valid realized dose. |
| Question and case binding | The exact question and assigned case, intended role and cluster, matched counterpart where applicable, and versioned expectation policy in the study. | The same case can be a positive for one question, a control for another, and ineligible for a third. Reuse does not create a new independent unit. |
| Auditor evaluation | The exact question binding and realized basis, candidate build and configuration, actual route, occurrence and cutoff. | A patched auditor or a new execution gets a distinct evaluation. Recovery of the same committed occurrence retains its identity. |
| Validation assessment | The observed evaluation compared against an exact oracle and adjudication policy, at a named evidence cutoff and audience. | Later oracle evidence or correction adds a linked assessment. A change to the intended criterion is a new criterion revision, with its own qualification and exposure history. |

A question names a target contract separately from the particular code
build evaluated against it. That lets a repair face the same validation
question. Keep the original build, execution, and assessment intact.
A threshold or applicability-policy change creates a different question
even when the same artifacts remain usable. A refactor that preserves the
declared rule and route gives a new candidate, with comparability to be
established under the same question. Keep the selected criterion version
and exact oracle basis on the question and case binding. Changing the
grading policy cannot convert an old failure into a pass at its original
scope.

Reuse the [S2 lifecycle and membership contract](subsystem2-family-profile-lifecycle-contract-2026-11-02.md)
for cases, assigned conditions, matched membership and grouping. Reuse
[S5's separation of question, rule and assessment](subsystem5-finding-identity-lifecycle-design-2026-11-05.md)
and [S6's exact view and artifact identities](subsystem6-report-identity-selection-design-2026-11-07.md)
for claims and presentation. S7 adds the evaluation target, construction
and independent expectation bindings. A filename, seed or hash of a
result alone does not identify any of those relationships.

## Four independent dispositions

1. **Construction validity.** Did the intended property and eligible
   dose actually occur? Were the invariants preserved? An assigned
   reversal that instead becomes unoriented fails the realization check.
2. **Applicability and evidence.** Does the finding's contract cover this
   representation, control and population? Does the auditor actually
   have the evidence needed to evaluate it? Applicability, sufficiency
   and the oracle's own access may differ.
3. **Expected and observed response.** Keep the independently supported
   expectation and the actual auditor result separately. A valid plant
   can call for an inconclusive result at small sample size. An alarm
   is defined by the target rule and its meaning, including which
   decision branch constitutes an alarm.
4. **Agreement or discrepancy.** A supported hold can satisfy a boundary
   question. A case with unresolved oracle truth cannot establish a
   scientific match. If evidence locates a discrepancy, name the first
   established boundary and retain the observed downstream effects.

For a detection study, a construction failure stays in the intended
roster with its reason and affects realization coverage. Apply the
declared eligibility policy before counting detections. If an eligible
positive was independently verified and the collector lost its stage
output, an unexpected hold still affects end-to-end coverage and
detection. Conditioning on decisive cases can be reported separately.
Expected holds have their own boundary-check role. A valid plant alone
supplies neither an alarm expectation nor a control denominator.

## Five worked bindings

Use one toy DAG with true committed arrows `A→B`, `A→C`, `B→D`, `C→D`,
`D→E`, and `E→F`. The input-stage graph reports all six correctly.
For this toy, adjacency F1 uses the full six-edge reference and the
declared unweighted adjacency definition. Each output-stage condition
below has its own assignment, while the base, reference and matched
scenario cluster can be shared. These are example expectations, not
results of an auditor run.

| Assignment | Independent construction and oracle check | Expected role and boundary |
|---|---|---|
| **Supported-link deletion** | Remove `A→C` and `C→D`. Four true adjacencies remain and their directions are unchanged. Precision is 1 and recall is 2/3, so adjacency F1 moves from 1 to 4/5. | A positive for measuring adjacency loss. The four retained committed directions have zero reversals. The two absent edges are deletions. A rule alarm needs the rule's own eligible units and evidence. |
| **Direction reversal** | Reverse `D→E` and `E→F`. The adjacency set remains the same and the output stays acyclic. Two previously correct committed directions are now wrong, with zero wrong-to-right flips. | A positive for measuring directional harm and a control for an adjacency-loss question. A single pair with two flips remains below the legacy K12 minimum. Counting a lost edge or an unoriented pair as a reversal would fail the oracle. |
| **Identity control** | Preserve all six arrows and the same stage boundary and reference. The adjacency change and number of flips are both zero. | A matched zero-perturbation control. It can establish correct zero measurement. Legacy K12 expects inconclusive when there are no flips. A separate adequate benign-direction control is needed to test the clear branch. |
| **Missing-stage boundary** | The assignment deliberately withholds the output-stage artifact from the auditor. The oracle may hold independently authorized evidence of what was withheld. The auditor sees the supplied input and gap. | Expect a supported hold or the target's equivalent unavailable disposition. If the stage was meant to be visible and capture unexpectedly lost it, keep the original assignment and record a delivery failure. If the oracle also lacks the needed evidence, leave the corresponding validation question unresolved. |
| **Report-only corruption** | Start with the same reversal result and exact underlying finding view. Change the delivered label to “adjacency loss.” The scientific basis, case and decision are shared with the prior evaluation. | A distinct S6 fidelity question and presentation variant. A changed file under the original pin fails integrity. The same false label under an independently pinned test artifact can still fail fidelity. Count the defect on the reporting route. |

The six-edge arithmetic is an oracle for a measurement case. The
[historical thresholds](../protocol/thresholds_v1.json) require five runs
for K10 and ten direction flips for K12, with further decision criteria
in the [legacy evaluator](../findings.py). These one-pair cases cannot
qualify the legacy finding alarms. A broader positive would predeclare
the independent units, eligible doses and exact response criterion.
Keep the historical and modern rule versions separately identified.

## Reuse, retries and corrections

- An interrupted capture followed by successful recovery can supply
  a later evidence view for the same assignment. Preserve the original
  cutoff and both observations. Retrying a write against the same
  operation does not add an execution or a replicate.
- Re-running Crucis on the same frozen inputs is a new evaluation
  occurrence. It remains in the same case and scenario cluster unless
  the study establishes an independent unit. Changing the auditor's
  implementation creates a distinct candidate. Matching outputs alone
  do not establish the same basis or coverage.
- Changing assigned reversal dose from two to four creates a related
  case in the same family. If two were assigned and only one was
  realized, retain both facts. Any separately justified use of that
  result at the realized dose must follow the declared policy.
- A discovered oracle error adds a linked expectation revision and
  assessment. Preserve the original auditor output and the comparison
  reported at the earlier cutoff. A later reinterpretation or a
  criterion chosen after exposure carries its actual history.

A single case ID covering the question, data, run and verdict would make
lookup simpler. Separate identities cost more references and let us
compare builds on the same question, reuse a control across applicable
questions, and correct the oracle without changing the observed result.
A binary expected verdict is also simple. Explicit construction,
applicability, response and agreement records preserve the difference
between a missed detection, a valid hold and a case that never supplied
the intended test.

## Where we’re going

Define how an oracle earns independence, which components it may share
with the auditor, and how to handle oracle disagreement or incomplete
truth. Then build the coverage matrix from exact question and case
bindings. Separate required detection, specificity, cross-effects,
boundary behavior and end-to-end fidelity before choosing fault families.
