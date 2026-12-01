# Generated XAH layered ranges

The original initializer consumes generated L1–L4 frames in both firmware
images. The encoder derives contiguous starts in section order and then
selector order. It also derives the total for XACDB HEADER field +76.
The per-section counts and opaque metadata remain caller inputs.
[Layer encoder](../../webapp/ntg/xah_layers.py)

The dense trial uses four sections with all four frames and totals 28
values. The sparse trial uses two sections, omits L2 and L4 and totals
five values. Both use distinct generated base records and inherit the
same declared transport and task setup. The original code formats and
looks up the four exact 16-byte names for each run. Each present version 1
frame starts its 44-byte records at +24.
[Native trial declaration](../../outputs/rea-xah-layer-structure-2026-11-05/declaration-v1.json)

For each section and selector, the original code writes the two halfwords
from source row +16 and +18 into a six-byte slot at collection row
`346 + 6 × selector`. An absent layer sets both halfwords to zero. A
present empty row retains its generated start. The high three bits of the
third halfword encode whether source DWORDs +24, +32 and +40 are nonzero
when the count is positive. A positive count with bit 15 clear invokes
diagnostic 4234. The tested empty row with +32 equal to 141 and +40
equal to 1 invokes diagnostics 4235 and 4236, then clears all three
presence bits. Absent layers clear the same bits and invoke 4233.

L1 also stores source +0 through +12 at row +68 through +80, and source
+20 through +32 at row +12 through +24. The original code compares the
unsigned row values at +12 and +20. Root +14350 holds 1 only if every
section has +12 greater than +20. The dense control changes the flag from
1 to 0 and produces two comparison diagnostics per image. The sparse
control retains 1. Both controls then reach the original missing
`MAJOR ROAD` branch, which sets the high two bits at row DWORD +84
to binary `10` and reaches internal offset 2399458.

Independent checks cover four native runs, 160 range source bytes, 216
layer DWORD reads and the complete captured states including the 64 KiB
pool. The original initializer clears the generated number of pointer
table entries and reuses the low read buffer after moving the XAH.
The first checker expected the low copy to persist into the layer stage.
The corrected checker verifies it before allocation and the relocated
copy after allocation. It also separates finder length reads from layer
DWORD reads and checks the inherited diagnostic boundary separately
from the collection writes. The original observations are retained.
[Independent verification](../../outputs/rea-xah-layer-structure-2026-11-05/independent-verification-v2.json)

The layer, comparison and fallback audit checks 1,091 instruction
locations, 112 relative targets, 119 literal loads and 32 computed
formatter transfers. The transfer checks include each indexed source
table read and the resulting executed target in both images.
[Code audit](../../outputs/rea-xah-layer-structure-2026-11-05/code-audit-v1.json)

The generated ranges still need a composed lookup test against the
newly initialized collection, particularly for omitted layers. The
existing address reader checks L1 count against the number of framed
`VEKTORBLOCK` sections and uses the start as the runtime vector base.
That is a concrete link for deriving counts when the map writer emits
the detailed members. Later initialization reaches an `ETA-KOSTEN`
lookup and dispatcher setup. These runs end at an internal stop after
the `MAJOR ROAD` fallback. Full initialization and the provider image
remain open. [Address reader](../../webapp/ntg/address_service.py)
