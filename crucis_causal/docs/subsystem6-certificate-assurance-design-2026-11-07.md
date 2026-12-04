# S6 certificate and scoped verification

DLV-08, DLV-09, DLV-10. 7 November 2026. Design proposal following
[traceable presentation](subsystem6-rendering-traceable-presentation-design-2026-11-07.md).
The examples use hypothetical reports and verification outcomes.

## What the certificate binds

A certificate declares the exact subject and the checks a reader can
attempt. An issuer may attest to an explicitly scoped statement. A
verification receipt records what a particular verifier actually checked.
Keep these roles distinct even when the publisher and first verifier are
the same party. The expected result in a check declaration is an input to
verification. A receipt needs an observed result or a reason it could
not obtain one. Any claim of independence needs a stated basis.

The certificate pins the authorized report view, its evidence cutoff and
scope, and the exact artifact, plan and map versions it covers. It states
the audience and release profile. Each check selects an exact subject,
such as the public Markdown and its map or the private verdict and its
decision trace. It declares the verification method and version, the
relevant dependencies by role and exact pin, the comparison criterion,
and any checks it relies on. A replay declaration also specifies the
frozen original and permitted replay basis. An outward certificate may
declare a public limit without naming or committing to protected evidence.
Bind expected values to their authorized source. A verifier independently
evaluates a declared criterion against its observations, so a certificate
cannot choose a weaker tolerance after seeing a replay discrepancy.

Keep the dependency graph acyclic. The report, plan and map can be
constructed first. The certificate then binds them, and a detached
publication manifest can bind the finished certificate and other release
members. A detached issuer signature or authorized channel can authenticate
the appropriate exact subject under a stated trust policy. A verifier
receipt pins its actual inputs, and can be included in a later verification
package. A receipt about the final release cannot also be a required member
of the exact release it checks. Human or machine output may carry a locator
or prior release reference where authorized. A mutable pointer is resolved
once and its observed target recorded before any checks on that target.

## Which checks can be established

| Check | Subject and criterion | Scope of a pass |
|---|---|---|
| Artifact integrity | Compare the exact delivered members with the expected pins and inventory for the selected release. | The checked bytes match the declared release. The source of the expected pins determines whether the check is anchored to an authoritative release or only establishes agreement with a supplied manifest. |
| Issuer authentication | Verify the issuer binding over the exact certificate, release or statement using the declared trust basis. If the policy requires status or timing evidence, pin that evidence too. | The named issuer can be attributed that exact assertion under the specified policy. A verified signature supplies no measurement or decision check. |
| Presentation fidelity | Verify the authorized view, plan, qualified format and exact realization, including the allowed transformations, labels, coverage and omissions. | The named artifact faithfully presents the checked view at the specified profile. A pass for JSON alone supplies no fidelity check on the chart. |
| Upstream evidence and decision basis | Resolve the exact, authorized claim lineage and check the required S1–S5 records and procedure constraints. For a finding, inspect the applicable S5 rule, decision trace, qualifying premises, population and cutoff. | The named claim has the required basis at the checked scope. Distinguish a resolved link or validated record from a check that its contents meet the claim's premises. |
| Replay | Execute the specified calculation or decision procedure on the frozen, admissible basis, record the observed outputs, and compare the declared roles using the pinned criterion. | The selected computation or decision reproduced under that criterion. A score-only replay, a replay that rederives a mask, and a decision replay on supplied measurements cover different roles. None of these records a new native trial. |
| Attributed assurance | Verify the exact outward assertion, its authorized disclosure, attributed issuer and permitted statement scope. Authenticate the issuer if the assurance profile requires that check. | The statement can be traced to the specified issuer and the public report represents it faithfully. Its underlying result has independent evidence only to the extent checked separately. |

A fidelity pass can coexist with an upstream failure. A validated
threshold miss is a scientific disposition and can itself receive a
verification pass. A narrow replay can agree when a separate lineage
check still lacks proof that the frozen inputs cover the intended frame.
If a check depends on another check's success, an unmet prerequisite
blocks that check. Sibling checks with satisfied prerequisites can proceed.
Verification cannot broaden a claim beyond the selected cutoff or evidence.

## The verifier's account

Each receipt pins the exact certificate and check identity, evaluated
subject, method and verifier version, actual dependency pins resolved,
comparison settings, observation or diagnostic, and verifier context.
Record the observation time separately from the report's evidence cutoff,
publication time and any issuer time claim. Record the access scope and
the authority for any active replay. A request for verification authorizes
only the actions permitted by the selected policy and execution authority.
Publish a separately authorized projection when the full receipt includes
protected diagnostics, dependency identifiers or access details.

Distinguish outcomes from coverage of a requested check plan:

- **Passed or failed.** The check obtained the observations required by
  its criterion. A digest mismatch or a qualified replay discrepancy is
  a failure. A checked claim can be a faithful account of a hold.
