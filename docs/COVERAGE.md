# How much of the disc do we understand? — 2026-09-20, updated 2026-09-28

A byte-level stocktake of the NTG1 image (the study's source filename was
`mbndvdca-entg1v19.iso`, 4,670,652,416 bytes): how much of it is decoded to real content, how much only parses
structurally, and how much has never been touched. Numbers come from counting
members and named sections with the decoders in `webapp/ntg/`, not from estimates
of effort. The percentage allocation below is the September 23 stocktake; the
September 28 review used the local `mbndvdca-entg1v19_valid.iso` for app checks
but did not recompute these shares. Later scoped MMI decoding and the
unchanged-member repacker do not turn these reader shares into encoder progress.

## 1. Headline

Of the **whole ISO**:

| | Share | What it means |
|---|---|---|
| Understood as content | **~30%** | names, house numbers, POIs, coordinates and road topology can be read out |
| Parsed, not understood | **~18%** | records split byte-exactly, field meanings unknown |
| Untouched | **~52%** | almost entirely two large blobs: `.gdb` (30%) and `.LIT` (17%) |

Of the **map database only** (tiles + `.poi` + `.b`/`.v` + `.xah` = 2.42 GB, i.e.
excluding those two blobs, raster and voice):

| | Share |
|---|---|
| Understood as content | **~58%** |
| Parsed, not understood | **~35%** (mostly road-link attribute payloads) |
| Untouched | **~8%** (spelling tables, place names) |

"Understood" means the bytes can be turned back into their real-world content.
It does not mean every flag is explained: the road attribute bits (road class,
speed, lanes, one-way) remain empirical correlations against OpenStreetMap, not
confirmed vendor fields.

These percentages measure **reader coverage**, not the ability to generate new map
bytes. The [implementation plan](IMPLEMENTATION-PLAN.md) tracks the remaining
name/search, address, header and routing dependencies for the non-POI encoder.

## 2. The disc by file type

5,955 members, 4,663,785,575 bytes (the remaining ~6.9 MB is ISO9660 filesystem
overhead).

| Part | Files | Bytes | Share | Status |
|---|---:|---:|---:|---|
| Map tiles `.xac` | 5,810 | 2,373,615,560 | 50.8% | see §3 |
| `ED722_15_v32a.gdb` | 1 | 1,406,602,584 | 30.1% | **untouched**; `DEADBEEF` magic, entropy 7.3–7.4 bits/byte (compressed or image-like) |
| `ED722a.LIT` | 1 | 797,370,947 | 17.1% | **untouched** apart from a few KB of label tables (§4); header `Lit`, then "Europa NavTeq Q2/201x"; entropy ~7 |
| `ED722.ras` | 1 | 35,462,336 | 0.8% | untouched raster (`DB RASTERINFOS`), low entropy |
| Higher-level network `.b` | 33 | 14,614,908 | 0.3% | structure parsed (`VEKTORBLOCK`, `ZF-NAMEN`), path commands unknown |
| Voice `.sm5` | 11 | 10,431,008 | 0.2% | audio, not a target |
| Level references `.v` | 32 | 6,162,136 | 0.1% | index + command stream parsed, command semantics unknown |
| TMC location tables `.tlt` | 11 | 5,088,492 | 0.1% | untouched |
| Place names `.ort` | 16 | 5,001,024 | 0.1% | untouched (`ORTSNAMEN`) |
| `.xbd` / `.xb1d` | 4 | 5,778,356 | 0.1% | untouched |
| Global POIs `.poi` | 16 | 2,229,776 | 0.05% | **decoded** (see POI-DECODING.md §5.3) |
| Global header `.xah` | 1 | 1,077,088 | 0.02% | partly decoded: attribute dictionary, cost tables, tile neighbours, structure tables |
| `.gp4`, `.gp7`, `.plz` | 18 | 351,360 | 0.01% | untouched |

## 3. Inside the map tiles (2.37 GB)

Section totals across all 5,810 tiles (size + 20-byte framing header):

