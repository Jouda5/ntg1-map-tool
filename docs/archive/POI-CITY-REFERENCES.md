# Global POI city-associated fields (analysis 0.38)

September 26, 2026. **Bounded stop: no global city-name association is established.** All 2,526 selected records contain the same three city-associated bytes, `03 FF FF`, despite 1,669 distinct city text strings. Numeric directory/name-table controls do not establish a target. Both readers now preserve the previously discarded following u16 as `cityReferenceExtra`; no sentinel or name-table meaning is assigned.

## Selection and frozen trial

[Selection](../../work/poi-city-selection-v38.json) reused France and Luxembourg for discovery and reserved Portugal by member identity before this study interpreted the fields. All global members had historical structural/reader coverage; Portugal was reserved for this interpretation, not historically untouched source bytes. The verified source remains `mbndvdca-entg1v19_valid.iso`; export and independent Swift admission each reverified all nine vendor-manifest payloads.

The hypotheses were first integer = table/member and following u16 = name ID, the reverse assignment, or unresolved metadata. Controls distinguish tile IDs from global vector IDs and test the main road's member as an implicit table. Text/geographic matching never selects a table or record. The first two records of each selected country supply fixed name-table diagnostics.

[Freeze](../../work/poi-city-freeze-v38.json) records the candidate, discovery result, selection, source fixtures and directory/catalogue hashes before the single Portugal trial. No country expansion or rule tuning followed it.

| Cohort | Members | Records | City-field bytes | Distinct city text strings | `03ffff` exceptions |
|---|---|---:|---:|---:|---:|
| Discovery | France `ED722_0.poi`, Luxembourg `ED722_3.poi` | 2,227 | 6,681 | 1,531 | 0 |
| Reserved | Portugal `ED722_13.poi` | 299 | 897 | 138 | 0 |
| Combined | Three fixed members | 2,526 | 7,578 | 1,669 | 0 |

France contributes 2,154 records and Luxembourg 73. Every selected record has `linkFlags` bit 0 clear and bit 1 set: the legacy first field occupies one byte, followed by the optional two bytes. The raw interpretations are first integer **3**, following u16 **65,535**, and concatenated integer **262,143** (`0x03ffff`). These are observed byte values, not proven semantic IDs or sentinels.

## Source relationships and negative controls

Python and Swift independently read the explicit tile directory, all **5,810 XAC member headers / 2,905 tile IDs**, and their declared ZE-NAMEN headers/counts. The verifier rereads those headers from the ISO. Global-ID controls use the frozen v35 catalogue; 827 relevant vector IDs have their source bytes/hashes and header IDs rechecked.

| Interpretation/control | Source result |
|---|---|
| Tile ID 3, name ID 65,535 | `ED722_AB03_1.xac` has 126 names: out of range. Companion `_2.xac` has no name table. |
| Vector ID 3, name ID 65,535 | Resolves to `ED722_AB00_1.xac`, whose 50-name table excludes that index. |
| Tile/vector ID 65,535, name ID 3 | Neither directory contains this ID. |
| Combined value 262,143 as tile/vector ID | Neither directory contains this ID. |
| Main road member's name table | First integer 3 is in range on all 2,522 nonzero main references; 65,535 and 262,143 are out of range. Four discovery zero pairs supply no implicit member. |

Bounds alone do not validate an association. The fixed first-two-record diagnostics decode name ID 3 from the member reached by each main road reference:

| POI member / ordinal | Road member | ZE-NAMEN index 3 | Stored POI city text |
|---|---|---|---|
| France / 0 | `FRAE_1` | `A LA SENTE GRISETTE, LIEU-DIT` | `VAUCHELLES-LES-QUESNOY` |
| France / 1 | `FR1Y_1` | `ABBATIALE, RUE DE L` | `CHIMILIN` |
| Luxembourg / 0 | `LU00_1` | `A GAESSEN` | `MONDORF-LES-BAINS` |
| Luxembourg / 1 | `LU02_1` | `ABATTOIR, RUE DE L` | `LUXEMBOURG` |
| Portugal / 0 | `PO16_1` | `A, IMPASSE` | `VILA NOVA DA BARQUINHA` |
| Portugal / 1 | `PO1F_1` | `ABOBODAS, TRAVESSA DAS` | `SANTAREM` |

All six differ. They are diagnostic failures of this simple interpretation, not text-selected alternative targets. Independent Swift decoding agrees on the exact name records and their byte positions; full source name-table hashes are retained.

