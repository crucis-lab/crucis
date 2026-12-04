# S6 rendering and traceable presentation

DLV-08, DLV-09, DLV-10. 7 November 2026. Design proposal following
[semantic report and claim lineage](subsystem6-semantic-report-claim-lineage-design-2026-11-07.md).
The values and artifacts below are worked examples.

## One semantic view, several presentations

Text, tables, charts and exports start from the same authorized report view.
That view supplies the exact values, dispositions, scope, evidence cutoff and
assurance. Presentation can format, order, group or convert under a declared
policy. A different population, scientific calculation or verdict needs its
own qualified claim. Reusing a claim in a headline, a table and a download
creates three occurrences with the same scientific basis.

Use one common binding for every supported format. A render plan fixes the
view, presentation profile and renderer or template version. Each material
occurrence has a key within the plan, the exact claim or approved presentation
fact it expresses, its role, its allowed transformation and the context it
requires. One cell or sentence can bind several roles. Required context can
live in a heading, table header or caption if the delivered artifact keeps
the association explicit. An independently distributed excerpt needs its
own required context. Static layout and decorative elements need no scientific
claim. A heading such as “All controls passed” makes a material claim.

A delivered artifact has a byte pin and a map from planned occurrences to
locations in those exact bytes. Locations can be bounded spans or text nodes,
row and column keys, chart mark and label IDs, or typed JSON selectors.
The renderer may emit the map. A verifier must check that those locations
resolve to the expected content and context in the delivered artifact.
The release binds the exact artifact and map without requiring either to
include its own digest. Coordinates or array offsets locate an occurrence.
The pinned view and claim reference identify its meaning.

The existing [report builder](../report/build.py) reads Markdown numbers
from the result, and the [recorded-data certificate](../report/certificate.py)
checks stored numbers using JSON pointers and recomputation. Reuse the
single-source and precise-location principles. S6 adds per-occurrence
context, expected coverage, audience closure and a check of the delivered
presentation. Its presentation result has a distinct scope from the
historical certificate result and its numerical tolerances.

## Text and rounding

For the private A2 example, a controlled sentence can say “Mean directed F1
was 0.12 higher with real names across the six paired cases. R1 was met.
Registration remained unresolved at A2.” The sentence binds the contrast
and its frame, the S5 verdict and the registration status separately. The
public A2 summary can carry an attributed statement with its approved
issuer, wording or bounded paraphrase, scope, cutoff and assurance. Omitting
“the audit team reported” changes who is making the assertion. A literal
quote also requires the authorized source excerpt.

Pin numeric display rules by role, including units, exact conversion,
precision, rounding mode and how to indicate approximation. Converting an
absolute 0.12 F1 difference to 12 percentage points preserves the quantity.
“12% better” implies a relative comparison with a different basis. A
threshold check uses the upstream verdict and exact inputs. For a separate
example with an exact effect of 0.0996, rounding to two decimals yields
0.10 while the inclusive 0.10 rule still misses. Prefer “0.0996, below the
0.10 cutoff.” If space requires two decimals, require wording such as
“about 0.10, below the cutoff before rounding” with the exact value
recoverable in the authorized view. Use precision or explicit inequality
when ordinary rounding hides a decision boundary, changes the apparent
direction, or turns a nonzero value into an apparent exact zero. An outer
bound displayed at lower precision needs outward rounding if it is still
asserted as an enclosure.

Start with controlled text and declared formatting. A qualified verifier
can compare the delivered text to an approved template with resolved claim
slots. Arbitrary prose can carry integrity, attribution or scoped human
review. A claim map and a reviewer receipt do not establish automatic
entailment of unrestricted prose.

## Tables and coverage

The six-role private roster has two decisive verdicts, one completed
inconclusive decision, one evidence hold, one unrun control and one
inapplicable control. “6 of 6 roles accounted for” binds the authorized
roster, all six dispositions and the accounting policy. “3 completed
decisions” uses the two decisive cases and the inconclusive one. “Six
completed decisions” would fail even if all six source rows were pinned.

Use stable row keys and typed columns with bound headers. The expected
rows and required cells come from the plan and its declared coverage.
An omitted detail row needs an allowed omission with the required summary
or explanation in that view. A repeated row in a second table still
represents one role. Reordering rows preserves meaning when the plan
allows it. Swapping the paired-condition labels changes the contrast.
Render a held value as “Held — reference evidence unavailable” when
that reason is supported and disclosable. A compact glyph needs a bound,
accessible explanation of its typed disposition. A blank or zero would
erase the distinction among held, unrun and inapplicable.

## Charts

