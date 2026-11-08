# S6 minimum account and support profiles

DLV-08, DLV-09, DLV-10. 8 November 2026. Consolidated design proposal.
The cases are hypothetical. Profile names are design handles.

This consolidates [identity and selection](subsystem6-report-identity-selection-design-2026-11-07.md),
[claim lineage](subsystem6-semantic-report-claim-lineage-design-2026-11-07.md),
[presentation](subsystem6-rendering-traceable-presentation-design-2026-11-07.md),
[certification and verification](subsystem6-certificate-assurance-design-2026-11-07.md),
and [disclosure, release and correction](subsystem6-disclosure-release-correction-design-2026-11-07.md).
These responsibilities group the contract. Wire record boundaries and
profile identifiers follow a separate review.

## The minimum depends on what exists

**Preservation floor.** An incomplete or historical source can be retained
with its capture or import identity, attributable origin, actual captured
content or pinned reference, extent and gaps, capture boundary, and read
scope. A known missing artifact can have a declaration with its basis.
Only actual captured bytes receive a capture pin. The import time gives
no evidence of the original authorship or report cutoff. An old report
with unknown scope can remain an attributed historical object.

**S6 request and selection account.** A new reporting request needs an
exact identity and origin, purpose and subject, intended audience,
expected roles or coverage boundary, selection rule, cutoff requirement,
and requested support profiles. A selection assessment binds that request,
its actual examined basis and evidence frontier where established, and the
disposition and known limits. An unresolved request can stop at a selection
hold with an explicit basis. It has no fabricated view, artifacts or
publication state. An authorized held-status report is a separate selected
view that can truthfully present the hold as its subject.

**Scoped selected report view.** Once a selection supports a view, bind
the exact immutable view to its request, selection basis and actual
cutoff or source frontiers. Establish the audience, outward scope,
disclosure basis and limits. Account for the requested roles within
the authorized scope as selected claims, typed gaps, or permitted
exclusions. Each material claim carries its own exact identity, kind,
subject, value or disposition, scope, qualified source relationship,
cutoff and necessary qualifiers. A report derivation such as coverage
also binds its counting rule and roster. A limited inventory can support
an explicitly scoped view while withholding total coverage. A legitimate
empty scope needs its own declared boundary and basis. An unknown roster
cannot justify a zero denominator.

Keep five questions independently answerable in an account. What was
requested? What did the selection establish? Which representations and
assurances were checked? Which destination effects occurred? What was
observed about current status? Each answer may have a different scope or
time. The report's evidence cutoff, later verifier observations, commit
receipts and pointer observations retain their own identities.

## Records required only when the subject calls for them

| Trigger | Required conditional account |
|---|---|
| Direct scientific claim, finding, or report-level derivation | Exact qualified S1–S5 basis for the claim. A number binds quantity, units, scope, uncertainty kind and alignment as applicable. A verdict binds the rule, decisive evidence and cutoff. Registration needs its own basis. Counts bind a role roster and definition. |
| Attributed claim or external assurance | Exact permitted statement, issuer, attribution relationship, scope, cutoff and disclosure authority. Issuer authentication or independent review needs evidence appropriate to that specific assertion. |
| Material representation | Presentation profile and plan, allowed transforms and qualifiers, artifact identity and bytes, occurrence map and expected coverage. A fidelity claim needs an observed check of that artifact and plan. Each independently delivered excerpt has its required context. |
| Certificate or check receipt | A certificate binds exact subjects, dependencies, methods, comparison rules, required checks and limits. A receipt binds what the verifier actually examined, under what access and authority, when and with what outcome. Replay adds the frozen basis, actual occurrence and scoped comparison. |
| Release to a destination | Approved projection and destination, closed inventory for the release profile, required readiness checks, authority and exact frozen intent. If issued, record or reconcile the outcome against the original operation. A release claim needs evidence of a matching commit. Record observed disclosure separately when bytes were exposed without a release commit. |
| History, status or correction | Exact permitted subject and affected scope, relation type, qualified basis and authorized replacement or disposition where relevant. If the replacement is restricted, a public notice can bind an authorized status statement and the public predecessor while omitting the private target. |
| Current route, availability or access change | Current selection needs the actual destination, namespace and revision or equivalent condition, eligible committed target, and appropriately fresh selection and status evidence. Availability, revocation and deletion use separate scoped observations or effects. |

