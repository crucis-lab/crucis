# S6 report identity and selection

DLV-08, DLV-09, DLV-10. 7 November 2026. Design proposal following the
[S6 opening review](subsystem6-reporting-certification-structure-design-2026-11-07.md).
The examples use the hypothetical name-swap finding from S5. Exact
record and version forms are for later review.

## Identities at different levels

| Identity | What it fixes | When it changes |
|---|---|---|
| Report series | An optional editorial lineage, such as one system's audit summary | A distinct reporting purpose or ownership may warrant a new series. A series supplies navigation and author attribution. |
| Report request | A pinned reporting purpose, requested subject and sections, expected coverage, intended audience and selection policy | A different audience, requested scope or selection policy needs its own exact request or linked revision. |
| Selected report view | One request and exact selection at a named evidence cutoff, including scoped claim identities, dispositions and authorized proof | A different cutoff, selected basis, audience or material claim creates a new view. An equivalent render can share the exact view. |
| Artifact and release | Each render has its own exact byte identity and format. A release pins one authorized report view and an exact inventory of distributed artifacts and associated certificates. | Changing delivered bytes or the release inventory needs a new exact release. A released URL can resolve to a particular release or to a separately managed pointer. |

Reuse the same pinned upstream assessment reference wherever authorized.
That does not make a private and a public report the same view. A
selection identity answers what the report asserts and from which
evidence. A release identity answers exactly what was distributed.
The recorded evidence cutoff, the time the report was built and the
time it was released are distinct. A late release of the same selection
can still describe an earlier cutoff.

## Selection and completeness

Before preparing the report, pin the reporting request and its
expected coverage. For a systematic report, enumerate or bind the
required questions, scopes and report roles. For a summary, define
what the summary promises to cover and what material omissions require
an explicit disposition. The selected evidence includes exact
assessments or authorized handoffs, plus descriptive upstream evidence
where needed. Preserve the scope, rule, cutoff and assurance for each
selected item. Multiple source views can carry distinct frontiers.
Any common-cutoff or pooled claim needs support across those views.

Within the authorized expected coverage, resolve each requested role
to a supported claim, an attributed statement, a typed gap, or an
explicit authorized exclusion. An open dispute can be shown as such
when authorized. A known held finding occupies its requested role.
An unresolved inventory limits any claim about total coverage.
Where a public policy protects the existence of a private finding,
even a placeholder, count or exclusion can disclose it. Define and
attest the outward coverage with public roles and permitted claims.

Completeness has separate dimensions:

- **Coverage.** Every expected role within the declared report scope
  is accounted for, or the report names the limits on that account.
  A hold or inapplicability can complete a coverage row.
- **Support.** Each presented claim has the kind of evidence and
  verification it advertises. A faithful report of a gap can be
  complete at its scope while the underlying scientific question
  remains unresolved.
- **Release.** The promised artifacts and their bindings are accounted
  for. A missing required appendix, source map or certificate holds
  the corresponding release claim even when the semantic view is ready.

Recommended selection is an explicit, pinned policy. It can use an
exact list or deterministically select an eligible current assessment
as of a pinned cutoff. Keep its selected and omitted dispositions
within the permitted view. An automatic latest-successful strategy is
simpler, but can hide a newer hold or dispute. An exact earlier report
can be selected for a dated historical view. A current report needs
supported current selection. A generic renderer cannot settle a
dispute, pick a winning rule or change the intended comparison.

## One finding in three reports

| Report | What it contains and what counts as complete |
|---|---|
| **Private review at A2** | The request covers the six-case names-only comparison under R1. The view binds the exact qualified drop of 0.12, the inclusive 0.10 rule, its meet, and the unresolved registration status. An authorized reviewer can inspect the six-pair frame and the decisive evidence. A privately requested registration section is complete if it records the unresolved status and its basis. It is still unresolved as a scientific or provenance claim. |
| **Dated public summary of A2** | A separate request and authorized view disclose the attributed 0.12 and that it met the named rule, with the approved scope, cutoff and assurance. If the case identities or cohort size are restricted, the public view carries only the permitted description of scope and preserves the exact correspondence privately. It is complete for the declared summary when all public roles and verification limits are represented. Its publication date is distinct from the A2 evidence cutoff. |
| **Corrected release at C** | A qualified alignment correction changes the mean to 0.09 and the same rule now misses. A new internal view selects C, binds the supported correction to A2 and preserves its own cutoff. A new public release requires its own authorization and can state the new aggregate or only a permitted supersession notice, depending on disclosure. A previously authorized A2 release can remain a dated historical report when permitted. Its presence supplies no evidence of current status. |

If the correction only invalidates the earlier alignment, a current
review can show retracted support and a held replacement. If only a
late registration receipt arrives, the new report view can update
that status while selecting the same exact decision. If only layout
or file format changes, the same selected report view can support a
new artifact, with its own byte pin and release binding.

If two independent views disagree, identify whether they used different
rules, populations, or evidence. Preserve the exact scopes. A current
selection may withhold a single verdict while authorized comparison
reports both. If the reporting charter requests a cross-system
comparison, bind the eligible set and qualified comparison; the act
of listing all systems does not establish that they can be ranked.

Reuse [S5's exact selection and history](../finding/history.py),
its [audience handoff design](subsystem5-decision-history-s6-handoff-design-2026-11-05.md),
and the [S3 cutoff, publication and pointer model](subsystem3-operational-contract-closure-2026-11-03.md).
The proposed separation costs an extra request, selection and release
binding. It preserves useful reporting lineages while making a change
of audience, scope, evidence or distributed bytes identifiable.

Next, review the semantic report and claim lineage. Use a number,
a threshold verdict, an attributed statement, a coverage count and
a chart to decide what each must bind before rendering.
