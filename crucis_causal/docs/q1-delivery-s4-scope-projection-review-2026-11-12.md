# Declared-evidence build: S4 scope projection review

DLV-08, DLV-09, DLV-10. Proposed correction discovered during D01/D02;
**the initial proposal cutoff did not adopt it; the later acceptance is below**.
D01-D08 build/free qualification is approved;
new provider work and remote publication are not authorized.

The accepted D00 review requires a versioned design review when an existing-wire
projection is impossible. This is such a case. Historical D00 documents, source
pins, fixtures and the existing S1-S4 readers remain unchanged.

## Reproduced incompatibility

`Interpretation.question_scope`, `Warrant.question_scope` and
`SlotAccount.question_scope` are written as `Ref<s4.scope>`. Adjudication depends
on the same scope through Interpretation and Warrant. D00 otherwise represents
these accounts as `s3.typed_payload` records with a pinned reference context.

- [The S3 reader](../execution/codec.py) accepts only S1/S2/S3 package formats
  in `_parse_snapshot_uncached`; its Resolver requires those pinned views.
- S3's known-reference identifiers use UUIDs. Actual S4 snapshot/record identities
  use the distinct S4 lexical grammar and native local/external references.
- The existing valid `tests/fixtures/s4-wire/graph.json` has snapshot identity
  `snapshot.graph` and scope identity `scope.covered`. S4 inspection passes.
  Loading those same bytes through S3 rejects with
  `s3.unsupported_package_contract`. Encoding that actual scope as an S3 known
  reference rejects with `s3.schema`.

These are two representation probes on an existing synthetic fixture, not native
scientific runs. Raw observations and source pins are retained outside the repo
in `q1-delivery-build-2026-11-12/scope-projection-review-v1.json`. No existing
decoder, UUID grammar, core format version or tolerance was widened.

## Recommended bounded correction

Introduce an explicit **CapturedScope** bridge in the declared-evidence contract
version `0.1.0-design.3`, keeping D00's substantive scientific rules. Its exact
fields would be:

| Field | Required form |
|---|---|
| `snapshot` | Existing known, package-qualified `Ref<s1.artifact_snapshot>` containing exact complete S4 snapshot bytes; its immutable content pin remains mandatory |
| `format` | Existing exact S4 format contract: `s4.measurement_package`, `0.1.0-proposal.1` |
| `record` | Existing S4 **local** reference: `ref_kind=local`, exact `target_id`, and `expected_contract={name:s4.scope,version:0.1.0-proposal.1}` |

All three fields are present; extra fields and unresolved anchors reject. The
three `question_scope` fields use this bridge instead of a fabricated S3 reference
to S4. Dependent assessment interfaces take the same anchor. Plan, launch schedule,
stage/action validity, delivery operation, native output identity and Comparison
retain their existing S1/S2/S3 forms. Interpretation/Warrant/Adjudication/SlotAccount
remain explicit new declared-evidence payloads; the bridge does not add a core
S3 record kind or ask S3 to load a raw S4 package.

An opt-in pure measurement reader must first establish authorized artifact-byte
access, inspect those bytes with the unchanged S4 codec, establish separate read
access to the actual S4 snapshot identity, and resolve the exact local scope with
the unchanged S4 reader. Referenced dependency bytes, exact digests, access and
closure are supplied explicitly. A captured artifact's readable bytes do not
automatically grant semantic read access or establish any premise. No locator is
opened, and no package name imports a decoder.

The scope snapshot must be premeasurement and acyclic: it cannot depend on the
assessment carrier containing its capture or on a future result. The bridge
checks the unwrapped dependency closure as well as the outer custody closure.
The S4 scope binds the same predeclared domain, propositions and question mask;
an arbitrary valid S4 scope is insufficient. Later changes create new snapshots,
anchors and linked reassessments, preserving the old cutoff.

## Tradeoffs and strongest alternatives

The recommendation adds one explicit, reusable boundary between execution and
measurement. It preserves actual S4 IDs, bytes and reference semantics, and keeps
S3 default behavior and historical identities intact. Costs are an extra captured
snapshot and dual custody/semantic-access checks; the inner closure must be
verified explicitly rather than inferred from the outer artifact hash.

The strongest broader alternative is to put the four measurement accounts in
native S4 carriers and use S4 references throughout their links. That follows
subsystem ownership directly, but requires a larger remapping of the accepted
typed payloads, interfaces and publication account. A further alternative is a
new S3 core version with direct S4-reader and identifier support; that introduces
backward dependencies and broader compatibility/recovery obligations for a narrow
current need. Neither alternative is silently implemented here.

## Required gates if adopted

1. A real S4 scope with its original non-UUID identity resolves through the exact
   captured bytes, without changing any existing reader or format version.
2. Wrong scope kind/version/ID, altered inner bytes, wrong outer artifact pin,
   unavailable dependencies, denied inner/outer access and extra fields hold.
3. Self/future dependencies, cross-package digest cycles, a mismatched domain or
   primary question mask, and a changed scope reused as an old assessment reject.
4. All four complete packages use the same explicit bridge; public restricted
   projections withhold conclusions whose inner scope or premises are unavailable.
5. Existing package conformance and historical source identities remain intact.

## Current build boundary

Pure native syntax/indicator tests and execution-side admission/receiver work can
continue. D02's scope-bound interface, D04's complete S1-S4 package projection and
their dependent acceptance claims await this versioned decision. No new native
qualification fixture, provider request, study block or clock has been started.

## Later accepted decision and implementation boundary

The user selected **“Adopt the captured-scope bridge (Recommended)”** in
`request_user_input_async/call_1f2f8ea59a8c475bb9ad7ea4c1f2c1ff/item0`.
The initial proposal and its pre-decision candidate are retained separately.

The three direct `question_scope` fields now use CapturedScope. Interpretation,
Warrant, Adjudication and SlotAccount payload contracts use explicit version
`0.1.0-design.3`; existing execution/delivery payloads retain `0.1.0-design.2`.
Existing S1-S4 core formats and readers are unchanged. The separate bridge
verifies original S4 bytes/references, custody and semantic access, dependency
closure, the native domain/proposition crosswalk and the fixed primary mask.

Its first profile admits premeasurement scope records rather than computed S4
results. This structural/dependency restriction alone does not prove exposure
timing or registration: those remain bound to the actual S2/S3 commitment,
launch and evidence-cutoff receipts. A matching artifact hash alone never proves
a scientific premise or temporal independence.

Nine focused bridge tests passed at the first implementation cutoff. Complete
scope-bound interpretation/adjudication interfaces and physical D03-D08 gates
remain separate work. No native qualification clock or paid work was started.
