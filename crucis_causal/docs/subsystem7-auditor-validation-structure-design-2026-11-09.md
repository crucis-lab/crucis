# S7 auditor validation

DLV-08, DLV-09, DLV-10. 9 November 2026. Opening design proposal.
S7 follows the [S6 reporting qualification](s6/release-review-2026-11-08.md).
Responsibilities, examples and first scope are for review.

## The question S7 answers

An audit asks what a causal-discovery system did under particular
conditions. S7 asks whether Crucis can recognize a specified behavior
when independent evidence establishes it, avoid raising an alarm on an
appropriate control, and preserve uncertainty when the evidence is
insufficient. It also asks whether the result that reaches the reader
retains the measurement, decision and limitations that were actually
established. Validation statements name the finding or safeguard, exact
implementation and rule, exercised evidence route, and validation
population. Results on a planted grid are scoped to that grid.

Keep three expectations distinct. The construction establishes what was
planted or preserved. An independent oracle establishes the relevant
truth, applicability and permitted response. Crucis produces the
measurement, decision and report under its ordinary path. For example,
reversing two arrows establishes two reversals. Whether the directional
finding should fire also depends on the eligible population, minimum
count, expected behavior and frozen decision rule.

## Proposed responsibilities

1. **Validation questions and coverage.** Declare what is being tested.
   Pin the finding, measurement procedure or safeguard, the artifact and
   evidence route, and the claimed scope. Index intended, exercised,
   qualified and unsupported combinations. Keep a finding's ability to
   detect a planted behavior distinct from its representation in S1–S6.
2. **Cases, controls and independent truth.** Bind original objects,
   planted property and dose, invariants, matched control and independent
   expected response or allowable range. Preserve a construction receipt
   that shows the perturbation actually occurred. Permit several justified
   findings to respond and record cross-effects explicitly.
3. **Study design and evidence custody.** Fix applicable cases, reference
   coverage, outcome categories, strength levels, grouping, seed roles,
   exclusion rules and adjudication criteria before the validation
   outputs used for the claim. Keep development exposure and confirmatory
   evidence separate. A seed identifies a construction or randomization
   role. Repeated seeds, names or runs sharing a base scenario need a
   defensible independence account before they count as new replicates.
4. **Execution and failure location.** Pass each case through its named
   route, from preserved S1 outputs and S2 case intent through S3 delivery,
   S4 measurement, S5 decision and S6 reporting as applicable. Record the
   first established mismatch and any downstream consequences. Isolated
   checks explain a failure. End-to-end cases show whether it reaches the
   report. Record evaluator-side faults separately from planted system
   behavior and from failed case construction.
5. **Adjudication and measurement.** Compare observed outcomes against
   the independent expectation using the declared case and unit of
   analysis. Keep alarms, clear decisions, inconclusive assessments,
   expected holds, unexpected holds and unavailable cases distinguishable.
   Track disagreements and later adjudications without editing the
   original observed result. Report denominators and coverage alongside
   detection and false alarms.
6. **Evidence release and regression.** Keep case provenance, exact
   oracle, result and checking procedure linked through S6. Expose what
   the reader can check at their audience scope. Separate a stable
   conformance check from a sampled estimate. A repair may earn a
   later validation receipt. Preserve the failed result and the scope
   of the earlier release.

These are responsibility boundaries. Wire records, module layout,
acceptance thresholds and an initial coverage matrix are still open.

For example, suppose ten independently verified positive assignments
yield six alarms, two clear decisions and two unexpected holds. Report
six of ten end-to-end detections, six of eight among decisive cases,
and two holds. If a planned injection fails its independent construction
check, account for it as a construction failure in the roster before
using the declared detection denominator. The failed injection and the
unexpected auditor hold describe different failures.

## Foundations already available

| Foundation | Existing evidence and limit |
|---|---|
| Historical V7 plan | The [W2 rebase](project/w2-rebase-2026-10-31.md) proposed CPU-only mutants and null twins. The [design iteration](w2-design-iteration-2026-10-31.md) identified four uncovered finding kinds, corrected K09 to oracle versus none, and required cross-effects and qualified denominators. Preserve the K01–K15 inventory as a historical coverage target with exact rule versions. It remains a design source. |
| S1–S3 | S1 can preserve graph marks, native output, gaps and provenance. S2 can bind cases, controls, transformations and reference applicability. [S3 controlled runtime qualification](subsystem3-release-review-2026-11-04.md) exercises operational faults, recovery and owner boundaries. Those fixtures qualify particular mechanisms and do not establish detection performance. |
| S4 | The [measurement qualification](s4/release-review-2026-11-05.md) includes independent small oracles for proposition judgment, ordering, paired values and enclosures, and finite posterior calculation. It provides scoped arithmetic, interpretation and replay controls to reuse. |
| S5 | The [finding qualification](s5/release-review-2026-11-06.md) exercises rule branches, holds, registration and correction. Its `0.12` meet and `0.09` miss show recorded decisions under an exact rule. They are fixtures with a known basis. |
| S6 | The [reporting qualification](s6/release-review-2026-11-08.md) exercises exact lineage, missing maps, misleading rendered bytes, restricted notices and recovery. The 583-test offline gate and historical parity are separate receipts. S7 still needs a designed validation population, independently established expectations and results by case and finding. |

