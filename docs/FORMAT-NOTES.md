# NTG1 format notebook — observed from the recovered image

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

> September 23 integration: [house numbers](HOUSE-NUMBERS.md) are decoded — one record per street name ID, with each address tied to a specific road link.
>
> September 22 integration: complete [street text](NAME-COMPRESSION.md) and [local/global POI records](POI-DECODING.md) are now implemented in both viewers. Historical statements below that names or POI positions are wholly undecoded are superseded. General search-key generation and a writer remain incomplete; [reader parity](READER-PARITY.md) separates current capabilities from those gaps.

## ED722 geographic alignment — September 11, 2026

The recovered native coordinates have an empirically supported angular interpretation:

```
longitude_degrees = native_x / 72000
latitude_degrees  = native_y * 0.000009
native_x = longitude_degrees * 72000
native_y = latitude_degrees / 0.000009
```

X increases east, Y increases north, with zero geographic offsets. The two axes have different angular units; neither a single metres-per-unit scale nor interpreting both axes with a common angular scale is correct. The inverse above returns floating-point native positions; it does not establish a writer's quantization/rounding convention.

This is an empirical ED722 interpretation validated against OSM, **not decoded datum metadata or a vendor specification**. The initial Monaco/Vatican coordinate magnitudes suggested these simple constants. No per-region fitting or offset was applied in the final comparison; Krumlov, Lerwick, Turku and Paris used the constants unchanged. Initial exploratory nearest-vertex affine fits in `work/projection_compare.py` were not adopted. The recognized version-9 XAC header contains `ED722` at file bytes 28–32; the implementation checks that field and the member prefix. Other dataset identities are not assigned this transform. Earlier statements below that no geographic transform is available are historical and superseded for this ED722 debug view only.

### Inventory and independent reference evidence

`projection-inventory.json` records 5,719 valid readable header rectangles, 22 short/unreadable and 69 unsupported/unordered-header omissions, raw XAH/Monaco/Vatican header hex, and nine freshly decoded samples totaling 261,488 source-addressed nodes. The valid rectangle envelope converts to longitude -18.152667…31.580361 and latitude 27.638721…71.169480 degrees, consistent with a European dataset including Atlantic islands. This is a coverage sanity check, not independent geographic verification of all tiles. Header inspection did not identify an explicit CRS/datum/scale declaration. The input recovery-map SHA-256 is `788ac61c0afb3e0a3eb8339f553bac5cf9dbd3eba7632671ab5e8283ce32fb03`, matching the version-0.6/0.7 analyses.

Small public OSM road-vector extracts were downloaded using Overpass `way[highway](south,west,north,east);out geom;`. No raster tile scanning or bulk offline tile download was used. Exact query boxes, OSM database timestamps, extract hashes, OSM node IDs, street names, native node addresses and residuals are in `projection-validation.json`. Input map identity is in the inventory; source ISO and recovery map were read only. Reference vector data and the OSM portion of the comparison image are © OpenStreetMap contributors, available under ODbL: https://www.openstreetmap.org/copyright. No derived database is published by this work.

The comparison forms junctions from unique graph neighbors, compares their fixed geographic positions, and retains all nearest-road-junction results. Control candidates require distance below 10 m, second-nearest junction farther than 20 m, equal degrees of 3–5, and a branch-direction assignment with every difference below 25 degrees. Duplicate native positions across sampled overlapping tiles are deduplicated. These are geometric correspondence candidates, not surveyed controls. Their error distribution is conditioned on that filter and must not be advertised as unbiased map accuracy.

