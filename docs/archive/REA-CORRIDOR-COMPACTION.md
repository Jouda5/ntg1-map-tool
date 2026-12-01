# Original corridor-based vector cache compaction

November 8, 2026. Original corridor collection now feeds original cache
compaction on the same live memory in both firmware builds. Collector 2464136
writes the packed corridor values; compactor 2460956 calls original predicate
2471580, removes selected vector frames, moves retained frames through original
`memmove` 651480 and updates the global runtime pointer table.
[Independent full-state verification](../../outputs/rea-corridor-block-work-2026-11-07/compaction-verification-v1.json)

The investigation began November 7; its artifact directory retains that date.
No original ISO or source-map fixture was opened for these controls. The six
authored straight-road frames contain 42 nodes and 36 roads. Their runtime IDs
are 256–261 and their framed sizes are 116, 140, 164, 188, 212 and 236 bytes.
Raw headers and reciprocal incidences, Python decoding and independent Swift
readback agree on every generated point, road, attribute and physical address.

## What the compact classes do here

The actual collector produces values `[2, 1, 3, 1, 2, 7]` for those frames
from declared absolute/class-01/class-10/controlled-class-11 commands. As
previously established, absolute references and class 01 produce value 1,
class 10 produces 2, and controlled class 11 produces 3. Historical source
scans found no class 11 commands.
[Collector contract](REA-LAYER1-BLOCK-CONSUMERS.md)

The compactor consumes two supplied byte cutoffs at collection-row offsets
4 and 8. The controls place them after frames 3 and 5 respectively. Its
requested layer argument selects these retention windows:

| Requested layer mode | Original retention rule | Retained frame indices in the base control |
| --- | --- | --- |
| 1 | Before the first cutoff, retain corridor values ≤1 | 1, 3 |
| 2 | Retain the complete prefix before the first cutoff | 0, 1, 2, 3 |
| 3 | Retain the first prefix unconditionally; in the next window retain values ≤2 | 0, 1, 2, 3, 4 |
| 4 | Retain the prefix before the second cutoff | 0, 1, 2, 3, 4, 5 |

Frames at or after the selected upper cutoff are discarded. Mode 4's second
cutoff is the end of the current six-frame fixture. The byte cutoffs are
declared runtime metadata here; their production from a complete XAC member
and their broader hierarchy meaning are separate requirements.

Changing only class bits swaps frames 0 and 3 between values 1 and 2. Mode 1
then retains frames 0 and 1 instead of 1 and 3, with identical source geometry.
Changing frame 4 from class 10 to controlled class 11 makes mode 3 discard it.
An empty-result control removes all six frames. A filtered owner at layer 2
requested at layer 3 returns without an upgrade or mutation. An invalid area
returns zero without compaction and takes its original quiet diagnostic.

This establishes a concrete use for the class distinction in cache retention.
It does not establish independent membership generation or physical DVD load
priority. The class-01 overinclusion counterexamples remain unresolved.

## Relocation and ownership

Mode 1 moves frame 1 from byte 116 to byte 0 and frame 3 from byte 420 to byte
140. The first move overlaps its source. All 328 retained bytes remain exact,
including their runtime IDs and frame-relative node/link addresses. Original
code returns the removed length 728, updates retained global pointers to the
new frame starts and writes zero to all four discarded entries.

The original helpers update the inline owner type, area, layer, used length
and ownership states. Original shrink 2389712 permits the empty-result
control's zero used length. Unused buffer tails retain their actual stale
contents; they are not cleared by the harness. Global pool ownership records,
related-area cleanup, root counters, lock state and unrelated pointer entries
are checked along with the complete vector buffer.

Nine paired controls run original collection followed by original compaction,
with no result, predicate, row, memory-move, pointer or ownership hook. The
independent model checks all twelve recorded regions and every ordered
relevant write. Both builds return normally with the saved ABI intact.
The exact read-domain audit checks 603 physical vector/pointer reads per build
against the source bytes and expected header/ID/copy/pointer fields. Every
computed transfer belongs to the paired original signed dispatch table.
[Read and dispatch audit](../../outputs/rea-corridor-block-work-2026-11-07/compaction-supplement-verification-v1.json)

Twelve report corruptions refuse, covering retained bytes, discarded pointers,
stale tails, owner size/release, a missing copy byte, copy length, predicate
threshold, root-counter clearing, services, reads and dispatch. The separate
diagnostic supplement checks all original call sites and recorded register
arguments and rejects an added diagnostic.
[Diagnostic verification](../../outputs/rea-corridor-block-work-2026-11-07/compaction-diagnostic-verification-v1.json)

## Original vector getter readback

Original 2128900 is also executed on the saved post-compaction root, pointer
table and frame bytes. Runtime IDs 257 and 259 return the relocated framed
addresses and exact authored frame contents. The four removed IDs return
zero. The exclusive global-bound and not-ready controls return zero without
reading the pointer table. All eight queries agree across the two firmware
builds and preserve the saved cache bytes.
[Original getter readback](../../outputs/rea-corridor-block-work-2026-11-07/compaction-readback-verification-v1.json)

This readback restores saved state into a new CPU. It is distinct from the
uninterrupted collector-to-compactor execution and from physical vector IO.
REA captures `ev_220edf4cec3bded1b1d45b8609ecf197bc04bb1d9ba1c0c21c9db61dcdf573cd`
and `ev_ff5a0f0a210f025a5959b879012b71b66599ce4a5b2c80208670899a129f4210`
provide the newly required original compactor/getter instruction and literal
bytes. Their combined audit covers 1,419 paired executed locations.

## Remaining integration

The harness supplies coarse command rows, generated frame storage, cutoff
lengths, inline owners, global pointer table, warm area/runtime metadata,
an empty related-area association list and quiet diagnostics. Only the two
established lowest synchronization services are modeled. Cache relocation
does not rebuild member headers, block partitions, cross-level duplicates,
address associations, containers or an image.

Follow the actual loading path at 2467320 → 2151798 and its context/readiness
inputs, reusing the established native/queued/member-read contracts. The
surrounding caller at 2463058 first collects corridor blocks, then computes
storage requirements at 2465276 and selects a memory profile at 2466542 before
loading at 2467844. Those later loading/profile operations remain static leads.

Independent class 01/class 10 membership, coarse partitions and boundaries,
quantity aggregation, provider conversion and derived-image acceptance remain
open under the full implementation goal. The
[checkpoint manifest](../../outputs/rea-corridor-block-work-2026-11-07/manifest.json)
preserves its complete corridor-collection parent inventory and every new
declared source/output.
