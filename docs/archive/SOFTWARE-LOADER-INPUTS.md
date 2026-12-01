# Loader MMU store, wrapper inputs and candidate unpacking function — v114–v116

October 5, 2026. This follows [v113 return provenance](SOFTWARE-RETURN-CONTRACTS.md). **A local MMU-register write and the four packages' wrapper-to-function inputs now agree independently. The associated function has a complete modeled static return scope. No software body had been unpacked at this milestone. [V117](SOFTWARE-DECOMPRESSION.md) subsequently validates all four bodies; [v118](SOFTWARE-MAP-CONSUMER-LEADS.md) inventories map-label/pointer leads.** Phase 2 relationship/travel generation remains incomplete.

## Frozen failure and separate correction

[V114 selection](../../work/sh-loader-inputs-selection-v114.json) freezes **4,370 bindings** before source scoring. Its [producer](../../work/sh_loader_inputs_v114.py) and [independent verifier](../../work/verify_sh_loader_inputs_v114.py) mistakenly limited address addition to a file pointer in the destination register. The source has `ADD R0,R4` at frame offset 2506: R4 initially holds 16 and R0 holds the wrapper address. The independent checker refuses before a source report or controller result is produced. Preserve the [failure log](../../outputs/sh-loader-inputs-v114/report.log) and [failed ledger](../../work/sh-loader-inputs-v114-evidence.json); passing synthetic tests did not validate the missing operand case.

The separately frozen [v115 selection](../../work/sh-loader-inputs-selection-v115.json), **4,377 bindings**, discloses that observation. Its [correction](../../work/sh_loader_inputs_v115.py) supports either file/constant operand order and retains the encoded destination. [Independent verification](../../work/verify_sh_loader_inputs_v115.py) computes raw operands separately and requires the actual body pointer in **R4**. The controller implementation/checker stays imported unchanged from v114. All four current complete package hashes match the pinned native captures; manifest/native admission remains inherited from v110.

## Local controller/MMU contract

The declared frame-relative controller scope **280–444** contains **82 rows / 114 states**. Every independently reconstructed constant, branch state and computed store agrees. The critical sequence is:

| Offset | Source relationship |
|---:|---|
| 280 | Signed PC-relative word `FE00` becomes **FFFFFE00** |
| 282 | Loads that value into GBR |
| 404 | Sets R0 to zero |
| 406 | `MOV.L R0,@(120×4,GBR)` computes **FFFFFE00 + 480 = FFFFFFE0** and writes 32-bit zero |

