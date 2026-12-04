# RC2: bounded numerical fixtures and independent checks

DLV-08/09/10. Implements the adopted continuous v3 numerical profile. No
development/study input, native application or provider request is included.

`continuous/bit_source.py` requires exactly 32 supplied seed bytes and an actual
PCG64/SeedSequence random-and-core binary manifest and environment pin. It requests exactly 20,000 raw words with explicit
initialization and big-endian serialization. There is no absent-seed entropy,
advance, spawn or distribution transform. `numeric.py` reserves four words per
noise, evaluates rows synchronously at 64/128/256 bits and accepts the first
stage certifying all five final-value cells. The 1,000-row CSV uses exact midpoint
dyadics and canonical fixed41 decimal bytes. Precision/resource/interruption holds
produce no complete CSV and do not replace rows.

`checker.py` separately computes direct linear-coefficient enclosures and parses
every decimal as an exact rational. It does not call the producer's mechanism
certifier or serializer. Seed replay explicitly trusts the qualified PCG64
implementation; independently fixed NumPy vectors check its first 1,000 words.
`validation.py` distinguishes binding, tape derivation, cell agreement,
serialization and profile conformance. Its supplied-material primitive does not
grant source qualification, audience access or publication. RC4 joins those
obligations over actual captured records. A restricted seed can leave replay
unresolved while numerical agreement verifies. A low-order tape mutation can
preserve cells but fail integrity/replay; neither facet substitutes for another.

`recovery.py` checks exact intent/reconciliation and new restart identity with a
continuation link, retaining logical and physical work counters. Cached numerical
continuation is unsupported. S3 owns durable history, storage and effect admission;
this pure helper is not a second authorization or journal implementation.

Controlled fixtures CF01/CF02 use only the approved public seeds 0xdeadbeaf/0.
Each produced 1,000 rows in 44,000 producer rational operations. CSV byte lengths
were 222,536 and 222,447, respectively, below the unchanged 225,015-byte maximum.
Exact CSV SHA256 identities were
`e5f13a91e0d59ecf2b6664c9217bcc577d90b7c814643b031a422e71a4cc259b`
and `966f7e883edfff52389159626e78679fc816b7667f71eaa19805dfd93aea4435`.
These identities were observed after implementation, not chosen as golden data.
The independently reconstructed cell/file checks passed for both fixtures.
The external `RC2-numerical-receipt-v3.json` retains source/runtime pins, stage
counts, exact byte identities and separate producer/checker operation counts.
The earlier v1 receipt remains scoped to its narrower pre-review binary pin;
it is not promoted to the strengthened implementation. Requalification retains
the same two public seeds, exact CSV bytes and numerical limits. A SeedSequence
binary-evidence mutation now holds before derivation.
A different or unavailable current replay environment produces an unresolved
replay facet; it does not refute an earlier check under the archived runtime.
An actual exact-stream mismatch remains a rejection. The v2 source receipt is
retained as an intermediate qualification before this availability correction.

Tests: eight numerical controls and three validation/recovery controls. CF03
includes deliberate 128-bit refinement, a 256-bit precision hold and duplicate
rows. CF04 changes tape order/bit, cell/stage, CSV spelling/header/length,
model, environment, certificate binding and producer identity, with scoped
rejection/withholding. Operation/digit limits and interruption at row417 retain
the actual partial progress. A test-only entry counter delegates unchanged to
the actual derivation/checker and conservatively caps each test/gate process at
64 derivation entries and 128 file-check entries. It is never runtime admission.

The full exact staged gate and enabled hook are required for bundle closure;
their retained receipts supersede component-only readiness. No iid, ideal
release-law equivalence, unseen-family coverage, empirical seed-failure rate,
native parsing/accuracy or benchmark membership follows from these fixtures.