An unknown outcome after an issued action needs an explicit state and
reconciliation basis. Leave an unrequested operation outside the plan.
Keep unsupported, unavailable, contradicted, and unfinished checks
distinguishable. Audience withholding applies to a particular outward
view. It can remove even a role identifier when existence is protected.

## Proposed profile matrix

Use composable guarantees. Every profile assessment binds the requested
profile and version, exact subject, audience, cutoff or observation scope,
requirements, actual evidence and limits. Qualification is specific to the
method, format or backend. The same case may establish one profile and
leave another pending. An operation receipt can be valid even when its
effect is unknown. Changing the profile after a failed check needs a
separately authorized request or revision and an honest record of the
earlier result.

| Profile | What it can establish and minimum evidence | What remains withheld |
|---|---|---|
| Preservation | Trace the exact supplied content, origin and capture extent with a supported preservation account. | Original authorship, semantic interpretation, and absent bytes unless established separately. |
| Scoped view | Select a pinned reporting scope and account for its roles, claim basis and gaps under the authorized view. A scoped hold can be a complete report. | Unqualified claims and total coverage of an unresolved inventory. |
| Presentation fidelity | Scoped view plus the named artifact, qualified representation, plan, occurrence map and a successful check of content, qualifiers and coverage. | Fidelity of another artifact or unsupported rendering. Scientific support beyond the view's evidence. |
| Certificate and verification | Bind the named certificate, check plan and subjects. Report integrity, issuer, lineage, decision checks or replay only for the checks supported by actual receipts. Decision and measurement replay each name their own frozen basis and observed comparison. | An unperformed check, inaccessible proof, unbound issuer or a wider reproduction claim. Certificate construction alone establishes its declared binding. |
| Attributed disclosure | Scoped view plus the exact authorized outward statement, issuer and public dependency closure. Claim authenticated attribution only with a qualified issuer check. | Direct proof of the underlying scientific assertion without authorized evidence and a separate check. |
| Immutable delivery | Exact authorized release and closed inventory, required checks under its chosen release profile, and matching destination commit evidence. | Current selection, notices, cross-destination atomicity and future availability. |
| History and status | Exact permitted subjects and supported typed relation or dated status claim. An outward supersession can rely on an authorized attributed statement. An adjudicated correction needs the qualified deciding basis. | Hidden replacement identity and scientific details, unadjudicated disputes, and currentness. |
| Current selection | Eligible committed release or status-only target, authorized selection, observed destination revision and required status under the profile's freshness rule. Operation causation needs separate correlation. | A global or perpetual current claim, notification to readers, or proof of this writer's effect from target observation alone. |

These profiles compose by explicit prerequisite. Scoped view supplies
the view for fidelity, attributed disclosure and an S6 release. A release
can require named fidelity and verification checks without requiring every
check family. Current selection needs established delivery of the target
at the relevant destination. History can be recorded before dissemination.
Replay, authentication, and status publication each require their own
authority when they have an effect. A universal record or a success ladder
would be easier to summarize but would tie unrelated guarantees together.
The proposed matrix costs explicit evidence and limits for each guarantee.

For the worked qualifications, use controlled Markdown and exact JSON,
an authorized outward statement without assuming an authentication
mechanism, and the S3 local immutable store and revision-checked pointer.
Other format and backend qualifications can use the same account and
need their own evidence. Arbitrary prose, native scientific reruns and
public-site delivery are outside these worked qualifications.

## Check the four worked packages

### A. Full private review at A2