| Region | All compared junctions | All nearest-junction median / p95 / max (m) | Control candidates | Candidate median / p95 / max (m) |
|---|---:|---|---:|---|
| Monaco | 527 | 6.50 / 73.12 / 115.15 | 49 | 2.17 / 7.00 / 7.93 |
| Vatican | 43 | 4.10 / 38.83 / 85.10 | 10 | 2.89 / 8.55 / 9.87 |
| Krumlov | 214 | 10.32 / 220.71 / 383.49 | 39 | 3.45 / 8.27 / 9.96 |
| Lerwick | 160 | 2.70 / 41.87 / 48.92 | 78 | 2.12 / 4.94 / 9.96 |
| Turku | 81 | 4.66 / 70.52 / 175.55 | 34 | 3.95 / 7.38 / 8.29 |
| Paris | 345 | 4.28 / 85.19 / 158.87 | 129 | 2.28 / 6.01 / 8.73 |

There are 339 candidates across six regions. `projection-validation.png` shows OSM geometry in gray, decoded straight links in cyan and candidate controls in pink. Visual inspection found coherent geographic placement in all six regions. Shape differences remain visible rather than being fitted away.

The largest three junction outliers per region are also compared with all downloaded highway vertices. For example, Monaco's 115.15 m nearest-road-junction outlier is 3.25 m from an OSM pedestrian vertex; Paris's 158.87 m outlier is 0.81 m from a pedestrian vertex. Krumlov's 383.49 m outlier is 10.15 m from an unclassified-road vertex. Thus the restricted junction graph produces some large correspondence errors even when geographic placement is close. Vatican outliers still include roughly 15 m differences. The report preserves every outlier; differing road coverage, graph segmentation, missing curves, source age and real positional errors are not exhaustively separated. No full-disc or survey-grade accuracy claim is made.

### Rendering and regression checks

`ED722Projection` converts native coordinates into a normalized Web Mercator square. `GeometryViewport` supplies the same forward/inverse viewport to geometry, raster tiles, fitting, node selection and native tile-bound hit tests. Mercator Y is nonlinear in native Y. Background On/Off does not change the viewport or fit separate layers. Coordinates stay floating point while rendering, avoiding the prototype's tile-corner rounding. Native JSON point values and source addresses remain unchanged; exports add `coordinateSystem: "ED722-angular-v1"` for recognized headers.

The UI now has one persistent **OpenStreetMap background** toggle. Unknown, unreadable or out-of-Mercator-range coordinate systems do not enable it. Only visible tiles are requested, with four concurrent requests, cancellation on viewport changes, an identifiable User-Agent, HTTP caching, a 256-image decoded cache, visible error/retry UI and a copyright link over the map. The map background is dimmed slightly for geometry contrast. Public tile availability is best effort. Provider requirements were checked against https://operations.osmfoundation.org/policies/tiles/; vector query syntax is documented at https://wiki.openstreetmap.org/wiki/Overpass_API/Overpass_QL.

`sh explorer/test-projection.sh` passed 339 saved OSM correspondence fixtures, header identity/range guards, native/geographic viewport inversion with pan and drag, and cursor-centered zoom. `sh explorer/test.sh` and `sh explorer/build.sh` passed; the build retains existing API deprecation warnings. Live Explorer checks verified OSM loading, attribution, closer zoom in Monaco and changing to Vatican with the toggle retained. A final visual-only adjustment dims the tiles and shortens the lower-left hint.

Reproduce the inventory and comparisons with `sh explorer/audit-projection.sh` (requires the source ISO/map plus cached `work/osm-monaco.json`, `work/osm-vatican.json`, `work/osm-validation-regions.json`; Python dependencies are NumPy and Pillow). That command performs no network requests. To refresh reference data, use the Overpass query above with these boxes, retaining new timestamps and hashes rather than claiming identical fixtures:

- Monaco: `(43.725,7.41,43.75,7.44)`.
- Vatican: `(41.899,12.442,41.907,12.46)`.
- The combined validation extract is a union of `(60.445,22.26,60.455,22.28)`, `(60.145,-1.16,60.16,-1.14)`, `(48.805,14.305,48.815,14.325)` and `(48.85,2.34,48.86,2.36)`.

Remaining work: identify datum/projection metadata if present, broaden geographic coverage to the dataset extremes, decode intermediate road shapes, and determine encoder quantization. Future generated-map validation should use this fixed transform and independent geographic fixtures; per-tile auto-fitting would conceal coordinate errors. Hierarchy opcodes and cost units are not prerequisites for this background viewer.

