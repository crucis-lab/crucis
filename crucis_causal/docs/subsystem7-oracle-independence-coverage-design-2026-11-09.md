# S7 oracle independence and worked coverage matrix

DLV-08, DLV-09, DLV-10. 9 November 2026. Design proposal following
[validation question and case identity](subsystem7-validation-question-case-identity-design-2026-11-09.md).
The cases and responses are hypothetical. The matrix records expectations
and coverage gaps for review.

## Independence belongs to the claim being checked

An oracle supplies an expected fact, set of permitted outcomes, or
scoped unresolved result on one exact question and case binding. It must
have a way to establish that expectation without relying on the behavior
it is supposed to check. Name the failure the check could catch, the
inputs and assumptions it shares with Crucis, and the independent basis
for its answer. A check can be independent for arithmetic and share an
assumption about graph interpretation. Its assurance ends at that shared
assumption unless another check covers it.

| Shared material | When sharing is appropriate | Independence boundary |
|---|---|---|
| Raw bytes, case assignment, reference and frozen specification | Both sides should compare the same named case, reference, eligible population, rule and cutoff. | A shared reference defines the target. Agreement under it supplies no independent proof that the reference is right or applicable to a different population. Check source scope and validity separately when they are part of the claim. |
| Digest, serialization and exact arithmetic primitives | A pinned, qualified primitive outside the tested boundary can be shared. For the toy score, both sides can use exact rational arithmetic. | Hand-enumerate the eligible adjacencies and derive F1 separately. Sharing Crucis's graph normalization or scoring helper would leave errors in that helper unchecked. If decoding or digest handling is the target, use an independently established expected decode or pin. |
| A checked upstream result | A decision check can start from the same supplied measurement, and a fidelity check can use the same approved semantic view. | Compute the rule outcome or required presentation semantics separately. A check on the supplied `4/5` validates the downstream use of that quantity. Measurement independence needs the separate edge ledger and derivation. |
| An injection recipe or generator receipt | Use it to establish the intended construction and locate the realized artifact. | Inspect the realized output and invariants separately. An instruction to reverse two edges is evidence of intent. The oracle must establish which edges actually reversed and that adjacency was preserved. |
| A second run, snapshot, or reviewer | A second Crucis run can check reproducibility. A reviewer can hand-enumerate or independently implement an expectation. | Two runs using the same scorer can reproduce the same error. Review requires an independently reasoned basis and a record of exposure. Different authors or implementations can still share a faulty assumption. |

Prefer an enumerated ledger for small cases and a separately qualified
procedure where enumeration is impractical. The six-edge deletion ledger
counts four true positives and two false negatives. Compute `2 × 4 /
(2 × 4 + 2) = 4/5` directly. The reversal ledger compares the ordered
endpoints separately and verifies the unchanged adjacency set. For an S6
label test, derive “directional reversal” from the exact typed finding
and independently check that the selected occurrence communicates it.
Reusing the renderer's chosen label as the expected wording would leave
that labeling defect unchecked.

Record each oracle's exact case, target, scope and source frontier,
method and version, qualified author or source, expectation and evidence,
shared dependencies and limits, and exposure status. Freeze the expected
semantics and adjudication rule before examining the auditor output used
for the claim. A single author can establish procedural independence by
deriving and pinning an answer before examining that output. Separate
review or blinded roles can strengthen the assurance and should be named
only when actually used. An oracle devised after seeing an output can
support a labeled exploratory diagnosis. Exact replay and a golden
snapshot remain useful at their respective reproducibility and change
detection boundaries. See the [S4 qualification](s4/release-review-2026-11-05.md)
and [S6 qualification](s6/release-review-2026-11-08.md).

## Conflicting or incomplete evidence

First compare exact scope, case and artifact pins, reference, cutoff,
counting convention and intended claim. Two expectations about different
stages or different eligible populations can coexist. Reconcile comparable
expectations using the declared adjudication policy and their evidence.
Preserve both observations and their reasons when a real conflict remains.
Agreement with the observed auditor output supplies no deciding basis.

| Situation | What S7 can establish | What remains unresolved |
|---|---|---|
| Two ledgers use the same six-edge reference and agree on all adjacencies, but disagree about whether a retained arrow reversed. | An independently supported adjacency claim can proceed. Keep the direction disagreement on its own scope. | The exact reversal count and any verdict that depends on that count, unless the declared criterion can establish it under every supported admissible completion. |
| The mutation log says two arrows reversed, while the realized bytes show one reversal and one unoriented pair. | The original two-reversal assignment failed its construction check. Preserve the observed one-reversal and one-unoriented result where supported. | A detection judgment on the assigned two-reversal case. A realized-dose analysis needs its declared eligibility policy. |
| A receipt establishes the stage artifact was deliberately withheld, and the oracle cannot read its scientific contents. | The boundary check can still establish whether the auditor properly withheld the stage claim under the supplied evidence. | The hidden measurement or planted direction claim. If the oracle also lacks proof of the exposure boundary, the hold expectation is unresolved too. |
| The stage was supposed to be visible and its verified construction survives, but the collector lost it. | The independently valid assignment remains a positive where eligible. Record the actual unexpected hold and loss of end-to-end coverage. | Any downstream measurement that required the missing artifact. This case cannot be reassigned to the intentional-withholding control. |
| A later independently supported receipt corrects one expected direction. | Issue a linked expectation revision and a new assessment against the same pinned auditor observation when compatible. Preserve the original conclusion at its original cutoff. | Earlier reports gain no retroactive access to the later evidence. A new grading policy has a different revision and exposure history. |

