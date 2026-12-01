# Vector descriptor ownership and runtime point inputs

October 21, 2026. This closes the two point-input helper boundaries needed by R3's geometry/cache study. It establishes byte provenance and instruction behavior, without assigning quantity units or generating map fields. The enclosing cache-builder and arithmetic chain are a separate contract.

## Declared evidence and result

The [declaration](../../outputs/rea-vector-point-2026-10-21/declaration.json), SHA-256 `4e2f512e639ec895536bc8e15465ef550a1f5500656f31ebda368696bce1e436`, was frozen before the new map-to-helper associations. It names the already-exposed ED423/ED722 VA01, MO00 and FI2G detailed members and the existing REA captures. The frozen [release fixtures](REA-RELEASE-FIXTURES.md) supply each member's allocation, hash and vector-section identities. Current member bytes and every vector payload hash agree with that admission. Full ISO SHA-256/vendor-manifest verification is reused from the frozen fixture study; this run does not claim a new full-image admission.

The [harness and direct-byte model](../../work/rea_vector_point_consumer.py) verify the REA captures against the actual decoded software, then execute its original instructions using the bounded SH machine. All 37 source-locator instructions and 139 point-expansion instructions agree byte-for-byte with the captures. Their literal pools remain data, outside the executable ranges. Successful paths invoke no external helper. The unsupported-marker diagnostic is an explicit stub only in negative tests.

Across all 58 declared vector blocks, **88,857 complete runtime points** match the independent raw-byte model, and their coordinates additionally match the production block decoder. **187,384 descriptor-owner lookups**, including every forward and reverse descriptor, match independent group/backlink ownership. There are no mismatches, omitted nodes or unsupported source forms. [The report](../../outputs/rea-vector-point-2026-10-21/report.json) retains block origins/scales, current source identities, deterministic result digests and source-addressed examples.

| Member | Normal points | Compact extended points | Metadata-bit-12 points | All descriptors |
|---|---:|---:|---:|---:|
| `ED423_VA01_1.xac` | 97 | 4 | 0 | 212 |
| `ED423_MO00_1.xac` | 2,553 | 223 | 150 | 6,520 |
| `ED423_FI2G_1.xac` | 40,090 | 10,854 | 45 | 107,446 |
| `ED722_VA01_1.xac` | 163 | 0 | 0 | 356 |
| `ED722_MO00_1.xac` | 1,902 | 203 | 126 | 4,664 |
| `ED722_FI2G_1.xac` | 24,885 | 7,883 | 21 | 68,186 |
| Total | 69,690 | 19,167 | 342 | 187,384 |

The long-coordinate branch occurs only in synthetic controls. Equal tile labels do not establish matching geography or entities across releases. The comparison uses each vector's actual origin, scale and point bytes, with no ED722 metadata substituted for ED423.

## Source locator at decoded offset 2,168,584

Inputs are `R4 = full VEKTORBLOCK section address` and `R5 = descriptor byte offset relative to that address`. The generic 20-byte section header is included in the base. The routine truncates R5 to its low 16 bits. With a valid descriptor position, it scans forward over descriptor/payload words and the supported boundary-tail forms until it reaches the owning node's backlink; it returns twice that backlink in R0. The result is the **owning source-node byte offset** in the same vector section. It does not follow the descriptor's target index.

The independent model obtains ownership by walking group footer/backlink chains backwards, assigning each descriptor to its enclosing node interval. It does not reproduce the firmware's forward scanning algorithm. Original execution matches this independently obtained owner for 93,692 forward descriptors, 84,304 within-block reverse descriptors and 9,388 cross-block reverse descriptors.

A null vector returns zero without a vector read. There is no ownership, version or allocation validator inside this routine. A changed backlink can produce an interior byte address; the external source association check detects that corruption. The caller must provide a valid descriptor and mapped readable bytes.

## Point expansion at decoded offset 2,168,820

Inputs are `R4 = full vector-section address`, `R5 = point byte offset` and `R6 = destination address for 12 bytes`. R5 is truncated to its low 16 bits. The routine writes every destination byte, in this order:

| Destination | Source/operation |
|---|---|
| `+0..3` | X coordinate plus vector's 32-bit origin at section `+40`, modulo 2³² |
| `+4..7` | Y coordinate plus vector's 32-bit origin at section `+44`, modulo 2³² |
| `+8` | Zero byte |
| `+9` | Signed metadata annotation described below, or zero |
| `+10..11` | Exact big-endian 16-bit word from vector section `+22` |

