# Temporary execution-reader lifetimes

DLV-08/09/10. A performance correction within the existing S3 read and execution
contracts. It changes no wire form, permission, Native mechanism, resource bound,
scientific procedure, population or historical receipt.

The [reader-reuse rule](q1-reader-index-reuse-2026-11-17.md) distinguishes immutable
byte indexes from authority and scientific results. Two execution frames retained
a temporary decoded resolver after its final use, across a potentially long
Native call. Clearing a global cache cannot release an index still referenced
by such a frame.

`Coordinator.issue` now releases its temporary resolver after constructing the
transmission's audience projection inputs. The exact resolved binding, command,
pinned read context and actual admission remain. Durable intent, current owner
and timing checks, replay restrictions, collection and return handling continue
through their existing paths.

`NativeDriver._run` releases the resolver returned by `_exact_request` after that
validation succeeds. It keeps the exact request and supplied read context, then
performs the original preparation and owner-boundary checks before the supplied
mechanic. Response validation and evidence publication are unchanged.

The focused test `test_audit_execution_index_lifetimes.py` observes weak references
to both actual temporary resolvers. At the independently executing fixture's
Native callback, both have been released; the original receiver still gets one
job and the operation completes. Existing dispatch, coordinator and resolver-reuse
controls cover complementary admission, access, lost-reply and recovery behavior.
Their actual results and the staged-tree/hook results are separate receipts.

The current [S3 source map](subsystem3-methodology-index-2026-11-03.json) also
tracks whole-file hashes and method locations. Its ten entries from these two
files now identify the corrected source. An explicit source-update entry retains
the predecessor index commit/digest, both old file hashes and old locations.
Accepted rules, case IDs and external bundle receipt identities are unchanged.
Methods whose bodies did not change acquire no new behavioral claim merely
because their containing file has a new hash. The additional lifetime fixture
is documented separately from the original acceptance history.

This establishes the scoped object-lifetime behavior, not an exact RSS saving or
host-readiness guarantee. Shared immutable caches and other live readers may
still retain indexes. A real Native launch must continue to satisfy its original
memory, timing, source, owner and financial checks. Earlier holds remain holds.

Where we're going: validate this change through the affected controls and ordinary
repository gate, identify the new implementation in subsequent runtime manifests,
then test real admission separately. Do not treat an offline lifetime test as a
completed scientific run.
