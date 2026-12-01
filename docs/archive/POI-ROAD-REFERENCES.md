# Analysis 0.34 — short local POI road references

September 23, 2026. **Local two-byte references contain a block byte and an offset byte.** The old readers incorrectly treated both bytes as a 16-bit offset with no block. Bit 4 of `linkFlags` selects a one- or two-byte offset; the local block byte is always present.

The corrected layout resolves all **28 nonzero short references** in the four-tile study, including ten in the two reserved tiles. All **24,396 full-width controls** still resolve. Both production readers now use the rule and expose the recovered road associations. The **165 zero pairs** remain unresolved and are never attached to a section header.

## Selection and evidence ordering

The [selection](../../work/poi-road-selection-v34.json) was written before inspecting road-reference records. From the prior header inventory, the largest Austrian table (AU05) is discovery; the second-largest Austrian table (AU1A) and largest German table (DE4L) are reserved. Monaco is a regression control. Names abbreviate `ED722_<code>_1.xac`.

All four have prior reader/text use; reservation concerns reference interpretation in this experiment, not globally untouched data. Reserved vector geometry was exported without decoding POI records, then reserved POIs were opened only after the [candidate freeze](../../work/poi-road-freeze-v34.json).

The [exporter](../../work/export_poi_roads.py) admits the source through all nine vendor MD5 checks and exports complete member bytes plus vector-only geometry. All 13 member/geometry/manifest files were reproduced byte-for-byte in a separate output directory. The [manifest](../../outputs/poi-road-fixtures-v34/manifest.json) binds source identity, member hashes, section addresses and selection. No source image is modified.

## Corrected local layout

For the observed local subset, `linkFlags & 0x0E == 0`:

```text
block       = read_u8()
offsetWidth = 1 + ((linkFlags >> 4) & 1)
offset      = read_big_endian(offsetWidth)
target      = vectorSections[block].memberOffset + offset
```

The offset is in **bytes**, relative to the start of the vector section including its framing header. An association is exposed only if the target is an accepted forward road descriptor. The independent Swift and Python decoders agree on all 155,698 descriptors and their endpoint coordinates in these four tiles.

| Link flags | Stored bytes | Meaning |
|---|---|---|
| `00` / `01` (optionally extension bit `80`) | `block:u8 offset:u8` | Short local reference |
| `10` / `11` (optionally extension bit `80`) | `block:u8 offset:u16be` | Full local reference |

The old split consumed the correct total number of bytes in both forms, so whole-stream framing tests could not detect the error. Correct targets require validating the internal field split against the road descriptors.

Source examples:

| Cohort / member / POI | Reference bytes | Decoded block / offset | Target member byte | Reference ISO byte |
|---|---|---|---:|---:|
| Discovery AU05 / 3866, THOMAS HARRER | `13 68` | 19 / 104 | 631,680 | 2,160,774,078 |
| Discovery AU05 / 4767, EPHESOS-MUSEUM | `16 64` | 22 / 100 | 719,016 | 2,160,785,706 |
| Reserved AU1A / 325, RAIFFEISEN BANK | `06 66` | 6 / 102 | 192,758 | 2,202,594,965 |
| Reserved DE4L / 849, KLEINGARTENANLAGE IMMERGRÜN | `15 66` | 21 / 102 | 662,034 | 2,521,291,152 |

Targets are predicted solely from stored bytes and the section directory. Geographic proximity helped diagnose the original wrong split, but no nearest-road rule selects a target. Same-tile sparse `_2` geometry and node/reverse-descriptor alternatives were bounded discovery checks; they did not establish the relationship.

## Results and negative controls

| Cohort | Records | Nonzero short / exact | Zero pairs | Full / exact |
|---|---:|---:|---:|---:|
| AU05 discovery | 13,109 | 16 / 16 | 131 | 12,962 / 12,962 |
| Monaco regression | 579 | 2 / 2 | 3 | 574 / 574 |
| AU1A + DE4L reserved | 10,901 | 10 / 10 | 31 | 10,860 / 10,860 |
| Total | 24,589 | 28 / 28 | 165 | 24,396 / 24,396 |

All record blocks consume exactly their declared boundaries. All **73,574 reference bytes** reconstruct from block, offset and source-selected width; small values in a two-byte offset retain that width. Extensions remain separately bounded opaque bytes. Reference-count/extension semantics and new record generation are not inferred from this reconstruction.

