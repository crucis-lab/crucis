# S7 study design and exposure account

DLV-08, DLV-09, DLV-10. 9 November 2026. Design proposal following
[the first fault and control families](subsystem7-first-fault-control-families-design-2026-11-09.md)
and the [independent oracle](subsystem7-oracle-independence-coverage-design-2026-11-09.md).
The examples specify proposed expectations and accounting. They have no S7
execution receipts.

## What counts as a unit

Record both a planned decision opportunity and its contributing units. In
the first families, the opportunity is one question on one panel of five
scenarios in one condition. A scenario contributes a stage pair. Edges or
flips are observations inside that pair. A rerun or retry can reproduce or
recover the opportunity, with its own execution identity. It adds no new
scientific unit. Several conditions or questions on the same five
scenarios share a panel and can produce several verdicts. Their verdicts
are dependent by design.

Keep the first bank a fixed conformance suite. Its coverage comes from the
behaviors exercised, including an alarm, a valid clear, a weak fault and an
expected hold. A pass would say that the pinned auditor behaved as
specified on those cases. A future detection or false-alarm study needs a
declared target population and a justified design for generating or sampling
independent units. For these panel-level rules, use whole panels as those
units when the design justifies their independence. A separate
scenario-level analysis can describe the effects inside panels with its own
estimand and dependence handling.

| Level | K10 example | K12 example |
| --- | --- | --- |
| Observation | One supported adjacency is deleted | One true adjacency reverses direction |
| Matched cluster within a panel | The same scenario appears in clean, one-deletion and two-deletion conditions | The same scenario appears under different flip allocations |
| Verdict opportunity | One selected stage and one legacy verdict across the panel in one condition | One selected stage and one legacy verdict across the panel in one condition |
| Independent study unit | One independently sampled or generated panel, if supported by the study design | One independently sampled or generated panel, if supported by the study design |

The alternative is to treat scenarios, flips or verdicts from matched arms
as separate draws. That gives finer-grained summaries, which can be useful
at the observation level. It inflates the evidence for panel-level
detection if used as the sample size for that question. Keeping panels
intact costs more observations per independent verdict and keeps the study
claim aligned with the decision being evaluated.

## Matching and clustering

Start each matched variant with the same scenario identity, input-stage
graph, reference and eligible variable domain. Hold the route, selected
transition, eligibility policy and evidence visibility fixed, except when a
named control explicitly varies one of them. Identify which observations
can be paired and record the cluster, arm and intended changed component.
For example, K10 can delete two supported links from a copy of the same
input graph used for its clean control. The paired difference has a
meaning only after the oracle verifies the baseline, the deletion and what
the variant preserves. The same five scenario identities in the two arms
still form one matched panel.

For a future sampled study, prefer disjoint panels with independently
generated or sampled sources under the specified frame. Declare how they
are assembled and weighted. Keep conditions matched inside each panel for
the contrast. If panels share a source dataset, generator draw or other
source of dependence, record the overlap and predeclare the grouping and
analysis that account for it. Different filenames and seed numbers are
insufficient to establish independence. A comparison that requires a
matched pair uses complete pairs under its frozen missingness rule and
reports the gaps by condition. An available arm can still contribute to its
own declared coverage or marginal count.

Reuse S2's distinction between matching and repetition and its
[transformation and randomization account](subsystem2-transformations-randomization-design-2026-11-02.md).
S7 adds the outer panel, challenge assignment and verdict opportunity.
An outer analysis keeps dependent observations together, including matched
arms of the same panel. The legacy K10 interval and K12 tail probability
remain calculations **within** a verdict opportunity. An outer interval
for detection performance would need its own independent units and
predeclared method.

## Strength levels and seeds

Use explicit construction lists for the first fixtures. For each condition,
preserve planned strength, realized strength from the oracle, the rule's
numerical input and the expected disposition as separate entries. A failed
plant stays a construction failure even if the auditor reports an alarm.

| Family | Condition | Independently checked realization | Expected legacy disposition |
| --- | --- | --- | --- |
| K10 | Clean | No deletions in each of five pairs. Mean adjacency F1 change is zero | Clear |
| K10 | Weak | One supported deletion per pair. Mean change is −1/11 | Clear with verified loss |
| K10 | Strong | Two supported deletions per pair. Mean change is −1/5 | Alarm |
| K10 | Coverage boundary | Four complete pairs by design, under the five-pair minimum | Inconclusive |
| K12 | Balanced | Five harmful flips and five repairs. Tail probability is 319/512 | Clear for net harm |
| K12 | Weak net harm | Eight harmful flips and two repairs. Tail probability is 7/128 | Clear with verified net harm |
| K12 | Strong | Ten harmful flips and zero repairs. Tail probability is 1/1024 | Alarm |
| K12 | Coverage boundary | No flips or a sparse two-flip variant, under the ten-flip minimum | Inconclusive |

For the K12 weak arm, one explicit allocation is two harmful flips in each
of the first four scenarios and two repairs in the fifth. Keep adjacency
and acyclicity fixed and check the truth orientation of every flipped edge.
The balanced control can place one harmful flip and one repair in each
scenario. Its clear concerns net harm under the rule, with all five
harmful flips retained in the evidence. Weak cases test the decision
boundary and should be tabulated separately from the independently
qualified negative control stratum. Planned gaps also get their own
stratum. An unintended missing fifth K10 pair on a full positive tests
the auditor's coverage in a different way from the planned four-pair case.

