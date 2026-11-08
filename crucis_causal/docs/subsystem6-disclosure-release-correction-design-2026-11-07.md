# S6 disclosure, release and correction

DLV-08, DLV-09, DLV-10. 7 November 2026. Design proposal following
[S6 certificate and scoped verification](subsystem6-certificate-assurance-design-2026-11-07.md).
The release and recovery examples are hypothetical.

## What a release authorizes and fixes

Start with one approved audience view, the purpose of the release, its
required verification profile and the actual destination. Freeze an
inventory of the exact artifacts, maps, certificate, and any separately
bound assurances to be delivered. Each required member has an identity,
role and byte pin. Permitted optional items are listed only if included.
Bind the inventory to the exact view, cutoff and release identity. A
published archive and a mutable current entry are separate selections.

Check audience closure over the complete delivered representation before
publication. That includes names and locators, transitive proof references,
maps, embedded data, metadata, diagnostics, accessible descriptions, and
any promised status feed. A projected row inside a file that also contains
private rows still distributes those private rows. An authorized public
view uses its own safe artifacts, references and verification scope.
When even existence is restricted, omit the item from the outward view
and its inventory without a revealing placeholder or denominator. Keep
the privately authorized correspondence separately. The destination must
actually enforce the allowed audience where access is restricted.

For example, suppose the public A2 profile requires a summary, its map and
a certificate. The private reviewer package includes the six-pair data
and decision trace. Public staging uses only the approved public members.
If the map is missing, withhold the release under that profile. An
explicitly commissioned summary-only profile can have different required
members and state its narrower assurance. It needs its own validated
release binding. A complete summary can still disclose a scientific hold
if the view authorizes it. An incomplete delivery of a required artifact
is a different condition.

## Publication and current selection are separate effects

1. **Freeze and authorize.** Before issuing a write, record the exact
   release, inventory, audience, destination and stable operation identity
   with the applicable authority. Read, prepare, publish and advance
   current have separate permissions. Recheck the authority at each
   effect boundary. A retry with identical bytes may reuse the frozen
   release subject. Changed bytes or membership require a new identity.
2. **Establish commit.** Stage required bytes in a scope that prevents
   unauthorized visibility. Establish the release commit under the actual
   backend guarantee. A single closed carrier or a manifest committed
   after the required members are established can support a coherent
   release boundary when the destination enforces it. Files at staging
   locations alone do not establish a release commit. If an endpoint
   exposes files before the manifest, record the actual exposure separately.
3. **Advance current if requested.** Resolve the committed target and
   check the current-selection rule and authority for the audience and
   series. Use the exact expected pointer revision where the backend
   supports a revision precondition. Preserve the selection receipt
   separately from the release bytes. A reader pins the resolved target
   and observed revision, and does not follow a moving pointer during a
   verification. A historical release can be published with no current
   update requested.

