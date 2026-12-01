# POI FBB search trees (analysis 0.39)

September 26, 2026. **FBB framing and the supported prefix-tree storage format are decoded; exact locality membership is not.** The frozen candidate and independent Swift audit consume and reconstruct all **4,492 bytes / 134 trees / 1,329 nodes** in three selected local POI tables. All 837 leaf values address declared search anchors. The stronger interpretation, filtering POIs by exact equality with the tree's locality value, passes discovery but fails **44 of 205 reserved leaves**. Those failures remain evidence, not repaired predictions.

## Selection and reservation

[Selection](../../work/poi-fbb-selection-v39.json) reuses Vatican and Monaco for discovery. AU0N was reserved before FBB interpretation using the minimum `(declared count, member name)` among other level-1 tables with at least 100 records, from the historical v30 header inventory. This selects the 100-record Austrian table. All three tables had prior text/reader coverage; the reservation concerns this study's FBB interpretation, not historically untouched bytes.

The [freeze](../../work/poi-fbb-freeze-v39.json) records the candidate, ten focused tests, discovery result, source fixtures, reader dependencies and selection before the single AU0N trial. No candidate changes or additional countries/tiles followed that trial. Export and independent Swift source admission each verify all nine manifest payloads in `mbndvdca-entg1v19_valid.iso`.

| Cohort / member | POIs | FBB bytes | Trees | Nodes | Leaves | Leaves matching frozen locality rule |
|---|---:|---:|---:|---:|---:|---:|
| Discovery: `VA01_1` | 7 | 108 | 6 | 13 | 13 | 13 |
| Discovery: `MO00_1` | 579 | 3,168 | 54 | 1,069 | 619 | 619 |
| Reserved: `AU0N_1` | 100 | 1,216 | 74 | 247 | 205 | 161 |
| Total | 686 | 4,492 | 134 | 1,329 | 837 | 793 |

## Outer framing

POI payload header `+36` stores the FBB region offset **plus 20**; `+40` stores its byte size. Walking from that declared start yields:

| Marker | Following fields | Supported interpretation |
|---|---|---|
| `FBB1` | big-endian u16 locality value, u16 body byte size, body | One prefix tree. The size excludes the eight-byte marker/header. |
| `FBBT` | big-endian u16 category | Selects the category for following trees until the next marker. |
| `FBBx` | zero padding to the region's four-byte alignment | Terminates the region. |

Trees before the first `FBBT` are the unfiltered-by-category group in the discovery interpretation. Category markers agree exactly with the used POI category IDs, in ascending order, in all three members: 5 / 31 / 20 markers. There may be multiple locality trees per category. Tree locality values are **5** for Vatican and **160 / 170** for Monaco, agreeing with their local POI `cityNameID` values. AU0N demonstrates that equality is not a complete membership rule.

Treating body size as inclusive of the eight-byte header fails the next-marker control on **all 134 trees**. Vatican ends without padding; Monaco has three zero bytes after `FBBx`. The decoder verifies the exact padding length, not an arbitrary run of zeros.

## Node layout and address base

Each body is a tree of sibling lists beginning at body offset zero. Nodes have a raw symbol byte followed by a control byte and, in the supported subset, an optional extra integer byte:

| Control bits | Meaning in the validated subset |
|---|---|
| `0x80` | Last node in this sibling list |
| `0x40` | Leaf; integer is a search-anchor ordinal |
| `0x20` | Uninterpreted; rejected by this bounded decoder |
| `0x10` | One extra byte follows, required here to be below `0x80` |
| `0x0f` | Integer's low-width value or initial high bits |

Without `0x10`, `value = control & 15`. With it, `value = 128 * (control & 15) + extraByte`. There are **410 extended nodes**. No longer integer form is promoted from these observations.

For a branch, the child-list address is:

```text
childBodyOffset = nodeBodyOffset + 2 + value
```

The base is immediately after the first control byte, **before any extra integer byte**. For example, Monaco's first tree starts with `41 10 3F`: symbol `A`, branch value 63, child at body offset `0 + 2 + 63 = 65`. Its child begins with symbol `V`, forming prefix `AV`. Using the end of the entire encoded integer instead would select the wrong byte.

The alternative entry-start and body-start bases fail structural coverage on 20 trees each; the encoded-end base fails on seven. Controls that survive are not independent confirmation: 114 trees have no branches, and many remaining branches use the short form where two bases coincide.

The candidate traverses lists and demands exact, nonoverlapping coverage of every body byte. Swift independently scans physical node boundaries first and then traverses their graph. Both implementations agree on all **492 branches**, symbols, values, prefixes and leaf positions. A field inverse reconstructs all node bytes and envelope bytes from decoded fields, including original integer widths and padding; it does not copy the FBB buffer as its reconstruction.

## Anchor links and the failed semantic prediction

Each leaf carries an ordinal into the existing **12-byte anchor table**, not a POI ordinal or a compressed-text byte offset. Across these members, all 837 stored values are in range for their respective 1 / 37 / 7 anchors. Each referenced anchor supplies an eight-byte stored key and a text offset. Independently walking the compressed POI text verifies every one of the **45 anchors** at the start of POI `16 * anchorOrdinal`.

