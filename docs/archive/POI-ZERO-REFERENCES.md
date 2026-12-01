# Zero POI references and the extra byte — analysis 0.36

September 25, 2026. In the fixed seven-member study, **extra byte `06` occurs exactly when the main POI reference is zero/zero**, and none of those records has an inline extension. Independent verification covers 27,515 records, 1,337 stored extra bytes and 175 zero pairs, including six zero pairs in the reserved member. Both readers now export the previously discarded byte as `recordExtra`.

This establishes a scoped storage relationship. It does not establish device fallback behavior, the meanings of individual extra-byte bits, or that these POIs cannot be routed to. No missing road is inferred or filled in.

## Fixed experiment and provenance

[Selection](../../work/poi-zero-selection-v36.json) was recorded before new record inspection. Discovery reuses all four 0.34 local members (AU05, AU1A, DE4L, Monaco) and the two 0.35 discovery country members (France, Luxembourg). FR65 was reserved by identity before inspecting its POI records in this study. It has historical geometry/text/reader use; this is a new interpretation reservation, not historically untouched bytes.

[Exporter](../../work/export_poi_zero.py) reverified all nine vendor MD5 payloads and exported complete members, section directories and hashes without decoding reserved records. The [freeze](../../work/poi-zero-freeze-v36.json) binds selection, fixtures, algorithm, framing dependencies, tests and discovery results before the single FR65 trial. No cohort was added, no member substituted, and no rule tuned from reserved results. Source images remain read-only.

The tested claims were: `06` is both necessary and sufficient for a zero main pair in this scope; zero pairs have no inline extension; coincident entity records may supply diagnostic context but cannot authorize reference inheritance. A failure of either storage claim would have been retained rather than repaired after validation.

## Results and negative controls

| Cohort | Records | Extra bytes present | Zero pairs | `06`/zero mismatches | Zero-pair extensions |
|---|---:|---:|---:|---:|---:|
| Reused discovery | 26,816 | 1,320 | 169 | 0 | 0 |
| Reserved FR65 | 699 | 17 | 6 | 0 | 0 |
| Total | **27,515** | **1,337** | **175** | **0** | **0** |

Extra values are `02` (923 nonzero references), `04` (239 nonzero references), and `06` (175 zero pairs). Another 26,178 records have no extra byte. This does not determine whether the values are enumerations or independently meaningful bits. Source `00` and other values are unobserved in this cohort; readers preserve them rather than reject them.

The main `flags` byte/category pair alone is insufficient: 129 discovery zero records share both values with a nonzero record. The complete extra byte distinguishes these cases. Neither individual bit `02` nor `04` alone identifies zero pairs: both also occur as the entire extra byte with nonzero references.

Extensions do not simply correspond to presence of an extra byte:

- 234 records with `04` have extensions, while five AU05 records with `04` do not.
- 62 records with `02` have extensions, while 861 do not.
- 1,233 records have an extension with no extra byte.
- All 175 zero-pair records have no extension. Thus an inline extension cannot supply an alternate road for these cases.

These are full-cohort counts, not just selected examples. No whole-disc extra-byte semantic claim is made. The previously reported 7,874 local and 12 global whole-disc zero pairs remain broader structural inventories.

## Source-linked entity context and its limits

The `cityNameID` field already refers into the local ZE-NAMEN table. This study joins it to independently decoded names and records exact same-position controls within each selected member. It does not search neighboring members or select roads by proximity.

Of 175 zero-pair records, 61 have a nonzero record at exactly the same stored X/Y position. **52 also have the same name and category** (50 discovery, two reserved); all 52 have a different city/area ID. The 50 discovery pairs also share `z`. Examples:

| Member / zero ordinal | Entity | Zero-pair area | Nonzero counterpart area |
|---|---|---|---|
| AU05 / 96 | BRUNN-MARIA ENZERSDORF BF. | MARIA ENZERSDORF | BRUNN AM GEBIRGE |
| AU1A / 42 | HALLSTATT BF. | HALLSTATT | OBERTRAUN |
| FR65 / 0, reserved | RENAULT RENT AUTOMOTOR AV. ALFRED-ANATOLE THEVENET | EPERNAY | MAGENTA |
| FR65 / 356, reserved | COURTEPAILLE EPERNAY | EPERNAY | PIERRY |