When multiple outcomes are admissible, use a predeclared rule for what
the common evidence establishes. For example, an independently qualified
reversal-count enclosure of `[1, 2]` supports a nonzero reversal count
while leaving the exact count unresolved. A list of guesses provides no
such enclosure. A supported rule outcome across all admissible cases
requires its own declared and qualified decision path. If the relevant
claim stays disputed or unsupported, keep the case in the roster and
leave the dependent validation comparison unresolved. An inconclusive
auditor result and an unresolved oracle comparison are separate states.

## Worked coverage matrix

Rows below share the six-edge base and scenario cluster when they use
the same graph. Columns name distinct validation questions. For the
legacy decision columns, assume a declared stage path with only this
one scored pair where visible. The current [K10 and K12 implementation](../findings.py)
and [frozen thresholds](../protocol/thresholds_v1.json) provide the exact
decision contract. A different availability route can carry a different
named gap disposition.

| Case | Adjacency measurement | Direction measurement | Legacy K10 decision | Legacy K12 decision | Reporting and boundary |
|---|---|---|---|---|---|
| **Delete two supported links** | Required positive. F1 change is `−1/5`. | Cross-effect control. Four eligible retained directions and zero flips. Report the deleted edges separately. | Inconclusive on one scored pair. A required alarm needs the full qualified rule design. | Inconclusive for no flips. | Present adjacency loss, eligible retained scope and the actual decision. |
| **Reverse two correct arrows** | Cross-effect control. F1 change is zero on the preserved adjacency set. | Required positive. Two right-to-wrong and zero wrong-to-right flips. | Inconclusive on one scored pair. | Inconclusive with two flips, below the ten-flip minimum. | Present direction harm and the count. Adjacency loss is an incorrect label. |
| **Identity control** | Matched zero. F1 change is zero. | Matched zero. Six retained correct directions and zero flips. | Inconclusive on one scored pair. | Inconclusive for no flips. | Preserve the zero observations and their inconclusive decision scope. |
| **Withhold the output stage** | Hold the stage comparison. | Hold the stage comparison. | With a declared stage path and no scored pair, expect inconclusive. A route with no stage capability has its own not-checkable expectation. | With a declared stage path and no stage flips available, the historical route is inconclusive. A route with no stage capability is separately not checkable. | State the actual availability boundary. A missing value cannot appear as a measured zero. |
| **Change only the report label** | Reuse the verified zero adjacency change from the reversal case. | Reuse its two reversals. | Same pinned result as the reversal case. | Same pinned result as the reversal case. | Required fidelity rejection. Original pin plus changed bytes fails integrity. Independently pinning the test artifact can establish its bytes while the false label still fails fidelity. |

The first three rows check measurement and decision-boundary behavior.
They leave **required alarm** and **decisive false-alarm control** cells
open for both legacy rules. Fill them with adequately supported positives
and healthy or benign controls under each exact rule. K10 needs at least
five eligible scored runs and its interval criterion. K12 needs at least
ten eligible flips and its directional test for an alarm. A separate
balanced, adequately supported direction case can exercise clear. The
missing-stage row tests evidence handling and the last row tests S6.
Neither supplies another observation of scientific detection. The shared
toy scenario supplies no sample for estimating general detection rates.

For a future study, distinguish required positives, evaluable negatives,
expected holds or inconclusive outcomes, legitimate secondary effects,
and out-of-scope cells. Track their planned, realized, oracle-qualified
and actually evaluated extents separately. Independently qualified
evaluable negatives define the false-alarm denominator. Alarms on those
negatives count in its numerator. An alarm with inadequate evidence can
also be a serious
boundary failure. Give it its own count, and keep the predeclared control
denominator intact. Cells with unresolved oracle truth remain visible
without assigning agreement or discrepancy on the unresolved claim.

## Where we’re going

Choose the first fault and control families against this matrix. For
each, specify what gets perturbed, how the oracle verifies realized
strength and invariants, and which supported positives, evaluable
negatives and boundary cases will fill the open cells. Then settle the
study design, grouping and exposure rules before choosing acceptance gates.
