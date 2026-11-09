# S6 reporting and certification release review

DLV-08, DLV-09, DLV-10. The [build entry](build-entry-2026-11-08.json)
pins the accepted design and [bundle DAG](../subsystem6-candidate-build-dag-2026-11-08.json).
The [qualification index](qualification-2026-11-08.json) records the
candidate and each bundle's validation scope.

| Accepted rule | Implementation and qualification | Scope and limits |
|---|---|---|
| Preserve exact scoped evidence | [Wire](../../reporting/codec.py), [typed grammar](../../reporting/grammar.py), and [golden and adverse controls](../../../tests/test_audit_reporting_wire.py). | The five snapshots cover four logical cases, including the separately frozen corrected release. Their wire-only dependencies are distinct from actual upstream evidence in later tests. |
| Bind each view and claim to its evidence | [Resolution](../../reporting/resolution.py), [selection and lineage](../../reporting/selection.py), and [predecessor controls](../../../tests/test_audit_reporting_selection.py). The [integrated fixture](../../../tests/test_audit_reporting_integration.py) uses separately observed S5 work for the 0.12 meet and 0.09 miss. | The first lineage qualification uses the exercised S4 results and S5 findings and explicit caller-installed qualification. General report-level count derivations are carried by the wire grammar. |
| Trace controlled presentations | [Renderer and maps](../../reporting/rendering.py) and [fidelity controls](../../../tests/test_audit_reporting_rendering.py) check exact JSON values, Markdown spans, coverage and rounding. | First qualification covers the deterministic representations. Unrestricted formats and arbitrary presentation omissions are outside it. |
| Separate check declarations from results | [Certificate and verification](../../reporting/verification.py) and [check tests](../../../tests/test_audit_reporting_verification.py) distinguish integrity, fidelity, lineage and scoped prerequisites. | A check result applies to its exact subject and available proof. Issuer authentication remains a separate future method. |
| Replay and record only authorized work | [Replay](../../reporting/replay.py), [recording](../../reporting/recording.py), [replay tests](../../../tests/test_audit_reporting_replay.py), and [journal recovery](../../../tests/test_audit_reporting_recording.py). | S5 exact decision trace and S4 exact selected-role replay use actual separately recorded work. The local journal route uses the applicable S3 scalar ceiling for the recorded snapshot. |
| Close public disclosure and immutable delivery | [Outward policy](../../reporting/disclosure.py), [delivery](../../reporting/publication.py), [disclosure](../../../tests/test_audit_reporting_disclosure.py) and [local owner tests](../../../tests/test_audit_reporting_publication.py). | The public notice binds public A2 and its approved statement. Restricted replacement and independent replay stay outside the outward view. Carrier and commit guarantees are scoped to the local owner. |
| Observe current selection separately | [Local owner read](../../execution/pointer_read.py), [current-status assessment](../../reporting/current.py), and [pointer fault test](../../../tests/test_audit_reporting_current.py). | Currentness requires matching revision reads around qualified status evidence. The cold read leaves the writer of a lost operation reply unresolved. |
| Retain legacy assurance at its own scope | [Legacy capture](../../reporting/legacy.py), [conflicting receipt controls](../../../tests/test_audit_reporting_legacy.py), and the data-backed qualification in the index. | The original verifier's numerical tolerances and paired verdict extent are unchanged. Legacy assertions carry their source attribution and original bytes. |

The offline CLI inspects or verifies explicitly supplied local bytes.
Qualified active replay, journal and storage effects, and pointer
observation use the typed Python interfaces and scoped authority.
The qualification index separates offline fixtures, installed
distribution checks and recorded historical comparison.

S7 remains the independent validation of the auditor itself. It needs
known-truth and injected-fault controls that test whether findings detect
their intended failure modes, how they behave on negative or ambiguous
cases, and whether failures survive the full reporting path. Its scientific
qualification is distinct from these implementation fixtures.