| Section | Sections | Bytes | Share of ISO | Status |
|---|---:|---:|---:|---|
| `VEKTORBLOCK` (road geometry) | 59,886 | 1,595,023,268 | 34.2% | structure fully parsed; content partly understood (below) |
| `ZE-NAMEN` (street names + link associations) | 2,843 | 256,021,380 | 5.5% | text and link associations readable; metadata/search generation open ([NAME-COMPRESSION.md](NAME-COMPRESSION.md)) |
| `HAUSNUMMERN` (house numbers) | 2,779 | 186,785,124 | 4.0% | **decoded** ([HOUSE-NUMBERS.md](HOUSE-NUMBERS.md)) — 99.7% of records byte-exact |
| `LOCAL POIS` | 2,812 | 167,548,168 | 3.6% | records readable; some metadata/generation open ([POI-DECODING.md](POI-DECODING.md)) |
| `ZE-NAMEN-MMI` (spelling / relationship tables) | 2,843 | 118,981,020 | 2.5% | mostly undecoded; a scoped name-indexed parent-link table was reconstructed in [POI-LOCALITY-MEMBERSHIP.md](POI-LOCALITY-MEMBERSHIP.md) |
| `LAYER 1 VERWEISE` | 2,861 | 26,738,032 | 0.6% | structure parsed, commands unknown ([HIERARCHY-REFERENCES.md](HIERARCHY-REFERENCES.md)) |
| `ZF-NAMEN` (place names per tile) | 5,810 | 21,568,336 | 0.5% | not decoded (layout visible, contents not read) |
| `RASTERINFOS` | 2,905 | 1,466,252 | 0.03% | not decoded |
| `XAC HEADER` | 5,810 | 1,254,960 | 0.03% | extents, tile ID and vector partitions readable; other fields/dependencies open |

### `VEKTORBLOCK` internals

Measured on six tiles (Belgrade, Monaco, DE0I, FR0X, UK00, IT00; 2.3 MB of
vector blocks), so treat as ±10% rather than exact:

| Part | Share of `VEKTORBLOCK` | Status |
|---|---:|---|
| Node coordinate records | ~30% | understood (real positions; ED722 projection) |
| Link attribute / payload words | ~31% | parses byte-exactly; meanings mostly unknown (see [SHARED-ATTRIBUTES.md](SHARED-ATTRIBUTES.md)) |
| Record framing, link endpoints, padding | ~39% | topology understood; framing exact, some fields opaque |

Counting coordinates plus roughly half the framing as "understood" puts about
half of `VEKTORBLOCK` in the understood column, which is how §1 is derived.

## 4. What was read out of `ED722a.LIT`

Only a small, uncompressed table area near the start of the member (about
315–450 KB in), which holds per-language string lists in a common entry format
(`u16 ID, u16 length, label`):

- POI category names (52 entries; 51 used on the disc)
- Restaurant cuisines (58 entries, all used)
- Shop types, sports facilities, nightlife and business types
- Hotel star ratings, price levels, accepted cards
- POI attribute names (cuisine, 24-hour opening, fuel type, rest-area type …)

Everything else in the 797 MB file is unexamined. Hotel star/price/review data is
**not** on this disc: the labels exist, but no POI uses them.

## 5. Where the remaining value is

1. **Road attribute payloads, ~0.5 GB** — they already parse; what's missing is
   the meaning of the bits (road class, direction, restrictions). Requires
   OpenStreetMap correlation of the kind in `webapp/analysis/`.
2. **`ZE-NAMEN-MMI` (119 MB) and `ZF-NAMEN` (22 MB)** — spelling and place-name
   tables; both sit next to formats we understand.
3. **`.gdb` (1.41 GB) and `.LIT` (797 MB)** — the two big blobs. Compressed or
   media-like, so a different kind of work from the record formats above.

## 6. Reproducing these numbers

- File-type totals: iterate `Disc.members` and sum `size` per `Item.kind`.
- Section totals: `Disc.inspect(member).sections`, summing `size + 20` per name.
- `VEKTORBLOCK` split: `GeometryDecoder.decode` per tile; node bytes ≈
  `len(points) × 5` (4- and 6-byte coordinate records), attribute bytes =
  `sum(len(edge.attributeWords) × 2)`, remainder = the rest of the section bytes.
- Entropy probes: 64 KB samples at 10/50/90% of a member.
