# Authored hierarchy path generation

November 7, 2026. Authored directed road sequences now generate absolute
`LAYER 1 VERWEISE` commands and their framed index. Both firmware builds
execute the original index extractor at 3234502, copy the selected bytes with
original `memcpy`, and initialize 3236204 → 3236818 on that same live buffer.
All returned roads match the authored physical descriptors and orientations.
[Independent verification](../../outputs/generated-layer1-paths-2026-11-07/verification-v3.json)

The [new encoder](../../webapp/ntg/layer_reference_paths.py) consumes a complete
decoded detailed graph, its ordered block offsets and an authored sequence of
forward-descriptor addresses with stored traversal selectors. It follows the
verified first-minimum-category continuation in physical incidence order.
When the next authored road differs, it emits a new explicit anchor. Each run
stores at most 64 roads. Only the first anchor carries the path-start marker.
Immediate backtracking therefore uses explicit anchors, and a path ending at a
dead end does not request another continuation.

Physical point identity determines connectivity. Separate ports at equal
coordinates remain separate. Incomplete graphs, invalid references/selectors
and disconnected paths refuse. A junction with more than seven incidences
uses explicit anchors to avoid the original continuation buffer limit.
These storage decisions do not establish legal travel permissions.
[Original continuation contract](REA-LAYER1-PATH-EXPANSION.md)

## Index and original execution

The section writer sorts coarse relative-block/descriptor keys, emits their
stream anchors and packs up to sixteen even descriptor-byte deltas per row.
It begins another row after a 254-byte gap limit, sixteen deltas or a block
change. Generated controls exercise paths 17 and 18, gaps 254 and 256, another
coarse block, a relocated detailed runtime base and changed physical offsets.
Missing and undersized requests return the original −1 and zero size without
writing any destination byte.

| Authored sequence/control | Encoded extra-road counts | Original result |
| --- | --- | --- |
| Default A→D→H→T | 3 | Four specified roads |
| Nondefault A→P→G→T | 0, 1, 0 | Four specified roads |
| Immediate backtracking | 0, 0, 0, 1, 0 | Six specified traversals |
| Cycle with another explicit anchor | 0, 3, 0 | Six specified traversals |
| Backward stored traversals | 2 | Three specified traversals |
| Equal categories, P first physically | 2, 0 | Authored P branch |
| Equal categories, D first physically | 0, 1, 0 | Authored P branch via an added anchor |
| 65-road chain | 63, 0 | All 65 roads, in either caller direction |

Eighteen paired controls verify 190 returned roads, 149 original detailed
continuation calls and 306 successor records per build. Five independently
decoded frame pairs contain 90 nodes, 89 roads and 25 authored paths encoded
as 57 commands. All indexed paths have independent raw-command expansion and
Swift section reconstruction, including paths not individually requested from
the firmware. Raw, Python and Swift graph readers agree on all points,
attributes and reciprocal physical addresses.

The verifier compares the complete 576-byte iterator after every output and
terminal refusal. Multiple runs retain untouched cache-tail cells, while the
opposite caller direction reverses run/output order and flips traversal
selectors. Every current geometry and 56-byte successor record is independently
predicted. The copied command buffer, destination tail, input frames, returned
size, call arguments, saved ABI and lock balance are checked. Twelve deliberate
report corruptions fail the independent verifier. Eleven encoder regression
tests cover branches, ties, cycles, backtracking, physical disconnection,
64/65-road boundaries, high degree, relative addressing and malformed storage.

## Retained corrections and evidence

Four first-run controls reached original unrolled byte-copy entries outside
the inherited code scope. REA capture
`ev_04f9e7dccd7262230c9281afb237546a6b5f4b2171e030ee187476728f570fcb`
binds the original `memcpy` family. Adding entries 665590 and 665626 allows
those four controls to complete. The other fourteen paired reports are reused.
The first verification also exposed the inherited machine's absolute observed
PC in read logs; the corrected checker subtracts the firmware base.

The next verification passed the full behavioral comparison and stopped at
its code-evidence gate. REA capture
`ev_ea1e5377a5056f044675e0c43c6569517a80c01ee1456bce5f743575fa4ae6e9`
adds the two missing area-lookup locations. The final paired code audit covers
2,323 executed locations. Every recorded computed transfer is checked against
the original signed dispatch table or a complete unrolled copy family.
All earlier reports, declarations and verifier stops remain preserved.

## Remaining generation work

This checkpoint generates absolute paths and indexes from specified detailed
sequences and coarse keys. Its original execution uses one generated detailed
block per fixture. The harness supplies the warm coarse/area mapping,
collection, runtime bases, generation, geometry ownership services and low
synchronization boundaries. Original instructions own index lookup, selected
path copying and continuation choices. The inherited four-byte geometry copy
service is restored after the real extraction returns.

Class 01/class 10 membership, coarse-road selection, partitions, boundaries,
cross-level duplicates and independently generated quantity aggregation remain
open. The frozen older compact serializer does not implement the verified
three-byte escape for low-six-bit value 63; this absolute-only API rejects
compact commands. Future compact writing requires a corrected version and an
independent membership rule. Higher-level graph generation must separately
check legal-route behavior and connector ownership/quantity effects.

The [checkpoint manifest](../../outputs/generated-layer1-paths-2026-11-07/manifest.json)
preserves its full parent inventory. Complete hierarchy, general writer,
provider conversion and derived-image acceptance remain open under the
[implementation goal](IMPLEMENTATION-GOAL-2026-11-07.md).
