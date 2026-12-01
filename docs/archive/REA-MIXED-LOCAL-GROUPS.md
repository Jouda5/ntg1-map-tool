# Mixed local relationship groups

The original detailed reader handles both ends of the same link in mode
3. Its wide-record endpoint starts from the payload's to-group bit. A
class 2 or 6 short record reads its own endpoint from control bit 5 and
clears the wide-record endpoint to the from end. Every subsequent
class 7 record uses that cleared value. The serializer preserves order
within each end and refuses any class order that would publish a wide
record under the wrong end.
[Bounded mixed-group serializer](../../work/generated_local_relationships_v2.py)

## Source behavior

All 14 mode-3 descriptors from the previously exposed FI2G member were
read at both ends in both firmware images. The 58 physical records
include 32 class 2, 11 class 6 and 15 class 7 records. Their partition
agrees with independently recovered reciprocal endpoint tags. The
raw check covers the 20 explicit block ordinals, including the target
block identity and descriptor address. It checks the full returned row
for all 56 original calls.
[Source verification](../../outputs/rea-mixed-local-groups-2026-11-06/source-verification-v2.json)

The reader writes some fields before checking whether the row belongs
to the requested end. A wide record that fails that check can leave
its numbers in the next published short row. This occurs on ten of
the source links. Those numbers describe the skipped wide record. The
short record's serialized grammar contains no quantities. Its flags
also preserve some bits from the previous contents of the same row.
Firmware consumers must interpret only the fields assigned by the
record class. The source audit covers 513 instruction locations.

The first prediction used a normalized control field that omits the
physical explicit-block bit. It also misread parts of the short and
wide flag transfer. The corrected independent model reads the original
physical block words and checks the exact field masks. It resolves all
17 mismatched endpoint predictions using the same saved original
executions. The original declaration and failed predictions are retained.
[Initial source trial](../../outputs/rea-mixed-local-groups-2026-11-06/source-firmware-v1.json)

## Generated readback

The new base and edited graphs serialize class 2, 6 and 7 records in
one vector block. The mode-3 bridge has two to-end records and three
from-end records. Two distinct short records share the same physical
target and retain both reciprocal references. A graph edit relocates
the bridge, changes its direction and changes one side category.
The east wide rank changes from 3 to 5 and the west wide rank stays 4.
The first west short row inherits the east wide numbers in both
fixtures. The next short row has zero numeric fields. The writer
rejects all-wide mode 3 and a to-wide record following a short record.
[Generated declaration](../../outputs/rea-mixed-local-groups-2026-11-06/generated-declaration-v1.json)

| Scope | Original calls across both images | Successful calls | Published rows |
|---|---:|---:|---:|
| Base | 24 | 12 | 20 |
| Edited | 24 | 12 | 20 |

The raw verifier and the Swift and Python readers agree on every node,
physical link, relationship, class control, reciprocal endpoint and
relocated target. Independent checks cover each original row, exact
source reads, lock and vector-service sequence and the unpublished
count for absent ends. The generated audit covers 462 instruction
locations. Both audits use retained REA captures and compare the reached
bytes with both decoded software images.
[Generated verification](../../outputs/rea-mixed-local-groups-2026-11-06/generated-verification-v1.json)

The tested writer takes declared endpoint pairs, class choices, short
controls and wide quantities. It derives rank, endpoint partition,
continuation and same-vector relocation. Source cross-vector cases
verify consumer behavior. The writer trial uses standalone frames.
Independent applicability, class and control choice, ambiguous paths,
stored quantity generation, legal routes and derived image acceptance
remain open. Phase 2 and the full Phase 1–6 goal remain active.
[Checkpoint manifest](../../outputs/rea-mixed-local-groups-2026-11-06/manifest.json)
