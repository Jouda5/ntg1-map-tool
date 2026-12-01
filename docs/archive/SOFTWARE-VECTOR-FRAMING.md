# Vector scanner entry, leaf data and supported framing — v122–v125

**Follow-up completed through v133:** the [section registry/callback study](SOFTWARE-SECTION-CALLBACKS.md) supersedes the upstream/receiver next-task statements below. Full field-consumer and generator contracts remain open.

October 6, 2026. This follows [v119–v121](SOFTWARE-VECTOR-CALLER.md). **An actual call now associates the scanner's register-save entry. Its referenced leaf data contracts and a bounded positive-input framing summary agree with independent checks.** The upstream processing body is captured; local relationship-field consumers and Phase 2 generation remain unresolved.

## V122/v123: entry association and upstream inputs

[V122 selection](../../work/software-vector-entry-selection-v122.json) freezes 4,451 bindings. Its [corrected entry reference scanner](../../work/software_vector_entry_v122.py) includes both signed BSR displacement endpoints and the final complete file word, with a separate displacement enumerator. Four regressions cover those boundaries and omitted-reference refusal. The prior v121 scan/entry rule remains immutable.

Both larger variants have an aligned pointer at **2,429,984** to candidate scanner entry **2,428,988**. A PC-relative load at **2,429,660** reads it, followed by JSR at **2,429,664**. There are no direct BSR candidates for this entry. The previous PR-save anchor at 2,429,006 was inside the function; register saves/initialization and the delayed PR save now have a specific external call association. Candidate contiguous-image coordinates still do not prove initial runtime mapping. [Report](../../outputs/software-vector-entry-v122/report.json), [ledger](../../work/software-vector-entry-v122-evidence.json): **4,454 bindings**; **1,035 tests**.

[V123 selection](../../work/software-vector-root-selection-v123.json), 4,458 bindings, freezes the upstream prefix **2,429,636–2,429,668** and processing capture **2,429,636–2,429,974**. [Producer and raw operand checker](../../work/software_vector_root_v123.py) independently agree on every prefix expression and predecrement/delay-slot effect:

| Scanner call operand | Verified expression from upstream function inputs |
|---|---|
| Target | `0C002000 + 2,428,988` |
| R4, source pointer | 32-bit internal memory value at incoming R5 +4, loaded in the JSR delay slot |
| R5, extent | 32-bit internal memory value at incoming R5 +8 |
| Preserved local R8 | Incoming R6, later used to receive the returned byte count |
| Preserved local R10 | Incoming R4 |
| Preserved local R13 | Incoming R5 |

These are **internal structure** offsets, not map file-header offsets. Captured subsequent rows copy R0 to R12 and store it through R8, then use internal/cache-like words and several further calls. The complete upstream function is not proved: the capture ends before source branch targets at 2,430,138/2,430,140 and includes only part of its inline literal pool. Widths/class meanings must not be inferred from those internal/cache-like values. [Report](../../outputs/software-vector-root-v123/report.json), [ledger](../../work/software-vector-root-v123-evidence.json): **4,461 bindings**; four additional regressions bring the suite to **1,039 tests**.

## V124: source-backed leaf data contracts