- **Unavailable.** A prerequisite was missing, access was denied, or a
  method or artifact format lacked supported verification. Preserve the
  actual reason privately where allowed. If the criterion itself requires
  member presence and the inventory proves that member absent, the
  completeness check fails. Further checks needing its bytes are blocked.
- **Unperformed.** A check was outside the requested plan, declined, or
  deliberately skipped. An interrupted or errored attempt needs its own
  execution disposition and any usable observations. It yields no verdict
  for an unfinished check.
- **Withheld.** The audience may receive only the authorized statement
  about scope or availability. Withholding is a disclosure decision. It
  leaves open what a private verifier attempted or concluded.

A required check that did not pass leaves the corresponding assurance
unestablished. Optional checks can leave a narrower assurance established.
A summary can say “public artifact integrity and presentation verified”
when those are the actual checks. A profile can have a completion summary
only against its named required checks. Resolve those requirements from
the pinned profile and claim scope before running the checks, so the
issuer cannot drop a required check from the summary after it fails.
Keep older receipts when later
access or a retry enables a new attempt. If two comparable receipts
disagree, preserve both with their actual inputs and methods and flag the
conflict until reconciled. A missing-input receipt and a later successful
receipt explain a change in availability. They do not form contradictory
scientific findings.

## Three worked certificates

### Private review at A2

The view selects the six-pair, real-minus-swapped directed-F1 difference
of 3/25, the S5 meet under the inclusive 1/10 rule, and unresolved
registration at A2. The certificate binds those claims and the Markdown
and JSON releases to the exact view, pins the selected measurement and
decision traces, and declares separate fidelity, decision-basis and replay
checks. Suppose the reviewer checks the files and bindings, verifies the
decision trace against the exact S5 rule and qualified measurement, and
independently reruns the recorded-data calculation on the same frozen
basis. The scoped checks can pass with the same exact number and meet.
The status claim remains “registration unresolved at A2.” If only the
decision was rerun on the already supplied 3/25, label it decision replay
and leave measurement replay unperformed. No new executions of the
audited causal-discovery system follow from either result.

### Dated public A2 summary

The outward view may say “the audit team reported a 0.12 difference and
that it met R1,” at the permitted scope and cutoff. The public certificate
pins the outward statement and release members, including the public
lineage and presentation map. The public reader can check the bytes and
fidelity to the attributed statement. If a valid, authorized issuer
binding is available, the reader can also verify that attribution under
its trust policy. The underlying measurement and verdict replay remain
outside public verification. The public package carries neither private
case locators nor pins, counts, diagnostic causes or checklist entries
that would reveal protected facts. An authorized private review can
support a separately approved outward assurance that describes what was
checked and by whom. The public reader verifies that assurance at the
scope of the statement.

### Corrected release at C

The alignment correction supports 9/100 on the same paired frame and an
R1 miss. C gets a new view, certificate and artifact pins, and an authorized
correction link to A2. A receipt for A2 is usable only within its exact
subject and check scope. C can cite a previously checked dependency if
its identity and applicable scope are identical and the check policy
allows reuse. C's changed claims and artifact require their own checks.
A2 can still pass artifact integrity and fidelity to its dated view, even
when the current selection points to C. The correction changes which
scientific result is supported for current use. If evidence at C merely
invalidates A2 and supplies no qualified replacement, certify a faithful
withdrawal or hold within the permitted audience scope. When a late
registration receipt alone changes the view, the old verdict and its
exact replay can still be cited at their original scope, with new bindings
and checks for the changed registration claim and its presentation.

## Tradeoff and existing support

A single certificate pass is easy to communicate and cheap to consume.
Scoped checks and receipts take more structure, and a concise summary
still has to name its scope. Use the scoped design to keep file identity,
issuer attribution, semantic fidelity and evidence replay independently
inspectable. A failed or absent check then affects the specific assurance
it governs.

Reuse [S3 publication and reconciliation](subsystem3-operational-contract-closure-2026-11-03.md)
for exact publication subjects and pointer observations,
[S4 exact replay](s4/b08-reproduction-implementation.md) for qualified
comparison of recorded computations, and [S5 audience handoff](subsystem5-decision-history-s6-handoff-design-2026-11-05.md)
for exact decisions and attributed disclosure. The
[legacy certificate](../report/certificate.py) retains its recorded-audit
procedure and tolerances. Its pass can be cited as a scoped legacy result
when the exact inputs and method are known. S6 fidelity and issuer claims
need their own evidence. This proposal does not select an authentication
mechanism, replay policy for new procedures, or exact receipt encoding.

## Where we’re going

Review disclosure, release and correction end to end. Walk through the
authorized release inventory, a write or pointer advance interrupted after
publication, an earlier report with a correction notice, and a public
view whose private details must stay undisclosed. Settle what a reader
can learn about current selection, historical availability and corrected
claims before consolidating the minimum records and support profiles.
