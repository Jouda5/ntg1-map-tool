# Street edit dependency audit — October 3, 2026

## Subsequent current edit contract (v26)

[STREET-EDIT-CURRENT.md](STREET-EDIT-CURRENT.md) completes the planned dependency refresh with v25 generation: both in-memory Vatican variants have correct tail locators, invariant catalogs and exact known graph/house/MMI relationships. All 482 tests and independent native/raw checks pass; classification/search, opaque metadata and container/ISO/device gates still refuse export. This document preserves the historical v22 failure and then-current next task. Use the [live plan](IMPLEMENTATION-PLAN.md).


## Subsequent physical storage correction (v23)

[STREET-TRAILING-REGION.md](STREET-TRAILING-REGION.md) records the completed locator/count/extent/row-padding correction: 439 tests and independent raw/native checks pass. This document retains its historical trial and then-current next task; v25 subsequently derives catalog/ordinals, and v26 above refreshes the edit contract; use the [live plan](IMPLEMENTATION-PLAN.md) for restricted street search admission.

## Result

The bounded **v22** audit identifies a real dependency missed by the [v19 standalone serializer](STREET-SECTION-GENERATION.md): framed street-section **+92 is the trailing-region byte locator**, and **+96 declares its byte size**. Copying these formerly unassigned words leaves an invalid locator after recompression or a text-length change. Existing street readers ignore the field, so successful text/association readback did not validate this part of the layout.

Independent raw Python and native Swift agree on the three source layouts and two Vatican diagnostic member variants. **426 Python tests pass**, including eleven new dependency/gate tests; native CRC32 and MD5 synthetic controls pass. The source ISO, archives, production writer/verifier and apps remain unchanged. **No diagnostic member file was exported.** Two generated street-section files and JSON evidence were saved; complete member variants existed only in memory.

The deliverable is a concrete dependency inventory and an executable refusal, not a valid edited member. The next task is to correct standalone trailing-region generation and validate the pointer/extent/count fields independently.

## Declared scope and reservation

[Selection v22](../../work/street-edit-selection-v22.json) declares one Vatican edit, a no-edit recompression baseline, fixed footer/directory screens and a header-reserved source control. Its [336-input freeze](../../work/street-edit-freeze-v22.json) predates footer-body interpretation and diagnostic scoring. Earlier storage work had already read/copied Vatican/Monaco footer bytes; these are reused sources, not untouched whole-member validation.

Two header-only selections are retained separately:

- V20 selected Dominican `DM01`, which has no `ZE-NAMEN` table. It was rejected before footer interpretation.
- V21 selected the already documented Belgrade `CS0Y` street table but required a 32-byte trailing extent. Its header declares 64 bytes, so that selection also refused.
- V22 retains Belgrade as an explicit footer-layout control, pins its real header/extent and allows the declared 0–512-byte aligned range. It does not adjust any model after footer-body scoring.

After pinning those headers, a recorded header-only refinement declared the exact +88/+92/+96 relationship and wrong-endian/base/unit controls before freezing/scoring bodies. Source member/text data have been used in earlier decoder work; the footer interpretation and dependency check are the new scope. No footer grammar was tuned after source access.

The producer and both independent source readers reverified **all nine vendor manifest payloads**. Source locations, section headers, FLDB directory entries and member digests are pinned. The native and raw auditors each read the source ISO; the raw auditor does not import the new writer or Python name decoder.

## Identified trailing-region fields

Offsets below include the 20-byte section frame.

| Member | Street names | +88 count | +92 locator | +96 extent | Physical trailing start / size |
|---|---:|---:|---:|---:|---:|
| Vatican `VA01` | 48 | 16 | 3,332 | 32 | 3,332 / 32 |
| Monaco `MO00` | 286 | 16 | 10,360 | 32 | 10,360 / 32 |
| Belgrade `CS0Y` | 243 | 31 | 8,444 | 64 | 8,444 / 64 |

In each source, the locator equals the end of the declared association region, and locator plus extent equals the framed section size. Little-endian, payload-base and word-unit controls fail all three sources. The extent also equals `align4(2 * count)` in all three: 16 two-byte values use 32 bytes; 31 use 62 bytes plus two bytes of alignment.

This identifies a supported physical storage relationship. The contents/selection/order and semantic meaning of the two-byte values remain unresolved. V19's fixed 32-byte footer assumption is a Vatican/Monaco subset, not a general footer rule. Do not infer that footer values remain valid under arbitrary text/order/metadata changes.

The source footer data are not opaque digest-shaped noise; they contain repeated two-byte patterns. None of the **33 predeclared direct footer digest models** matches any source: SHA256/ASCII MD5 whole-footer forms, raw MD5 edge forms and CRC32 edge forms over the fixed declared regions. None of the **seven directory-word models** matches either: member/name/directory-filename CRC32 or MD5 edge-word forms. This rejects those exact models only. No wider checksum sweep or guessed correction was added.

## Concrete in-memory edit

The declared selector chooses the first non-anchor name with nonempty printable ASCII text. It selects Vatican record **1**, `CENTRO DEL BOSCO, VIALE`; the diagnostic appends ` EXTENSION`. Anchor ordinals remain 0, 16 and 32, with identical texts/keys. Every other text, area/bit-5/tag/trailer value/width, dictionary, association and supplied metadata remains identical.

The baseline first substitutes V19 storage without changing logical text. This is necessary because the chosen alternative compression already grows the section.