The private request names the six-pair comparison, result, R1 decision
and registration roles. The A2 selection binds the qualified S4 contrast
of 3/25, the S5 meet under the inclusive 1/10 rule, and unresolved
registration. Markdown and exact JSON have separate artifact pins and
checked presentation maps. The certificate has distinct check entries
for the measured difference, rule trace and registration status. A
receipt can verify that registration remains unresolved while the result
and verdict are established. A successful qualified measurement replay
can be added with the frozen inputs and actual comparison. If the
reviewer only re-evaluates R1 on the supplied 3/25, record decision
replay. A view delivered to authorized reviewers can add a destination
receipt. A privately prepared artifact alone leaves delivery unclaimed.

### B. Dated public A2 summary

The public request has its own role roster and selects the permitted
statement that the audit team reported 0.12 and a meet under R1. Its
own public view, plan, summary bytes, map and certificate support fidelity
and attributed disclosure. With matching commit evidence, the dated
release supports immutable delivery at that destination. An authorized
issuer check can add authenticated attribution. The public count and
inventory speak only for the public scope. Neither points to the six
private cases, private receipt pins, or the existence of a protected
role. A private replay receipt can support a separately approved outward
assurance statement. Public scientific replay still requires its own
authorized basis and observed check.

### C. Public correction notice with a restricted replacement

Privately, C has a new assessment on the same paired frame with 9/100
and a miss. The public request and view can select just the approved
statement that the exact public A2 summary is superseded. The public
history record binds the earlier public release and the scope of the
status statement. It can carry a certificate and independent delivery
receipt without exposing a private C reference, reason, result or cohort
size. The notice's observation or issuance time adds no evidence to
A2's cutoff. If the notice is actually selected as the current target,
verify current status at that boundary. It establishes the public
status, while a current public scientific result remains withheld. If
even supersession is restricted, the public record contains no revealing
placeholder. Any surviving A2 archive remains dated.

### D. Interrupted release and pointer update

An authorized publisher freezes an exact C release and its required
members. A timeout after issuing the publish action leaves that effect
unresolved. The account keeps the frozen subject, destination, original
intent, available staging or exposure evidence, and lookup state. Its
view, fidelity and certificate may already be established. A matching
commit recovered by lookup can establish immutable delivery. If a
pointer update from A2 at revision 7 loses its reply, an observed
revision 8 selecting C can support the selection
claim once its status is checked. It leaves this writer's causation
unresolved unless the operation is correlated. If revision 8 selects D,
retain the conflict and C's dated commit separately. With neither an
authoritative pointer read nor adequate operation evidence, withhold
currentness and keep the same exact release available for reconciliation.

## Gaps exposed and proposed resolutions

1. **Selection can stop before a view exists.** Preserve a request and
   its scoped hold. A released report of that hold needs an authorized
   view and its own required representation and delivery evidence.
2. **Completeness has distinct subjects.** Account for scientific report
   roles, required verification checks and release members separately.
   A faithful held role can complete a view. A missing required map
   blocks that release profile. An unperformed replay affects the named
   replay assurance, and blocks delivery only if the profile requires it.
3. **Status can be released without a visible replacement.** Let the
   notice bind the authorized predecessor and outward status basis.
   Keep replacement bindings only where authorized. A current status-only
   view has no obligation to invent a current scientific result.
4. **Receipts and current observations answer different questions.**
   Keep delivery and selection observations per destination, and operation
   correlation separate. Later evidence adds a receipt or assessment
   instead of changing old bytes, cutoffs or unresolved observations.
5. **Readiness and delivery evidence arrive on opposite sides of commit.**
   Preflight can check the frozen release's inventory, policy, dependency
   closure and prepared bytes. A receipt about the finished release or
   its destination commit lives outside that release. A profile can
   require the later receipt to establish delivery without making it a
   prerequisite for issuing the commit or a member of its exact subject.

Exact role types, cardinalities and reference forms remain open,
including how declared absence differs from an unresolvable required
reference, and how a withheld outward relation avoids a private locator.
The bounded representation also needs version rules and concrete
compatibility limits for formats, verifier methods and destinations.

## Where we’re going

Pin down the S6 role cardinalities and typed references. Use these four
packages to check which links are mandatory, which are conditional, and
which may be absent under an authorized view. Then work through bounded
serialization, including missingness and version rules, before the
operation and recovery contracts.
