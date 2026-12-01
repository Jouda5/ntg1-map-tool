# Street class catalog and ordinal generation — October 4, 2026

## Subsequent edit contract (v26)

[STREET-EDIT-CURRENT.md](STREET-EDIT-CURRENT.md) completes the current generated-storage member dependency audit with 482 tests and independent raw/native checks. The Vatican edit retains catalog/ordinals and correct trailing fields. Export remains refused; the [live plan](IMPLEMENTATION-PLAN.md) now follows restricted street search admission. The v25 trial below retains its dated test count and then-current next task.


## Result

**V25 establishes a scoped storage inverse for the name-word high byte and trailing catalog.** In all five selected source tables, the high byte consistently addresses a two-byte catalog row as a zero-based ordinal. Catalog values are unique, every row is used, and rows follow their first occurrence in name-record order. The standalone street generator now accepts explicit **per-record u16 `class_code` values** and derives both the catalog and each record's high byte. It accepts no original ordinals or catalog order.

**466 Python tests pass**, including fourteen new catalog tests; nine native mutation/schema controls refuse. Independent raw Python and native Swift agree on **22 sections / 34,059 names / 656 catalog rows / 4,074 road links**: seventeen synthetic cases, four reused source sections and a header-reserved `DE5T` section. The source subset contains **631 names / 109 catalog rows / 4,064 links**. Each source reader independently verifies all nine vendor manifest payloads.

`class_code` names the explicit two-byte catalog value in this prototype; its two bytes' meanings remain unknown. Source class values are resolved through the proposed lookup itself. Independent checks establish storage consistency, uniqueness and first-use ordering; they do not supply an independent semantic classification or a text-to-class rule. A zero-based catalog-relative **word address is numerically identical to a row ordinal** and cannot be distinguished by these storage checks.

The production member writer/verifier, both apps, ISO and earlier code/evidence remain unchanged. Only standalone sections and audit artifacts were written. **Edited-member export remains refused.** Next: refresh the bounded street-edit dependency contract using this generated catalog and its explicit class context, then inventory the remaining opaque/search/container gates in the [live plan](IMPLEMENTATION-PLAN.md).

## Declaration, reservation and freeze

The [v25 declaration](../../work/street-catalog-selection-v25.json) predates new source interpretation. It uses the [v24 observation](STREET-ROW-DEPENDENCIES.md), declares zero-based ordinal lookup, catalog uniqueness/all-used/first-use order, fixed unit/base/order controls and an explicit-class-code generator. The ten failed v24 direct tag/trailer/dictionary models remain frozen.

[The selector](../../work/street_catalog_select.py) uses the already hash-pinned v24 inventory of 219 qualifying headers. It excludes all four v24 body cohorts, requires at least 32 catalog rows, then selects the smallest `(name_count, street_size, filename)`. It reads no new bodies. This selects **`ED722_DE5T_1.xac`: 40 names / 35 rows / 3,096 street bytes**, street member offset 1,224, with a 72-byte trailing extent. This is a reservation within the catalog trial; historical whole-member novelty is not claimed.

After the four reused discovery sections and seventeen synthetic cases passed independently, the [499-input freeze](../../work/street-catalog-freeze-v25.json) pins the selection, selector, generator/fixtures, producer, raw/native auditors, binary, fourteen tests, nine native refusal controls and all discovery/synthetic outputs. It precedes reserved body access. The reserved trial uses the unchanged rule, unchanged implementation and unchanged selected table; all checks pass without refinement or reselection.

## Generated inputs and recipe

[The public serializer](../../work/street_catalog.py) receives:

- Ordered records: text bytes, explicit u16 class code, B5 flag, optional tag, optional decimal trailer and its explicit width.
- Explicit anchor ordinals/keys, dictionary bytes, association entries/vector context, reserved word and unresolved stream-record word.

It rejects record `area` values, supplied `trailing_rows`, catalog order/ordinals and other source layout/header/footer fields. The frozen v23 physical serializer and earlier text/metadata/association recipe supply the rest of the storage.

