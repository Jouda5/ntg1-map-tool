# Original Layer 1 index and block-reference readers

November 7, 2026. Original firmware routines now select indexed
`LAYER 1 VERWEISE` paths and iterate their block references in both
builds. Twelve paired controls verify 49 returned block IDs per build,
every copied command byte and every iterator field. The code audit
covers 1,072 paired instruction locations.
[Independent verification](../../outputs/rea-layer1-command-reader-2026-11-07/verification-v2.json)

The extractor at 3234502 calls the original header reader at 2132824,
which obtains the framed section through the loaded collection. It
reads the index count and pointer at section offsets 24 and 28 and
the command count, pointer and byte extent at offsets 36, 40 and 44.
The packed query combines a runtime block ID and an even descriptor
offset. Index rows contain a relative block, a descriptor offset,
a stream offset and sixteen descriptor deltas. The original comparison
and delta scan select direct rows, later deltas and a later relative
block. Original 651408 and its copy worker move exactly the selected
path bytes. A missing descriptor and an undersized destination return
−1 and zero length without writing the destination.

Initialization at 3235256 invokes the iterator at 3235674. The caller
supplies the maximum accepted command class. Each returned block ID
includes the detailed-layer runtime base obtained through original
2137416. Changing that supplied base by 320 shifts every returned ID
by 320 while preserving the original command bytes.

| Command family | Original block-ordinal operation |
| --- | --- |
| Class 00 | Read the absolute big-endian u16 following the opcode |
| Compact low bits 0–62 | Add the low six bits to the current class accumulator |
| Compact low bits 63 | Read a big-endian absolute u16 from the next two bytes |
| Change of command class | Reset the accumulator to zero for the next class |
| Class above caller limit | Return −1 and retain cursor and output |
| End or stale generation | Return −1 and retain cursor and output |

Class 3 follows the compact reader when explicitly admitted by the
caller. Its controlled fixture includes the extended form. Historical
source scans reported no class 3 records. The observed class limit
controls therefore describe the firmware operation on declared inputs.

The three-byte form establishes how a future encoder can represent
large gaps. The earlier Swift `ReferenceCompactDeltas` API encodes
low bits 63 as a single delta byte. That encoding crosses the original
reader's escape boundary. The retained 4,421-path exported sample has
zero `0x7f` or `0xbf` commands. Its existing compact lists supply
corroboration for the smaller delta domain. Any writer extending that
domain must emit the absolute u16 form and account for its extra
bytes in path/index extents.

The harness supplies a warm runtime-to-area mapping, collection,
loaded marker and generation state. Both lower synchronization services
are explicit boundaries. Header parsing, index selection, copying,
class selection, delta arithmetic and original returns execute in
the firmware. The retained first trial stopped at previously unadmitted
computed copy entries. The first verifier incorrectly checked an
unused fourth memcpy register. Its correction retains the original
three-argument ABI and all report bytes.

The separate path-expansion entry at 3236204 reaches 3236818. Its
static code calls the original detailed reader at 2373724 and ranks
successors by the low three category bits while excluding the incoming
packed key. Equal categories retain the first encountered candidate.
That continuation path needs execution against generated graph controls
before resolving the retained ambiguous paths. The block classes'
generation roles, hierarchy partitions and aggregation remain open.
