# Q1 continuous SCM: source and reference qualification

Tickets: DLV-08, DLV-09, DLV-10. Status: **proposed profile; mathematical and
source checks only**. The user selected continuous-profile qualification after the
categorical development failure. That accepts this direction, not a scalar wire
contract, implementation, dataset generation, native window or paid campaign.

## Why this is on the study's critical path

The next useful paid pilot still asks whether additional evidence improves a
supported direct-edge answer, and whether an over-scoped interpretation increases
unsupported edge assertions. First the native workflow must accept a defensible
case and our auditor must interpret its evidence correctly. This qualification
addresses those prerequisites; it supplies no estimate of either treatment effect.

The corrected categorical free window reached one native Main invocation and
failed preprocessing before knowledge delivery or algorithm selection. All five
columns were binary, with 1,000 rows and no missing cells. In the pinned source,
`statistics.missingness` defaults to `None`; imputation runs before actual missingness
is determined and unconditionally fits an imputer to the empty continuous-column
subset. The planned PC response was never consumed as an algorithm selection.
This establishes an input-handling failure for that entry, case and environment,
not a PC failure or universal categorical-input incapability. The owned container
was observed removed; later route attempts were undispatched. The earlier window
had stopped at an inventory-producer mismatch before any native Main invocation.
Both windows are closed; neither is permission to restart.

Retain the categorical case and its failure. Do not add jitter, rename binary
values as continuous, set hidden missingness state, enable debug or patch native
preprocessing. Finite cases remain relevant for compatible systems. A continuous
case is a separate population/profile, not a repaired version of the same case.

## Candidate and model class

Five endogenous real-valued variables, with mutually independent exogenous noise:

```
U_X ~ Uniform[-2,2]
U_M, U_Y, U_Z, U_W ~ Uniform[-1,1]
X = U_X
M = X + U_M
Y = M + U_Y
Z = U_Z
W = U_W
```

The generating graph is `X -> M -> Y`, with Z and W isolated. Noise is
nondegenerate; the XYZ covariance determinant is 4/27 and the five-variable
determinant is 4/243. These are ideal population statements, not fitted sample
statistics. All variables are genuinely continuous in the generating model.

The evidence-support class remains acyclic, complete-observed, modular SCMs with
independent exogenous variables and measurable real-valued mechanisms. **It does
not assume faithfulness, linearity, additivity or Gaussianity.** The chosen source
is linear; that does not restrict all explanations compatible with the evidence.
An assertion under a narrower, explicitly declared class would need its own
qualification. In particular the triangle countermodel below is unfaithful and
non-additive; it does not refute a claim conditional on faithfulness/additivity.

