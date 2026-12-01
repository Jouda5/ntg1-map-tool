# Local-record software consumer — v158–v165

October 6, 2026. This completes the bounded entry, selector, branch and numeric investigations proposed in [v147–v157](SOFTWARE-FORWARD-ATTRIBUTE-CLIENT.md). The source now corroborates the existing detailed local-reference layout and base-four decoder. It does not supply a relationship generator, quantity units or legal travel rules. Phase 1/2 exits remain open.

## Entry, endpoint selector and conditional scope

The associated client starts at **2,169,680**. Its prolog saves seven general registers and PR, allocates 16 local stack bytes, copies incoming R4 into R13 and R6 into R11, and sign-extends the low byte of incoming R5 into R14. R11 is the output buffer.

V159 independently finds three aligned entry-pointer words, four PC-relative uses and no direct BSR candidates. V160/v161 associate two actual calls:

| Call | Packed address in R4 | Selector in R5 | Output pointer in R6 |
|---|---|---|---|
| 3,402,784 | incoming R9 & `0xFFFF7FFE` | R9 & 1 | caller SP + 16 |
| 3,402,892 | incoming R9 & `0xFFFF7FFE` | 1 − (R9 & 1) | caller SP + 660 |

The address clears bit 0 and bit 15 while preserving the high 16-bit block identity. These callers request the same or opposite packed endpoint bit. Combined with v155, selectors 0/1 gate the corresponding two stored local-mode bits; other signed-byte selectors bypass those two gates. This establishes endpoint-related consumption, without establishing access, one-way or turn permission.

V161 covers the client over `[2169680, 2171232)` with **674 reachable instruction rows**, explicit unsigned dispatch targets and complete local literal accounting. No unknown instruction, unresolved local branch, missing literal, code/pool overlap or out-of-scope local branch remains. Called functions are modeled with conditional continuations: this is not firmware execution or a complete PR/stack return proof for every callee.

## Numeric helper: exact stored-word expansion

Two actual calls at **2,170,844** and **2,170,882** pass the current buffer/cursor address to helper **2,166,456**. Each read advances the cursor by two bytes. V162 associates its 17 reachable instructions and literal pool; v163 checks the exact source transformation over **all 65,536 loaded words** in both software variants:

```text
value = (word & 0x0FFF) << (2 * ((word >> 12) & 7))
```

The native word load is zero-extended before masking. Bit 15 does not affect the decoded number. The maximum value is 67,092,480. A null pointer returns zero without reading memory. R0, R1 and R2 are scratch registers; the pointer in R4 and other general registers are preserved in the scoped helper.

This agrees with the existing Swift `Base4Quantity.decode` on its 15-bit domain. It confirms a stored-number consumer, not the geometry inputs, units, aggregation, rounding or exponent choices needed to generate quantities for a new road. Initial runtime mapping and native-load memory assumptions remain conditional. Phase 1's failed precision families stay stopped.

## Source class widths and complete reused FI2G association

For post-attribute record high byte H, the source uses class `H & 7` and dispatch ordinal `H & 3`:

- An extra summary word is read only for class 7.
- A first numeric word is read for ordinal 1 or class 7.
- A second numeric word is read unless ordinal is 2.
- All branches read the common target word; H bit `0x20` adds a block-ordinal word.

The prefix word counts for classes 0–7 are **1, 2, 0, 1, 1, 2, 0, 3**. Counts include summary/numeric words and exclude the record header, common target and optional block ordinal.

V164 compares every local reference in the already exposed [v90 native FI2G graph](../../outputs/fi2g-foundation-v90/native.json): **4,644 references over 34,093 edges**, comprising **172 class-2**, **14 class-6** and **4,458 class-7** records. There are **zero prefix-width mismatches**. All 18 exposed vector headers are version 3/dimension 1 and require zero initial pre-record skip under the source predicate.

The existing short classes 2/6 and wide class 7 therefore match this source consumer. Other source class widths are known here, but their map-family meanings are not independently assigned by this comparison. This is a complete reused-cohort association, not fresh predictive validation or broader app coverage. It does not generate class selection, relationship applicability, multiplicity or ordering on a new graph.

