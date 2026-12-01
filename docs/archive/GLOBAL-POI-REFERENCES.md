# Global POI reference widths and addresses — analysis 0.35

September 24, 2026. Global POI references contain a big-endian **global vector-block ID followed by a section-relative descriptor offset**. Both Python and Swift readers now split these fields correctly. The fixed four-country study resolves all 6,241 nonzero references, including 4,018 reserved records. Four zero pairs remain unresolved. This completes the bounded address study, not Phase 4 or a new-map encoder.

## Selection and source provenance

[Selection](../../work/global-poi-selection-v35.json) preceded reference-content inspection. France (`ED722_0.poi`) and Luxembourg (`ED722_3.poi`) were discovery because the existing notes already contained two-/three-byte prefix examples. Germany (`ED722_14.poi`) and UK/Ireland (`ED722_11.poi`) were reserved by country identity. Earlier reader-parity work had decoded all global POIs; reservation here concerns this interpretation study, not historically untouched bytes. No additional countries were added after the trial.

[Exporter](../../work/export_global_poi.py) reverified all nine vendor MD5 payloads and exported complete selected members without decoding reserved POI records. It inventoried all 66,800 vector sections in XAC and higher-level containers: **64,729 distinct global IDs plus 2,071 byte-identical duplicate copies**, with no conflicting contents for an ID. Global ID is the u16 at section +52 (payload +32). Every catalogue entry retains its member, member/section/ISO offsets, size and SHA-256. Duplicate physical copies are preserved; conflicting bytes fail admission. Counts supersede older recovery-era catalogue coverage, not its historical evidence.

The [freeze](../../work/global-poi-freeze-v35.json) binds selection, algorithm, tests, fixtures, catalogue and discovery report before the reserved run. The candidate was not adjusted after that run.

## Decoded rule

For global `linkFlags`:

```text
prefixWidth = 1 + ((linkFlags >> 2) & 3)
offsetWidth = 1 + ((linkFlags >> 4) & 1)
globalID    = big-endian reference[0:prefixWidth]
offset      = big-endian reference[prefixWidth:prefixWidth+offsetWidth]
target      = catalogue[globalID].vectorSectionStart + offset
```

Both zero fields form an explicit unresolved pair. A nonzero target must be an exact **parsed forward descriptor**: a link field in a decoded node layout, with top bits `11`. A raw word with those bits elsewhere is insufficient. This establishes the stored descriptor address; it does not independently validate its complete reciprocal topology, routing permissions or the rule for choosing a road for a new POI.

| Example | Correct split | Previous split |
|---|---|---|
| France ordinal 147, flags `86`, `60 DF 64` | ID `60DF`, offset `64` | prefix `60`, offset `DF64`; not a descriptor |
| France ordinal 0, `67 B9 19 9C` | ID `67B9`, offset `199C` | Same split; full-width control |
| Luxembourg ordinal 0, `00 9C A5 52 26` | ID `9CA5` stored in three bytes, offset `5226` | Same split; leading-zero control |

The first France control names block ID 26,553 in `ED722_FRAE_1.xac`, whose tile ID is 1,197 and whose local vector count is 24. All 6,241 successful references differ from their target member's tile ID and exceed that member's local block-ordinal range. Thus neither tile ID nor local ordinal explains the prefix. The catalogue uses the same global block-ID field already used for boundary references.

All **1,554 successful target blocks** in this study occur in detailed XAC files and have a single physical copy. The catalogue also contains higher-level copies, but this study supplies no successful POI examples targeting them. The earlier suggestion that global POIs refer exclusively to a higher-level network was too narrow.

## Frozen results

| Cohort | Records | Exact nonzero descriptors | Zero pairs | Legacy nonzero failures | Reference bytes |
|---|---:|---:|---:|---:|---:|
| France + Luxembourg discovery | 2,227 | 2,223 | 4 | 7 | 8,969 |
| Germany + UK/Ireland reserved | 4,018 | 4,018 | 0 | 15 | 16,361 |
| Total | **6,245** | **6,241** | **4** | **22** | **25,330** |

All 22 nonzero short offsets resolve. The old split consumes exactly the same number of bytes, so framing alone cannot distinguish it. The four zero pairs all carry extra byte `06`; that correlation does not establish absence/fallback semantics.

Observed width pairs are 1+1, 1+2, 2+1, 2+2, 3+1 and 3+2. All 383 three-byte prefixes in the fixed study have a leading zero. Preserve source widths even when the value fits fewer bytes. Four-byte prefixes and IDs requiring nonzero bytes above u16 remain unvalidated; this study supplies no width-minimization policy for new records. Extensions, the optional city-associated u16, `z` and extra-byte meanings remain opaque.

