# Generated vector metadata through original initialization and loading

November 8, 2026. Generated member inventories now supply the XAC/XAH fields
used by original vector loading. Both firmware builds initialize the generated
XAH through the original return, then load the generated member on the same
CPU and memory. The harness does not overwrite collection metadata, readiness,
epoch, prefix or pointer-table values after initialization.
[Independent verification](../../outputs/generated-vector-loading-metadata-2026-11-08/independent-verification-v1.json)

The new [metadata component](../../webapp/ntg/vector_loading_metadata.py) derives
aggregate frame-header node/link counts and bounds, frame count/span, runtime
base and byte cutoffs. It requires consecutive emitted IDs and their repeated
base, validates framing and partition boundaries, and generates the base84 and
L1 records. Partition ordinals remain explicit inputs. Geometry and header
counts are independently checked against Python/Swift decoded point/road
inventories before accepting these fixtures.

## Field correspondence

| Generated member field | XAH field | Original collection field |
| --- | --- | --- |
| XAC +128 / +136 regular partition cutoffs | Base84 +8 / +16 | +4 / +8 |
| XAC +116 / +120 vector offset/span | L1 +20 / +24 | +12 / +16 |
| XAC +112 / +108 count/first ID | L1 +16 / +18 halfwords | +352 / +354 |
| XAC +84..96 bounds | L1 +0..12 | +68..80 |
| Four-character member tile label | Base84 +0..3 | +0..3 |

All four regular cutoff bytes are generated from explicit frame ordinals.
The two XAC subcutoffs +164/+168 map to base84 +68/+72; the original base loop
does not consume those two fields. The source correspondence is independently
checked on the previously exposed Vatican and Monaco members: 22 comparisons
against their saved XAH tables pass. These are reused cross-file observations,
not original compiler execution or fresh source holdouts.
[Source correspondence](../../outputs/generated-vector-loading-metadata-2026-11-08/source-correspondence-v1.json)

## Original composition and relocation

Each case contains two areas. The first has one vector in the base case and
two in the relocation case. The target area has six frames, 42 nodes and 36
roads. Its regular cutoff ordinals `(0,4,4,6)` produce cache windows of 608
and 1,056 bytes. Its vector region begins after a generated 196-byte XAC
header. L2–L4 are explicitly omitted. Header runtime totals are seven and
eight, derived from the complete emitted inventory.

Original 2401238 derives `ED941` from the mounted `ED941.XAH` filename.
Original 2395934 reads that XAH, allocates and initializes the collection and
pointer table, parses the generated base/L1 records, publishes FE membership,
sets readiness/epoch and returns zero with its caller ABI intact. The target
row contains the generated count/base, ranges, bounds and vector-presence bit.
Original 2467320 then formats `ED941_VA01_1.xac`, follows original 2151798 and
2426260 into queued native IO, and publishes all six frames. Original pre-load
work at 2161016 runs; its old harness skip bit is no longer supplied.

The relocation prediction was fixed before executing that authored control:

| Result | Base | Relocated |
| --- | --- | --- |
| Target runtime IDs | 1–6 | 2–7 |
| Runtime pointer-table address | `0x16007e34` | `0x16007e34` |
| Allocated collection address | `0x16007e50` | `0x16007e54` |
| Aligned physical read destination | `0x16008140` | `0x16008150` |
| Published first target frame | `0x16008204` | `0x16008214` |

Both builds agree exactly. The target geometry, frame sizes and partition byte
cutoffs stay the same; only its runtime ID/base words move. Each target load
reads sector 37 once and consumes 266 recorded source-buffer reads. The warm
area call performs no physical read and preserves every captured subsystem
byte. Temporary ownership is released while the generated FE owner and the
allocated collection/pointer owners remain valid.

The original default-context enable word is zero after this initializer.
Consequently vector loading obtains context zero without parsing the carrier's
separate `db_part_number 722` property. The application's `context_ready` byte
is a different field. Positive partition context and special `s` filenames are
not exercised here.

## Independent checks and lifecycle boundary

The verifier checks all 752 collection bytes, including actual stale bytes
in uninitialized descriptor tails and low flag bits inherited from the reused
XAH read buffer. It predicts the complete root/pool/pointer transition from
the returned initialized state, including source prefix/padding, retained FE
link changes, generation increments and new owners. Raw register/stack/return
checks supplement the harness ABI checks. Python/Swift readback covers all
15 emitted frames across the two cases: 90 nodes and 75 physical roads.

The detailed model corroborates the base discovery and is fixed before the
relocated execution. These are authored implementation controls, not untouched
vendor holdouts. Complete startup, native/queue/application behavior and every
ordered write do not have a new independent model. Eight corrupted reports
are rejected, plus an added diagnostic in the separate code/dispatch audit.
Four focused metadata tests pass.

The inherited pool bootstrap is a suspended initializer prefix with two nested
writer-lock levels. This composition declares a lifecycle handoff that calls
original 2128620 twice, checking both complete transitions and caller ABIs.
It then executes the original read/write synchronization wrappers instead of
the inherited context-lock result services. Writable lock storage preserves
the original/supplied bytes; timer, task, medium and scheduling boundaries
remain explicit. This does not complete the suspended pool initializer or
establish full boot/scheduler behavior.

Saved attempts retain the original clock-storage stop, waiter-storage stop and
the first one-release assertion. Corrections map the runtime clock and release
the actual recorded depth two. Another snapshot correction uses root +58 as
the vector total; +60 is the collation selector. Full saved root/pool bytes
permit correcting the base projection without firmware replay. Model-development
corrections preserve untouched collection bytes and the DWORD FE-key width.

The paired code audit checks 11,053 executed locations, all reached direct-call
scope admissions and 72 computed transfers per build at twelve original
tables. New REA Evidence
`ev_9d8890a5026e306f7f8254bad7738c37aa938913c82b5abd54069474e4bbcd00`
supplies the remaining 40 instruction locations and 22 literal bytes.
[Code/dispatch/diagnostic audit](../../outputs/generated-vector-loading-metadata-2026-11-08/code-dispatch-diagnostic-audit-v1.json)

## Remaining implementation

This closes the previously authored vector-loading collection fields for these
generated inventories. Original ISOs are untouched. Unproved XAC header fields
are explicitly zero test inputs, absent entity spans are a controlled profile,
and consistent empty-POI map storage has not been established. This is not
general member/image or provider acceptance.

Next compose the initialized metadata and native loading with original corridor
collection and compaction, then follow the enclosing requested-area/memory
profile path. Class 01/class 10 membership, the 35 selected-end overinclusions,
coarse graph/partitions/boundaries/duplicates and quantity aggregation remain
required. The full non-POI Phase 1–6 goal, licensed provider conversion and both
viewer acceptance deliverables remain open.

The [additive checkpoint](../../outputs/generated-vector-loading-metadata-2026-11-08/manifest.json)
preserves the 9,909-binding physical-loading parent and every new declared
source, control, stop and correction.