These observations describe this disc, not every NTG1 release. No vendor format specification has been confirmed. All offsets below are byte offsets, zero-based.

## Outer container: FLDB

All nine outer database files share the signature `FLDB` at offset 20. The header is little-endian:

| Offset | Width | Observed interpretation |
|---|---:|---|
| 0 | 4 | Member-table offset: 544 (`0x220`) |
| 4 | 4 | Value 1; semantics not established |
| 8 | 4 | Varying word; semantics not established |
| 12 | 4 | Member count |
| 16 | 4 | Member-record size: 36 (`0x24`) |
| 20 | 4 | ASCII `FLDB` |
| 32 onward | variable | Optional `!dbinfo0001` text |

Each 36-byte member record:

| Record offset | Width | Interpretation |
|---|---:|---|
| 0 | 4 | Little-endian payload offset relative to outer file |
| 4 | 4 | Little-endian payload byte count |
| 8 | 24 | NUL-terminated ASCII member name |
| 32 | 4 | Unidentified word; do not assume standard CRC32 |

All 5,955 observed entries have in-bounds, non-overlapping extents in directory order. Payload starts observed here are sector aligned, while lengths need not be. Padding is outside member lengths. Repacking requires reproducing more than these directory fields; the unidentified word and any internal integrity mechanisms remain to be established.

## Map sections

Many payloads are sequences of:

```
16-byte ASCII section label
4-byte big-endian payload length
payload[length]
```

The next section is at `current + 20 + payload_length`. A 16-bit big-endian word at the start of the payload behaves like a version field across examples, but this interpretation remains provisional.

Example: `ED722_GR0V_2.xac`, length 656:

| Relative offset | Label | Payload bytes | Total bytes |
|---|---|---:|---:|
| 0 | XAC HEADER | 176 | 196 |
| 196 | ZF-NAMEN | 92 | 112 |
| 308 | VEKTORBLOCK | 212 | 232 |
| 540 | LAYER 1 VERWEISE | 96 | 116 |

This chain accounts for all 656 bytes. Larger tiles contain multiple `VEKTORBLOCK` sections, `ZE-NAMEN`, `ZE-NAMEN-MMI`, `HAUSNUMMERN`, `LOCAL POIS`, and `RASTERINFOS`. The XAH file includes `ATTRIBUTE`, `ZF-TOKEN`, `ETA-KOSTEN`, `MAJOR ROAD`, `BUILD INFOS`, several `XAC-STRUKTUR` levels, and other tables.

The parser stops if a header overlaps unresolved bytes. A valid header allows locating the next section even if some of the current payload is damaged; the section remains marked damaged.

The final full-image audit identified **87,659 sections**. Of 5,871 members in the supported section-framed formats, 5,818 have section boundaries accounting for their full lengths and 53 stop early. Every early-stop member overlaps known damage. Full framing does not prove that the section payload is intact or semantically decoded.

## Dataset identification and recovery impact

The LIT payload contains `Europa NavTeq Q2/2017 NTG1`, `Q2_17 NTG1 ECE`, and a Harman copyright string. Several XAC/XAH headers contain December 2017 timestamp strings. These are observations from the image, not an independent provenance guarantee.

There are 5,810 XAC members split across three FLDB volumes (2,715 + 2,840 + 255 XAC members). Other members include place-name/postcode/POI tables, GDB and LIT data, and separate software and voice packages.

67 internal members overlap unresolved bytes. All their names begin with `ED722_DE`, ranging from `ED722_DE28_1.xac` through `ED722_DE3B_1.xac` with gaps. `DE` is consistent with a Germany grouping, but geographic bounds and tile-code semantics have not yet been verified. Some missing bytes may lie in archive padding rather than member payloads; the map remains authoritative for the ISO itself.

The member payloads account for 9,185,944 unresolved bytes. The remaining 28,008 unresolved bytes lie outside member payloads, in gaps/padding within the affected outer archive. Total unresolved ISO bytes remain 9,213,952.

