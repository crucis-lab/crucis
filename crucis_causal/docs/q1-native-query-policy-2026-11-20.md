# Explicit algorithm-allowance request binding

Q00â€“Q03. Adopted 20 November 2026. This Copilot-specific policy extension uses
the existing NativeChoice.policy BoundBlob. It changes neither the S1â€“S7 wire
formats nor the default request. It grants no execution or spending authority.

The named S1 artifact format is
`crucis.q1.native_algorithm_allowance_query_policy`, version `1.0.0`.
Its closed JSON payload has schema
`crucis.q1.native_algorithm_allowance_query/v1` and these fields:

| Field | Meaning |
|---|---|
| native_source_digest | Existing FullDigest of the resolved manifest native-source bytes |
| base_query | Default request, newline and the exact rendered allowance clause; at most 4096 UTF-8 bytes |
| allowance_minutes | Canonical positive decimal text in [.000001,1440], at most six fractional digits |
| unit / scope | `minutes` / `algorithm_computation` |
| condition | Exact B0, B1, H0 or H1 assignment |
| query | Existing BoundBlob for the full captured S1 request |
| native_selection / external_limits | `unforced` / `separate_window` |

The accepted configuration uses `5` and the clause:

> For the causal-discovery algorithm computation, I can wait up to 5 minutes.

The clause follows the original base request and precedes any condition document.
All eight conditions must share the base request. The numeric grammar is not
authority to choose another allowance for a study.

`q1_pilot.query_policy` supplies `base_query`, `descriptor`, `validate`, `loads`
and the supplied-context `resolve` operation. Descriptors are bounded to 65,536
bytes; duplicate/extra keys, nonfinite JSON and unsupported versions reject.
Resolution uses the enclosing assessment's bounded resolver. It resolves the
descriptor, source and query and charges new S2 dependency joins to the same
budget. It does not discover paths, fetch resources or execute record contents.

The query must be the exact Native plan text and the subject of the unique,
required `crucis.initial_cue` S2 channel's known `s2.supplied_payload` requirement.
The condition, source identity, document and existing case/run/task/domain joins
must agree. Supported scope is the V5 paid-budget single-input profile only.
A recognized bad/new-version descriptor never falls back to legacy behavior.
Ordinary legacy policies retain the exact original-query rule; changed text under
a legacy policy rejects. No outer operational catalog was changed.

Validation maps this rule to `q1_pilot/query_policy.py` and the manifest consumer
in `q1_pilot/multi_input_manifest.py`, with captured S1/S2 and complete eight-arm
metadata controls in `tests/test_audit_multi_input_query_policy.py`. These controls
establish scoped binding behavior, not causal correctness or model comprehension.
The private campaign separately validates authority, startup, accounting,
settlement, source-function replay and the actual prepared context before launch.

Native may return five, a default, a wrong value, a string, no answer or an
exception. Preserve that evidence without presetting hidden state, coercing
algorithm selection or retrying for a preferred acknowledgement. The independent
480/570/600-second send/receiving/total arm limits remain separate from the
requested algorithm allowance. Default-request and changed-request evidence are
different configurations; variability and cost do not automatically transfer.
No main-study population, uncertainty method or execution is adopted here.
