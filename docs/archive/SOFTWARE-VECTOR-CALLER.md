# Vector-label operand, helper and caller source association — v119–v121

October 6, 2026. This follows [decompression](SOFTWARE-DECOMPRESSION.md) and the [fixed map-label inventory](SOFTWARE-MAP-CONSUMER-LEADS.md). **The vector label now has a source instruction/call association in both larger software images. Two referenced leaf functions have independently agreeing static return scopes.** Full caller/data semantics and Phase 2 generation remain open.

## V119: complete PC-relative use candidates

The [selection](../../work/software-pointer-uses-selection-v119.json) freezes 4,432 bindings before decoded instruction contexts are examined. The [producer/raw enumerator](../../work/software_pointer_uses_v119.py) finds all `MOV.L @(disp,PC),Rn` candidates for the six v118 pointer words in each larger image. One implementation scans the preceding 1,024-byte domain; the independent check reconstructs both PC alignments for all 256 displacements. The encoding and aligned address calculation follow [Renesas SH software manual, section 10.1.31](https://www.renesas.com/en/document/mas/sh-4a-software-manual).

| Label | Pointer offset | PC-relative load offset | Loaded register |
|---|---:|---:|---|
| VEKTORBLOCK, padded | 2,429,132 | 2,429,060 | R5 |
| VEKTORBLOCK, unpadded | 3,209,504 | 3,209,200 | R5 |
| XAC HEADER | 3,209,500 | 3,209,190 | R5 |
| ETA-KOSTEN, padded | 2,399,736 | 2,399,480 | R6 |
| ZE-NAMEN | 3,209,512 | 3,209,220 | R5 |
| ZF-NAMEN | 3,209,508 | 3,209,210 | R5 |

Both variants agree on all coordinates. There are **12 big-endian use occurrences**, with zero swapped-byte candidates. Associated NUL-terminated extents are bounded and retained. The primary vector label has sixteen padded bytes followed by NUL; the second vector label is unpadded. This is more specific than assuming every literal is an interchangeable section name.

Every ±32-byte context is retained as tentative encoding rows, not automatically admitted code. [Report](../../outputs/software-pointer-uses-v119/report.json), [ledger](../../work/software-pointer-uses-v119-evidence.json): **4,435 verified bindings**. Five arithmetic/tampering/domain tests bring the suite to **1,026 tests**.

## V120: exact vector call and referenced comparison helper

The [selection](../../work/software-vector-call-selection-v120.json), 4,439 bindings, separately freezes the exposed call window **2,429,052–2,429,066** and a 256-byte window at its referenced target **652,412**. [Producer](../../work/software_vector_call_v120.py) and a separate raw operand evaluator agree on every incoming expression, literal, delay-slot value and call target:

| Operand | Verified local source expression |
|---|---|
| Call at 2,429,062 | JSR through R1; target word `0C0A147C` |
| R4 | Incoming R11 + incoming R9 |
| R5 | `0C002000 + 2,428,960`, the padded vector-label pointer |
| R6 | 16, written in the call delay slot |

The call target is captured **before** executing the delay-slot effect, as required by the instruction semantics. Synthetic tests include a delay slot that overwrites the target register, signed constants, input expressions, PC alignment, bounds and tampering.

The unchanged v113 symbolic producer and independent raw/per-bit checker agree on the selected helper: **32 instruction rows / 30 states / two caller exits**, no unresolved stop or outside transfer. The swapped-byte control stops at an unknown instruction. All reached helper bytes occupy the first 64 bytes of the frozen 256-byte window. The actual JSR target provides the entry association; an arbitrary word near a string was not used as the helper entry.

The source reads signed bytes from R4/R5, tests equality, stops on matching NUL or exhausted R6, and returns the signed-byte difference on the first mismatch. This supplies a **bounded NUL-aware comparison candidate**, with early NUL termination. Numeric/data semantics have not yet received a separate contract proof. ASCII padded vector labels have no NUL within the sixteen compared bytes, but this does not eliminate the distinction for other inputs.

[Report](../../outputs/software-vector-call-v120/report.json), [ledger](../../work/software-vector-call-v120-evidence.json): **4,442 verified bindings**. Five additional call regressions bring the complete suite to **1,031 tests in 8.359 seconds**. [Tests](../../work/test_software_vector_call_v120.py), [suite log](../../outputs/software-vector-call-v120/python-tests.log).

## V121: expanded caller and subsequent reader helper

The [selection](../../work/software-vector-scope-selection-v121.json), 4,444 bindings, freezes a ±256-byte window around the vector call and a 128-byte window at the subsequent source-associated target **2,394,862** (`0C24AAEE`). [Capture](../../work/software_vector_scope_v121.py) and independent raw/symbolic checks agree in both variants. The reader has **19 instruction rows / 17 states / two caller exits**, with no unresolved stop or outside transfer. [Report](../../outputs/software-vector-scope-v121/report.json), [ledger](../../work/software-vector-scope-v121-evidence.json): **4,447 verified bindings**.

The new source relationships are:

| Caller offset | Observed computation |
|---:|---|
| 2,428,988 onward | Saves R8/R9/R10/R11, initializes R9=0, copies incoming R5→R10 and R4→R11; PR is saved in the conditional branch delay slot at 2,429,006 |
| 2,429,066–2,429,070 | Tests comparison return against zero; mismatch transfers to returning R9 |
| 2,429,072–2,429,076 | Calls the reader through its PC-relative target; R4 advances sixteen bytes in the delay slot |
| 2,429,078–2,429,080 | Adds returned R0 to R9, then adds 20 |
| 2,429,082–2,429,086 | Compares R9 with incoming extent R10 and forms the loop/overrun condition |
| 2,429,088–2,429,100 | Returns R9, restores PR and saved registers; R8 restores in RTS delay slot |

The referenced reader tests R4 for null, otherwise loads four bytes, zero-extends each byte and combines them by repeated left shifts of eight and OR. Its source supplies the big-endian word equation `b0×2^24 + b1×2^16 + b2×2^8 + b3`; null input returns zero. This equation still needs a separately checked data contract before a broad semantic claim. The helper and caller together supply a concrete association with the **16-byte name / 4-byte size / payload** framing already used by both app readers: [Python framing](../../webapp/ntg/core.py), [Swift framing](../../explorer/Sources/Core.swift).

The capture's canonical PR-save entry search reports candidate 2,429,006 with no aligned pointers or direct BSR calls. **That is not the actual function start**: register saves and initialization begin at 2,428,988, with PR saved later in a delay slot. The report correctly leaves full function-boundary admission false. Do not infer absence of external calls from the candidate anchor's negative references. Entry discovery must handle initialization/branches between saves. The source scan's last theoretical BSR endpoint is omitted by its linear loop; independent displacement enumeration still confirms complete candidate equality on these two sources, which have no such endpoint match. Preserve this scoped result and correct the reusable boundary case in a separate version before using the scan more generally.

## Historical next task, followed by v122–v125

[The subsequent entry/data/framing study](SOFTWARE-VECTOR-FRAMING.md) establishes the actual entry call, corrects reference-domain boundaries and supports the declared positive framing paths. Use the implementation plan for the current upstream processing/receiver task.

Establish the caller entry at candidate **2,428,988** from independent reference/control-flow evidence, and account for the delayed PR save. Separately derive/check comparison and big-endian reader data contracts, and then validate the caller's bounded supported-input framing paths. Keep null, overrun, mismatch, signed comparison and unresolved diagnostic calls explicit; do not assume its behavior is identical to the app parser's bounds.

Once that association is supported, follow the software's section dispatch to local relationship/control consumers. A generic framing/label association is useful executable evidence, not the missing applicability/order/width/control/FE/travel rule. Phase 1 quantities and Phase 2 exits remain incomplete. Runtime boot/MMU/load assumptions remain unknown. No firmware, GUI/hardware test, production writer change, protected CZ00/PO00 class body, semantic reserve or POI body inspection occurred.

Reproduce each stage to a fresh output path:

```sh
PYTHONPATH=work:webapp python3 work/software_pointer_uses_v119.py work/software-pointer-uses-selection-v119.json NEW_USES.json
PYTHONPATH=work:webapp python3 work/software_vector_call_v120.py work/software-vector-call-selection-v120.json NEW_CALL.json
PYTHONPATH=work:webapp python3 work/software_vector_scope_v121.py work/software-vector-scope-selection-v121.json NEW_SCOPE.json
```