## Next experiments toward an updater

1. Extend the partial vector decoder described below: resolve the extended-coordinate flags, curved shape records, inter-tile links and geographic projection. Require agreement with independently known locations before exporting longitude/latitude.
2. Resolve the tile code and bounds using XAH structure tables and raster indexes. Compare repeated fields across neighboring tiles; avoid interpreting arbitrary integer pairs as latitude/longitude.
3. Decode names and their references, house numbers, POIs, road classes, connectivity and turn restrictions. A drawn road network is not yet a routable network.
4. Investigate LIT/GDB and archive integrity words. Implement a no-change encoder that reproduces a known-good sample byte-for-byte before attempting modifications.
5. Define a source-neutral road model for geometry, names, attributes, junctions and restrictions. Import a small licensed OpenStreetMap extract into that model. Compile to NTG1 only after the target schema and indexes are understood.
6. Validate on a spare navigation unit or emulator before relying on an edited database. A checksum-correct archive alone does not establish firmware compatibility.

## Current map sources

OpenStreetMap provides reusable database content under ODbL, including attribution and applicable share-alike requirements: https://www.openstreetmap.org/copyright

Google Maps' additional terms restrict copying, bulk downloading and certain creation of other mapping datasets. Google Maps should not be assumed to provide a downloadable source for rebuilding this navigation DVD: https://www.google.com/help/terms_maps/

No online map content has been downloaded or inserted into the ISO. No proprietary database files have been uploaded.

## Geometry decoder added in version 0.2

The implemented subset reconstructs node positions in native database coordinates and joins mutually referenced local links. The map is a partial graph; no routing or geographic transform is claimed. The native reader omits an entire vector block if the recovery map marks any of its bytes unresolved.

### Vector-block payload header

Analysis [0.26](VECTOR-METRICS.md) identifies payload offset +2 as an unsigned Q15 horizontal scale. All 59,886 source words equal `floor(32768 * (125/81) * cos(floor((minY+maxY)/2) * 9e-6 degrees))`. Its role in routing quantities remains unresolved. The decoder exports it and provides a limited northern-Y field generator.

All offsets in this table are relative to the payload, after the 20-byte section header. Integers are big-endian.

| Offset | Width | Observed interpretation |
|---|---:|---|
| 0 | 2 | Version word: 3 in supported blocks |
| 2 | 2 | Q15 horizontal scale generated from the floored integer Y-bound midpoint; see analysis 0.26 |
| 4, 8, 12, 16 | 4 each, signed | Minimum X/Y and maximum X/Y bounds |
| 20, 24 | 4 each, signed | Reference X/Y for node coordinates |
| 28 | 2 | Apparent link count, including links outside the implemented local subset |
| 30 | 2 | Node count; matches complete group traversal |
| 56 onward | variable | Node groups |

### Groups and node boundaries

Each group starts with a 20-byte header: a word with top bits `11` and a 14-bit node count, a word giving the next group's **byte offset from the section start** (zero for the final group), and four signed 32-bit bounding coordinates.

Each node ends with a 16-bit backlink giving its starting **word index from the section start**. To recover a record's payload-relative start, compute `2 * backlink - 20`. The group end is known, so the decoder walks records backwards using these trailers. Forward searching is unsafe: attribute values can equal a valid backlink before the true trailer. All group bytes, counts, and boundaries must agree before the block is accepted. A final zero word is allowed as padding.

### Coordinates

For a record whose first word's high bit is clear:

```
x = block_reference_x + first_word  - 16384
y = block_reference_y + second_word - 32768
```

For records with the high bit set, the next two words behave as the low 16 bits of relative X/Y. The complete prefix interpretation is unresolved. The reader reconstructs a coordinate only when exactly one wrap by a multiple of 65,536 places it inside the independently stored group bounds. Groups spanning 65,536 units or more on either axis are not used to unwrap that axis. Any coordinate outside its group bounds is omitted.