The [selection](../../work/software-leaf-data-selection-v124.json), 4,465 bindings, binds the full previously exposed **64-byte comparison / 38-byte reader** sources before new data-contract checking. [Static bit-flow and data summaries](../../work/software_leaf_data_v124.py) inspect exact source words in both variants. They do not execute firmware. Signed loads, postincrement and zero extension follow [Renesas SH software manual, sections 10.1.22 and 10.1.30](https://www.renesas.com/en/document/mas/sh-4a-software-manual).

The nonnull reader proof tracks **all 32 output bit variables**, including sign extension followed by `EXTU.B`, disjoint OR lanes and the final OR in the RTS delay slot. It reads bytes at offsets **0, 1, 2, 3** and returns their big-endian u32. R4 advances by **three**, because the final load does not postincrement. Its source-bound null branch returns zero without a data read. This is a complete symbolic bit identity on the declared nonnull path, not a handful of sample word matches.

The comparison contract reports R0 and the R4/R5/R6 effects:

- Count zero: no data read; result zero; input pointers unchanged.
- Matching nonzero bytes: decrement remaining count and continue.
- Matching NUL or exhausted count: result zero; pointers advance by the number of compared equal bytes.
- Mismatch: return **signed eight-bit left byte minus signed eight-bit right byte**, as a 32-bit word. Both pointers rewind to the mismatching byte; that byte does not decrement the count.

Exact source clauses, previously verified reachable branches/returns and a decreasing-count induction support the summary under readable-input preconditions. Independent first-event enumeration agrees on **all 65,536 byte pairs** and every mismatch/NUL position for counts 0–32: **66,625 cases total**. Other clobbered registers, invalid reads and native memory-safety are outside this contract. [Report](../../outputs/software-leaf-data-v124/report.json), [ledger](../../work/software-leaf-data-v124-evidence.json): **4,468 bindings**. Eight regressions cover signed difference, early NUL, no-read count zero, pointer/count effects, all output bits, source tampering and domains; the full suite reaches **1,047 tests**.

## V125: supported scanner framing paths

The [selection](../../work/software-vector-framing-selection-v125.json), 4,472 bindings, declares a **nonnull readable region, positive extent below 2^31, readable comparison prefixes, and every matching step fitting that extent without wrap**. It explicitly excludes null, diagnostic-call, invalid-read and overrun paths. This supports useful framing behavior without claiming a full native scanner contract.

The [summary and independent byte-weighted checker](../../work/software_vector_framing_v125.py) bind every **57 source words / 114 bytes** and the exact sixteen-byte padded `VEKTORBLOCK` label. The source-supported rule is:

1. Start offset at zero; compare sixteen bytes against the padded label.
2. Mismatch returns the current offset: the size of the matching vector prefix.
3. Match reads the u32 payload length at +16 and advances by **20 + payload length**.
4. Exact extent returns that offset; a smaller offset repeats. Each matching step advances at least 20, so the declared bounded/no-wrap domain terminates.

The equality branch reads T **before** its `CMP/GE` delay slot replaces T. The later BF uses that signed comparison only on the non-equal path. Positive extents/offsets below 2^31 make that signed bound consistent with the selected domain. Saved-register/PR restoration and the returned R9 source clauses are retained; error logging is not assumed to be a returning no-op.

All **256 synthetic framing cases / 1,152 records** agree independently, including variable/zero payloads and stopping at another section name. The unpadded-label control returns a zero matching prefix; little-endian size, overrun and truncated matching size controls refuse the supported summary. These are data prototypes with explicit bounds, not tests that execute a device routine or read protected map data. [Report](../../outputs/software-vector-framing-v125/report.json), [ledger](../../work/software-vector-framing-v125-evidence.json): **4,475 verified bindings**. Six regressions bring the full suite to **1,053 tests in 8.249 seconds**.

### Relation to both application readers

Both [Python](../../webapp/ntg/core.py) and [Swift](../../explorer/Sources/Core.swift) use sixteen name bytes, a big-endian payload length at +16 and a +20 step. They inspect broader printable section names, reject unresolved headers, check that the extent fits, cap the section count and require **payload length at least four** for their version-bearing section inspection. The scoped software vector scanner has no minimum-four test: a matching zero-payload record advances twenty in the supported data summary. This difference is documented as a scanner/reader contract boundary; it does not establish a valid zero-payload navigation section or permit a writer export. No app change is required by the evidence collected here.

## Next execution task

Complete the source-associated upstream processing function's bounded control/return and inline-pool account from entry **2,429,636**, using the observed branch targets to extend its capture. Independently establish its later call at **2,429,876** to **2,386,970** (target word `0C248C1A` at literal offset 2,430,040). The exposed operands are internal descriptor in R4, cached-record-like pointer in R5, zero in R6's delay slot and the scanned prefix size in R7. Validate that call relationship before interpreting the receiver's field reads. Preserve alternate/error calls and unknown internal values; do not classify them as graph fields by their offsets alone.

This advances from generic label/framing evidence toward actual map-processing consumers. Applicability, record ordering/multiplicity, width selection, remaining short controls/summaries, FE meaning and legal travel remain unresolved. Phase 1 quantity generation and Phase 2 exits remain incomplete. Source runtime/MMU/CPU assumptions remain conditional. No production app/writer change, changed map, firmware execution, GUI/hardware test, protected CZ00/PO00 class body, semantic reserve or POI body inspection occurred.

Reproduce to fresh report paths:

```sh
PYTHONPATH=work:webapp python3 work/software_vector_entry_v122.py work/software-vector-entry-selection-v122.json NEW_ENTRY.json
PYTHONPATH=work:webapp python3 work/software_vector_root_v123.py work/software-vector-root-selection-v123.json NEW_ROOT.json
PYTHONPATH=work:webapp python3 work/software_leaf_data_v124.py work/software-leaf-data-selection-v124.json NEW_LEAF_DATA.json
PYTHONPATH=work:webapp python3 work/software_vector_framing_v125.py work/software-vector-framing-selection-v125.json NEW_FRAMING.json
```
