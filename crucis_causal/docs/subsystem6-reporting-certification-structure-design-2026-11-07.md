# S6 reporting and certification

DLV-08, DLV-09, DLV-10. 7 November 2026. Opening design proposal.
The responsibility boundaries and worked cases are for review. The
certificate contract, initial formats and support profiles are open.

## Responsibility

S6 turns an authorized selection of audit evidence into an intelligible,
traceable report and a scoped certificate. A report says what the audit
established, where it applies, and what remains unresolved. A certificate
identifies the exact report and evidence claims it binds, the verification
procedure and the available proof for each claim. Verification returns
what was checked and the result at the verifier's actual access scope.

S5 supplies selected findings, decision and registration status,
history and disclosure limits. S1–S4 can supply authorized identity,
execution, population or measurement evidence for descriptive reporting.
A claim about a finding still follows the S5 decision path. S6 owns the
faithfulness of selection, presentation and certificate binding. It
consumes qualified upstream evidence for scientific decisions. S7 tests
the auditor against known faults and controls, including whether those
findings survive the reporting path faithfully.

## Proposed responsibilities

1. **Report identity and selection.** Specify who the report is for,
   what it covers, the cutoff, and how it selects exact assessments and
   descriptive results. Distinguish a dated release from a mutable
   pointer to the currently selected release. Retain relevant gaps and
   conflicts in the selected scope.
2. **Semantic report and claim lineage.** Bind each material claim to
   its subject, scope, exact source, cutoff and assurance. Keep units,
   denominators, control direction, uncertainty type, and applicability
   with the result. Identify eligible comparisons explicitly. A round
   report can include several populations or regimes in separate sections
   while comparative claims require compatible scopes or a qualified
   comparison. A report-level count or conclusion needs its own
   authorized derivation and coverage rule.
3. **Rendering and traceable presentation.** Render human and machine
   views from the same selected semantics. Map material text, numbers
   and visual encodings to stable claim identities. Record presentation
   conventions such as rounding, units and disclosure. Summary wording
   carries the conditions that make the statement true.
4. **Certificate construction.** Pin the exact report view and released
   artifact bytes, relevant protocol and procedure versions, authorized
   dependencies, and the verification method and expected result for
   each scoped claim. Separate content integrity from issuer
   authentication. Detached receipts or signatures can pin the finished
   objects without introducing self-reference.
5. **Verification and receipts.** Distinguish checking bytes, checking
   evidence lineage, checking presentation fidelity, independently
   replaying a decision or measurement, and verifying an attributed
   assurance. A reader can have evidence for some checks and lack it
   for others. Verification declares its actual access, methods,
   comparison conventions, outcomes and limits.
6. **Disclosure, release and correction.** Bind exactly the audience
   view being released. Reuse S3 authority, immutable publication and
   pointer reconciliation. A correction produces a new release and
   cites the supported history at an authorized scope. Earlier
   versions retain their content and cutoffs.

## Worked boundary

Take the six-case name-swap example from the
[S5 handoff design](subsystem5-decision-history-s6-handoff-design-2026-11-05.md).
An internal report at cutoff A2 can state that the measured drop was
0.12 and met the inclusive 0.10 rule, with registration unresolved.
An internal correction at cutoff C can show the qualified 0.09 and
its threshold miss and link the alignment correction. The earlier
report still represents its own cutoff. If the only new evidence is
a receipt establishing timely registration, update the registration
claim and preserve the exact decision it refers to.

The public audience might be permitted to see only a dated attributed
statement, the disclosed scope and the aggregate. Its certificate can
pin those bytes and identify what is independently checkable. A public
reader may establish artifact integrity while the underlying replay is
unavailable. An authorized private verifier can perform a wider check
under its own evidence and access. The public report does not acquire
that wider verification claim automatically.

Two presentation checks are especially useful:

- A stored exact result of 0.0996 displays as 0.10 at two decimals.
  The verdict still follows the exact value. Show enough precision or
  explain the rounding so the rendered result and verdict make sense.
- A qualified utility enclosure [0.08, 0.16] can support a completed
  inconclusive decision at 0.10. Its label and source keep it distinct
  from a sampling interval. A four-pair description from a held
  six-case finding stays visibly scoped to the four observed pairs.

## Foundations already available

- [Legacy report builder](../report/build.py) renders a structured
  audit result as JSON and Markdown, writes the certificate, and checks
  the declared regime rule before ranking. Its presentation follows
  the historical audit layout and vocabulary.
- [Legacy certificate and verifier](../report/certificate.py) pin the
  protocol, system, battery, run manifest and report numbers and
  findings. Verification checks the body hash and input-file hashes,
  recomputes the recorded audit, and compares numerical values and
  verdicts with its historical rules. Its existing certificate and
  verification receipt retain that scope.
- [S5 release evidence](s5/release-review-2026-11-06.md) supplies exact
  decisions, typed holds, registration and history, attributed and
  direct assurance paths, and a verified audience handoff. The recorded
  compatibility gate provides historical numerical and verdict evidence
  separately from fixture qualification.
- [S3 publication controls](subsystem3-operational-contract-closure-2026-11-03.md)
  and [S4 replay](s4/b08-reproduction-implementation.md) supply scoped
  storage, retrieval and replay mechanisms. They establish only the
  effects and checks their receipts actually cover.

## Important design choices

| Choice | Proposed direction and strongest alternative | Cost and failure addressed |
|---|---|---|
| Report representation | Bind one typed semantic report before rendering each format. The simpler alternative is for each renderer to build its own report directly from findings. | A shared representation adds a contract. It keeps narrative, machine rows and charts on the same scientific scope. |
| Verification claims | Use scoped check results for integrity, lineage, fidelity, replay and attributed assurance. A single certificate pass flag is easier to display. | Readers need a short summary plus check detail. It keeps a verified digest from being read as independently reproduced science. |
| Presentation trace | Give material claims stable identities and keep presentation bindings distinct from display offsets. Exact output bytes still receive their own pins. The simpler alternative is a digest of the finished file with whole-report sources. | Per-claim mapping adds work. It lets a reader trace a statement through reordered tables, summaries and format changes. |
| Audience | Freeze separate authorized views for different audiences. The simpler alternative is to hide selected fields in the renderer over a single underlying report. | Multiple views require closure checks. This prevents leakage through an identifier, digest, diagnostic, embedded artifact or proof dependency. |
| Release history | Preserve immutable versions and explicit correction links, with separate authorized pointer advancement. The simpler alternative is to overwrite the current report. | Readers must choose a release or cutoff. They can recover what was said before a correction and see what the current view supports. |

The next review should start with report identity and selection. Use
the same finding in a private evidence review, a dated public summary
and a corrected release. Decide when they share an identity, when
they need separate identities, and what completeness means for each.
