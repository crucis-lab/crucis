# Q1 Copilot SDK source, artifact and provisioning qualification

11 November 2026. DLV-08, DLV-09, DLV-10. **The selected client dependency
artifacts close as data, and one separately admitted offline copy passed
independent byte and receipt verification.** No SDK or native package was
imported in this milestone. This is preparation for a native client
qualification, with no new model request or scientific case.

This account follows commit `183e5f3b302643ad87768113656f8b50be8400a2` and its
[constructed aggregate controls](q1-copilot-aggregate-constructed-conformance-2026-11-11.md).
The accepted [primary-product decision](q1-copilot-primary-endpoint-decision-2026-11-11.md)
remains the native graph-producing workflow, with fixed-stage tests as
diagnostics and reports/discussion audited separately. It does not settle the
exact graph cutoff, information policy, stopping policy or native transport
variant. The [methodology index](q1-copilot-sdk-artifact-provisioning-qualification-methodology-index-2026-11-11.json)
binds each supported claim to local source and retained receipts. Those local
artifacts are not distributed with this public account; the index does not
make them publicly available or establish a portable replay environment.

## Question and stage boundary

Before any served-model test of the pinned native client, can we identify its
declared SDK dependencies, preserve exact source and resource bytes, and
construct a separate physical layout without executing package code? The
completed work answers that bounded question for CPython 3.12.13 on Windows
AMD64, with no optional extras. It does not qualify the full graph workflow's
numerical/data environment.

The staged design separates three permissions:

| Stage | Status at this evidence cutoff | Claim available |
|---|---|---|
| P0, provision bytes | One copy completed and independently verified; allowance closed | Exact physical layout, byte identity and retained provenance |
| I0, import only | Later implementation/preparation authorized separately; no target-import admission or execution | No import, ABI, environment-effect or native method qualification |
| M0, canned method fixtures | Proposed nine controls; no method admission or execution | No SDK request/default/retry/redirect or native return-behavior qualification |

The current source and Python-audit evidence is not OS isolation attestation.
The four compiled extension files are retained **unloaded**. A physical CA file
is not evidence that certificate trust behavior has been exercised.

## Source findings that determine the next controls

The native source commit is `a31aa7cab277d7e19478bc326dbec154525969cc`; no
upstream release tag was verified for it. The selected public source is the
three `Causal-Copilot/llm/` files. Native constructor arguments do not freeze
configuration: `llm_client.py:66-99` reads provider, model and key from the
environment. `llm/__init__.py:1-4` eagerly imports both client modules, and the
native Ollama module imports Requests even when the prospective provider is
OpenAI. The native client drops the SDK envelope when extracting content; a
future observation seam must therefore preserve evidence before that loss.

The native CPU/GPU declarations select OpenAI 1.52.2, HTTPX 0.27.2, HTTPCore
1.0.6, Pydantic 2.9.2 and Requests 2.32.3. Exact captured wheel sources show:

| Source fact | Consequence for later qualification |
|---|---|
| OpenAI defaults are a 600-second timeout, 5-second connect timeout and two retries; its default HTTP client follows redirects. | Logical SDK calls, SDK send attempts and lower HTTP transactions need separate counts. These defaults are not a whole-study clock. |
| Qualifying statuses, header-directed responses, timeouts and other exceptions can trigger retries. | An exception raised by a local guard can itself be retried; every lower attempt must remain guarded. |
| Native calls supply no output cap or service tier, whereas the earlier paid pilot supplied explicit bounds. | A bounded live variant requires a new identity and approval; the old four-request allowance cannot be reused. |
| Bare HTTPX defaults differ from OpenAI's default client; custom transport construction changes environment proxy selection. | Canned transport qualification must disclose the intervention and withhold stock proxy/TLS/environment equivalence. |
| SDK imports consult environment/logging configuration; the retained Requests path can create an SSL context and load CA material during import. | Environment and effect controls must precede the first target import. |
| Pydantic imports compiled support and may inspect distribution/plugin metadata. | Artifact presence does not prove safe or successful import; the exact visible roots and effects need their own gate. |
| `with_raw_response` adds a header and changes the returned type. | It is not a transparent replacement for the native completion path. |