This extended form is an evidence-supported inference, not a fully decoded bitfield. In the 66-tile sample, 896,529 of 897,193 declared nodes were accepted; 664 were omitted. The view uses database X/Y directly. Candidate angular scales were explored but are not implemented because the geographic transform has not been validated against surveyed points.

### Local links

A word of the form `0xC000 | target_node_index` is a candidate forward link. It is accepted only if the target node contains exactly one matching reverse reference of the form `0x4000 | forward_link_word_index`, with the reverse reference uniquely belonging to that target node. Coordinate words and node trailers are excluded from this search. Both endpoint coordinates must be accepted.

This reciprocal rule rejects one-sided pointers and ambiguous matches. Attributes have not been exhaustively parsed, so it remains a conservative experimental inference rather than a complete record grammar. Curved intermediate shapes, cross-block references, road class, directionality and turn restrictions are not derived from this subset. A line on the view is a straight connection between two accepted nodes.

### Validation and examples

The reproducible sample selects every 97th XAC file plus six named examples: 66 tiles total. It decoded 554 intact blocks, omitted two damaged blocks, and accepted 885,129 local links. All structurally processed intact sample blocks satisfied their group chains and node counts. Additional sections beyond a damaged section header cannot be discovered by this traversal and are not counted as decoded or omitted blocks.

| Example | Accepted nodes | Accepted local links |
|---|---:|---:|
| ED722_MO00_1.xac | 2,105 | 2,138 |
| ED722_VA01_1.xac | 163 | 164 |

Rendered examples are saved beside this notebook. They show coherent local networks, including the Monaco harbour area and an oval in the Vatican example, but visual resemblance alone is not a coordinate/projection validation. The JSON export retains section and record offsets so each point and link can be checked against the source bytes.

## Version 0.3: connections across blocks and name tables

This section supersedes the version 0.2 local-link coverage above. Sources remain read-only.

A reverse word `0x8000 | forward_word_index`, followed by a block ordinal, points into another vector block in the **same tile**. Ordinals refer to section order, not the header's global block ID. Omitted/damaged blocks retain their ordinal positions. The referenced forward word must equal `0xC000 | reverse_owner_node_index`. Local reverse words use `0x4000 | forward_word_index` without a block ordinal. Candidate reverse owners are collected per forward address; only a unique owner is accepted. Coordinate fields and trailers are excluded. This also recovers local links previously rejected because an unrelated attribute looked like a reverse reference.

Link orientation is storage orientation; no travel direction is inferred. Structural matches are counted even when endpoint coordinates are unavailable. The JSON includes raw node words and source offsets. The Map view highlights cross-block edges in orange and offers node selection, neighbor stepping and source-byte inspection.

The 66-tile audit matches 978,673 of 980,229 declared links in decoded blocks. Of these, 977,701 have accepted coordinates, including 88,089 cross-block links; 972 cannot be drawn. Counts agree in 64 tiles. DE28_1 has damaged omitted blocks and lacks 1,555 matches; IT6P_2 lacks one unexplained match. These mismatches remain visible rather than being filled with guessed edges. Monaco matches and draws all 2,332 links; Vatican matches and draws all 178. All counts are a sample, not a whole-disc completeness claim.

### Street and POI name storage

The Names view exposes validated table boundaries, dictionary fragments and search anchors, **not full decompression or road/POI associations**. Payload fields are big-endian; stored table offsets are section-relative, so subtract 20 to index a payload buffer.

| Field | ZE-NAMEN v2 payload offset | LOCAL POIS v9 payload offset |
|---|---:|---:|
| Declared names, u32 | 16 | 4 |
| Search anchor count, u32 | 4 | 24 |
| Search anchor offset/size, u32 pair | 8 / 12 | 28 / 32 |
| Dictionary entry count | 28 (u32) | 44 (u16) |
| Dictionary offset/size, u32 pair | 32 / 36 | 46 / 50 |
| Encoded name offset/size, u32 pair | 44 / 48 | 8 / 12 |

