# Global group source context — v62, October 5, 2026

## Result and scope

The [v61 component trial](CLASS-COMPONENT-ASSOCIATION.md) stops every fixed text-identity model. The next independent source capture targets the explicitly named `FE GRUPPEN` and `L3 GRUPPEN` sections, alongside the three retained [incidence FE escapes](NODE-INCIDENCE-ESCAPES.md).

**Complete native/Python/raw bytes and source identities agree. No group layout or FE operand meaning is established.** The two group sections total 18,288 framed bytes. Full current NL00/DE01 hashes and all three retained raw node records match v42; the established header tile IDs are 1,874 and 310. Source section names and numeric bounds do not prove an escape reference.

Both implementations freshly verify all nine expected vendor MD5 payloads and the complete current global-member hash. No source/app/production changes, POI interpretation, new class reserve access or changed-member export follows. Native compilation and independent source checks pass; the full **778-test result is retained from v61**, with no new synthetic test mirroring this read-only capture.

## Declared capture

[Selection/freeze](../../work/global-group-selection-v62.json) binds **3,849 inputs** before access. Capture the complete two named group sections, their literal u32 grid at framed +24 through +60, both established local headers and the existing FE node bytes. No count, locator, row width, table ID or operand indexing model is scored during capture.

The three candidate escapes remain NL00 nodes 480392/480430 with candidate BE operand 989 and DE01 node 255724 with candidate BE operand 566. Their escape framing and byte order remain unpromoted. The v42 finite local-address interpretations and incidence permutations stay failed/ambiguous.

## Literal prefix observations

| Section | Offset in global member | Framed size | Version | u32 at +24 | u32 at +28 | u32 at +32 | u32 at +36 |
|---|---:|---:|---:|---:|---:|---:|---:|
| FE GRUPPEN | 773,680 | 12,320 | 4 | `0x00240010` | 5,976 | `0x00260000` | `0x475203F8` |
| L3 GRUPPEN | 786,000 | 5,968 | 1 | `0x001C0010` | `0x475203F8` | 504 | `0x000C0337` |

The first two bytes at FE +36 and L3 +28 are literal `GR`. Subsequent captured prefix words also agree at corresponding positions. These are observations, not an assigned marker grammar.

Reinterpreting only the captured prefix bytes as candidate mixed-width fields gives FE u16 +24 = **36**, FE u32 +28 = **5,976**, and L3 u16 +24 = **28**. The proposed FE interval `[36,5976)` and L3 remaining interval `[28,5968)` both have length **5,940**. Full interval equality has **not** been evaluated in v62. Another scoped declaration must test it and the proposed boundaries before any record/operand interpretation.

The source-prefix arithmetic is different from a count-at-+24 model: the u32 words there are packed-looking values exceeding section bounds. Do not silently install an assumed 12-byte row table, assign `GR` a semantic label, or use candidate operand 989/566 as an index based on range alone.

## Evidence and reproduction

- [Final ledger](../../work/global-group-v62-evidence.json): **3,854 final verified bindings**.
- [Native source capture](../../work/GlobalGroupSourceV62.swift), [independent raw verifier](../../work/global_group_context_v62.py).
- [Complete group bytes/source headers](../../outputs/global-group-context-v62/native.json), [raw agreement and FE node witnesses](../../outputs/global-group-context-v62/verification.json).

Use fresh paths; reports refuse overwriting.

```sh
swiftc -parse-as-library -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift work/GlobalGroupSourceV62.swift -o work/ntg-global-group-v62-source-replay
work/ntg-global-group-v62-source-replay mbndvdca-entg1v19_valid.iso work/global-group-selection-v62.json outputs/global-group-v62-replay-native.json
python3 work/global_group_context_v62.py mbndvdca-entg1v19_valid.iso work/global-group-selection-v62.json outputs/global-group-v62-replay-native.json outputs/global-group-v62-replay-verification.json
```

## Next bounded question

**Follow-up completed through v67:** [Global group storage](GLOBAL-GROUP-STORAGE.md) verifies the full common region and complete physical framing/count inverse, retaining failed v64/v66 models and padding ambiguity. The subsequent [v68–v70 audit](GLOBAL-GROUP-ENTITIES.md) now establishes entity/member tag associations and list generation, while v69 supplies no local FE tile/group association. Remaining global source context is next. The paragraph below is the historical v62 queue.

Separately freeze and test the mixed-width locator/region boundaries and proposed complete cross-section identity, with fixed width, byte-order and boundary controls. Retain supplied/reserved words, remaining bytes and every nonmatch. This would establish storage/source association, not FE escape execution or group membership semantics.

Only an independently established group/entity structure can justify a further operand association. Keep text/component identity stopped, CZ00/PO00 class reserves unopened, all v42 address failures intact and POIs parked. Phase 2 still requires incidence ordering/escapes, remaining controls, applicability, widths, order/multiplicity, supported travel semantics and controlled new graph generation.
