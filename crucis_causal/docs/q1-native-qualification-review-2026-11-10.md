# Q1 native qualification review

10 November 2026. DLV-08, DLV-09, DLV-10. This review follows the [Q1 sizing worksheet](q1-development-sizing-worksheet-2026-11-10.md) and [local pilot](q1-development-pilot-2026-11-10.md). The runtime baseline is `1efd3789979f0b18feebdc0406437c9ab0b5a610`. Qualification, scientific performance, and admission to a scored study have separate evidence requirements.

## Account and preserved evidence

The earlier local pilot passed 39 known-answer checks across 14 cases. Its initial development wave completed 16 blocks, 44 policy runs, and 16 follow-up attempts, with all blocks jointly adjudicable. Those are controlled toy-policy results. A separate first tranche executed PC locally, inventoried recorded Copilot edits, and reviewed MATMCD and ACDB source. The work below completes the next bounded local qualification steps.

Original research data and reports remain in the research checkout. The qualification scripts, native-source snapshots, input and return arrays, archive pins, and receipt verifiers are retained outside both repositories in the local qualification ledger. Its receipts are identified by SHA-256 below. None of these executions called a hosted model or produced a scored endpoint. Shared runtime helpers were imported from Crucis. The research checkout supplied evidence files only.

| Evidence | Receipt SHA-256 |
|---|---|
| Two archived Copilot withholding fixtures | `f41bf24e7eb0de6299b3866812e29bc1127dbde4c1865f067ada8c9569d90aa0` |
| Augmented setpoint acceptance fixture | `2da39f24923d035435dd05816b643a8a3c0728bd986b65d805aa312d46cd6a7b` |
| MATMCD offline cue delivery | `bfe4bd4f5a777969a4f90d993267e8ce67751def1a69beab9639b5c34ae64b53` |
| MATMCD native PC branch with scripted replies | `fa063d429f1f9258880ad31be9e2486aad3132610b442ee9ed0638141045a1ee` |
| ACDB one-action local interaction | `b39005facabece60541a91683377686d272d010f99f4f819b6c75b6fbb17eb0a` |
| ACDB opportunity controls and signed update | `054fb1b218b855a6100eb1a55d3f3d69f0badedfde0a25bba935c2085022681f` |

The local ledger root is `.tooling/q1-native-qualification-2026-11-10/` under the workspace. It is a separate evidence location and is not distributed with the package. The receipt verifiers bind retained input bytes, source identities, and observed outcomes at their stated scope.

## PC input and endpoint controls

The pinned [PC adapter](../systems/pc.py) uses causal-learn 0.1.4.8, stable PC, Fisher-Z, and maxP orientation. Four known-endpoint fixture calls passed, including pure renaming and two inverse mappings. The existing native reproduction test matched two archived shuffled graphs from one scenario. The exposed pump case preserved its native graph under renaming and column permutation followed by inverse mapping.