Each search anchor is 12 bytes: an eight-byte ASCII key prefix and a u32 offset within the encoded name stream. Dictionary storage is 250 entries of ten bytes, mapped to tokens 6–255. Each fragment ends at its first NUL; embedded controls are displayed as `<02>` etc. Bytes after NUL are not concatenated. The complete prefix/backtracking and control grammar remains unresolved: naive token expansion produces truncated or incorrectly joined names, so the app deliberately does not present those as names. **Update 2026-09-19:** the `ZE-NAMEN` grammar is solved; see [NAME-COMPRESSION.md](NAME-COMPRESSION.md).

All supported name tables in the 66 sampled tiles passed boundary, size and anchor checks. Monaco declares 286 street names and 579 local POI names; Vatican declares 48 and 7. `monaco-name-tables.json` records the exposed fields and source offsets. This does not establish that each declared name corresponds to a distinct road or POI entity.

### Remaining work before full viewing or encoding

Complete name decompression and references to geometry; intermediate shape points; extended-coordinate flags; verified geographic transformation; road attributes, travel direction and turn restrictions; inter-tile links; POI positions/categories and address associations; remaining RAS/ORT/PLZ/TLT section semantics. Then validate full-disc coverage and an unchanged-data round trip before attempting any replacement-map encoder. No current provider data has been imported.

## Version 0.4: name associations and tile relationships

Street-name IDs can now be associated with exact forward-link addresses, including multiple name IDs on one link. The reader validates the association-region framing, name/link counts and unchanged-data serialization. Map can highlight links by name ID; full text decoding is still incomplete. Tiles exposes the recorded neighbor lists and resolves intact member headers to tile IDs. The neighbor directory has 2,905 IDs, 14,723 directed references and 13 asymmetric pairs. 5,785 member headers were readable enough for mapping; 25 were omitted. Mapped members cover 2,902 tile IDs.

The detailed field layout, preservation constraints and encoder dependencies are in [ENCODER-READINESS.md](ENCODER-READINESS.md). Full-disc validation outputs are in `full-disc/`; the earlier 66-tile sample remains a separate historical result. The new region-level serialization check is not a complete database encoder or proof that changing map data will work in the vehicle.

## Version 0.5: descriptor boundaries and explicit extended coordinates

### Link payload framing

A forward descriptor is followed by at least one payload word. The payload continues while each word's high bit is set and ends with the first word whose high bit is clear. The payload can contain values that look exactly like forward or reverse descriptors. Those values must not participate in pointer matching. Local reverse descriptors consume one word; cross-block reverse descriptors consume two. A zero word ends the internal descriptor sequence; later node data remains opaque.

The initial fix established the sequence at a reciprocally supported address. The current reader instead uses the explicit metadata length described below. For example `8478 1076 F411 FE05 8301 FE05 8310 CE19 C162 000C ...` contains four metadata words before the real `CE19` forward descriptor. The payload's road-class, shape, direction and restriction semantics remain unresolved.

This framing resolves all 27 version-0.4 counterexamples without omitted blocks. Reproduce the native checks with `sh explorer/test-disc.sh`; results are in `link-regressions-v05.json`. The geometry JSON now includes each link's `attributeWords` (raw attribute/shape payload, not interpreted attributes) and `reverseRecordOffset`.

### Extended coordinate layout and inverse

For the three-word coordinate form, with first word `P` and subsequent unsigned words `Xlo`, `Ylo`:

```
x = referenceX + Xlo + ((P & 0xF) - 8) * 65536
y = referenceY + Ylo + (((P >> 4) & 0xF) - 8) * 65536
```

The X upper nibble is the low nibble; the Y upper nibble is the next nibble. Both use bias 8. Each relative coordinate therefore spans -524288 through 524287 (signed 20-bit range). The upper byte of `P` is preserved and still carries unresolved node metadata. The decoder independently verifies each coordinate against stored group bounds; it no longer guesses a wrap using those bounds. This supersedes the version-0.2/0.3 extended-coordinate hypothesis above.