A two-mark chart can show A2 at 0.12 and C at 0.09 with a reference line
at 0.10. Bind each mark to its own claim and cutoff, and bind the line to
the exact R1 threshold. The axis identifies mean directed-F1 difference
and its direction. The chart labels A2 and C as assessment revisions over
the same paired cases. “Performance over time” implies a different
comparison. An explicit gap can represent a held point when permitted.
Placing that point at zero or connecting across it could imply a measured
value or uninterrupted sequence.

The plan fixes data marks, quantity, unit, axis transform and domain,
order, reference marks, legends and uncertainty encodings. A qualified
utility enclosure of [0.08, 0.16] can use an interval glyph labeled as
an outer bound. The same glyph labeled “95% confidence interval” fails
fidelity. Titles, legends, captions and accessible descriptions carry
the same claim bindings as the visual marks. The profile also needs rules
for encodings that visually distort a comparison, such as clipped marks
or a bar baseline that exaggerates differences.

For strong assurance, verify a declarative chart and its delivered
realization under a qualified renderer or structural verifier. Validating
the source chart spec alone leaves open whether the delivered graphic
matches it. An arbitrary raster or hand-edited slide can have a byte pin
and scoped review without a machine-verified mark-to-claim mapping.
Exact reproduction of rendering also needs a pinned environment and
its own check. A verified chart grammar gives no blanket guarantee
about layout in every browser or client.

## Machine-readable views

An exact JSON projection for the rounding example carries the claim
identity, exact 249/2500 value, quantity and units, cutoff and disposition.
If it also carries a two-decimal string, keep it in a display field with
the relevant format policy. The verdict has its own claim reference.
Replacing the exact field with 0.10 fails fidelity even if the presentation
field is correct. A withheld row carries a typed disposition and approved
reason. An export may use a declared null convention for an absent value
when a required status field distinguishes the reason. Neither missing
nor withheld is an implicit numeric zero.

A flat export can be qualified as a narrower projection with explicit
keys, columns, units, escaping, value and gap grammar, and supported
scope. Duplicate or ambiguous keys fail resolution. An export that drops
required scope or dispositions cannot claim to be the complete machine
view. Downstream consumers should be able to find the meaning without
relying on the row's current ordinal or Markdown formatting.

## Verification and failure boundaries

1. Resolve the exact authorized view, plan, profile and artifact/map pins.
   Check the supported format and whether all released components are
   authorized for that audience.
2. Resolve each mapped occurrence in the delivered artifact and check its
   role, exact claim or presentation fact, allowed transform and required
   nearby or structurally linked context. Use deterministic reconstruction
   or qualified structural comparison for the selected profile.
3. Independently check coverage in both directions. First compare the plan
   against the view and the declared scope of the projection. A plan
   cannot silently remove a required role or qualification. Every required
   occurrence then needs a realization or an authorized omission where the
   view permits it. Every material slot in the supported output needs a
   binding. This catches both a deleted held row and an added unsupported
   headline. Refuse ambiguity where the selected profile cannot enumerate
   and check those slots.
4. Check the outward artifact and its companions as one audience boundary.
   Private roster items or identifiers must not reappear in a denominator,
   chart tooltip, alternate text, embedded source, download, metadata or
   map when the public view does not authorize them. A public scope can be
   complete on its own terms. An audience check can establish closure over
   the supported representation and its declared components. Unmodeled
   embedded content needs a narrower profile or withholding.

A re-pinned artifact with an altered label can pass byte integrity and
fail fidelity. A faithfully rendered public attribution can pass scoped
presentation verification while the underlying verdict remains
independently unverifiable to that audience. Report integrity, fidelity,
upstream proof verification and any replay separately, scoped to the
checked view, artifacts and profiles. A supported but mismatched
presentation has failed a check. An unsupported format or inaccessible
proof leaves the corresponding check unavailable or unperformed.

Whole-file pins with a source list are the strongest simpler alternative.
They accommodate arbitrary formats and are cheaper to maintain. They
cannot distinguish an accurate file from a newly pinned file with a
misleading label or dropped qualifier. Separate format-specific semantic
pipelines make custom rendering easier and let definitions drift across
exports. The proposed common binding keeps scientific policy shared and
requires format-specific checks only for realization. Exact profiles,
selector forms and layout tolerances remain design decisions.

## Where we’re going

Define the S6 certificate and verification account. Walk through what a
certificate can assert for exact artifact identity, semantic presentation
fidelity, qualified upstream evidence and replay, including a public
attribution and a corrected release. Pin the subjects and dependencies
of each assertion and distinguish failed, withheld and unperformed checks
before choosing the bounded package forms.