## Independent verification and integration

[Swift audit](../../work/GlobalPOIAudit.swift) independently checks member-directory and section addresses, rereads all physical copies, checks their header IDs, and parses node/link layouts. Including legacy-control blocks, **2,186,208 descriptor fields in 1,573 blocks / 1,575 physical copies** exactly match Python inventories. Descriptor counts include controls, not just successful POI targets.

[Verifier](../../work/verify_global_poi.py) imports no candidate parser. It independently walks every selected POI record from the source ISO, checks raw fields and block boundaries, rebuilds all 25,330 reference bytes, verifies target hashes/words, and compares all reader fields with Swift. [Address controls](../../work/global_poi_controls.py) independently check tile IDs and local ordinal ranges. These passes validate calculations and source relationships; cross-language agreement alone is not new format evidence.

Both production readers now use the corrected widths. `linkPrefix` contains the global ID, `linkPrefixBytes` preserves its width, and global `linkBlock` is null even for one-byte IDs. Local semantics are unchanged. Global `linkRecordOffset` remains null: the viewers need a member identity as well as an offset to navigate across members, and this analysis does not implement that UI feature.

Whole-disc structural decoding and Python/Swift parity pass on **15,383 global POIs**. There are 67 nonzero short-offset records and 12 zero pairs in that broader inventory; only 22 and four respectively belong to the fixed source-target study. Do not claim the remaining targets were validated. Compared with the old Swift snapshot, 155 records change in reference fields only: 79 prefix/width splits, 67 numeric offsets and 109 local-block classifications change, with overlaps. Names, coordinates, categories and all unrelated exported fields stay identical.

Validation: **165 Python tests**, both Swift synthetic suites, the frozen 0.34 local-reference verifier (24,589 POIs and 73,574 reference bytes), and the native app build pass. Build warnings concern existing deprecated macOS APIs. Frozen 0.29–0.34 evidence is unchanged. The existing reader test that asserted the legacy global split was updated because that behavior is the bug being corrected.

## Evidence and reproduction

[Compact evidence](../../work/global-poi-evidence-v35.json) retains 33 source-addressed examples, including all short offsets and zero pairs, plus report/code hashes. Large source fixtures and [discovery](../../outputs/global-poi-discovery-v35.json), [reserved](../../outputs/global-poi-reserved-v35.json), [verification](../../outputs/global-poi-verification-v35.json) and [control](../../outputs/global-poi-controls-v35.json) reports remain under `outputs/`.

With canonical frozen fixtures and Swift audit outputs present:

```sh
python3 work/global_poi_probe.py discovery outputs/global-poi-discovery-v35-replay.json
python3 work/global_poi_probe.py reserved outputs/global-poi-reserved-v35-replay.json
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/GlobalPOIAudit.swift -o work/ntg-global-poi-audit
work/ntg-global-poi-audit mbndvdca-entg1v19_valid.iso outputs/global-poi-discovery-v35.json outputs/global-poi-reserved-v35.json outputs/global-poi-swift-v35-replay
python3 work/verify_global_poi.py outputs/global-poi-verification-v35-replay.json
python3 work/global_poi_controls.py outputs/global-poi-controls-v35-replay.json
python3 -m unittest discover -s work -p 'test_*.py'
sh explorer/test.sh
sh explorer/test-reader-parity.sh
sh explorer/build.sh
```

Writers refuse existing outputs. The verifier reads canonical paths; replays do not create new validation cohorts. Missing fixtures can be recreated with `python3 work/export_global_poi.py mbndvdca-entg1v19_valid.iso work/global-poi-selection-v35.json outputs/global-poi-fixtures-v35`; their hashes must agree with the freeze. The ISO remains read-only.

## Next bounded analysis

Investigate **zero POI reference pairs and the extra byte**. Use 0.34/0.35 zeros as reused discovery; reserve a new local member before inspecting its record contents. Compare zero and nonzero references sharing flags, categories and extra values, and inspect source-linked extension/entity context for an explicit alternate association. Distinguish “no stored main reference” from a proven absence/fallback meaning. Do not manufacture links from nearest-road proximity. Stop with one independently supported rule or a documented ambiguity; do not enlarge the cohort after the reserved trial. Reference extensions and cross-member viewer navigation remain separate work, and cost/punctuation sweeps stay parked.