The candidate hardware map identifies `FFFFFFE0` as MMUCR; clearing AT disables translation. This supports a local instruction contract **when that instruction is reached on compatible hardware**. It does not establish the initial MMU state, boot caller or actual loader address. [Renesas SH7709S hardware manual, sections 3.1.4, 3.2.5 and 3.4.2](https://www.renesas.com/en/document/mah/sh7709s-group-hardware-manual).

The scope starts after the earlier unproved modified return at 1944. Its later zero store cannot justify that earlier transfer. Conditional shadow-address checks retain MMU-off and valid address-region preconditions, reject P4 control-space transfers and reject segment-crossing extents. No normalization was added to the original-entry trace. [Hardware manual, section 3.1.3](https://www.renesas.com/en/document/mah/sh7709s-group-hardware-manual).

## Exact wrapper-to-function association

The declared **2498–2512** window reloads the wrapper pointer, reads its +4/+8 words, forms the payload pointer in R4 and issues BSR at 2508 to **1332** with a NOP delay slot. Every raw calculation and input agrees across four current packages, under the explicit aligned, contiguous in-memory file-layout precondition:

| Package | R4, file coordinate | R5, wrapper +4 | R6, wrapper +8 |
|---|---:|---:|---|
| B00306710.XB1D | 5,248 | 2,332,072 | `0C002000` |
| B00306710.XBD | 5,248 | 2,332,076 | `0C002000` |
| B00306790.XB1D | 5,248 | 546,632 | `0C002000` |
| B00306790.XBD | 5,248 | 546,632 | `0C002000` |

R0 retains wrapper coordinate 5,232; R4 advances sixteen bytes. The wrapper size words include the header in the earlier framing account. Do not silently treat R5 as the exact compressed-body length or infer a runtime load address from file coordinates. The [complete v115 report](../../outputs/sh-loader-inputs-v115/report.json) retains every controller state/store, input register and swapped-byte control.

## V116: supported static scope of the associated function

The [v116 selection](../../work/sh-compression-source-selection-v116.json) freezes **4,381 bindings** and selects entry 1332 using the verified BSR/input association. It reuses the unchanged v113 producer and independent raw/per-bit checker; no opcode additions, alias assumptions or new algorithm implementation are introduced.

The [report](../../outputs/sh-compression-source-v116/report.json) covers **256 rows at offsets 1332–1842 / 1,395 states**. Both modeled caller exits preserve PR; no unresolved stop or outside transfer remains. The swapped-byte control fails. This supports the local decoding/return scope under the candidate SH instruction subset; it does not prove numeric termination, safe memory bounds, a complete loader ISA or device execution.

After this frozen run, every decoded instruction in the function was inspected. The following source relationships supply a concrete codec candidate:

| Offsets | Observed source computation |
|---|---|
| 1346–1356 | Saves supplied count in R11 and output base in R9; initializes input/output counters to zero; input base stays in R4 |
| 1358–1402 | Byte refill, shift and sentinel implement control-bit extraction |
| 1404–1414 | Literal byte is copied from input to output; both counters advance |
| 1418–1546 | Variable offset prefix uses alternating data/continuation bits |
| 1548–1624 | Prefix 2 reuses the prior distance; otherwise offset byte, all-ones sentinel, low length bit and distance update |
| 1626–1788 | Length bits, extended length and the strict distance threshold `0x500` |
| 1790–1822 | Forward overlapping copy from prior output |
| 1824–1826 | Return value is supplied R5 minus consumed input, not output length |

These computations resemble **NRV2D with byte control-bit refill**, a candidate inferred from the source. The [official UPX NRV2D decompressor](https://github.com/upx/upx/blob/devel/src/stub/src/arch/i386/nrv2d_d32-easy.S) independently supplies the family-specific offset/length structure; its bit-refill width differs, so it is not a drop-in implementation. No candidate codec was run on packed source bytes in this milestone.

## Next task and unchanged gates

Derive the exact byte-refill, prefix, previous-distance, length, overlap and end-marker rules from these associated instructions. Implement a bounded decoder and a separate independent implementation; declare the candidate and controls before unpacking any package. Validate all four bodies, consumed/unconsumed input, output limits and decoded framing. Preserve wrapper/header/trailer bytes and identify the returned residual rather than tuning until a plausible header appears. Keep the initial loader/MMU assumptions separate from this local format contract.

Only after the unpacked results pass should consumer research inspect associated map-field functions. Phase 1 quantities, Phase 2 applicability, ordering/multiplicity, widths, controls/summaries, FE meanings and legal travel remain open. No changed map, production app/writer change, GUI/hardware test, firmware execution or protected semantic/POI inspection occurred.

## Tests and evidence

Fourteen v114 tests cover signed/scaled GBR stores, branch alternatives, clobbers, bounds, input tampering, wrapper fields and shadow-region preconditions; three v115 regressions cover both ADD operand orders and R4 tampering. **1,008 tests pass in 8.144 seconds.** All **4,380 v115** and **4,384 v116** final bindings verify, including the retained failed v114 evidence. [V115 ledger](../../work/sh-loader-inputs-v115-evidence.json), [v116 ledger](../../work/sh-compression-source-v116-evidence.json).

Use fresh report paths; existing outputs refuse overwriting:

```sh
PYTHONPATH=work:webapp python3 work/verify_sh_loader_inputs_v115.py mbndvdca-entg1v19_valid.iso work/sh-loader-inputs-selection-v115.json NEW_INPUT_REPORT.json
PYTHONPATH=work:webapp python3 work/verify_sh_return_contracts_v113.py mbndvdca-entg1v19_valid.iso work/sh-compression-source-selection-v116.json NEW_FUNCTION_REPORT.json
```
