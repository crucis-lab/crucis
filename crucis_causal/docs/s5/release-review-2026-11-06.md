
# S5 findings release review

DLV-08, DLV-09, DLV-10. The [build entry](build-entry-2026-11-06.json)
pins the accepted design and
[bundle DAG](../subsystem5-candidate-build-dag-2026-11-06.json).
The release receipts bind the exact candidate commit and validation tree.

| Scope | Implementation and evidence | Limit |
|---|---|---|
| Preservation | [Legacy finding mapping](../../finding/legacy.py) and [source tests](../../../tests/test_audit_finding_legacy.py) preserve exact bytes, known v1 verdicts and reported labels. | Source attribution supplies reported meaning. Independent evidence must establish a new scientific claim. |
| Scoped assessment | [Wire codec](../../finding/codec.py), [preparation](../../finding/planning.py), and [predecessor tests](../../../tests/test_audit_finding_planning.py) exercise bounded reference resolution, exact versions and scoped holds. | An interpretable assessment can describe gaps even when no evaluated decision is available. |
| Rule decision | [Numeric rules](../../finding/rules.py), [counts](../../finding/counts.py), [exact checks](../../../tests/test_audit_finding_rules.py), [count and compound tests](../../../tests/test_audit_finding_counts.py), and [observed work](../../../tests/test_audit_finding_work.py) exercise qualified selected inputs, exact decisions, and interrupted recording. | Sampling cases qualify endpoint decision semantics with supplied evidence. They supply no new estimator qualification. |
| Registration | [Registration](../../finding/registration.py) and [temporal checks](../../../tests/test_audit_finding_registration.py) distinguish anchored order, overlapping windows, incompatible clocks and missing amendment support. The [integrated fixture](../../../tests/test_audit_finding_integration.py) checks late status evidence against the original decision pin. | Scope-specific receipt interpretation, conformance and authority remain the responsibility of the installed policy. |
| History | [History](../../finding/history.py) and [history tests](../../../tests/test_audit_finding_history.py) check pinned predecessor scope, adjudication and historical reopening. The integrated fixture records 0.12 and corrected 0.09 under the same exact rule. | A supported history relationship does not give an otherwise held replacement a decision. |
| Handoff | [Publication](../../finding/publication.py) and [local S3 storage tests](../../../tests/test_audit_finding_publication.py) exercise the exact carrier, attributed disclosure, access and pointer recovery. | The audience and verification scopes travel with the view. S6 report rendering and certification are separate. |

The [profile interface](../../finding/profiles.py) checks claims under
explicit caller-supplied criteria, exact pins and read authority.
Supported examples remain scoped to their fixtures. The offline CLI
inspects or prepares explicitly supplied local bytes. A metadata-only
plan supplies no scientific qualification or work authorization.

Separate receipts cover the full staged repository and enabled hook
checks, offline exact-tree distribution, and historical comparison at the
original tolerance. The historical route and checkpoint identities retain
their original meanings. Fixture work supplies no new live-system study.