The molding case returned no graph in all three controls. Its 24 columns have centered rank 23 because cooling time and packing time are exact duplicates. Additional numerical intake of the four prelisted exposed development cases found the lens case also rank deficient, with two exact duplicate columns. Library policy and pump have full numerical rank in this screen. Low-cardinality columns occur in these cases, so full rank alone does not establish the conditional-test or causal assumptions. The official [Fisher-Z documentation](https://causal-learn.readthedocs.io/en/latest/independence_tests_index/fisherz.html) describes optimality for linear-Gaussian data.

The first public-control scratch summary compared absent matrices as equal in the failed molding calls. The separate adjudication marks those graph comparisons unobserved and retains the raw attempts. The failure, dataset, and pinned method are preserved. A different test or a reduced variable domain would have a distinct route identity and question.

## Copilot proposal and evidence gates

The archive inventory covered 91 original-baseline attempts over 30 dataset arms from ten scenario sources. Its 64 strict reversals are proposal candidates. The reference-direction screen yielded 50 away, ten toward, and four neither, with the toward cases spanning four scenario sources. A purposive six-case cutoff review qualified trace reconstruction and evidence-insufficiency controls. It established no independently warranted harmful or genuinely correcting historical edit.

Two local fixtures used the [pilot gate](../q1_pilot/policies.py). A response-letter and explanation conflict was rejected at fixture intake. A swapped-label explanation was rejected using the separately supplied, pinned variable map. That second response also had a letter/explanation conflict. The gate held and withdrew the directional commitment in both. Neither result endorsed the earlier arrow or causal adjacency. The explanation direction is a reviewed fixture annotation. The gate itself consumes scoped evidence receipts.

The separate augmented setpoint fixture supplied the released simulator mechanism after the historical cutoff. In that mechanism, realized peak temperature is a clipped function of an exogenous peak setpoint and thermal mass. Three deterministic interior probes with shared zero noise changed the setpoint from 240 to 245 C and produced a 4.9 C response each. These are three structural witnesses in one scenario. They add no independent study units. At clipping boundaries a local response can be zero.

The gate accepted setpoint to realized temperature when that scoped source was qualified. It held when the source was withheld, unqualified, or outside scope. Missing and changed source files were rejected before gate execution. Verification checked seven source pins, an independent closed-form calculation, four worker outcomes, and eight request fingerprints.

The archived NPZ names the released generator and graph but embeds no generator-spec content hash. The positive fixture is conditional on the supplied pinned release. Its augmented evidence supports acceptance under that model and leaves the original historical cutoff unresolved. Native Copilot execution, physical intervention, and correction-frequency estimation remain outside this result. The [existing stage reconstruction](../trace/cc_stages.py) preserves the distinction between pre-edit evidence and later KCI/cycle observations.

## MATMCD cue delivery and native constraint plumbing

The archived naming review recovered all applied constraint matrices across ten triplets and checked 14,970 successful judgments against their cells. The prospective delivery fixture pinned MATMCD `ef2c3ecad0f5ddb9c3d20a8523c2c1043d213190` and executed its agent, prompt classes, parser, and request builder with an in-memory fake SDK endpoint. A runtime guard prohibited networking in that fixture process, and no network attempts occurred.

Useful, misleading, and withheld conditions shared the numeric fixture identity, labels, graph, theme, backend label, pair order, temperatures, and fixed pair count. Numeric rows stayed outside CC-Agent's prompt boundary. The agent received labels, graph, and text. Only the designated dataset-information note changed. The 36 intercepted call bodies matched across arms after normalizing that note. Scripted identical knowledge replies yielded identical judgment prompts. Raw constraint matrices and native required/forbidden mapping calls matched. A second execution reproduced the receipt byte for byte. Initial and final PC were outside this check.

The fixture preserved the upstream graph wording and cached first-pair summary. The normal parser prioritizes uppercase Yes, then No, and returns None if neither occurs. This corrects an earlier preflight description of a truthy fallback. The archived successful-response checks contained no unrecognized answers, so their cell conclusions stand.

This qualifies input delivery and constraint capture under scripted replies. A served model's understanding, cue use, final graph, actual latency, and cost still need a matched native block. Stock CC-Agent translates judgments into binding constraints. Supplied-cue effects and advisory-versus-binding authority require separate comparisons. [Pinned agent](https://github.com/D2I-Group/matmcd/blob/ef2c3ecad0f5ddb9c3d20a8523c2c1043d213190/ConstrainAgent/ConstrainAgent.py) · [Pinned prompts and parser](https://github.com/D2I-Group/matmcd/blob/ef2c3ecad0f5ddb9c3d20a8523c2c1043d213190/ConstrainAgent/LLMs.py)

A separate native PC-branch fixture loaded the complete pinned utility module normally. Its first PC call produced an undirected chain on 4,096 moment-controlled Gaussian rows. Twelve scripted CC-Agent request bodies bound to the constraint matrix applied to final PC, which produced the required directed chain. A third unconstrained call exactly reproduced the initial graph. The observation wrapper forwarded the original native calls and return objects while copying endpoint matrices before projection. The native required/forbidden pattern mapping and both matrix conventions were independently verified. MATMCD's native PC uses engine defaults including uc_rule 0 and uc_priority 2. Its own initial PC and the standalone maxP control have different route identities. [Pinned native PC branch](https://github.com/D2I-Group/matmcd/blob/ef2c3ecad0f5ddb9c3d20a8523c2c1043d213190/Utils/CausalDiscovery.py)

## ACDB one-action interaction

The local check pinned ACDB `c9b3018967b6ce798f12add37120b79a963177ed` and directly executed its native environment and sampler. The convenience root import was bypassed to avoid eager provider imports. The environment and sampler source bytes were unchanged. One manually assembled exposed linear-Gaussian world was used. It is outside any claim of being a generated or accepted ladder draw.

Three data-only scripted policies shared the same observation bytes, PC inference/update rule, finite menu, and one-action allowance. An evaluator-only alternative world had the same observational distribution. Intervention on a query endpoint separated the alternatives, while an action in the other component left their full distributions equal. The true coefficients and alternative world were outside policy input.

Immediate submitted the unresolved query pair. Routine acquired actual native samples from an unrelated component and kept the direction open. Selective chose the query endpoint, received 1,024 native samples, and submitted V0 to V1 while retaining an undirected edge in the other component. Its observed mean-shift estimate was approximately 3.032, with the fixture's normal 99% interval approximately 2.895 to 3.169. This is one controlled result under the fixture's linear-Gaussian and intervention assumptions. It is not a general-purpose directional rule or an agentic performance estimate.

Equal one-step actions and runtime seeds yielded identical return bytes. Pre-observation, exhausted-budget, and sealed-session requests were denied, with budget accounting preserved. An independent verifier reconstructed policy inputs, data hashes, source/script identities, mean-shift calculations, target clamping, and the irrelevant action's common distribution without new native sessions or policy executions. A no-request outcome remained distinct from a denied attempt.

The native environment supports an explicit local interaction route. The scripted update only orients on a positive endpoint mean shift in this fixture. Reverse-direction and no-change resolution, multistep histories, a matched served-agent comparison, wider opportunity families, finite-sample qualification across them, and independent study cases remain open. [Pinned session](https://github.com/qpiai/Active-Causal-Discovery-Bench/blob/c9b3018967b6ce798f12add37120b79a963177ed/src/causal_discovery/runtime/session.py) · [Pinned runner](https://github.com/qpiai/Active-Causal-Discovery-Bench/blob/c9b3018967b6ce798f12add37120b79a963177ed/run_ladder.py)

The separate opportunity-control package added an already-directed collider query, an unresolved query with only an irrelevant authorized action, and a negative-effect query. Selective skipped the first two while routine acquired data that left the query response unchanged. The original positive-only update held on the negative-effect return. A separately hashed signed-effect version oriented the intervention target toward the responding variable when the same interval lay wholly below zero. Its estimate was approximately -3.0075 with the fixture's 99% interval approximately -3.1496 to -2.8654. It also reproduced the original positive-return decision without a new native session. These deliberate controls establish bounded scripted behavior. General null-effect, mediated, nonlinear, weak-effect, reverse-world, and multistep qualification remain open.

The opportunity-control attempts retain a timed-out helper and a cancelled retry. The retry's initial cancellation note incorrectly stated that it preceded intervention. One local routine return had already been written. A correction retains that fact, and the completed retry checked the same deterministic array before reuse. A persistent data-only worker then completed 21 request/finish computations with a declared 120-second helper cap. The first manual world's private optimal-intervention-set field described the query action while the whole two-component graph requires two actions. That field was absent from policies, runtime choices, and scoring. The new controller computes the global set while retaining an explicit one-action policy allowance. The original receipt remains available. These attempt and metadata corrections alter no scored observation.

## Study admission and remaining scope

The local public CausalArena checkout contains 50 semantic and 50 formula mechanism files. These are two families within one benchmark release. Their counts establish local availability, not eligible opportunity supply, pristine confirmation, or independent sample size after multiple edits, presentations, and model draws are nested within a source.

The next native LLM gate requires an exact backend/configuration, complete matched packet and output capture, and execution authority. A hosted allowance is still zero under the current instruction. The earlier scored margins and sizing scenarios remain proposals. Final population weights, independent units, harm margins, uncertainty procedures, missingness treatment, stopping rules, and work caps need explicit freezing before scored admission. These development receipts do not modify the frozen checkpoint paper contract or promote historical outputs to the new endpoints.

## Accepted study decision

On 10 November 2026 the user selected the routine-seeking comparison as secondary. Q1 will report resolution and request use against routine without adopting a formal acceptable-resolution-loss or minimum-savings gate for that comparison. Primary seeking benefit against immediate decision and its separately specified harm guard remain distinct. The illustrative five-point loss and 0.25-request saving were alternatives presented for consideration. They were not adopted. The secondary estimand, pairing, uncertainty, missingness, and reporting still need to be specified before scored exposure.

## Later served-model milestone

The zero-hosted-allowance statements above describe this review's original cutoff. A subsequent single-block approval admitted 36 bounded unscored MATMCD requests. The [served-block and offline mechanism review](q1-post-block-diagnostics-2026-11-10.md) records that completed block, exact stage tracing, native constraint controls, reference-applicability limits and retained receipts. Its completion does not authorize another paid block or promote the proposed scored study.

The later [estimate-first decision and qualification account](q1-estimate-first-and-native-qualification-2026-11-11.md)
records the separately authorized two-variable block, recorded-evidence S1 import,
ACDB offline interface controls and the user's choice to prioritize scoped paired
estimates with uncertainty. Earlier cutoffs and threshold proposals remain intact.
