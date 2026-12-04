# Fixed-family real-law reference: R03 derivation

DLV-08/09/10. The [adopted contract](q1-diversified-continuous-build-contract-2026-11-16.md)
defines C0/C1/C2, raw coordinates and the broad acyclic modular warrant class.
[reference.py](../continuous/reference.py) implements the scoped theorem dispatch,
exact response calculations and witness compatibility checks. This is a curated
analytic proof for those closed recipes, not an arbitrary-equation theorem solver.

## The base joint law

For C0, the density of (X,M,Y) is 1/16 on
`|x|<2, |m-x|<1, |y-m|<1`. Independent Z and W contribute 1/4, so the full
five-variable density is 1/64 on the corresponding support. Boundaries are null.
The following constructions use mutually independent exogenous draws and
globally defined measurable mechanisms.

Write `ell_X(m)=max(0,min(2,m+1)-max(-2,m-1))`. The marginal density of M is
`ell_X(m)/8`. Its inverse CDF on u in [0,1] is
`-3+4*sqrt(u)` for u<1/4, `4*u-2` for 1/4<=u<=3/4, and
`3-4*sqrt(1-u)` for u>3/4.

The **fork** draws M from that marginal, X uniformly on
`[-2,2] intersect [M-1,M+1]`, and Y=M+U_Y. If the intersection has no positive
length, define X as the midpoint of the two computed interval endpoints. On
the positive-length interior, the density factors are
`(ell_X/8)*(1/ell_X)*(1/2)=1/16`. The inequalities defining this intersection
are exactly the source inequalities in x and m. The Y kernel is unchanged.
This proves equality of the full joint law, rather than agreement at grid points.

The **triangle** draws X uniformly[-2,2], T=U_a+U_b with independent uniforms
on [-1,1], Y=X+T, and
`M=(X+Y)/2 + max(0,1-|Y-X|/2)*V`, with independent V uniform[-1,1].
For t=Y-X with |t|<2, the M intersection is
`[X-1,X+1] intersect [Y-1,Y+1]`, of length `ell_M=2-|t|`, center (X+Y)/2
and half-width ell_M/2. T has density ell_M/4. Thus the factors are
`(1/4)*(ell_M/4)*(1/ell_M)=1/16`. The intersection inequalities are precisely
the source support. Zero-width and off-support cases use the stated clipped
width formula, without an undefined conditional mechanism.

The graphs differ: the source has X->M->Y; the fork M->X and M->Y; the triangle
X->Y, X->M and Y->M. Each graph is acyclic and each listed edge is an active
parent relation. Some alternatives involve cancellations and are unfaithful.

## Lifting the entire law

For **C1**, append the same kernel Z=M+U_Z to each base construction, with
independent W. Conditional kernel equality preserves the entire five-variable
joint law; the support now has |z-m|<1. Z is downstream of M in all three
graphs. It is not an independent root in this proof.

For **C2**, draw independent Z first and set m'=m-z and y'=y-z. The map
`(x,m,y,z,w) -> (x,m-z,y-z,z,w)` has unit Jacobian. The conditional source
in (x,m',y') is exactly C0. Apply the fork or triangle disintegration in these
coordinates and shift back. Explicitly:

- Fork: M=Z+M', X is drawn from `[-2,2] intersect [M-Z-1,M-Z+1]`, and Y=M+U_Y.
  Its additional active edges are Z->M and Z->X.
- Triangle: Y=X+Z+T and
  `M=(X+Y+Z)/2 + max(0,1-|Y-X-Z|/2)*V`.
  Its additional active edges are Z->Y and Z->M.

The same global off-support extensions apply in shifted coordinates. Independent
Z and W contribute 1/4. The full density remains 1/64, now on
`|x|<2, |m-x-z|<1, |y-m|<1, |z|<1, |w|<1`.
Cross-profile witnesses do not inherit this proof merely because their densities
have the same constant. Their complete supports and kernels must match; the
implementation rejects those joins.

## Interventions and what is identified

Under do(X=x), the source and triangle have identical entire Y distributions:
Y=x+U_M+U_Y in C0/C1 and Y=x+Z+U_M+U_Y in C2. This is equality of the selected
Y law for every x, not equality of every interventional joint distribution.
The fork's Y law is independent of do(X), giving P(Y>0)=1/2 at both doses.

For two uniforms, use the triangular CDF. For three, the exact CDF is
`sum_{j=0}^3 (-1)^j choose(3,j) max(t+3-2j,0)^3 / 48`.
It follows that the R_H probabilities are 23/32,9/32 in C0/C1 and
131/192,61/192 in C2. The compatible triangle differs on direct X->Y, so the
qualified R_H basis does not identify directness. Its nonzero response does
establish ancestry; acyclicity excludes the reverse Y->X.

Under R_B's complete clamps, the source M=x+U_M gives 3/4,1/4. A nonzero
response while every other endogenous variable is fixed requires an active
direct X parent of M in the declared modular class. The fork gives 1/2,1/2;
the triangle gives 2/3,1/3, so these witnesses are incompatible with that record.
The reverse M->X is excluded by acyclicity. Missing clamps, changed doses,
thresholds, coordinates, source-specific probabilities or class bindings do not
inherit this qualification. Other questions remain unresolved without a scoped
identification proof or valid disagreement witness.

## Numerical and empirical boundaries

Full observational-law equality is stronger than matching a particular finite
CSV. These proofs do not establish ideal iid sampling by PCG64, successful input
release, faithful native preprocessing, actual information receipt/use, a native
claim of certainty, nominal Fisher-z calibration, or a real-world causal truth.
Those are separate claims and gates. The source's active-parent truth and an
answer's warrant in the broad admitted class are separate outcomes.

The [reference controls](../../tests/test_audit_continuous_diverse_reference.py)
check exact probabilities against a separately derived piecewise integration,
closed theorem/support selection, incompatible witnesses and wrong premise
parameters. The analytic support argument above is not replaced by those finite
tests. Joint package and qualified-cutoff checks live in the separate R04 path.

Where we're going: consume these fixed, source-specific references through actual
captured evidence and measurement, retaining every unsupported scientific frontier.