Among the 28 nonzero shorts, treating the old combined u16 as a block-zero offset lands on four descriptors, but only one is the correct target (the reference already has block zero). Using the previous full reference's block lands on five descriptors, with **zero** correct targets. Accidental descriptor matches are retained as failed controls, not counted as successful associations.

All 165 zero pairs have an extra byte of `06` in this sample. That is a source correlation, not a decoded meaning for the flag or proof of why the link is absent. Their raw block/offset remain `0/0`; `linkRecordOffset` stays null. Other invalid targets likewise remain unresolved rather than becoming invented road links.

## Reader integration and validation

- [Python POI decoder](../../webapp/ntg/pois.py) and [Swift POI decoder](../../explorer/Sources/Names.swift) implement the corrected local split. `linkPrefixBytes` is now one for short local records, `linkBlock` is their first byte, and `linkOffset` is their final byte. Full local fields remain unchanged.
- Both geometry loaders require a real accepted descriptor before assigning `linkRecordOffset`. This prevents zero references from pointing at the first section header.
- Global decoding is explicitly selected with `global_references=True` / `globalReferences:true` and preserves the previous split. All **15,383 global POIs** match the previous Swift snapshot exactly. Their width interpretation and higher-level target association need a separate study.
- [Independent verifier](../../work/verify_poi_roads.py) rereads complete members from the ISO, independently walks every record, checks all source addresses, widths, fields, negative controls and target endpoints, compares the frozen Python graph with a separately decoded Swift graph, then compares integrated POI output from both production readers. [Verification report](../../outputs/poi-road-verification-v34.json): pass, all 24,589 POIs.
- [Swift audit](../../work/POIRoadAudit.swift) additionally decodes **all 2,812 local POI sections / 3,040,978 records** with the corrected layout: **11,167** short records, including **7,874** zero pairs. This is a whole-disc structural check; exact target-association checks cover 28 of the disc's 3,293 nonzero short records, in the four selected tiles.
- Eleven new Python tests cover compact/wide splitting, preserved source width, zero values, extension boundaries, malformed input and explicit global scope. All **157** work tests pass. The original Swift suite and updated reader synthetic tests pass. The native app bundle rebuild passes; the initial sandboxed attempt failed because SwiftUI's macro plugin could not launch its nested sandbox, and the authorized build outside that sandbox succeeded.

The readers now resolve the newly decoded local associations in their existing POI hover/highlight behavior. No new route-permission, global-reference or hardware-acceptance claim is made.

## Durable evidence and next task

[Compact evidence](../../work/poi-road-evidence-v34.json) retains every one of the 193 short records, including the 165 zero pairs, plus eight full controls, raw source addresses, target coordinates, negative controls and report hashes. Full reports: [discovery](../../outputs/poi-road-discovery-v34.json), [regression](../../outputs/poi-road-regression-v34.json), [reserved](../../outputs/poi-road-reserved-v34.json).

This completes the bounded short-reference layout study, not Phase 4. The next task is global POI reference widths and target address spaces: reserve a separate country member before choosing a rule, test whether bit 4 similarly selects offset width, and connect prefixes to an explicit higher-level directory/address relationship. Preserve the existing global split as a control until evidence supports changing it. Local zero-pair/extra-flag semantics remain a separate question.

## Reproduction

With the canonical frozen fixtures present, writers refuse overwrite:

```sh
python3 work/poi_road_probe.py discovery outputs/poi-road-discovery-v34-replay.json
python3 work/poi_road_probe.py regression outputs/poi-road-regression-v34-replay.json
python3 work/poi_road_probe.py reserved outputs/poi-road-reserved-v34-replay.json
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/POIRoadAudit.swift -o work/ntg-poi-road-audit
work/ntg-poi-road-audit mbndvdca-entg1v19_valid.iso work/poi-road-selection-v34.json outputs/poi-road-swift-v34-replay
python3 work/verify_poi_roads.py outputs/poi-road-verification-v34-replay.json
python3 -m unittest discover -s work -p 'test_*.py'
sh explorer/test.sh
sh explorer/test-reader-parity.sh
sh explorer/build.sh
```

The verifier checks canonical report and Swift snapshot paths. Replays are implementation checks, not fresh validation. To recreate missing fixtures, run `python3 work/export_poi_roads.py mbndvdca-entg1v19_valid.iso work/poi-road-selection-v34.json outputs/poi-road-fixtures-v34`; a changed source identity must not silently replace frozen evidence.