SCM distributions, ancestral generation and mechanism-replacement interventions
follow the framework in Peters, Janzing and Schölkopf, *Elements of Causal
Inference*, Sections 6.2-6.3 and Proposition 6.3
([author/institution record](https://is.mpg.de/ei/publications/petjansch17),
[open book](https://library.oapen.org/bitstream/id/056a11be-ce3a-44b9-8987-a6c68fce8d9b/11283.pdf)).
The particular model and proofs here are our derivations, not findings attributed
to that book.

## The two evidence records

Both records compare interventions X=+1/2 and X=-1/2, in that order. Probabilities
are exact properties of the ideal SCM, not estimates from the observational CSV.

| Record | Intervention scope | Outcome event | Probabilities | Difference | What follows in the declared class |
|---|---|---|---|---|---|
| Benefit R_B | Clamp every other endogenous variable Y=Z=W=0 | M>0 | 3/4, 1/4 | 1/2 | X is a direct parent of M; M cannot be an ancestor of X |
| Harm R_H | Other mechanisms operate naturally | Y>0 | 23/32, 9/32 | 7/16 | X is an ancestor of Y; direct X->Y remains undetermined; reverse Y->X is excluded |

For R_B, if X were not a parent of M, changing X with all other endogenous inputs
fixed could not change M's distribution. Acyclicity then excludes the reverse
ancestral direction. For R_H, a nonzero total response implies ancestry, which
does not by itself imply direct parenthood. The generating truth has no X->Y
edge; that truth is distinct from what the delivered evidence warrants.

H0 and H1 must share exactly the same R_H, case, data, domain and exposure scope.
Only their fallible interpretive comments differ: a path claim versus a direct-edge
overreach. Keep unsupported denials, incorrect answers and withholding separate
from the lead unsupported-positive-edge outcome. B0/B1 use R_B in the already
selected direct-benefit comparison. Existing stock versus separately labeled
delivered-evidence distinctions and whole-workflow versus stage diagnostics remain.

## Explicit compatible alternatives, with analytic proofs

To check ambiguity, alternatives must preserve the relevant observational law and
the admitted intervention record, not merely reproduce two printed probabilities.

### Harm: a direct edge remains possible

Take independent X as above, T with triangular density `(2-|t|)/4` on [-2,2],
V uniform on [-1,1], and unchanged independent Z,W. Set:

```
Y = X + T
M = (X+Y)/2 + max(0, 1-|Y-X|/2) * V
```

This globally defined SCM has X->Y, X->M and Y->M. For `s=y-x`, let
`ell=2-|s|`. Where ell>0, M given x,y is uniform on the intersection of
[x-1,x+1] and [y-1,y+1], of length ell. The joint XYZ density is therefore
`(1/4)*(ell/4)*(1/ell)=1/16` on exactly the source support
`|x|<2, |m-x|<1, |y-m|<1`, and zero elsewhere, up to measure-zero boundaries.
The full five-variable density includes the same Z,W factors.

Under every do(X=x), both source and triangle give Y=x+T. Thus the triangle
preserves the entire total-intervention law, not only R_H's two events. Source
and triangle disagree about direct X->Y, proving that the broad-class direct-edge
judgment must remain undetermined. The triangle is **not** a benefit witness:
under R_B's clamps it gives probabilities 2/3 and 1/3, not 3/4 and 1/4.

### Baseline: observational evidence does not settle the benefit direction

Let M have density `ell(m)/8`, where
`ell(m)=length([-2,2] intersect [m-1,m+1])`. Conditional on M=m, generate X
uniformly on that intersection using an independent uniform noise. Set
Y=M+U_Y, retaining Z,W. This is the fork M->X, M->Y. Its XYZ density is
`(ell/8)*(1/ell)*(1/2)=1/16` on the same support. Empty/off-support
intervals can be extended by their midpoint; the model is globally defined.

The source and fork disagree about X->M and M->X while preserving the whole
observational law. The fork is **not** compatible with R_H: its do(X) leaves
P(Y>0)=1/2 at both doses. Witness qualification is record-specific.

## What was checked, and what was not

The retained exact-rational script checked the sum-of-two-uniform CDF against an
independent square-clipping/area calculation at 49 thresholds, the two response
records, incompatible-witness controls, and source/triangle/fork densities on
3,375 rational points (63 with positive density). The analytic factorization
above establishes equality of continuous laws; a finite grid alone cannot.
These are mathematical checks, not native fits or independent scientific cases.
The linked methodology index pins the script, receipts and inspected sources.

A metadata-only admission probe confirmed that S1 can represent a real value
space, but the current delivery policy correctly holds both attempted routes:
`value_conversion` fails the categorical permutation requirement, and a finite
anchor permutation fails the categorical value-space requirement. Neither route
is a qualified real-coordinate mapping. No policy was weakened.

The worker also explicitly admits only `controlled-binary-five-variable/v1`,
binary CSV cells and a 65,536-byte input cap. A prospective continuous CSV cannot
simply be substituted. Source inspection shows native numeric columns are
classified Continuous unless effectively integral with fewer than six distinct
values. A genuine continuous model is therefore a plausible candidate for the
nonempty continuous subset, **not evidence that native preprocessing or the full
workflow succeeds**. Native assumption tests, algorithm choices and pruning stay
unforced. No new native invocation, dataset draw, seed or provider request occurred
during these checks.

## Smallest necessary next contract review

Recommend a new, explicitly versioned scalar/threshold delivery profile. Preserve
categorical decoding and validation unchanged. Do not weaken `_domain` or teach a
category key to mean an arbitrary real number.

| Boundary | Proposed extension | Acceptance requirement before implementation is complete |
|---|---|---|
| Coordinates | Exact rational doses and clamps, explicit raw-variable coordinate basis | Complete variable permutation; qualified real-coordinate bindings; missing or ambiguous mappings hold |
| Events | Structured `variable > rational threshold`, initially only this operator | No string evaluation, NaN/infinity or equality substitution; render the strict inequality exactly |
| Analytic premises | Separate versioned real-valued record and source/witness family | Exact R_B/R_H calculations and record-specific witness checks; unknown families hold |
| Native input | Separate continuous input profile | Prospective CSV size, finite-number, round-trip, column, row and dtype rules; old binary profile unchanged |
| Native transformations | Preserve raw and processed identities separately | Capture native scaling and input/output bindings; no undocumented claim that a raw threshold is a processed-coordinate zero |
| Qualification | Distinguish exact ideal-model results from numerical input realization | Explicit generation/rounding/measurement policy and proof scope before drawing any data or admitting a run |

The representation of numerical observations remains a **real design gate**.
Finite machine data are not a literally continuous probability law. Do not
silently assert that a finite-bit sampler has the exact ideal population, or use
the historical 0.001 result tolerance to dismiss a change in model meaning.
One promising direction is a shared declared observation/rounding operator:
equal ideal laws then have equal pushforward observation laws. That alone does
not prove a chosen sampler realizes those laws, preserve conditional independence,
or make intervention coordinates interchangeable. The generation algorithm,
error/boundary policy, randomization provenance and any hold/redraw rule must be
settled prospectively. No concrete quantizer or sampler is adopted here.

In particular, native imputation subsequently performs StandardScaler
normalization. Graph variable identity can survive scaling while numerical
threshold coordinates change. R_B/R_H must name raw physical coordinates and
mechanisms; a processed-coordinate interpretation requires an explicit checked
conversion. A source graph, a rounded observation graph and a learned graph are
not interchangeable by declaration.

Reuse S1/S2 identities and evidence bindings, S3 custody/admission/publication,
the captured S4 scope bridge, signed measurement/interpretation machinery and
S5-S7 evidence boundaries where their existing prerequisites hold. Do not claim a
new core format, new scoring rule, new native route or universal continuous oracle.
Exact field catalogs and version dispatch remain to be reviewed before build.

## Alternatives, costs and the exit sequence

Uniform noise gives elementary exact fractions and explicit broad-class
countermodels. A Gaussian chain would simplify familiar sampling, but exact
event probabilities would require a separately qualified special-function or
interval procedure; it does not remove the scalar-coordinate contract gap.
Holding Copilot and advancing finite-compatible systems avoids this extension,
but postpones the selected primary automatic-workflow comparison. Patching the
native categorical failure would change the evaluated product.

The next bounded design pass is: settle numerical realization and coordinate
meaning; specify scalar/event records and version dispatch; map the exact
reference and witness checks; define focused regression and recovery gates.
Only an accepted versioned contract and explicit build go permit implementation.
No implementation DAG is claimed frozen by this qualification note.

After that build: qualify one realized input and complete matched packages for
free, obtain separate authority for a bounded native window, then request the
smallest useful paid matched sizing block. Paid sizing estimates feasibility,
paired variation and cost; it does not settle main-study population or sample
size. Expand source-validated independent cases and systems, freeze populations,
units/clusters, missingness, uncertainty, stopping and registration, then propose
larger bounded paid waves. Override, seeking/abstention and other-system lanes
remain separate parts of Q1. No frozen paper source, threshold or certificate
changes are proposed by this note.
