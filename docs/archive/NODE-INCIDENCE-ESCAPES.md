# Incidence metadata and FE source-association audit (analysis 0.42)

**Later October 5 follow-up:** [v75 FE-to-MIX trial](MIX-NODE-ASSOCIATIONS.md#v75-separate-fe-to-mix-trial) tests eight fixed scalar/row operand models on all three retained escapes. Every model has zero source/neighbor hits, with pinned native predictions and fresh independent source/metadata/coordinate checks agreeing. Keep this finite local-association family stopped as well; distant/nonspatial references and the original framing/order ambiguities remain unresolved. All 822 tests pass at v75.

**October 5 source follow-up:** [v68–v70](GLOBAL-GROUP-ENTITIES.md) establishes tile/group member-tag associations and storage generation. The separately frozen v69 audit tests 26 global/own/packed-group tile interpretations on all three FE cases; none identifies a source tile or directory neighbor. This is a local-association screen, not a universal constraint on FE references. Keep that finite model family stopped; the local-address failures and unassigned framing/order/execution meanings below remain unchanged.

September 27, 2026. **The bounded audit does not establish FE operand semantics or incidence ordering.** Three retained v20 records reconstruct under a candidate `FE + two operand bytes` framing. Finite address-space controls find incidental valid addresses under both byte orders, but none belongs to the source node or a directly connected node. The reserved DE00 member has no FE cases, so it supplies no fresh escape validation. This branch stops pending an explicit entity relationship or device/executable evidence.

No production parser, prior incidence parser, repacker or source image changes. POIs remain parked.

## Observation, selection and scope

[Selection](../../work/incidence-escape-selection-v42.json) records the observation, hypothesis, controls and stopping condition before source interpretation. Discovery reuses the three v20 cases: NL00 node records 480392 and 480430, and DE01 record 255724. Hypothesis: an FE operand might identify a framed node or descriptor through an established address space, providing an independent constraint on incidence order.

Before inspecting new metadata, reserve the first sorted German detailed member with at least 100,000 archive bytes, excluding all members in existing `geometry-input-*.json` exports. This chooses **ED722_DE00_1.xac**, 1,068,084 bytes. Other studies may have read it; reservation applies to this FE/metadata interpretation, not globally untouched bytes. Do not replace it when it has no FE examples.

Fixed controls compare big- and little-endian operand interpretations, section/member byte and word addresses, and zero-/one-based block-local node and descriptor ordinals. Separate ordinary-pair and optional-word controls use the same address candidates. All hits retain owning nodes, source-relative coordinate differences and explicit adjacency; range membership alone is not evidence of a reference. Optional words are never scanned as part of the pair stream.

The first discovery export established source context. A second added ordinary/optional address controls and the storage inverse; a final pre-trial run added invalid-prefix/u16 guards. Address models and discovery conclusions did not change. [Freeze](../../work/incidence-escape-freeze-v42.json) hashes the final candidate, tests, selection, source dependencies, Swift audit and discovery report **before the single DE00 trial**. No candidate changes followed that trial.

## Results

| Member / role | Metadata nodes | Reconstructed metadata bytes | FE nodes | Unsupported candidate layouts |
|---|---:|---:|---:|---:|
| NL00 discovery | 1,050 | 2,272 | 2 | 0 |
| DE01 discovery | 486 | 1,004 | 1 | 0 |
| DE00 reserved | 720 | 1,482 | 0 | 0 |
| Total | 2,256 | 4,758 | 3 | 0 |

All ordinary nibble pairs fit the incident descriptor counts. This repeats and independently checks storage evidence; it does not identify descriptor order. At each degree-three FE node, all six incidence permutations preserve those bounds.

The experimental inverse preserves the candidate token sequence, raw operand bytes, padding and optional words. It does not choose operands or relationships for new nodes. Even the meaning, width and byte order of an FE operand remain unpromoted: self-consistent reconstruction is not independent proof of the candidate interpretation.

| Source node | Raw metadata | BE comparison value | LE comparison value | BE address hits | LE address hits | Same/adjacent owner hits |
|---|---|---:|---:|---:|---:|---:|
| NL00 480392 | `FE 03 DD 12 20 FF` | 989 | 56,579 | 5 | 1 | 0 |
| NL00 480430 | `21 FE 03 DD 02 FF` | 989 | 56,579 | 5 | 1 | 0 |
| DE01 255724 | `FE 02 36 12` | 566 | 13,826 | 5 | 2 | 0 |

Examples of ambiguity:

- NL00 BE 989 as a section word address lands on node **473738**, unrelated to the source by a direct graph edge. The LE comparison also hits a node under member-word addressing, **113158**.
- DE01 BE 566 as a section byte address lands on descriptor **242414**. LE 13,826 hits descriptors under both section-byte and section-word interpretations. None has a source/adjacent owner.
- Twelve separately selected ordinary/optional control words produce **78 address hits**, also with no same/adjacent owner. A pointer-shaped value is insufficient to establish a reference.

The Dutch FE nodes have an explicit shared neighbor: **480380**. Source node 480392 connects through forward descriptor **480408**; node 480430 connects through forward descriptor **480384** (its local reverse descriptor is 480446). Their own coordinates differ by `(−80, +18)` native units. Both contain bytes `03 DD`, but no tested interpretation identifies the shared neighbor. This is a retained topological relationship, not a decoded condition ID or turn restriction.

The negative result is limited: it rejects promoting these address coincidences to a local relationship rule. It does not exclude an external table identifier, nonlocal reference or a different escape layout.

## Independent verification

- [Python candidate](../../work/incidence_escape_probe.py) uses established geometry framing; exports verified-source member bytes, selected raw metadata, ordered incidences and every candidate hit. Reads no POI records.
- [Swift audit](../../work/IncidenceEscapeAudit.swift) separately extracts **129,985 nodes / 283,074 descriptors** from the three original members, validates every raw node/backlink and exports all metadata plus block address inventories. Uses `GeometryDecoder.block`, not the POI-integrating whole-member viewer decoder.
- [Independent verifier](../../work/verify_incidence_escape.py) imports no candidate functions. Rereads original ISO bytes, checks source/export/Swift hashes, independently walks metadata tokens and rebuilds bytes, verifies reciprocal endpoints and all address/ordinary/optional controls, and checks the frozen hashes.
- [Six tests](../../work/test_incidence_escape_probe.py) cover all retained streams, `FF` inside an operand, optional-word isolation, invalid prefixes/counts/truncation/padding, incidence-permutation ambiguity and address hits without adjacency. **All 255 Python tests pass.**

Both source-reading implementations verify all nine vendor MD5 payloads. Exact bytes, coordinates and graph relationships are independently checked; no vehicle behavior is inferred. [Compact evidence](../../work/incidence-escape-evidence-v42.json) contains hashes and verification summaries. Full discovery/reserved reports and Swift inventories are under `outputs/incidence-escape-*v42/`.

## Reproduction

Do not rerun the one-time selector over changed historical exports and call its output the original reservation. Use the saved selection and new output paths. Replays are regression checks, not new validation.

```sh
python3 -m unittest discover -s work -p 'test_incidence_escape_probe.py' -v
python3 work/incidence_escape_probe.py mbndvdca-entg1v19_valid.iso work/incidence-escape-selection-v42.json outputs/incidence-escape-discovery-replay-v42
python3 work/incidence_escape_probe.py mbndvdca-entg1v19_valid.iso work/incidence-escape-selection-v42.json outputs/incidence-escape-reserved-replay-v42 --phase reserved
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/IncidenceEscapeAudit.swift -o work/ntg-incidence-escape-audit
work/ntg-incidence-escape-audit mbndvdca-entg1v19_valid.iso outputs/incidence-escape-discovery-replay-v42/report.json outputs/incidence-escape-swift-discovery-replay-v42
python3 work/verify_incidence_escape.py outputs/incidence-escape-discovery-replay-v42/report.json outputs/incidence-escape-swift-discovery-replay-v42 work/incidence-escape-freeze-v42.json outputs/incidence-escape-verification-replay-v42.json
```

Use the analogous reserved paths to verify that replay. Existing output directories/files are rejected.

## Stop and next work

Leave `node_incidence_probe.py` unchanged: it still rejects FE records. Do not enlarge cohorts or sweep additional offsets/orderings from these coincidences. Reopen when an explicit referenced entity or device/executable observation discriminates interpretations. Phase 2 remains incomplete.

Next: integrate the already established attribute/local-payload structures and inverses into the restricted member repacker, retaining unresolved fields, source widths/order and the no-mutation gate. Validate exact Vatican/Monaco reconstruction, source reference targets and independent structured-span accounting. POIs and exact-cost sweeps stay parked.