The last word is the block scale field already exposed by the vector header decoder. Here its established operation is a direct copy, including both bytes. This helper does not assign its physical units. R0 is scratch/result state from the selected path; it is not an established success flag.

Let `h` be the point's first big-endian word. For normal points (`h & 0x8000 == 0`), the deltas are `(h & 0x7fff) - 0x4000` and the following unsigned word minus `0x8000`.

For extended points (`h & 0xc000 == 0x8000`), the low nibble and the next nibble supply the high X/Y bits. If bit 13 is clear, two following big-endian 16-bit values supply the low bits: `deltaX = ((h & 15) - 8) * 65536 + lowX`, with the corresponding Y expression using `(h >> 4) & 15`. The coordinate encoding occupies six bytes total. If bit 13 is set, each low value occupies three bytes instead: combine each header nibble at bit 24 with its 24-bit low value, then subtract `0x08000000`. This form occupies eight bytes total and has synthetic instruction validation only.

For an extended point with bit 12 set, bits 8–11 give the number of opaque metadata words following the coordinates. A value of 15 replaces that count with the next unsigned word plus one, including the count word itself. The helper reads the word immediately after those metadata words and writes `((word >> 8) & 31) - 16` as the signed byte at destination `+9`. Its range is −16..15. No elevation, grade, travel or quantity meaning is inferred from that annotation. Bit 12 clear produces a zero annotation. A normal coordinate word's bit 12 is part of the coordinate and does not activate this branch.

A null vector or null output skips point reads and output writes. Marker `h & 0xc000 == 0xc000` invokes the explicit diagnostic boundary and produces no point writes. The routine itself does not validate vector version, section length or point ownership; the harness refuses unmapped/truncated reads. No target-block lookup is performed here. The caller must select the target section before expanding a target point.

## Concrete fixture for the cache study

The report includes a minimal memory fixture touching only the fields read by these routines. It is not a complete generated vector section. Put scale `0x8000` at section `+22`, and zero origins at `+40/+44`. Then supply these words:

| Section byte offset | Word | Role in the fixture |
|---:|---:|---|
| 96 | `0x4000` | Source normal X encoding |
| 98 | `0x8000` | Source normal Y encoding |
| 100 | `0xc036` | Forward descriptor, whose low 14 bits times two select point 108 |
| 102 | `0x0000` | Terminated payload |
| 104 | `0x0030` | Owning source backlink: 48 words → byte 96 |
| 108 | `0x400a` | Target normal X encoding |
| 110 | `0x8014` | Target normal Y encoding |
| 112 | `0x4032` | Reverse descriptor pointing to forward descriptor byte 100 |
| 114 | `0x0036` | Target-node backlink: 54 words → byte 108 |

Original execution of `source(section,100)` returns **96**. Expanding 96 yields `(X=0,Y=0,byte8=0,annotation=0,scale=32768)`; expanding 108 yields `(10,20,0,0,32768)`. This distinguishes the current node from its target using actual instructions. It supplies concrete memory inputs for the enclosing cache-builder study; that caller's arguments, cache writes and subsequent arithmetic require their own validated execution.

## Controls, reproduction and limits

The run includes 1,725 synthetic point cases: normal bounds and scale boundaries, all extended high-nibble pairs in compact/long forms, unsigned arithmetic wrap, all annotation values, and fixed/extended metadata counts. Twelve [tests](../../work/rea_vector_point_test.py) additionally detect source-mask and coordinate-bias literal mutations, changed backlinks/coordinates/origins/scales, wrong source-versus-target models, low-16 offset behavior, ignored annotation bits, null inputs, the diagnostic marker and truncated bytes. Changing a backlink changes the helper's returned address rather than creating a firmware refusal; the tests preserve that distinction.

Run from the repository root with a fresh output path:

```sh
python3 work/rea_vector_point_consumer.py \
  --declaration outputs/rea-vector-point-2026-10-21/declaration.json \
  --output NEW_REPORT.json
PYTHONPATH=work:webapp python3 -m unittest work/rea_vector_point_test.py -v
```

`point_model(vector_bytes, offset)` returns the independently constructed 12 bytes and source-field details. `PointHarness(image,vector).source(descriptor_offset)` and `.point(point_offset)` execute the original helpers. The [evidence manifest](../../outputs/rea-vector-point-2026-10-21/evidence.json) pins inputs, code, tests and outputs. Source ISOs remain read-only; POI, reserve and name bodies receive no new semantic inspection. No production code, shared instruction engine, projection or writer guard changes were made. These point inputs reduce an opaque geometry boundary; they do not establish a forward quantity rule, legal travel, map generation or a phase exit.