The inverse derives the two biased upper nibbles and the low 16-bit words from the coordinate deltas, rejecting values outside signed20 range. `encodeExtendedCoordinates` preserves the upper prefix byte. It produces only these six bytes' word values: it does not relocate records, choose a coordinate mode, alter group bounds, rebuild names, or encode a replacement tile.

The full coordinate audit (`coordinate-validation-v05.json`) checks stored group bounds and unchanged six-byte reconstruction for every accepted extended record. The separate `full-disc-v05` audit validates revised link framing using the prior coordinate-selection logic; its visible-link/node counts predate the explicit-coordinate change. Structural link addresses and matches are independent of that coordinate-selection change. The prior full-disc report remains in `full-disc` for comparison.

Coordinate results: 59,100 readable blocks, 98,882,183 accepted nodes, zero out-of-bounds/rejected nodes, and 7,797,632 exact extended-coordinate round trips. This recovers all 54,179 nodes omitted by the previous bounds-based method. Damaged or undiscoverable blocks remain excluded; the counts do not imply recovery of missing ISO bytes. Reproduce with `sh explorer/test-coordinates.sh`.

### Explicit node metadata length

For extended nodes, bits 8–11 of the first word give a short metadata count. Bits 12 and 13 each add one optional metadata word. Their semantic roles remain unidentified. If the short count is 15, a following u16 gives the actual count, and that count word itself occupies space before the descriptors. The observed escape form has both optional flags clear; other combinations are rejected pending evidence. Bit 14 is unsupported. Compact-coordinate nodes have no such prefix metadata.

Thus `8478` precedes four metadata words, `9087` precedes one, and `B088` precedes two. `8F77  ...coordinates... 000F` precedes a count word plus 15 metadata words. The rare `B088` and explicit-count cases were found in SP3A_2 and UK0L_1 and added to regression tests. Connection descriptors are now parsed directly from these boundaries rather than found by searching for values resembling pointers.

### Boundary peer-node slots

After a zero word terminates the internal connection list, a boundary node has four slots, each containing a u16 global vector-block ID and a u16 node byte offset. The offset's high bit is set in the first three slots and clear in the last; its low 15 bits give a **byte offset from the target vector section's start**. `(0,0)` is an empty slot. Slot order and empties are preserved. Their complete role across graph levels is not yet established.

This is distinct from internal cross-block reverse links, which use a block ordinal within a tile and a word offset. Confusing those address spaces would corrupt an encoder.

In six source tiles, all 1,618 non-empty boundary references resolve to target node starts with identical native X/Y and reciprocal references. Some targets reside in higher-level `.b` containers. The audit indexes 63,943 distinct readable global blocks and verifies 2,071 duplicate copies byte-for-byte before selecting a copy. It refuses conflicting duplicates. Results and exact offsets are in `boundary-validation-v05.json`; reproduce with `sh explorer/test-boundaries.sh`.

The geometry JSON now preserves these references as `boundaryNodes`. These are peer-node correspondences, not newly inferred road edges or proof of travel permissions. New-map encoding will need to maintain global block IDs, target byte offsets, reciprocal references, slot ordering, graph levels and duplicated block copies consistently.

### Whole-disc node framing validation

The final coordinate/node audit independently parses and reassembles all 98,882,183 readable node records with zero layout errors. It frames 107,834,415 forward descriptors, checking each readable block against its declared count. All 7,797,632 extended coordinates re-encode exactly. The audit also parses 592,396 boundary-node tails containing 1,276,037 non-empty references. This full-disc tail count is structural validation; target-coordinate and reciprocal validation remains the separate 1,618-reference sample above. Metadata and link payload bytes are preserved opaquely during record reconstruction, so this is not proof of their semantic interpretation.

### Higher-level smart container directories

`VERYSMART XAC HD` version 1 contains a u16 version and u16 entry count, followed by fixed-stride entries. All fields are big-endian. `.b` entries are 16 bytes: u16 tile ID, u16 unidentified word (zero in every observed entry), u32 member-relative vector-section offset, u32 vector-section size, u32 names-section size. `.v` entries are 12 bytes with the same first four fields, indexing `LAYER 1 VERWEISE` instead of vector sections and omitting names size. Sizes include the 20-byte section header.