Reuse [S3's publication and recovery rules](subsystem3-evidence-publication-reconciliation-design-2026-11-03.md)
and [local storage implementation](../execution/publication.py) for exact
commit lookup and revision-checked selection. S3 supplies distinct
operation bindings and effects. S6 supplies release membership,
publication readiness, and reporting selection policy. A local storage
receipt establishes its own destination effect. It does not establish
deployment to a mirror or notification of readers. A value-only pointer
condition can miss an A2 → C → A2 change. The stronger selection profile
requires a revision check or equivalent guarantee.

## Worked recovery from interrupted writes

Start with public A2 selected at revision 7. Assume the corrected public
release C is independently authorized and eligible for selection. Track
the release commit, current pointer and status announcement separately.

| Interruption | Reconciliation | What can be said |
|---|---|---|
| Some C members were written, but manifest commit was never observed. | Look up the original exact release operation at its destination. Resume the same frozen subject only under current authority and a retry contract that can safely handle any delayed original write. A negative lookup alone may leave that write in flight. If the outcome is unknown, retain it as unknown and withhold completion. | Staged bytes or a timeout provide insufficient evidence of a committed release. Exposed bytes, if observed, still count as disclosure. |
| C commit succeeded and its acknowledgement was lost. | Recover evidence against the original identity and expected digest. Validate the exact inventory and distinguish a matching commit from an identity or byte conflict. | A matching commit establishes C's publication at that destination. It does not establish that C became current. |
| C is committed. The pointer write at revision 7 was interrupted. | Query the actual pointer and available operation evidence. If revision 7 still selects A2 and the precondition, policy and authority remain valid, continue through the supported recovery path. If revision 8 selects C, record that observation. Confirm that this writer caused it only if correlation evidence supports that claim. | Release commit, observed selection, and this operation's outcome can have different knowledge states. Seeing C at revision 8 establishes the selected target at the observation time. |
| The pointer now selects D at revision 8. | Preserve both releases and the conflict. Review D under the selection policy before any newly authorized update with a fresh expected revision. | C may remain a valid dated release. A conflict does not justify overwriting D or inferring which scientific assessment is correct. |

If current selection cannot be resolved, report that limit. Avoid serving
an archived result as verified current on the strength of a cached pointer
or a successful archive lookup. A dated URL can still serve its exact
release where availability and access are established. A partial update
across destinations requires destination-specific receipts. The reporting
layer should avoid promising an atomic release across independent stores.

## What a reader of A2 should learn

Preserve the exact bytes of A2 and its evidence cutoff. When permitted,
publish a new immutable correction or supersession record naming the
affected release and claims, the relation and effective scope, and the
authorized replacement or disposition. Use the selected S5 correction or
other applicable basis privately. Distinguish an evidence correction, a
withdrawal without replacement, a registration-only update, a presentation
fix and an unresolved dispute. A chronology or pointer move alone cannot
classify the change or adjudicate competing results.

Serve an independently bound status notice alongside A2, or let readers
follow an authorized status locator. An HTML archive wrapper can show the
notice next to the exact downloadable A2. If it edits the original report
bytes, the result is a different artifact. A reader holding an offline
copy can verify the dated release when its expected pins are available.
Currentness needs an observed status or current-selection source with the
freshness required by its policy. Distinguish an authoritative status query
that found no applicable notice from a failed, stale or unperformed query.
A notice known to the publisher may still be unavailable to a particular
reader. When publication of a notice and current-pointer advancement are
independent, track both and show whichever state has actually been
established. A current result should be advertised only when the required
selection and status checks for that profile are established.
Bind the status check to the selected exact release and the observation
boundary. If selection changes while a reader checks status, the reader
can still verify the pinned dated subject. A fresh current assertion
needs a new observation or a destination snapshot that binds both facts.

### Restricted public correction

Privately, C corrects the aligned result from 0.12 to 0.09 on the same
six cases, changing the R1 verdict from meet to miss. The public audience
may have authority to see only “The A2 summary has been superseded and
should be treated as historical.” In that case publish a new public
notice and certificate scoped to that statement. The public notice has
its own exact identity and can be selected under a status-only current
profile. It carries no private result, cohort size, reason, link or
digest that the policy protects. A2 remains retrievable only where access
and retention permit. Its integrity receipt still shows what was released
at A2, even if its scientific result was later withdrawn.

If the existence of the correction is itself restricted, publish no
revealing status, pointer target, revision metadata or error detail. An
authorized dated A2 archive may remain. Any public current assertion
requires a separately supportable public view. If the current route would
otherwise imply continuing support for A2, withhold that assertion under
the applicable policy and destination authority. Check whether a change
in what the route serves would itself reveal the protected event. If a
destination cannot enforce the approved outward behavior, record the
unresolved distribution issue and withhold the affected assurance.
Withdrawal of a copy's access, deletion, and an announcement are distinct
authorized effects with their own evidence. A status notice establishes
neither removal from other destinations nor erasure of earlier downloads.

## Tradeoff and scope

Replacing one current file in place is operationally simple and familiar
to readers. Immutable releases, revision-aware selection and separate
notices cost more storage and reconciliation work. They let a reader
recover exactly what was released, distinguish a published correction
from a selected one, and see the limits of a restricted public update.
Reuse the [S5 audience handoff](subsystem5-decision-history-s6-handoff-design-2026-11-05.md)
and the [S6 report identity rules](subsystem6-report-identity-selection-design-2026-11-07.md).
Exact release envelopes, pointer and status interfaces, and the supported
destination profiles remain open.

## Where we’re going

Consolidate the six S6 responsibilities into the minimum account and
conditional records. Check full private, attributed public, corrected,
and interrupted-release examples against candidate support profiles.
Identify the guarantees and evidence required for each profile, the
limits carried by an archive or status-only view, and any gaps to resolve
before bounded serialization and interface design.