These are static statements about the retained versions, not observed SDK
execution. `source-catalog-v2.json`, `openai-pydantic-source-inspection-v1.json`
and `http-transport-artifact-inspection-v1.json` retain exact member hashes and
line selectors. Public parent metadata is available from
[OpenAI 1.52.2](https://pypi.org/pypi/openai/1.52.2/json),
[HTTPX 0.27.2](https://pypi.org/pypi/httpx/0.27.2/json),
[HTTPCore 1.0.6](https://pypi.org/pypi/httpcore/1.0.6/json),
[Pydantic 2.9.2](https://pypi.org/pypi/pydantic/2.9.2/json) and
[Requests 2.32.3](https://pypi.org/pypi/requests/2.32.3/json).

One source correction matters. A possible TQDM-to-Colorama-to-ctypes path is
not proof that an ordinary SDK-core import reaches it. The only explicit
OpenAI TQDM import found is function-local in CLI progress handling. A
344-predicate static correction, including a 311-module package-local
overapproximation, found no such path from the selected native/SDK-core entry.
That does not prove dynamic absence. The proposed initial import guard still
denies OpenAI CLI/TQDM/Colorama and ctypes effects, with expected count zero;
CLI function execution remains forbidden. Merely having Colorama in the
dependency closure is no reason to permit Kernel32.
Earlier conditional-path notes remain preserved.

## Artifact closure and preserved retrieval history

The data-only closure contains 19 exact wheels. An independent review passed
2,306 predicates covering official metadata/hash/size/tag joins, native version
declarations, 736 selected source/binary/metadata member pins, 82 raw dependency
clauses, all 30 observed marker forms and 26 active constraints. These are
review predicates, not independent scientific observations.

| Retained retrieval account | Actual public-software HTTP attempts | Collected bytes | Outcome |
|---|---:|---:|---|
| Initial five parent wheels and version JSON | 10 | 1,264,086 | Captured and hash verified |
| V2 continuation | 4 | 131,061 | Held after two additional wheels |
| Fresh, separately admitted V4 continuation | 24 | 3,279,861 | Twelve additional wheels; seven earlier wheels reused with zero new HTTP |
| Total | **38** | **4,675,008** | All retrieval accounts closed |

These are public software retrievals, not model/provider requests. There was
no sdist/build/pip execution, target import, real credential discovery or new
scientific dataset/reference/seed access. The conditional Colorama node was
activated from actual TQDM wheel metadata before its version metadata fetch.

The V2 hold remains a hold. `fetch_sdk_closure_v2.py:180` rejected bracketed
extras before evaluating the false no-extras marker at line 182, on
`anyio[trio] ; extra == 'test'`. This establishes a helper-ordering defect,
not a new active dependency or corrupted artifact. V3 corrected supported
marker evaluation before inactive-extra traversal, but was not executed.
Root review caught stale path/history descriptors; V4 corrected those records
without changing the critical helper logic and received a fresh bounded
admission. The original source, four actual HTTP attempts and partial artifacts
remain preserved. No retry or success was written into the held account.

## The completed P0 copy

An independently derived inventory was frozen from the original wheel bytes
and native sources before copying. It contains all 802 wheel members plus
three native Python files and the native MIT license: **806 files, 106
directories including the prefix, and 12,422,547 bytes**. It rejects unsafe,
case-colliding, file/directory-colliding, symlink, `.pth`, bytecode and wheel
relocation entries. The complete vector includes four `.pyd` files, one
physical Certifi CA resource and 21 license/notice/author paths. An additive
V2 classification correction included British `LICENCE` spelling; the
earlier full file vector had already retained that file.

The frozen P0 profile has SHA-256
`9c508b176956841bd6b2d9add90be03e0c6c82696c5af7247f6127e56b7141ab`.
Root reviewed the complete copier, supervisor and independent verifier,
source pins, harmless checks and peer findings before supplying the separate
one-shot admission. The external admission's exact raw bytes were retained
verbatim; SHA-256
`fccf81f36b0b6edcd7a1e710f45bcd42562ac33a025f5c05eae9ebdcd9046924`
identifies both copies. This route deliberately rejects differently serialized
authority even when parsed JSON is equal. The copier's own control JSON has
a separate canonical ASCII/LF policy; package and authority bytes are never
normalized to satisfy it.

The host supervisor launched one pinned base-interpreter worker directly,
with `-I -S -B` and an exact parent-PID handoff. The active workspace venv was
unchanged. Durable scope/launch and provision intents preceded copying;
exclusive writes and fsyncs retained each planned file's intent, bytes and
completion. A prefix or account that already exists blocks launch. There is
no delete, overwrite, resume or retry branch.

The sole copy completed with 806 files, 106 directories, 12,422,547 bytes and
**1,718 ordered events**. Worker elapsed time was **37.532 seconds**; supervisor
elapsed time was **37.766 seconds**. The worker exited with code zero and its
exit was verified. No denied effect attempt was recorded; selected package,
SDK and native imports remained zero under the source-defined copy guard.
The monitor has a 600-second target with a 15-second cleanup reserve. Its
direct-worker kill/wait evidence does not attest universal descendant control
or hard OS scheduling deadlines.

One separate stdlib-only verifier then passed without importing the copier,
SDK or native package. It checked the actual complete file/directory layout
against the original independent vector, every file's size and SHA-256, all
1,718 expected events, process/authority/scope/intent/terminal joins and raw
external-versus-retained admission identity. It found source, account and
external-admission hash/mtime snapshots unchanged over its verification
window, including 33 source paths. Receipt SHA-256 is
`1328a74c2c31edd4c49de8f18d5edb9af34b5f640cf373718e59ba9093ea37b8`;
scope SHA-256 is
`1496edb0f949474495e1432dba14e0e5cbb53d19401009d14ec48cfd5d5ac4b9`.
P0's copy allowance is closed. The read-only verifier does not recreate,
repair, resume or import the retained package.

## Tests, failure custody and claim limits

Before P0, the final copier source passed **38 harmless checks**, using small
text fixtures and three completed text-file copies. They cover invalid paths,
collisions, changed source identity, interrupted publication, no resume,
admission types, simulated denied effects and intent-before-copy ordering.
The final independent verifier passed **51 separate harmless checks** covering
byte pins, sidecar associations, authority grammar/raw identity, partial and
unknown states, simulated reparse flags and a bounded read-only custody window.
Four subsequent read-only CLI inspections passed for the host copier,
direct-base copier role, supervisor and standalone verifier. These counts
describe different checks; they are not a sample size or proof of adversarial
filesystem isolation.

Two preparation limitations remain visible. The verifier's V2 harmless test
held on its first stdlib `__future__` load, before any fixture case. A new V3
test explicitly preloaded that dependency before the unchanged guard, with a
fresh plan and output; it did not relax arbitrary reads. Separately, the exact
bytes of an earlier **unexecuted** verifier draft were overwritten before
preservation. Its old SHA-256
`f89c7e9df2ed81f299310a802e6c5586b9796bd0649505f1d0ad33602f1cd631`
and 20,345-byte size survive in the old plan, but its raw bytes are unavailable.
The original 38 helper checks never loaded that verifier. No reconstruction
or qualification claim is made for the missing draft; final verifier and
failed/later test versions are separately pinned.

Supported claims stop at the retained source findings, declared target
artifact closure and the verified physical P0 layout. This milestone adds
zero independent scientific cases, paid/model requests, native method entries
or graph/scoring runs. Earlier four paid requests, 36 selected parser/client
entries and two-per-category aggregate controls remain closed and unchanged.
It does not establish successful SDK import, ABI/DLL compatibility, active CA
trust, stock proxy/TLS/environment fidelity, streaming/partial-body fidelity,
full native application support, causal correctness, benefit/harm or a Q1
population estimate. It changes no paper source, threshold or scoring rule.

## Next qualification gate

The next free gate is a fresh, separately reviewed I0 worker whose environment
and effect policy exist **before** its first target import. Later I0 source
preparation does not expand this evidence cutoff. Import success, if observed,
must reconcile actual package/resource/metadata/logging/environment and binary
effects while native constructors/chat/parser and SDK constructor/create/send
remain zero. Unexpected effects hold for diagnosis; P0 success grants none of
those imports.

Only after I0 qualifies can the separately specified M0 canned controls test
native message mutations, serialized body/defaults, retries/redirects, typed
returns/errors and evidence capture under a disclosed transport intervention.
Their proposed nine cases and 31 selected native method entries are unexecuted
at this cutoff. A future served-model pilot requires its own concrete bounded
paid approval. The exact scientific graph endpoint, reference applicability,
follow-up/information policy and paired comparison eligibility remain open;
`scientific_followup_policy_unqualified` is unchanged.
