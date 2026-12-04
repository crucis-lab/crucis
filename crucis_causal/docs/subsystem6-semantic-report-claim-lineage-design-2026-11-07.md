# S6 semantic report and claim lineage

DLV-08, DLV-09, DLV-10. 7 November 2026. Design proposal following
[report identity and selection](subsystem6-report-identity-selection-design-2026-11-07.md).
The cases below use hypothetical data and proposed claim roles.

## The contract before rendering

The selected report view declares the claims the report is entitled
to make. Give each material claim a stable key within that view and
bind the exact claim version to its immutable report view. A reporting
role can connect a claim to its successor across releases. A correction,
new scope or changed proof retains distinct exact claim identities.

A claim binds its kind, subject and predicate or quantity, scoped
meaning, value or disposition, evidence basis, cutoff, and authorized
audience and assurance. Exact source references select particular
records or members, with their original package identities and pins.
The basis states the relationship to the source, such as direct
selection, attributed statement or a declared report derivation.
Qualifications and limitations stay attached to the claims they
govern. A scoped gap needs a reason and its actual basis when known.

Keep provenance for the scientific subject separate from provenance
for the report. S6 can select a qualified measurement or finding. It
can also derive a report inventory count or perform an explicit
presentation conversion. A new scientific aggregate, ranking or
verdict needs its own qualified upstream basis. The renderer consumes
the prepared claims and their allowed representations.

## Five worked claims

### Number

Use the six-case name-swap comparison at A2. The authorized number
claim selects the exact S4 result, its qualifying scope and evidence,
and the selected quantity's definition. The value is the exact
rational 3/25. Its meaning is mean directed-F1 difference on the
paired frame, real minus swapped, on the stated scale and under the
named scoring and reference conventions. Bind the intended frame and
actual six eligible pairs, the direction, units and source cutoff.
The display may say 0.12 or 12 percentage points of F1 under a
declared conversion. A relative percentage would require another
quantity. If a qualified enclosure were supplied, bind both
endpoints and its kind. A generic low/high shape supplies no
uncertainty interpretation.

### Verdict

The claim that R1 was met selects the exact S5 assessment and
decision trace, rule revision, tested question, scope and cutoff.
The trace binds the measurement and decisive clause, with the
inclusive threshold 1/10. A separate claim can state that
registration remains unresolved at A2. The number and verdict may
appear on the same row. Their lineage shows which role supplied
each part. If a different exact result of 0.0996 displays as 0.10,
the selected S5 threshold miss remains the verdict and the
presentation should make the rounding visible. A held assessment
supplies a claim about the hold and its reason.

### Attributed statement

An authorized public S5 handoff may say the audit team reported
that the threshold was met at A2. Bind the exact outward statement,
the attributed issuer, its approved text and scope, the permitted
cutoff and the disclosed assurance. A quote needs the authorized
source text and exact excerpt. A paraphrase needs an allowed
rendering with the same attribution and scientific limits. An
integrity or issuer check can be named at its actual scope.
Independent verification of the underlying decision requires the
corresponding proof and access. Protect private locators, digests
and evidence existence where the policy requires it.

### Coverage count

An internal request has six expected finding roles. A selected
coverage ledger records two decisive verdicts, one completed
inconclusive decision, one evidence hold, one unrun control and one
inapplicable control. A report derivation can state **6 of 6 roles
accounted for** and **3 completed decisions**. Bind the exact
authorized roster, one disposition per role, cutoff, counting policy
and included keys for each count. Define the numerator and
denominator when a proportion is shown. A repeated appearance in
a table or chart still represents the same role. If the roster is
unresolved, a visible count remains descriptive and total coverage
stays open. A public summary can have its own closed roster. Its
denominator speaks only about that declared public scope.

### Chart

A proposed correction chart compares the A2 report's 0.12 and the
later corrected 0.09 for the same six-case scope, quantity, scale and
control direction. Bind each mark to the corresponding exact
number claim and cutoff and bind a rule reference line to R1's
threshold claim. Bind the comparison or revision relationship
and label it as an evidence correction over the same cases. The
two marks do not establish two independent trials.

Before rendering, the chart specification fixes the marks and
series, axis quantities, units, transforms, order and any uncertainty
encoding. A missing or held point gets an explicit gap representation.
Any derived chart statistic needs a permitted claim with its own
lineage. A legend, caption or accessibility description that
states a material claim references that same semantic claim.
Pixel coordinates, row positions and visual styling identify
presentation locations and provide no scientific basis by themselves.

## Where lineage attaches

Bind lineage once to the semantic claim and later bind each visible
occurrence to that claim. A verdict in a table and in a summary has
one exact decision basis and two presentation locations. A table
cell can render several claims, such as an estimate, its enclosure
and the scope label. Preserve their distinct identities. A chart
can combine several qualified claims and its own declared comparison
relationship. Keep the graph from claims to evidence acyclic.
Navigation across releases can retain earlier claims without
changing their original proof.

The strongest simpler alternative is to pin a finished report and
list source files at section level. That can establish file identity
and some attribution with less work. A claim-level map costs more
structure and verification, and prevents visually similar numbers,
verdicts and attributed statements from inheriting one another's
evidence or audience scope.

Reuse the [S4 measurement support account](s4/release-review-2026-11-05.md)
and the [S5 finding and handoff scope](s5/release-review-2026-11-06.md).
Next, review rendering and traceable presentation. Specify how
tables, text, charts and machine-readable artifacts cite the
semantic claims, how rounding and omission are recorded, and
how a verifier detects a rendering that changes meaning.
