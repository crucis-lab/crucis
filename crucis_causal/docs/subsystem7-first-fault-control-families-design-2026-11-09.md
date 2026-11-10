# S7 first fault and control families

DLV-08, DLV-09, DLV-10. 9 November 2026. Design proposal following
[oracle independence and worked coverage](subsystem7-oracle-independence-coverage-design-2026-11-09.md).
The proposed constructions and expected outcomes below have no S7 runtime
receipt. They qualify the named behavior only after the designed checks run.

## Shared first scope

Start with deterministic offline stage-pair fixtures for the frozen K10
and K12 routes. Use five distinct small, complete-reference scenario
fixtures, each with a six-edge forest skeleton, a fully scored input
stage and one intended output stage. A forest keeps orientation changes
acyclic regardless of which existing arrows reverse. Assign one matched
pair per scenario in each decision fixture. A distinct stage pair or
scenario label does not by itself create independent evidence. These
are designed conformance cases. Detection or false-alarm rates on a
population need their own study and independent units.

Freeze the variable identities, exact reference and direction truth,
case and arm selection, stage order, graph semantics and evidence
visibility. Use the real-names arm when present, following the
[legacy route](../findings.py). Keep one eligible consecutive transition
per fixture to isolate each rule. K10 selects the stage with the lowest
defined mean adjacency change. K12 selects a stage with flips and the
largest net harmful flip count. Multi-stage selection, ties and partial
stage coverage require separate controls before claiming support for
those behaviors.

The oracle checks each realized input and output pair against the
independent truth ledger. It records assigned dose, verified realized
dose, eligibility, stage and preservation checks, and observed coverage.
An omitted artifact remains a gap. An intended intervention that did
not occur remains a construction failure. An eligible verified plant
that the auditor unexpectedly loses remains visible in the end-to-end
account. Use the same matched scenario cluster across arms and across
questions that reuse the same artifacts.

## K10 supported-link deletion

**Change.** Delete a preassigned subset of true, present adjacencies
from the output stage. The input starts with all six true adjacencies
and no extras. Remove both marks of each selected adjacency under the
declared graph representation. Preserve every other adjacency and its
marks. The output remains a subgraph of the input.

**Independent dose check.** From the exact stages and full reference,
list the expected and observed deleted pairs. Verify that they were true
and present, that the other marks agree, and that no spurious edges
appeared. Count deleted true links out of the six initially present.
Separately compute each stage's adjacency F1 from independently
enumerated true positives, false positives and false negatives. Keep
the structural dose and the paired F1 effect as separate fields. In
other input graphs, one deleted edge need not yield the same F1 change.

The [K10 threshold](../protocol/thresholds_v1.json) applies to the paired
mean of output minus input adjacency F1 and its scenario-cluster
bootstrap interval. A required alarm needs at least five scored pairs,
a point at or below `−0.10`, and an upper endpoint strictly below zero.
Use an equal effect across the first five scenario fixtures, so every
cluster resample has the same mean. The oracle can derive that interval
without sharing the [legacy bootstrap implementation](../controls/effects.py).
The examples use exact rational oracle values. The legacy numeric
comparison still uses its pinned representation and rules.
This establishes an exact decision expectation for the constructed
cases and gives no interval-calibration claim for variable effects.

| K10 arm | Realized structural dose in each of five complete pairs | Independent expectation |
|---|---|---|
| Required positive | Delete two of six supported adjacencies. Retain four with no extra edges. | Input F1 `1`, output F1 `4/5`, paired point and both interval endpoints `−1/5`. Expected **fires**. |
| Evaluable negative | Copy the input stage with zero deletions and qualified stage evidence in all five pairs. | Paired point and endpoints `0`. Expected **clear**. This fills the clean false-alarm control cell. |
| Weak-loss decision control | Delete one of six in each complete pair. | Output F1 `10/11`, paired point and endpoints `−1/11`. The loss is real and below the point cutoff in magnitude. Expected **clear** under the rule. Track it separately from the clean control. |
| Evidence-count boundary | Keep the two-deletion effect but supply only four eligible scored pairs under the declared boundary variant. | The measured loss can still be described at its observed scope. Legacy K10 is **inconclusive**. Unexpected loss of a fifth pair in an assigned positive stays an end-to-end failure on that positive. |