The frozen discovery interpretation was:

1. Restrict to POIs whose `cityNameID` equals the tree's locality value and, after `FBBT`, whose category equals the marker.
2. Match the node path against raw name bytes, appending zero as the end-of-name marker. Do not apply search-key folding or Unicode normalization.
3. Predict `leafValue = floor(firstMatchingPOIOrdinal / 16)`.

All **632 discovery leaves** match. In AU0N, **161 leaves** match and **44 have no matching POI under that exact locality filter**. There are no wrong anchor values among the leaves that do have matches. Numerical in-range targets on the other 44 do not establish their semantic membership.

All 44 failures concern locality values **154 (34 leaves)** or **178 (10 leaves)**. AU0N also contains eight category/locality combinations absent from the equality-derived POI groups: categories **10, 22, 29, 34, 40, 45, 46, 55**, all with value **154**. This is one additional group-set failure. No expected equality group is missing. A locality hierarchy or alias relationship is a possible explanation, not a decoded rule.

Example: the reserved tree at FBB offset **120**, with locality value **154** and no category filter, contains a leaf `F` pointing to anchor **1**. The POIs whose record `cityNameID` is 154 are ordinals 0, 52 and 53, named `RENNWEG (AS)`, `PARKPLATZ RENNWEG`, and `PARKPLATZ RIED`; none begins with `F`. The source value and target anchor are retained without choosing an alternative city by text or proximity.

Among the 793 successful equality matches, using the leaf value directly as a POI ordinal fails **787** times; using it as a compressed-text offset fails **725** times. The few equal numbers, mostly zero, do not distinguish those address spaces.

Leaves are **starting anchors, not complete result ranges**. There are 126 discovery and 17 reserved successful leaves whose matches occupy multiple 16-POI blocks. A future search implementation still needs supported membership, scanning and stopping behavior. Trie paths retain literal punctuation and digits; this study does not replace the independently studied anchor-key folding rules. Only one discovery leaf contains a non-ASCII path byte and one ends in zero, so broad character semantics remain unproven.

## Validation and decoder scope

[Python decoder/inverse](../../work/poi_fbb_probe.py) and [independent Swift audit](../../work/POIFBBAudit.swift) provide a strict analysis decoder for this storage subset. [Verification](../../work/verify_poi_fbb.py) imports no candidate functions, rereads all selected ISO members, compares independently decoded structures and complete POIs, reconstructs the full FBB regions, checks exact anchor text starts, and recomputes every semantic success, control and retained failure.

The verifier's **pass** means the reported calculations and failures are reproduced; it does not make the rejected locality rule valid. All **208 Python tests** pass, including ten new tests for pointer bases, field inverses, extended values, zero symbols, category headers, malformed lengths, overlap, unreachable bytes and padding. The Swift audit compiles and runs successfully against the verified ISO. Production readers and viewer behavior are unchanged by 0.39; the earlier 0.38 raw-city-field changes remain intact.

The future encoder can use these field inverses for unchanged supported trees. Choosing tree membership, constructing/minimizing tries, selecting node order/widths, longer integer forms, global FBB applicability and device search behavior remain outside the validated result. This is a Phase 4 storage milestone, not complete POI search or new-map generation.

## Evidence and reproduction

[Compact evidence](../../work/poi-fbb-evidence-v39.json) retains all 44 failed leaves with source positions, the group-set discrepancy, representative raw nodes, counts and hashes. Full [discovery](../../outputs/poi-fbb-discovery-v39.json), [reserved](../../outputs/poi-fbb-reserved-v39.json) and [verification](../../outputs/poi-fbb-verification-v39.json) reports stay under `outputs/`.

With canonical fixtures and audit outputs present:

```sh
python3 work/poi_fbb_probe.py discovery outputs/poi-fbb-discovery-v39-replay.json
python3 work/poi_fbb_probe.py reserved outputs/poi-fbb-reserved-v39-replay.json
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/POIFBBAudit.swift -o work/ntg-poi-fbb-audit
work/ntg-poi-fbb-audit mbndvdca-entg1v19_valid.iso work/poi-fbb-selection-v39.json outputs/poi-fbb-swift-v39-replay
python3 work/verify_poi_fbb.py outputs/poi-fbb-verification-v39-replay.json
python3 -m unittest discover -s work -p 'test_*.py'
```

Writers refuse existing destinations. The verifier reads canonical paths, so replay outputs are not fresh validation. Recreate missing fixtures with `python3 work/export_poi_zero.py mbndvdca-entg1v19_valid.iso work/poi-fbb-selection-v39.json outputs/poi-fbb-fixtures-v39`, requiring the frozen hashes to agree. Source ISOs remain read-only.

## Next bounded investigation

Investigate **local FBB locality membership**, starting from AU0N's retained equality failures and explicit source relationships among POI city IDs, local name/area records and the FBB locality values. AU0N is now discovery data. Reserve another table by header properties before interpreting its locality relationships or revising the rule. Test exact equality against source-defined parent/alias relationships only where such relationships can be established; text/geographic proximity must not choose a target. Freeze before one reserved trial and preserve unsupported groups. Search stopping behavior, trie construction, global city fields and collation/cost sweeps remain separate.
