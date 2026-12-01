# POI extension framing and additional references — analysis 0.37

September 25, 2026. POI extensions store a **reference count followed by paired width controls**. Each control byte describes up to two references, low nibble first. Both readers now expose the additional references and preserve the entire raw extension. The fixed eight-member study independently validates **46,729 reference addresses** and reconstructs **215,641 extension bytes**, including 1,968 reserved references.

This establishes storage and source addresses, not access direction, reference ordering semantics, or how to select roads for a new POI. Main-reference behavior and zero-pair handling remain unchanged.

## Fixed selection and provenance

[Selection](../../work/poi-extension-selection-v37.json) preceded new extension-content inspection. Discovery reused AU05, AU1A, DE4L, Monaco, France and Luxembourg from 0.36. AU00 and Spain (`ED722_12.poi`) were reserved by identity. These members have earlier reader coverage, and AU00 has historical POI geometry use; reservation concerns extension interpretation in this study, not historically untouched source bytes.

The existing [verified exporter](../../work/export_poi_zero.py) exported the eight selected members without decoding reserved POIs and reverified all nine vendor MD5 payloads. Global targets use 0.35's frozen vector-ID catalogue; source identity, hashes, header IDs and actual member/section locations are checked again. [Freeze](../../work/poi-extension-freeze-v37.json) binds inputs, framing dependencies, candidate, tests and discovery results before the single reserved trial. No cohort or rule was enlarged after validation.

## Storage rule

All integers are big-endian:

```text
u16 totalSize       # includes these four header bytes
u16 referenceCount  # references, not control bytes/items
repeat until referenceCount references have been read:
    u8 control
    decode one reference using control's low nibble
    if another reference remains:
        decode one using control's high nibble

prefixWidth = 1 + (nibble & 3)
offsetWidth = 1 + ((nibble >> 2) & 1)
reference   = prefix[prefixWidth] + offset[offsetWidth]
```

Bit 3 of each active nibble is outside the supported subset. With an odd count, the last control's unused high nibble is zero in the checked source. Widths apply separately to each reference; they are not inherited from the main POI or the other half of the pair.

For a local section, prefix is the member-local vector ordinal. For a global section, it is the global vector ID at vector section +52. Offset is relative to the vector section start. Every target in the fixed study is an exact parsed forward link field, not merely a descriptor-like word found by scanning bytes.

| Raw example | Interpretation |
|---|---|
| `00 0B 00 02 44 0F 21 4C 0F 21 6A` | 11 bytes, two references under one control: local block `0F`, offsets `214C` and `216A` |
| Control `40` | First reference uses 1+1 bytes; second uses 1+2 |
| Controls `51` / `15` | Global 2+1 then 2+2 / 2+2 then 2+1 |
| Spain ordinal 275: `00 09 00 01 02 00 DB 05 7A` | One reference: global ID `DB05` stored in three bytes, offset `7A` in one byte |

The final example is reserved evidence: discovery had no 3+1 reference, but the frozen nibble rule predicted it without adjustment. It also illustrates why a writer must preserve leading zeros and source width choices. The study does not establish a minimal-width policy for newly generated data.

The header-count-as-items hypothesis fails: 1,287 discovery and 33 reserved extensions contain more references than control bytes. A fixed-width interpretation disagrees on 44 discovery and one reserved extension. High-nibble-first disagrees on 869 discovery and 118 reserved extensions. Symmetric widths and single-reference records can be uninformative controls; all such cases remain included in the reports.

## Source trial results

| Cohort | POIs | Extensions | Extension bytes | Exact reference targets |
|---|---:|---:|---:|---:|
| Reused six-member discovery | 26,816 | 1,518 | 206,185 | 44,761 |
| Reserved AU00 + Spain | 3,108 | 138 | 9,456 | 1,968 |
| Total | **29,924** | **1,656** | **215,641** | **46,729** |

All extension layouts in this fixed cohort are supported; all references resolve, with no zero pairs or unresolved targets. There are 58 short-offset references: three local and 54 global discovery references, plus the reserved Spain reference. Source-tested width pairs are 1+1, 1+2, 2+1, 2+2, 3+1 and 3+2. Four-byte prefixes and active nibble bit 3 are unvalidated.

The reference count is not a count of distinct physical roads. Discovery has 44,696 distinct descriptor addresses and reservation has 1,958. There are no repeated addresses within an individual extension in this cohort, and no extension repeats its own main reference. These observations do not authorize deduplication, sorting, or a general disjointness rule. Source order is preserved; synthetic duplicate tests ensure readers preserve multiplicity too.

All **1,480 target vector blocks** have one physical copy in the catalogue. [Swift audit](../../work/POIExtensionAudit.swift) independently rechecks directory/section addresses and parses their node layouts. All **2,271,189 forward descriptor fields** agree with Python. Matching these fields does not independently establish complete reciprocal topology or device routing behavior.