1. Walk records in input order.
2. On the first occurrence of a full u16 class code, append it to the catalog and assign the next ordinal.
3. On repetition, reuse that ordinal. Identical low bytes with different high bytes remain different full codes.
4. Put the ordinal in name-word bits 8–15, preserving the separately generated prefix/B5/TAG/TRL fields.
5. Emit the derived catalog through v23, generating row count, byte locator, aligned extent, row bytes and zero padding.

The one-byte ordinal has capacity **256 distinct codes**. Exactly 256 are supported, including ordinal 255; a 257th distinct value refuses. Booleans, negative/oversized numbers, floats and noninteger codes refuse. Empty records generate an empty catalog in synthetic fixtures; empty-source conventions are not newly established.

The source adapter refuses duplicate catalog rows, out-of-range ordinals, unused rows or catalog order inconsistent with first use. The supported canonical subset is explicit; this is not a claim that every vendor table must obey it. No broad all-disc body scan was made.

## Source checks and controls

| Member | Names / anchors / links | Catalog rows | Original locator | Generated locator | Original size | Generated size |
|---|---|---:|---:|---:|---:|---:|
| `VA01` | 48 / 3 / 143 | 16 | 3,332 | 3,916 | 3,364 | 3,948 |
| `MO00` | 286 / 18 / 2,090 | 16 | 10,360 | 13,688 | 10,392 | 13,720 |
| `CS0Y` | 243 / 16 / 1,639 | 31 | 8,444 | 10,856 | 8,508 | 10,920 |
| `MK02` | 14 / 1 / 129 | 11 | 3,008 | 3,068 | 3,032 | 3,092 |
| Reserved `DE5T` | 40 / 3 / 63 | 35 | 3,024 | 3,148 | 3,096 | 3,220 |

Each source's original high-byte sequence, every catalog code and all other logical text/metadata/anchor/dictionary/association inputs reconstruct exactly. Alternative compression changes section sizes and physical pointers while preserving the class catalog and its ordinals.

All five sources reject the declared one-based ordinal, byte-address and one-based word-address alternatives, and reject ascending-code and reversed-first-use catalog order. One-based ordinal and one-based word-address controls are the same numeric alternative and are not counted as independent interpretations. Zero-based catalog-relative word units remain equivalent to the supported ordinal representation.

Class codes were obtained as `original_catalog[original_high_byte]`. Recreating those values alone would be a circular semantic argument. The additional constraints—unique catalog codes, complete use and sequential first introduction—are checked independently against original encoded arrays before generation. The result supports this canonical storage inverse with caller-supplied context; class meanings and classification generation remain separate.

## Synthetic changes and refusals

The seventeen cases preserve the previous empty/duplicate/prefix/run/metadata/association/32,768-name boundary cases. They add zero/max/duplicate codes, 255/256 distinct-code boundaries and a class merge.

- The text edit keeps every class value/catalog/ordinal unchanged; it adds **10 compressed stream bytes / 8 aligned section bytes**, with updated downstream pointers.
- The explicit class merge changes `[0, 1, 0, 2]` to `[0, 0, 0, 1]`, removes a catalog row and reduces the section by **4 aligned bytes**, while leaving its text stream identical. This is a synthetic storage edit, not an established vendor class change.
- Fourteen tests cover full code identity, first-use/repeat behavior, capacity, malformed/schema/source-field refusal, complete raw ledgers/readback, empty catalogs, duplicate/unused/out-of-range/noncanonical source catalogs, text/class changes, controls, native report tampering and unconditional export refusal.
- [Nine native controls](../../work/street_catalog_refusal_probe.py) recompute candidate file hashes, then refuse wrong/out-of-range ordinals, changed/duplicate/reversed catalog storage, supplied catalog rows/source areas, boolean codes and capacity overflow. They write no native result.

## Independent implementation and coverage