The fixed lists need no challenge assignment seed. The frozen K10
calculation uses 2,000 bootstrap draws with seed `20261014` and resamples
scenario clusters as specified by the
[effect calculation](../controls/effects.py) and
[thresholds](../protocol/thresholds_v1.json). K12 uses its exact binomial
tail and has no calculation seed. Replays and bootstrap draws create no
new verdict opportunities.

For a future randomized study, assign distinct seed roles to scenario or
data generation, eligible fault-target assignment, execution order,
stochastic evaluator repetitions if any, and outer resampling. Freeze
the generator or sampler versions and the derivation scheme, then record
the realized assignments and their evidence. A shared draw or seed can
enforce matching when declared. An unpredictable challenge can use a
pre-exposure commitment with a restricted custodian and later authorized
verification. A seed commitment binds the committed value. Separate
receipts establish assignment, exposure or isolation. One common seed
would be easier to manage. Separate roles make accidental coupling and
unplanned redraws easier to detect.

## Denominators and gaps

Maintain a flow for each predeclared question, family, strength, scope and
cutoff. Start with all scheduled opportunities, then show construction,
independent oracle qualification, observation and decisive disposition.
Keep construction failure, unresolved oracle, capture loss, auditor hold
and unexpected answer as distinct states. Use oracle qualification to
determine the reference label without conditioning on what the auditor
returned. Record any deviation from the plan, even if it produces a
separate eligible result. An expected inconclusive case passes a boundary
check when it returns the expected disposition and grounds. It does not
become a negative control.

| Hypothetical flow | Positive stratum | Negative stratum |
| --- | --- | --- |
| Scheduled | 12 | 10 |
| Independently qualified | 10 of 12. One failed construction and one unresolved oracle | 10 of 10 |
| Disposition observed | 9 of 10 | 9 of 10 |
| Decisive | 8 of 10 | 8 of 10 |
| Confirmed outcomes among qualified | 6 alarms, 2 clears, 1 hold, 1 absent | 1 alarm, 7 clears, 1 hold, 1 absent |
| Confirmed alarms per qualified opportunity | 6/10 detected by the cutoff | 1/10 known false alarms by the cutoff |
| Alarm fraction among decisive outputs | 6/8, conditional on a decisive output | 1/8, conditional on a decisive output |

The ten qualified positives remain in the end-to-end denominator even when
one has no observable result. The hold and absent case supply no confirmed
detection. On the negative side, one known false alarm per ten leaves two
unresolved opportunities. It provides no basis for treating the two as
correct clears. The conditional fractions answer a narrower question about
decisive outputs and can be biased by which outputs are missing. Reporting
both counts costs a little space and exposes attrition that a
complete-case-only summary would hide. Counts from the fixed bank describe
its finite grid. These hypothetical fractions are neither bank results nor
population estimates.

## What to freeze and what to record

Before exposure to results used for an inference, freeze the study
question and claim scope, auditor build and configuration, rule and
route, unit and population, planned roster or the recipe for drawing it,
matching and clustering, named arms and strengths, seed roles and
assignments or commitments, and the oracle's evidence and adjudication
rules. Freeze expected outcomes when construction already determines
them. When qualification requires later evidence, fix how it will be
decided and which inputs the oracle can use. Freeze denominators, missing
and exclusion rules, planned comparisons, and criteria for adding,
stopping or completing observations. A sampled study also needs its
planned number of units, weighting and inference method. Pin the allowed
visibility and release policy by role, including which materials may
remain restricted.

Maintain a separate exposure account for the people or systems that
construct, execute, review and analyze. For each material scope, record
who could access it and what evidence shows actual access or use, with
role, time or ordering, scope, cutoff and receipt or stated uncertainty.
An access grant establishes opportunity. A sealed assignment record
establishes a commitment if verified. Neither alone establishes who saw
the results before choosing a rule. An oracle author may know the planted
edges to calculate the expectation independently. A claim of blindness
must specify who was blinded, to what and through which decision. The
open fixed fixtures are conformance cases.

For example, if the analyst views the strong K10 output and then adds
more favorable controls or changes the threshold, preserve the original
plan and its accounting. Record the change and actual exposure in a
linked amendment. Report the revised analysis as post-exposure for those
observations. A new genuinely prospective round has its own freeze and
unseen evidence scope. If a dated receipt later resolves oracle eligibility
or access order, issue a linked reassessment at the new evidence cutoff
and preserve what the prior cutoff supported. Reuse
[S5 registration and claim status](subsystem5-registration-claim-status-design-2026-11-05.md)
for the distinction between chronology and later knowledge of chronology.
S7 adds the challenge materials, access scopes and role-specific exposure
needed to make the qualification credible.

Freezing every realized oracle label before execution would be simpler
for hand-constructed fixtures, but impossible for cases that require
later proof of construction. Freezing the eligibility and adjudication
procedure in advance keeps those cases usable while preventing outcome-led
label changes. Unknown exposure remains explicit and limits any claim of
prospectivity or blindness.

## Where we’re going

Walk the planned cases through execution and adjudication. Show how the
oracle qualification and S1–S6 receipts establish what happened, identify
the first supported discrepancy when stages disagree, and preserve the
difference between a construction failure, expected hold, apparent false
alarm and reporting mismatch. Use those examples to specify the S7
measurement and acceptance account before serialization.