## What remains unknown

The observed `0x03ffff` is also the maximum 18-bit value. That makes a combined unavailable-name sentinel a plausible hypothesis, but a prefix plus `FFFF` or other metadata is indistinguishable in this cohort. No differing value establishes the field's domain, an escape, a selector or an absence meaning. The observation also does not rule out contextual or indirect encodings outside the tested explicit ID spaces.

Stop this branch until varying fields or an explicit source/device relationship can discriminate those hypotheses. Do not manufacture a city link from the main road member, coincident text or geography. The independently decoded `fields.city` already supplies display text.

## Reader contract and validation

Both production readers add optional **`cityReferenceExtra`**: the big-endian u16 immediately following the first city-associated integer when `linkFlags & 2` is nonzero. Python exports null when absent; Swift stores nil and omits it in synthesized JSON. Zero and `FFFF` remain numeric values. The existing `cityNameID` remains unchanged for compatibility: it is a supported local name ID, but its global interpretation is still unverified. The property names do not prove the two global fields form a reference.

The independent [verifier](../../work/verify_poi_cities.py) imports no candidate parser/control functions. It walks raw record blocks, independently locates city fields, reconstructs all 7,578 bytes, verifies source addresses and all controls, and compares complete production Python/Swift POIs. Discovery's 2,227 records retain all v37 fields after excluding the new property; Portugal's 299 retain all shared v35 fields. All **24,589** local regression POIs retain their complete v37 output with the added property absent. Earlier full-object snapshot verifiers retain their historical schemas; v38 supplies the current compatibility check.

Validation: **198 Python tests**, both Swift synthetic suites and the native app build pass. New tests cover absent fields, zero/FFFF/other values, leading-zero field widths, retained pattern counterexamples, exact field boundaries and truncated extras. Existing macOS deprecation warnings remain. The three-country interpretation study does not claim whole-disc semantic coverage, and Phase 4 remains incomplete.

For a future writer, preserve these raw values and their flag-selected widths on unchanged records. This study supplies no rule for choosing city metadata for a new global POI, converting a value to a sentinel, or relocating a reference.

## Evidence and reproduction

[Compact evidence](../../work/poi-city-evidence-v38.json) retains cohort totals, raw source examples, all six name diagnostics, empty counterexample lists, verification results and hashes. Full [discovery](../../outputs/poi-city-discovery-v38.json), [reserved](../../outputs/poi-city-reserved-v38.json) and [verification](../../outputs/poi-city-verification-v38.json) reports remain under `outputs/`.

With canonical fixtures and audit outputs present, these replay commands write new destinations:

```sh
python3 work/poi_city_probe.py discovery outputs/poi-city-discovery-v38-replay.json
python3 work/poi_city_probe.py reserved outputs/poi-city-reserved-v38-replay.json
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/POICityAudit.swift -o work/ntg-poi-city-audit
work/ntg-poi-city-audit mbndvdca-entg1v19_valid.iso work/poi-city-selection-v38.json outputs/poi-city-discovery-v38.json outputs/poi-city-reserved-v38.json outputs/poi-city-swift-v38-replay
python3 work/verify_poi_cities.py outputs/poi-city-verification-v38-replay.json
python3 -m unittest discover -s work -p 'test_*.py'
sh explorer/test.sh
sh explorer/test-reader-parity.sh
sh explorer/build.sh
```

The verifier reads canonical paths; replay files are not fresh validation. To recreate missing fixtures, use `python3 work/export_poi_zero.py mbndvdca-entg1v19_valid.iso work/poi-city-selection-v38.json outputs/poi-city-fixtures-v38` and `python3 work/export_poi_city_directory.py mbndvdca-entg1v19_valid.iso outputs/poi-city-directory-v38.json`, requiring frozen hashes to agree. The v35 global-ID catalogue and earlier snapshots remain prerequisites. Exporters and report writers refuse existing destinations; source images remain read-only.

## Next bounded investigation

Investigate **POI FBB search-table framing and relationships to search anchors**, starting from declared header offsets/sizes. Reuse a small known table for discovery and reserve another by header properties before interpreting its FBB bytes. Separate raw entry boundaries, numeric links and exact anchor targets from the hypothesized next-letter/speller semantics. Include alternate address-base/count controls, freeze before one reserved trial, and stop with a supported storage rule or retained ambiguity. Global city associations, reference ordering/access, zero fallback and cost/punctuation sweeps remain separate.