[The producer](../../work/street_catalog_probe.py) reads logical sources with frozen v23 parsing, checks canonical source catalogs, converts to explicit per-record codes and invokes the new serializer. [The raw verifier](../../work/verify_street_catalog.py) independently computes catalogs/ordinals/controls and uses frozen raw name/vector walks and the complete generated compression/layout/association ledger. It independently rereads source ISO bytes and repeats header inventory/ranking during discovery. It imports neither the catalog generator nor Python name decoder.

[Native Swift](../../work/StreetCatalogAudit.swift) independently constructs the catalog and ordinals from public inputs, checks original raw source words/catalogs and controls, and runs the native name decoder plus an independent generated text/metadata/layout/association recipe. It independently reads source vector contexts and ISO sections. Raw/native agree on every source/generated code, ordinal, control, record/metadata field, region, anchor pointer, road link and digest.

Source standalone ledgers total **22,010 generated / 12,890 supplied bytes**. Class-code values are explicit semantic context even though their catalog encoding and ordinal assignments are generated storage. These alternative standalone ledgers do not increase production whole-member coverage, which remains **4,313 Vatican / 48,514 Monaco regenerated bytes** in v16. No source classification, text order, key or dictionary-construction algorithm is claimed.

## Evidence and reproduction

[Compact evidence](../../work/street-catalog-v25-evidence.json) records **117 code/audit/test hashes**, **57 new output hashes**, **304 unchanged prior output hashes**, all five source results, controls, text/class changes and the freeze. Earlier member/native/UI audits were hash-rechecked rather than rerun; no device test was performed.

With original frozen files retained, use fresh output paths from the repository root:

```sh
python3 -m unittest discover -s work -p 'test_*.py'
python3 work/street_catalog_select.py outputs/street-catalog-v25-replay/headers.json
python3 work/street_catalog_probe.py mbndvdca-entg1v19_valid.iso outputs/street-catalog-v25-replay/headers.json synthetic outputs/street-catalog-v25-replay/synthetic
work/ntg-street-catalog-v25-audit mbndvdca-entg1v19_valid.iso outputs/street-catalog-v25-replay/headers.json outputs/street-catalog-v25-replay/synthetic/report.json outputs/street-catalog-v25-replay/synthetic/native.json
python3 work/verify_street_catalog.py mbndvdca-entg1v19_valid.iso outputs/street-catalog-v25-replay/headers.json outputs/street-catalog-v25-replay/synthetic/report.json outputs/street-catalog-v25-replay/synthetic/native.json outputs/street-catalog-v25-replay/synthetic/independent.json
python3 work/street_catalog_refusal_probe.py outputs/street-catalog-v25-replay/headers.json outputs/street-catalog-v25-replay/synthetic/report.json work/ntg-street-catalog-v25-audit outputs/street-catalog-v25-replay/refusal
```

For original-source replay, substitute `discovery` and `reserved` stages with their own fresh destinations, then run the same native/raw commands. Synthetic stages do not open the ISO; original-source stages each require nine manifest checks. The reserved stage checks all original freeze hashes.

The frozen binary was built in Swift 5 mode with `Core.swift`, `Geometry.swift`, `Attributes.swift`, `Costs.swift`, `Names.swift`, `Directory.swift`, and `work/StreetCatalogAudit.swift`, using `work/swift-cache-parity` as the module cache. Preserve that binary when replaying; build a separate binary for changed experiments.

## Next work

Refresh the bounded street-edit dependency contract with v25 generation. Keep explicit class codes, record order, anchor texts/keys/ordinals, dictionary and graph/house/MMI context fixed for one non-anchor text edit. Independently prove catalog/ordinal invariance, correct trailing fields, and moved-section dependencies; check the relevant source text/anchor constraints and inventory the exact remaining opaque metadata, search and FLDB/container/ISO gates. Retain the unconditional export refusal while any required gate is unsupported. POIs, address-count/edit, key punctuation and exact-cost sweeps remain parked.
