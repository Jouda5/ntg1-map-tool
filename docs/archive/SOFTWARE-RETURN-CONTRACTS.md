# Loader return provenance and address-mapping prerequisite — v113

October 5, 2026. This follows the failed [v111/v112 loader identification](SOFTWARE-PACKAGE-FRAMING.md#loader-trials-v111v112--identification-still-incomplete). **The saved-register return relationships are now supported within the candidate SH subset. The complete loader trace remains unvalidated.** This is a Phase 2 consumer-source prerequisite, not a generated relationship or travel rule.

## Frozen question and independent proof

The [selection](../../work/sh-return-contracts-selection-v113.json) freezes **4,362 bindings** before scoring five declared entries. Every helper has an independently checked direct BSR source association; entry 16 is the original loader entry. All four current software packages are rehashed and compared to the unchanged native captures from v110. Native extraction and vendor-manifest admission are inherited from that pinned milestone, not rerun here.

The [producer](../../work/sh_return_contracts_v113.py) tracks PR separately from a direct-call stack and follows constants or symbolic return addresses through registers. A return value consists of its caller/instruction origin and kept/forced bit masks; its origin is not a runtime load address. Arithmetic and memory loads lose provenance. No memory, numeric loop or firmware instruction execution is performed.

The [independent verifier](../../work/verify_sh_return_contracts_v113.py) uses raw instruction masks and a separate 32-bit symbolic representation. It reconstructs every reachable state, transition, caller exit and stop; it separately checks literal positions/values and direct branches. BSR changes PR before the delay slot; RTS/JMP selects its target before the slot. STS/LDS transfer PR to/from registers under the common instruction definitions in [Renesas' software manual, sections 10.1.71 and 10.1.26](https://www.renesas.com/en/document/mas/sh-4a-software-manual).

## Results

| Entry, frame-relative | Source calls | Rows / states | Result |
|---|---|---:|---|
| 16 | Original entry | 46 / 57 | Stops at modified PR returns; cannot validate complete loader traversal |
| 176 | 198 | 10 / 9 | One modeled exit preserves the symbolic caller address |
| 196 | 226 | 20 / 26 | Saves caller PR in R2, calls 176, then returns through JMP @R2 |
| 216 | 988 | 31 / 36 | Saves caller PR in R3; nested 196 calls preserve it; two modeled exit states return through JMP @R3 |
| 1936 | 276, 1854, 1886 | 6 / 5 | ORs `0xA0000000` into saved PR, restores PR and returns; the modified address remains unresolved |

The [complete report](../../outputs/sh-return-contracts-v113/report.json) retains all states and swapped-byte controls. In each of the three supported helper scopes, every modeled exit preserves the caller address and no unresolved stop/outside edge remains. This does **not** prove termination of serial wait loops or string loops, nor behavior under exceptions, modified memory or an unidentified CPU.

At entry 16, the modified return occurs at frame offset 1944, with return-site origins 280 and 1858. V112 followed these returns using only its call stack, even though LDS had changed PR. Its absence of unknown instructions was therefore insufficient. Preserve that failed result. The v113 model stops rather than assuming those addresses reach identical code.

## New primary-source lead, observed after the frozen trial

The observed peripheral values match an SH7709S-compatible register map: `A4000124` is an 8-bit port register; `A4000140` is a serial register base, with transmit data at +6 and 16-bit status at +8; `A40000B0` and `FFFFFFEC` are 32-bit cache controls. This is a compatibility inference, not exact chip identification. [Hardware manual, tables 19.5, 17.2 and 5.3](https://www.renesas.com/en/document/mah/sh7709s-group-hardware-manual).

That manual maps P1/P2 directly to physical memory. With the MMU disabled, upper address bits form shadow aliases; with translation enabled, P0/P3 require mapping evidence. Consequently, an unconditional mask is not yet justified for the loader's unknown runtime address. [Hardware manual, section 3.1.3](https://www.renesas.com/en/document/mah/sh7709s-group-hardware-manual).

This reference lookup occurred **after** v113 source scoring. No chip/mapping candidate was scored against new firmware observations, and no normalization was added to the frozen code.

## Subsequent local contracts

[V114–v116](SOFTWARE-LOADER-INPUTS.md) now verifies a later local zero MMUCR store and all four wrappers' R4/R5/R6 inputs to function 1332, then checks that function's modeled static scope. This leaves the earlier initial-state/modified-return condition unproven. The next queue derives exact codec rules/bounds from the associated function before decoding any body; the original-entry gate remains failed.

## Next foundation task at v113 (historical)

Declare a bounded check of the loader's load/caller address and MMU state, using the associated peripheral map as a candidate and explicit controls. Establish the conditions under which both observed upper-bit transformations preserve executable memory before extending the complete trace. If those conditions remain unavailable, retain conditional mapping assumptions explicitly; do not claim whole-loader identification or interpret unknown transfers as ordinary returns. Then derive compression bounds/format from an associated loader routine before unpacking and searching for map-field consumers.

Phase 1 quantity generation and Phase 2 applicability, ordering/multiplicity, widths, controls/summaries, FE meanings and legal travel remain unresolved. No new map, writer/app change, GUI/hardware test, protected class-body inspection, POI scoring or firmware execution occurred.

## Tests and evidence

[Twelve tests](../../work/test_sh_return_contracts_v113.py) cover nested register saves, stale PR, LDS restoration, delay-slot ordering, constant/masked/unknown targets, lost memory provenance, branch correlation, recursion limits, byte order, outside targets and independent-verifier tampering. **991 tests pass in 7.664 seconds.** The [v113 final ledger](../../work/sh-return-contracts-v113-evidence.json) contains **4,365 bindings**, all verified. The preceding [v112 ledger](../../work/sh-loader-v112-evidence.json) is now finalized and all **4,357 bindings** verify; its identification gate remains failed.

Reproduce to a fresh output path; existing outputs refuse overwrite:

```sh
PYTHONPATH=work:webapp python3 work/verify_sh_return_contracts_v113.py mbndvdca-entg1v19_valid.iso work/sh-return-contracts-selection-v113.json NEW_REPORT.json
```