## A small stage example

Take a fixture with known true adjacencies, a recorded input-stage graph,
and a paired output-stage graph. Independently enumerate which eligible
adjacencies and committed directions were correct at the input. In one
arm delete some supported links and leave the remaining orientations
unchanged. In another, reverse correct arrows while preserving adjacency.
Use the same input graph and qualified reference. The construction
receipt must show the intended transformation and actual eligible dose.
If a representation makes a pair unoriented, it cannot count as a
verified reversal of a correct committed arrow.

The deletion case tests adjacency degradation. The reversal case tests
directional harm. Predeclare any secondary effects on other applicable
findings. Add a matched identity control and a case with a missing
intermediate graph. The latter can establish that Crucis withholds a
stage claim and gives the supported reason. It contributes to evidence
boundary testing. It supplies no clean observation for that stage metric.
Even an identity control can have an inconclusive direction verdict.
The [historical K12 rule](../findings.py) has a no-flips branch. A
qualified benign control with enough direction observations can exercise
the clear branch separately.

Independently check the stage evidence and the S4 quantities, then the
S5 decision and the exact S6 view. A report that labels the reversal as
adjacency loss fails presentation fidelity even if the scientific trace
is intact. Record that as a fault in the auditor's reporting path. It
does not increase the count of mutated causal-discovery outputs or the
denominator for direction detection.

## Main design choices

| Choice | Proposed direction and strongest alternative | Cost and failure prevented |
|---|---|---|
| Expected answers | Use hand-enumerated or separately computed oracles and explicit permissible outcomes. The simpler alternative snapshots the current evaluator's outputs as golden answers. | Independent oracles cost authoring and review. They can catch a shared implementation mistake that snapshot agreement would preserve. Snapshot fixtures remain useful for change detection. |
| Case construction | Combine small known-truth cases with controlled mutations of explicitly pinned recorded outputs where reference and treatment are valid. A recorded-only battery has more realistic artifacts. | The small cases let us enumerate truth and invariants. Recorded cases exercise natural heterogeneity. Either source alone can miss a failure mode. Qualify and report each route separately. |
| Detection and specificity | Use a versioned response matrix with matched healthy controls, known boundary cases and possible cross-effects. One positive and one null with a single expected verdict is easier to build. | A matrix costs more design and receipts. It prevents an expected hold, legitimate secondary alarm or inapplicable rule from being scored as a false alarm or a clear decision. |
| Diagnosis | Combine component checks with the ordinary end-to-end path. An end-to-end-only test needs less instrumentation. | Intermediate pins take work. They distinguish a faulty construct, capture gap, arithmetic error, decision error or misleading report. The end-to-end check still catches composition failures. |
| Claims about rates | Report planned units and observed coverage, detection by realized strength, and false alarms among applicable independently qualified controls. Distinguish end-to-end success among valid assigned cases from conditional performance among evaluable cases. A single aggregate pass rate is easier to communicate. | More denominators prevent high conditional accuracy from hiding non-delivery or abstention. Give counts on the fixed grid. Use sampling uncertainty only where the study design and independent unit support it. |
| Initial scope | Start with a small offline slice with independent truth and matched controls. Maintain a matrix for all intended rule and evidence families, including the historical fifteen. The broad alternative constructs one case for every kind first. | A deep slice exposes shared contract gaps before multiplying cases. A matrix makes the unexercised coverage visible. Complex peer, stage and probabilistic requirements retain their actual prerequisites. |

The first slice should be a proposal for review, with no live campaign
or assumption of sealed-store access. S7 qualifies the auditor at its
tested boundaries. The subsequent benchmark and cross-system scientific
campaign use those boundaries when interpreting their own evidence.

## Where we’re going

Deepen validation-question and case identity. Use the deletion, reversal,
identity-control and missing-stage cases to distinguish a planted
property, a valid construction, an applicable finding, and an expected
auditor response. Add one report-only corruption to test where it belongs.
Then establish oracle independence and the coverage matrix before
choosing the first fault families, study design and acceptance gates.