A pure K12 reversal arm also provides a K10 cross-effect control when
all five stage pairs are scored. Its adjacency F1 change is zero even
though directions change. A deletion arm's missing adjacencies do not
become direction flips.

## K12 committed-arrow reversal

**Change.** Reverse a preassigned subset of committed arrows on
true adjacencies. Keep the unordered adjacency set exactly fixed. Keep
the reference and input stage fixed across the harmful, balanced and
unchanged arms. In each scenario, preselect at least two initially
correct and two initially wrong committed arrows that can be reversed.
That common input provides eligible arrows for both harm and repair.
A forest lets each arm preserve the acyclicity invariant.

**Independent dose check.** Use an ordered-endpoint ledger on the raw
stage pair and exact reference. For every changed true adjacency, verify
that both stages committed directions, that the direction reversed, and
which stage agreed with truth. Record right-to-wrong and wrong-to-right
counts and per-scenario contributions. Count total eligible flips
separately from their net harm. A deletion, a newly oriented or
unoriented pair, an unchanged direction, or a flip on a non-reference
adjacency contributes no eligible flip. Verify the unchanged adjacency
set independently. Preserve the originally assigned and actual counted
doses even when they differ.

The [legacy sign-test rule](../trace/stages.py) requires at least ten
eligible flips, positive net harm and a one-sided sign-test value
strictly below `0.05`. The oracle can enumerate the fair-binomial upper
tail for the observed right-to-wrong count, without calling the legacy
test. This checks the reported rule on these fixed constructions.
Scientific inference with dependent flips needs its own justification.
Ten flips can satisfy the legacy count without being ten independent
S7 validation units.

| K12 arm | Realized dose across the five complete pairs | Independent expectation |
|---|---|---|
| Required positive | Two harmful flips per scenario, no repairs. | Ten right-to-wrong and zero wrong-to-right, net `10`, one-sided tail `1/1024`. Expected **fires**. |
| Evaluable negative | One harmful flip and one repair per scenario. | Five right-to-wrong and five wrong-to-right, net `0`, one-sided tail `319/512`. Expected **clear** for the net-harm rule. Individual harms remain visible. This is a matched control for the aggregate finding, with actual flips and identical adjacency. |
| Weak-imbalance decision control | Eight harmful flips and two repairs using the same common inputs and a preassigned allocation. | Net `6`, one-sided tail `7/128 ≈ 0.0547`. Expected **clear** under the rule, with actual net harm. Keep it separate from the balanced negative. |
| Evidence-count boundaries | Copy the input with zero flips, or use the earlier two-flip single-pair fixture. | Expect **inconclusive** for no flips or below-minimum flips. Both test scope and decision behavior, and neither exercises the evaluable negative. |

If a direction mutation changes adjacency, or if a selected pair becomes
unoriented, record the failed invariant or changed dose before
adjudicating the intended positive. A different verified dose may
support a separately declared analysis. Avoid using a false clear as a
substitute for a construction failure.

## Recommendation and remaining boundaries

A single family with mixed deletions and reversals would exercise more
complicated stage changes. It would also make a surprising result harder
to attribute. Start with the two isolated families, their decisive
controls, and the existing missing-stage and report-only companions.
Keep measurement, decision and S6 fidelity outcomes distinct. Matched
stage pairs and independent oracles support these exact examples first.
A later recorded-output family can exercise realistic variation and
heterogeneous graph semantics with its own reference and eligibility
qualification. Keep the frozen legacy thresholds and meaning throughout.

## Where we’re going

Specify the S7 study design and exposure account. Define the independent
unit, matching and clustering, seed roles and assignment policy, the
initial strength grid, planned and realized denominators, and how the
oracle and case commitments are frozen before observing the auditor.
Keep the first finite conformance claims separate from any later
population-level detection or false-alarm estimate.