## Reader integration and raw preservation

Both readers add optional **`referenceExtension`**, while keeping `extensionBytes` and every prior POI field:

- `rawHex`: entire original extension, including size/count and controls.
- `referenceCount`: declared u16 count.
- `status`: `decoded` or `opaque`.
- `references`: ordered records with `byteOffset`, `linkPrefix`, `linkPrefixBytes`, `linkOffset`, `linkOffsetBytes`, and local `linkBlock` (null/omitted for global references).
- `reason`: present for an opaque layout.

Unknown active bits, nonzero unused nibbles, internal overrun/remainder or missing controls preserve the complete raw extension as opaque and expose **no partial reference list**. Invalid outer size or a section/block overrun still rejects the malformed POI framing. This keeps the earlier reader's ability to carry unrecognized extension contents while preventing them from becoming guessed links. No opaque layouts were found on the source disc.

The additional references are exported as addresses. The viewers continue to use the main local reference for road highlighting; extension highlighting and global cross-member navigation are separate integration work. No extra reference replaces a zero main pair or supplies unproven travel semantics.

[Independent verifier](../../work/verify_poi_extensions.py) imports no candidate parser. It rereads ISO members, independently locates every extension with a raw record walk, decodes references one at a time, verifies negative controls and all target words, rebuilds every extension byte and compares complete Python/Swift POIs. All **26,816 reused records retain their prior fields** after excluding only the added `referenceExtension`. Historical snapshots and frozen verifiers retain their original schemas.

Validation passes: **189 Python tests**, both Swift synthetic suites and native app build. Tests cover odd counts, mixed widths, global leading zeros, changed-value reconstruction, bounds, opaque layouts, no partial output and preserved order/multiplicity. Build warnings concern existing deprecated macOS APIs.

## Whole-disc structural coverage

[Coverage audit](../../work/POIExtensionCoverage.swift) independently admits the verified source and runs the integrated Swift reader on all 2,828 local/global POI sections:

| Structural result | Count |
|---|---:|
| Local / global POIs | 3,040,978 / 15,383 |
| Extensions | 37,678 |
| Extension bytes | 2,776,963 |
| Decoded references | 629,466 |
| Opaque layouts | 0 |

This verifies framing and implementation coverage, not another source-target trial. Only the fixed 46,729 references above have the independent exact-target verification reported here. No new order/access/selection rule follows from whole-disc consumption.

## Evidence and reproduction

[Compact evidence](../../work/poi-extension-evidence-v37.json) preserves all 45 short-offset extensions, first member/control examples, source addresses and hashes. Full [discovery](../../outputs/poi-extension-discovery-v37.json), [reserved](../../outputs/poi-extension-reserved-v37.json), [verification](../../outputs/poi-extension-verification-v37.json) and [structural coverage](../../outputs/poi-extension-coverage-v37.json) reports are under `outputs/`.

With canonical frozen fixtures and audit outputs present:

```sh
python3 work/poi_extension_probe.py discovery outputs/poi-extension-discovery-v37-replay.json
python3 work/poi_extension_probe.py reserved outputs/poi-extension-reserved-v37-replay.json
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/POIExtensionAudit.swift -o work/ntg-poi-extension-audit
work/ntg-poi-extension-audit mbndvdca-entg1v19_valid.iso work/poi-extension-selection-v37.json outputs/poi-extension-discovery-v37.json outputs/poi-extension-reserved-v37.json outputs/poi-extension-swift-v37-replay
python3 work/verify_poi_extensions.py outputs/poi-extension-verification-v37-replay.json
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/POIExtensionCoverage.swift -o work/ntg-poi-extension-coverage
work/ntg-poi-extension-coverage mbndvdca-entg1v19_valid.iso outputs/poi-extension-coverage-v37-replay.json
python3 -m unittest discover -s work -p 'test_*.py'
sh explorer/test.sh
sh explorer/test-reader-parity.sh
sh explorer/build.sh
```

Writers refuse existing outputs. Verifiers read canonical paths; replays are not fresh validation. To recreate missing selected fixtures, run `python3 work/export_poi_zero.py mbndvdca-entg1v19_valid.iso work/poi-extension-selection-v37.json outputs/poi-extension-fixtures-v37` and require frozen hashes to agree. The global-ID catalogue remains the frozen v35 input. Source images are read-only.

## Next bounded investigation

Investigate **global POI city/area references**, including the optional u16 after the current `cityNameID` when `linkFlags` bit 1 is set. Determine whether these fields identify a source-defined name table/member and exact name ID, using explicit directory/header relationships. Reuse known global records for discovery and reserve a different country member before field interpretation. Keep numeric controls, unresolved cases and text-encoding limits explicit; text or geographic proximity alone must not select an association. Freeze before one reserved trial and end with a supported rule or documented stop. Extension ordering/access meanings, zero-pair fallback and cost/punctuation sweeps remain outside this task.
