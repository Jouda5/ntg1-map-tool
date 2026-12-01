# Available consumer-source inventory — v108/v109

October 5, 2026. After the [eight failed mode candidates](MODE-JOINT-OCCUPANCY.md), the next foundation task was to seek an independently linked source relationship or producer/consumer contract. This inventory establishes which non-map packages are available and captures bounded identification evidence. **It does not establish a map-consumer contract or a Phase 2 rule.**

## Scope and admission

Native Swift and Python independently reverify all **nine expected vendor MD5 payloads**. Complete FLDB headers and directory records agree for all **5,955 members**: every allocation, name and stored directory word, including 5,810 XAC members. The separate raw reconstruction checks every current directory byte/record. ISO filesystem locations are corroborated by the two production readers; the third reconstruction independently parses FLDB, not ISO9660.

Only the first **4,096 bytes** of each member in four explicitly selected non-map archives are sampled:

| Archive | Selected members | Prefix bytes |
|---|---:|---:|
| E10-40_3067_EU.DB | 4 XB1D/XBD software packages | 16,384 |
| GPS222.DB | 1 GP4 package | 4,096 |
| GPS7_A412.DB | 1 GP7 package | 4,096 |
| SDB_1873b.DB | 11 SM5 packages | 45,056 |
| **Total** | **17** | **69,632** |

Map/class/POI member bodies and semantic reserves were not inspected. Reading directory names is not a POI decoding experiment. Complete prefix bytes, SHA-256 values, every printable run of at least six bytes and every occurrence of the six declared map-format literals are retained.

## Identification evidence and next action

The four software prefixes contain source/build text naming `DCWxxxNaviBox`, `VxBSP/Tornado`, `UpdateInfo.asm`, `BR211HIGH`, version `3067`, and machine identifiers `0xD`/`0x1D`. Their explicit `OPROOT` strings distinguish `NaviBoxRoot` (B00306710) from `xbololoader_main` (B00306790). Loader messages describe packed flash images and application CRC checks. These are observed strings, not a decoded CPU architecture, executable entry point or compression algorithm.

| Software member | Directory size | Big-endian word at +4 | Word at +12 |
|---|---:|---:|---:|
| B00306710.XB1D | 2,337,308 | 2,337,308 | 2,048 |
| B00306710.XBD | 2,337,312 | 2,337,312 | 2,048 |
| B00306790.XB1D | 551,868 | 551,868 | 2,048 |
| B00306790.XBD | 551,868 | 551,868 | 2,048 |

This size equality is a prefix observation; +12 has no admitted offset/entry-point meaning. GPS prefixes identify `GPS4700` and versions 222/412; SM5 prefixes expose `_type_ ZF5`, language/dialect and index/data size text. Those packages supply no routing contract in this capture.

There are **zero occurrences** of the declared literals `VEKTORBLOCK`, `XAC HEADER`, `LAYER 1 VERWEISE`, `ETA-KOSTEN`, `ATTRIBUTE`, `FE_MIX_INFO` in the sampled prefixes. This says nothing about unsampled or compressed bodies. It does not justify claiming that the software lacks a map consumer.

**Subsequent bounded foundation task (now executed by v110):** capture the complete four software members only, preserving allocation/SHA and both XB1D/XBD variants. Inventory their full header/region framing, paired byte differences and literal/build records. Validate any compression boundary/format before unpacking; identify a supported architecture/entry point before interpreting instructions. Then seek explicit map-section or field consumers. No additional GPS/voice/map/POI body sweep or new mode formula follows automatically. Evidence associated with actual mode/incidence fields is required before reopening FE semantics or promoting a generator.

[V110](SOFTWARE-PACKAGE-FRAMING.md) now completes that full capture, retaining a common loader and E5V boundary. Its declared E5X walk stops in all four; next separately validate wrapper/ISA associations before compression or actual map consumers.

This is a concrete consumer-source lead. It has not supplied the missing quantity input, mode applicability, relationship ordering/multiplicity, controls or legal travel semantics.

## Retained failure and independently corrected capture

V108 native capture succeeds, but its Python producer compares uppercase ISO names directly with lowercase manifest keys and stops before parity. Preserve the [selection](../../work/consumer-inventory-selection-v108.json), [code](../../work/consumer_inventory_v108.py), [native report](../../outputs/consumer-inventory-v108/native.json), [failed log](../../outputs/consumer-inventory-v108/verification.log) and [failed ledger](../../work/consumer-inventory-v108-evidence.json). No successful three-way result is attributed to v108.

Separately frozen v109 changes only that filename normalization. Two regression tests reproduce the original stop and reject missing/extra payload names. The native implementation is unchanged and rerun against the new selection; Python and the separate raw reconstruction agree on every directory and prefix byte, printable run and literal occurrence.

- [Corrected producer](../../work/consumer_inventory_v109.py), [raw verifier](../../work/verify_consumer_inventory_v109.py), [native implementation](../../work/ConsumerInventoryV108.swift).
- [Six prefix/directory tests](../../work/test_consumer_inventory_v108.py), [two normalization regression tests](../../work/test_consumer_inventory_v109.py). The recorded full suite passes **959 tests in 7.732 seconds**.
- [V109 selection](../../work/consumer-inventory-selection-v109.json) freezes **4,319 bindings** before the corrected capture; [verification](../../outputs/consumer-inventory-v109/verification.json) records complete agreement. The [final ledger](../../work/consumer-inventory-v109-evidence.json) binds **4,324 files**, all verified.

Source ISOs, production readers/writer, old code and frozen evidence are unchanged. No new GUI/hardware test, source mode scoring, disassembly, executable parser or export is claimed. Phases 1/2 remain incomplete; hardware stays deferred and POIs parked.

## Reproduction

Existing reports refuse overwriting. Use fresh output paths and a native binary built from the pinned Core.swift and ConsumerInventoryV108.swift:

```sh
swiftc -parse-as-library -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift work/ConsumerInventoryV108.swift -o NEW_NATIVE_BINARY
NEW_NATIVE_BINARY mbndvdca-entg1v19_valid.iso work/consumer-inventory-selection-v109.json NEW_NATIVE_REPORT.json
PYTHONPATH=work:webapp python3 work/verify_consumer_inventory_v109.py mbndvdca-entg1v19_valid.iso work/consumer-inventory-selection-v109.json NEW_NATIVE_REPORT.json NEW_VERIFICATION.json
```
