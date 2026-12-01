# Decoded software map-consumer leads — v118

October 6, 2026. [V117](SOFTWARE-DECOMPRESSION.md) validates the complete decoded data. This inventory finds **34 literal occurrences and 12 exact aligned pointer occurrences** across the two larger software packages. These are static association leads, **not established field consumers or relationship generators**.

The [selection](../../work/software-map-leads-selection-v118.json) freezes 4,425 bindings before searching decoded bodies. Eleven fixed non-POI labels come from existing map framing; all v117 bytes/framing were already exposed, but decoded string/pointer positions had not been searched. The [inventory](../../work/software_map_leads_v118.py) independently compares byte-find and regex literal positions, then regex and raw aligned-u32 pointer positions. It retains complete zero results and each little-endian / ±1 address control. The [report](../../outputs/software-map-leads-v118/report.json) records every occurrence; the [ledger](../../work/software-map-leads-v118-evidence.json) has **4,428 verified bindings**. Existing codec/full-suite verification remains **1,021 tests**; this inventory is checked directly over all four outputs rather than by a new mirrored unit test.

## Results

Each `B00306710` variant has the same 17 selected literal positions and six exact big-endian aligned pointer words. Each `B00306790` variant has zero hits for all eleven selected labels. There are no selected little-endian or ±1 control hits. The fixed `LAYER 2 VERWEISE` and `LAYER 3 VERWEISE` labels have no exact hits in any package; absence of an exact spelling does not establish absence of a consumer.

| Literal with exact pointer | Decoded literal offset | Aligned pointer offset |
|---|---:|---:|
| ETA-KOSTEN | 2,395,917 | 2,399,736 |
| VEKTORBLOCK | 2,428,960 | 2,429,132 |
| XAC HEADER | 3,208,676 | 3,209,500 |
| VEKTORBLOCK | 3,208,687 | 3,209,504 |
| ZF-NAMEN | 3,208,699 | 3,209,508 |
| ZE-NAMEN | 3,208,708 | 3,209,512 |

The candidate pointed-to address is decoded +8 header word `0C002000` plus the literal offset. This is an explicit contiguous-image hypothesis, not recovered runtime state. The four adjacent pointers may belong to a label table; no table type or instruction/data boundary has been proved. The cost-label pointer and separate vector-label pointer are stronger first leads for a scoped executable association.

Other exact occurrences include `LAYER 1 VERWEISE`, `ATTRIBUTE`, `FE_MIX_INFO` and `HAUSNUMMERN`, alongside further copies of the pointed-to labels. No selected aligned direct word points to these other occurrences. Strings can be diagnostic text or table labels; finding them does not prove field layout, record generation, legal travel or access behavior.

## Historical next task, followed by v119–v121

[The subsequent operand/call and leaf-return association](SOFTWARE-VECTOR-CALLER.md) completes this bounded follow-up. Use the implementation plan for the current caller/data/framing task.

Start with the `VEKTORBLOCK` occurrence at 2,428,960 and pointer at 2,429,132 in both larger variants. Establish the pointed string extent, pointer operand use and actual function/instruction boundaries with independent raw checks. Validate an explicit executable/data association before following map reads. Keep the cost-label and adjacent label-table leads as separate controls; do not silently assume all decoded bytes are SH instructions or all candidate addresses are executable.

After an association is supported, trace the local relationship, mode/control and quantity consumers with bounded source ranges. Quantity and Phase 2 semantic hypotheses stay stopped until the new association supplies discriminating evidence. Initial boot/MMU/load mapping remains unknown. No protected CZ00/PO00 class bodies, semantic reserves or POI bodies were opened/scored; no firmware, app UI, production writer or changed-image test ran.

Reproduce to a fresh path:

```sh
PYTHONPATH=work:webapp python3 work/software_map_leads_v118.py work/software-map-leads-selection-v118.json NEW_REPORT.json
```
