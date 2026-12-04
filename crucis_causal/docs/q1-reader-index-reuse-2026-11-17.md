# Bounded reuse of immutable reader indexes

DLV-08/09/10. Implementation correction within the existing S3 read contract.
No record, mathematical procedure, threshold, scientific population, deadline or
source-identity rule is revised by this change.

Repeated resolution of the same supplied snapshots previously rebuilt identical
merged indexes. The common `execution/codec.py` reader now shares those immutable
indexes. Each resolver retains a fresh mutable namespace and its caller's current
read capabilities. Adding a package or modifying a returned record cannot change
another resolver's namespace or the shared indexes.

The key is the exact ordered tuple of immutable snapshot bytes. A reader limit
variant is reusable only after ordinary validation has succeeded for that exact
byte set and those exact limits. A new or stricter limit follows the existing
validation path. Every reuse checks current view access and claimed package
identity, format and digest; the surrounding context-access checks also remain.
Payload registries and semantic decoding results are not cached. Public record
and view metadata access still returns copies.

Retention is limited to four byte sets, eight successfully validated limit
variants per set, and 64 MiB of retained source-key plus canonical-record-signature
bytes. This is an explicit cache accounting bound, not an exact process RSS
guarantee. Decoded object overhead remains additional. Eviction changes reuse
opportunities, never a read result or permission. Large, lazy, non-pinned and
subclass-specific construction retains the ordinary path.

The focused controls in `tests/test_audit_execution_resolver_reuse.py` exercise
uncached/cached equivalence, independent mutable namespaces, current permissions,
forged pins, stricter limits, duplicate-view capabilities, returned-copy mutation,
eviction, bounded limit variants, subclass isolation, capability lifetime and
same-identity/different-byte conflicts. Existing S3 wire/registry tests remain
applicable. The staged-tree gate and enabled commit hook qualify the final tree;
their actual receipts must be reported separately from focused-test results.

A faster metadata reader is not a mathematical pass, native integration result,
source permission, or readiness witness. Real proof phases still start at their
original anchors, include preparation/transfer/decoding/capture, and require
their own timely durable results and closing evidence. Earlier held cutoffs stay
held. Historical source hashes are preserved; later runtime inventories identify
the changed implementation.

Where we're going: validate the shared implementation, then exercise it in the
separately admitted source and execution paths. Only those actual receipts can
establish their scoped timing or integration results.