| Case | Member size | Street size | Physical trailing start | Copied +92 | Locator valid? |
|---|---:|---:|---:|---:|---|
| Source | 11,540 | 3,364 | 3,332 | 3,332 | Yes |
| No-edit recompression | 12,124 | 3,948 | 3,916 | 3,332 | **No** |
| Record-1 text edit | 12,136 | 3,960 | 3,928 | 3,332 | **No** |

Recompression adds **584 bytes**. The incremental text edit adds **10 stream bytes / 12 aligned section and member bytes**. +92 therefore needs relocation in both candidates. +88 and +96 still describe the retained footer count/size; the edit does not prove content independence.

Every section after the street table moves; its bytes remain identical:

| Section | Source member offset | Baseline offset | Edited offset |
|---|---:|---:|---:|
| `ZE-NAMEN-MMI` | 6,848 | 7,432 | 7,444 |
| `HAUSNUMMERN` | 7,308 | 7,892 | 7,904 |
| `LOCAL POIS` | 7,512 | 8,096 | 8,108 |
| `RASTERINFOS` | 11,484 | 12,068 | 12,080 |

POI bytes were preserved as opaque spans; no POI fields, generation or viewer features were investigated. Their moved location is an unresolved dependency, not evidence that moving them is safe.

## Supported checks and remaining blockers

The producer reparses/reconstructs its in-memory variants; native Swift independently rebuilds them from the source plus supplied generated section. The raw auditor independently reconstructs the same variants and checks every unselected section byte and relocation. It re-walks the unchanged vector bytes, validates known XAC counts/bounds, fully checks street inputs/metadata, and validates house references against actual forward descriptors and their own street IDs.

- **143 road associations** still hit the same forward descriptors. Vector sections precede the street table and do not move.
- **Two house-number references** still identify the same own-street roads. House index/chain addresses are section-relative; the whole house section moves without changing its internal bytes.
- **48 MMI rows** retain identical name-indexed parent relationships and metadata bytes. Its established parent-table pointer is section-relative; its section moves intact. Other MMI fields remain outside the proven dependency contract.
- Known XAC aggregate counts, partitions, vector bases and sizes remain exact. Remaining XAC header fields are preserved, with no independence claim.

The producer inventories source-preserved spans; the raw audit verifies their ownership, hashes, ranges and every reported address coincidence. The bounded scan finds **zero naturally aligned u16/u32 member-address coincidences** in those spans for the moved targets. This does not rule out section-relative, packed, unaligned or encoded references. The stale +92 pointer is a concrete example of a dependency that this member-address scan alone would miss. POI content is excluded from that scan.

[The executable export guard](../../work/street_edit_audit.py) refuses even if caller-supplied gate flags are changed. Remaining blockers are:

1. Correct the known stale trailing-region locator; establish footer content/selection dependencies.
2. Account for unassigned street/XAC/MMI metadata and hidden internal references.
3. Establish changed-text collation/search behavior; retained anchor texts/keys alone are insufficient.
4. Resolve FLDB allocation, member lengths, the unknown directory word and parent-archive integrity.
5. Update ISO/container extents/manifests and validate device behavior when the supported scope reaches that gate.

A diagnostic parse/repack round trip treats the candidate as its own source. It does not authorize changing the original member. The production writer continues to require unchanged source bytes and is not modified by this work.

## Evidence and reproduction

[Compact evidence](../../work/street-edit-v22-evidence.json) records 95 code/audit/test hashes, eight new output hashes and **216 unchanged prior output hashes**, plus source layouts, relocation tables, failed header selections, the concrete edit and export refusal. Earlier whole-member/native reports were hash-rechecked, not rerun; app UI checks were not repeated.

From the repository root, use new output paths:

```sh
python3 -m unittest discover -s work -p 'test_*.py'
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity \
  explorer/Sources/Core.swift explorer/Sources/Geometry.swift \
  explorer/Sources/Attributes.swift explorer/Sources/Costs.swift \
  explorer/Sources/Names.swift explorer/Sources/Directory.swift \
  work/StreetEditAudit.swift -o work/ntg-street-edit-v22-audit
work/ntg-street-edit-v22-audit --selftest
python3 work/street_edit_audit.py mbndvdca-entg1v19_valid.iso outputs/street-edit-replay
work/ntg-street-edit-v22-audit mbndvdca-entg1v19_valid.iso outputs/street-edit-v22/headers.json outputs/street-edit-replay/report.json outputs/street-edit-replay/native.json
python3 work/verify_street_edit.py mbndvdca-entg1v19_valid.iso outputs/street-edit-replay/report.json outputs/street-edit-replay/native.json outputs/street-edit-replay/independent.json
```

The source stage checks the original freeze, including original headers/test logs and binary hashes. Replays do not rewrite it; changed implementations require a separate declared follow-up. Failed v20/v21 selections stay retained, while v22 is the active selector for this historical study.

## Next work

Correct standalone street trailing-region storage from **explicit two-byte row values**: derive +88 count, +92 byte pointer, +96 aligned extent, emitted rows and zero alignment without a source footer address or length. Freeze a new contract and raw/native auditors before scoring the three reused sections. Exercise 32/64-byte source layouts, synthetic empty/boundary/changed-length cases and stale-pointer controls. Refuse unsupported padding/inputs; keep row semantics, selection/order, real-member export and search/container/integrity gates explicit.

Key punctuation, address-count/edit and exact-cost sweeps remain stopped; POIs remain parked. Use the [live plan](IMPLEMENTATION-PLAN.md).