Each entry's body starts with a 24-byte `SMART XAC HEADER` section whose payload is u16 version 1 and u16 matching tile ID. The indexed offset is immediately after that marker. A nonzero payload size describes one `VEKTORBLOCK` (`.b`) or `LAYER 1 VERWEISE` (`.v`) section. Zero size means the section is absent; the offset then addresses the following section or end of file. In `.b`, a `ZF-NAMEN` section follows the vector span, including when that span is empty. Its size comes from the entry. These spans lead directly to the next marker; the final entry ends at the member's exact length.

All 65 containers pass these directory, marker-ID, offset, section-kind, size and whole-member-coverage checks: 14,525 entries (8,715 `.b`, 5,810 `.v`), including 2,768 empty payload spans. See `smart-index-validation-v05.json`; reproduce with `sh explorer/test-smart-index.sh`. This verifies the directory layout, not every indexed section's contents or the algorithm that constructs higher-level graphs.

## Version 0.6: link payload backward references

First payload word bit 11 selects a same-block backward descriptor reference; bits 0–10 give a 1–2047 word distance measured from the referring forward descriptor. Geometry exports now include the validated member-relative target byte offset. A relocation primitive regenerates this distance while preserving the remaining bits. The full new-input scan verifies all 22,687,835 references among 108,552,368 link payloads, with no invalid targets or chains. See [PAYLOAD-REFERENCES.md](PAYLOAD-REFERENCES.md) for exact examples, input provenance, validation scope and unresolved inheritance semantics, and `payload-validation-v06.json` for the scan results.

## Version 0.7: shared attribute field boundaries

Direct first-word values index the 2,048-entry `ATTRIBUTE` dictionary. First-word bit 14 supplies an optional local scalar before the shared record. Dictionary bits 31/15 request high/low word overrides; expanded bits 30/29 request a fixed pair and a variable list whose continuation bit is 14. Reference records select these shared fields from the earlier direct descriptor while retaining their own scalar, mode and tail. Mode-0 tails are empty in detailed records and exactly two words at higher levels.

All 108,552,368 readable payloads pass structural checks, including 95,481,414 independently constrained mode-0 endings. Structured encoding reconstructs 893,582 direct records exactly in a separate sample. Other tails remain opaque; packed attribute meanings and suffix units are unresolved. See [SHARED-ATTRIBUTES.md](SHARED-ATTRIBUTES.md) for the field order, flags, source counts, encoder limits and reproducible audits.

## Further cost/suffix analysis

The checked `ETA-KOSTEN` layout has two section-relative offset/size pairs describing 512 and eight big-endian u32 values. Its serializer reconstructs the complete payload unchanged. A candidate higher-level quantity packing uses a 12-bit mantissa and three-bit base-four exponent. Preserve the stored exponent: the broad mode-0 scan found 201 boundary aliases. All 5,527,714 values pass exponent-preserving reconstruction; this does not establish units or routing semantics. [COST-SUFFIXES.md](COST-SUFFIXES.md) records the candidate table indexing, counterexamples, exact scope and next path-aggregation test.

## Higher-level path references

`LAYER 1 VERWEISE` uses a 28-byte payload header, 24-byte index rows holding up to 17 descriptor addresses, and a command stream aligned to four bytes. An opcode below `0x40` precedes a u32 absolute reference; observed other classes are one-byte compact commands. Absolute-word bit 14 marks path starts. All 4,843 sections, 491,182 path indexes and 2,574,772 commands pass structural reconstruction and paired-vector checks. Index regeneration matches every source section. Lower-level block/word addresses and bit-15 stored orientation match all 653 sampled path starts. Full command execution remains unresolved; see [HIERARCHY-REFERENCES.md](HIERARCHY-REFERENCES.md) for offsets, proofs and relocation constraints.