This is consistent with alternate-locality listings, but no encoded pointer from a zero record to its counterpart has been established. Position/name equality is insufficient as a general replacement rule: 114 zero records have no nonzero counterpart at the same position within the selected member. Four reserved VATRY records have no such match. Even where a counterpart exists, the readers retain the zero pair.

The bounded investigation therefore stops with a validated storage marker and explicit semantic ambiguity. The optional byte remains raw; it is not called `unroutable`, `alias`, `inheritPrevious`, or `fallback`. Additional evidence from a decoded entity relationship or device behavior would be needed to assign those meanings. Broader coordinate/name matching alone is not the next experiment.

## Reader change and independent checks

`PoiDecoder` and Swift `POIDecoder` now retain the optional byte following `z` as **`recordExtra`**. It is distinct from the textual `fields.extra` attribute string. Python uses null when the byte is absent; Swift's optional Codable property omits it. A stored zero is retained as zero. No existing flag, name, coordinate, reference or target behavior changes.

[Candidate](../../work/poi_zero_probe.py) uses the frozen 0.34 local and 0.35 global framing rules. [Swift audit](../../work/POIZeroAudit.swift) independently reads member/section addresses and decodes all selected POIs and ZE-NAMEN IDs. [Verifier](../../work/verify_poi_zero.py) imports no study parser or summarizer: it rereads source bytes, independently walks each record and block, reconstructs all 1,337 extra bytes, checks source addresses, reproduces every diagnostic match/count and compares both readers.

All **26,816 reused records retain their previous exported fields** after excluding only the new `recordExtra`. Integrated local graph checks cover all five local members, including FR65: all 171 local zero pairs retain null road targets, and the four historical local snapshots agree on every prior field. Global zero pairs are preserved in the raw reader checks. The overall 175 includes four global zeros.

Validation passes: **174 Python tests**, both Swift synthetic suites and the native app build. Build warnings concern existing deprecated macOS APIs. Tests explicitly distinguish absent, stored zero and unknown extra values; accept synthetic counterexamples to the empirical marker; and prove that a coincident entity does not replace a zero reference.

Frozen prior algorithms and evidence remain unchanged. Older full-object snapshot verifiers expect their historical output schema; the v36 verifier supplies the current compatibility check by excluding only the added field. Their old reports must not be overwritten or relabeled as current-schema results.

## Evidence and reproduction

[Compact evidence](../../work/poi-zero-evidence-v36.json) retains all 175 zero records, their same-position counterparts and 19 nonzero controls, with raw bytes, source addresses and hashes. Full [discovery](../../outputs/poi-zero-discovery-v36.json), [reserved](../../outputs/poi-zero-reserved-v36.json) and [verification](../../outputs/poi-zero-verification-v36.json) reports remain under `outputs/`.

With canonical frozen fixtures and Swift audit outputs present:

```sh
python3 work/poi_zero_probe.py discovery outputs/poi-zero-discovery-v36-replay.json
python3 work/poi_zero_probe.py reserved outputs/poi-zero-reserved-v36-replay.json
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/POIZeroAudit.swift -o work/ntg-poi-zero-audit
work/ntg-poi-zero-audit mbndvdca-entg1v19_valid.iso work/poi-zero-selection-v36.json outputs/poi-zero-swift-v36-replay
python3 work/verify_poi_zero.py outputs/poi-zero-verification-v36-replay.json
python3 -m unittest discover -s work -p 'test_*.py'
sh explorer/test.sh
sh explorer/test-reader-parity.sh
sh explorer/build.sh
```

Writers refuse existing outputs. The verifier reads canonical paths; replays are not new validation cohorts. Recreate missing fixtures with `python3 work/export_poi_zero.py mbndvdca-entg1v19_valid.iso work/poi-zero-selection-v36.json outputs/poi-zero-fixtures-v36`, requiring the frozen hashes to match.

## Next bounded investigation

Decode **POI extension record framing and additional references**. Use existing records as discovery and reserve a new member before interpreting its extension bytes. Test count/length fields and observed item controls against exact source descriptor addresses, preserving unknown controls and opaque spans. Freeze the candidate before one reserved trial. Do not infer access direction, reference ordering semantics or zero-pair fallback from a successful byte reconstruction. Stop with one supported extension subset or retained counterexamples; keep cost/punctuation sweeps parked.