## Wide summary bit 8 reaches internal flag 17

V165 verifies the exact 53-word flag-transfer sequence at **2,170,670–2,170,774**, including seven literal masks. For a class-7 summary, the source copies bits as follows:

| Summary input bit | Internal row flag bit |
|---|---|
| 0–7 | 18–25 respectively |
| **8** | **17** |
| 10–12 | 26–28 respectively |
| 9, 13–15 | Ignored by this transfer |

Internal bits 29–31 are set, the source endpoint-group bit is copied to bit 16, and initial bits 0–15 are preserved at this stage. Later code copies the target endpoint's low bit to internal bit 15.

All **65,536 summary words × four initial patterns × two group bits = 524,288 cases per software variant** match an independent bit permutation. Thus the unresolved [summary bit 8](LOCAL-SUMMARY-BIT8.md) has a direct consumer association. **The meaning of internal flag 17 and the rule for generating summary bit 8 remain unproved.** Existing failed attribute-only hypotheses remain rejected.

The output has a count byte at buffer +0 and rows with stride 20. Flags are stored at buffer +4 +20×index; conditional numeric values at +12/+16 and packed target at +20. The count advances only when row flag 16 equals the incoming selector. This storage/filter behavior does not define legal travel.

## Evidence and the retained v160 fixture failure

| Version | Final evidence |
|---|---|
| v158 entry/prolog | [Ledger](../../work/software-attribute-client-entry-v158-evidence.json) |
| v159 entry references | [Ledger](../../work/software-attribute-client-callers-v159-evidence.json) |
| v160 endpoint calls and failed synthetic fixture | [Ledger](../../work/software-attribute-endpoint-calls-v160-evidence.json) |
| v161 conditional client scope and corrected fixture | [Ledger](../../work/software-attribute-client-scope-v161-evidence.json) |
| v162 actual numeric calls/helper | [Ledger](../../work/software-attribute-numeric-reader-v162-evidence.json) |
| v163 exact base-four contract | [Ledger](../../work/software-base4-numeric-contract-v163-evidence.json) |
| v164 record classes/FI2G widths | [Ledger](../../work/software-local-record-classes-v164-evidence.json) |
| v165 complete wide-summary bit transfer | [Selection](../../work/software-wide-summary-transfer-selection-v165.json), [producer](../../work/software_wide_summary_transfer_v165.py), [report](../../outputs/software-wide-summary-transfer-v165/report.json), [ledger](../../work/software-wide-summary-transfer-v165-evidence.json) |

The v160 source call checks passed, but one synthetic fixture failed: shifting the call-site alignment by two bytes made its mask and callee literals collide. The exact failed fixture is preserved in [the v160 snapshot](../../work/frozen/attribute-endpoint-v160/test_software_attribute_endpoint_calls_v160.py), together with the [failed log](../../outputs/software-attribute-endpoint-calls-v160/python-tests.log). The current fixture corrects that displacement and is separately frozen and tested in v161. V160 retains `synthetic_test_fixture_gate_passed = false`; it is not an all-tests-passing checkpoint. Its original selection still names the original logical fixture path, so historical reproduction requires restoring the snapshot at that path in an isolated checkout. The cumulative ledgers bind both the archived original and corrected current fixture.

The current full [Python regression log](../../outputs/software-wide-summary-transfer-v165/python-full-tests.log) records **1,124 passing tests**. All **4,700 final v165 bindings** verify. No production app, reader or writer change, new GUI/hardware test or changed-image validation occurred. The source ISO remains unchanged; protected CZ00/PO00 class bodies, semantic reserves and POI bodies remain unopened. Hardware is deferred and POIs are parked.

## Next bounded task

Trace how actual callers consume **internal row flag 17**. Start with the established client calls and their output buffers; declare bounded source windows and independent byte/control checks before capture. Determine the tested field relationship before proposing any summary-bit generator. If the caller only forwards the row, establish that call's argument contract before following its receiver. Keep applicability, ordering/multiplicity, other controls, FE and legal travel open until their own evidence gates pass. Reassess Phase 1 only if a new independent quantity input or aggregation relationship appears.
