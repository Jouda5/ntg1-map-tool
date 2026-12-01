# ETA table loader and quantity arithmetic consumer

October 20, 2026. R3 of [the REA plan](REA-RESEARCH-PLAN.md) now has an implemented source contract. The software loads the serialized `ETA-KOSTEN` tables and uses a primary coefficient selected by attribute bits **10–12, 0–2, 5–7**. Its bounded arithmetic is a multiplication retaining the low 32 bits. This independently corroborates the existing empirical table index. Quantity units, the source of the multiplicand, and generation from a new road remain open.

The [new standalone model and original-instruction harness](../../work/rea_quantity_tables.py) is separate from the application cost model. It executes the actual SH words in both decoded software variants, with synthetic section/object inputs, the existing conditional runtime mapping `file + 0x0C002000`, and a declared RAM overlay for one mutable global. It does not boot firmware or model devices. [Eleven focused tests](../../work/test_rea_quantity_tables.py) pass; [the retained log](../../outputs/rea-quantity-2026-10-20/python-tests.log) and [contract report](../../outputs/rea-quantity-2026-10-20/contract-report.json) record the checks.

## Source association and serialized input

The starting ETA string/pointer leads were followed to actual instructions and calls. File offsets are decimal throughout.

| Source location | Established relationship |
|---|---|
| 2,399,480 | PC-relative load of the `ETA-KOSTEN` name pointer into R6 |
| 2,399,482 | JSR to the section lookup lead; R7 points to a caller stack word |
| 2,399,486–2,399,490 | Returned R0 copied to R13; null skips the following loader |
| 2,399,492–2,399,496 | Load verified loader pointer and JSR; delay slot passes R13 in R4 |
| **2,441,748** | Loader entry: null returns `0xFFFFFFFF`; non-null initializes the cache and returns zero |
| **2,394,862** | Actual called bytewise big-endian u32 reader; its original instructions execute in the harness |

For section base `S`, the loader reads `BE32(S+24)` and adds S. From that address it reads **512 consecutive u32 values** and stores them as an 8×8×8 table at `0x0C5810E4`. It then reads `BE32(S+32)`, adds S, and copies **eight u32 values** immediately after that table, at `0x0C5818E4`. Finally it publishes the table base through global `0x0C45B8A4`. The non-null run performs **522 reader calls, 520 cache writes, and 18,159 executed instructions per image**. Null input performs no reader call and leaves the cache/global unchanged.

These offsets are relative to the **framed section**, not its payload. Subtracting the existing 20-byte name/length header gives payload offsets +4 and +12, matching [the established serialized ETA layout](COST-SUFFIXES.md). On that known layout, offsets 40 and 2088 address 2048 and 32 bytes. The software's fixed loop bounds establish the dimensions without fitting values against map records. The lookup routine itself was not executed or assigned a new full contract here; the call/return-to-loader relationship and the loader's input semantics are separate established facts.

The loader does **not** validate the name, version, stored region lengths, or input bounds in this scope. The independent model requires both regions to fit supplied section bytes; this is a harness precondition, not claimed firmware validation. Tests cover moved and reversed regions, unaligned serialized region starts, endian-sensitive u32 values, saved registers, stack restoration, write addresses, and cache canaries. Intentionally corrupted version/size fields do not prevent the source loader from loading the data.

## Arithmetic and its actual caller

All three arithmetic entries have actual PC-relative pointer loads followed by JSRs, independently checked in the original bytes. They were not admitted solely because adjacent code resembled a function.

| Entry | Associated call | Contract |
|---:|---:|---|
| **2,441,928** | 2,165,604, pointer word 2,165,616 | R4 scalar; R5/R6/R7 indices; returns low32(scalar × selected primary value) |
| **2,441,996** | 2,213,462, pointer word 2,213,644 | R4/R5/R6 indices; returns selected primary u32 unchanged |
| **2,442,060** | 2,229,718, pointer word 2,229,768 | R4 scalar, R5 index; returns low32(scalar × selected auxiliary value) |

Each index uses its low 16 bits and accepts only 0–7. Invalid indices return zero without reading the published pointer or the tables. For primary indices `(i,j,k)`, the byte address is `table + 256*i + 32*j + 4*k`, equivalent to flat index `64*i + 8*j + k`. High bits of incoming index registers are discarded; e.g. `0x10001` selects index 1. No division, normalization, rounding, addition to a preceding total, or unit conversion occurs in these three routines.

The original-instruction primary caller scope **2,165,540–2,165,616** consumes an internal object:

```text
if object.u32(+48) != 0: return with that cache unchanged
if ((object.u32(+28) >> 9) & 3) != 1: return without computing
attribute = object.u32(+16)
scalar = object.u32(+44)
i = (attribute >> 10) & 7
j = attribute & 7
k = (attribute >> 5) & 7
object.u32(+48) = low32(scalar * primary[64*i + 8*j + k])
```

The source performs the j extraction through the native big-endian word at object+18; the result is the same low three attribute bits. The model and source agree for **all 512 index combinations in each image**, including the actual JSR arguments and stored result, plus non-computing mode/cache gates. This supplies a concrete quantity-input/attribute/table consumer relationship. **Object+44 is an internal field here; its serialized origin and whether it denotes length, time, a base-four decoded word, or another quantity have not been established.** The serialized source association proved in this note belongs to the ETA coefficients, not to that scalar.

## Verification and boundary

Seven retained REA observations use Rizin's SH, 32-bit, big-endian settings and explicit 512/1024/2048-byte blocks. An independent reader compares **all 1,010 returned row byte strings** to the hashed image and recomputes **82 raw relative branch targets**. Literal-pool rows remain data even when Rizin renders them as instructions. All declared executed code and supporting data spans are byte-identical in the paired software images. The two entire image hashes are checked before execution. The initial captures are exposed source discovery; this work does not describe them as a previously unseen holdout.

The tests additionally compare **1,024 getter cases, 5,120 primary product cases, and 1,024 complete primary caller cases** across both images, plus auxiliary products, invalid-index no-read exits, low16 truncation, null-loader exits, relocation/bounds behavior and cache gates. Mutation controls change a real source stride and a real offset-reader argument; asymmetric data expose both errors. Wraparound examples distinguish low32 multiplication from unbounded multiplication, and a transposed-index control gives a different value. These are source/model tests, not coefficient fitting or predictive map validation.

This improves Phase 1 evidence for coefficient input selection and bounded arithmetic, but does not close Phase 1 quantity generation or any Phase 2 routing exit. It supplies no geometry transform, path aggregation, physical units, legal turn/access meaning, rounding/exponent-generation policy, or complete relationship generator. The next justified source step is to find the producer of **this caller's object+44** and prove its input association; the adjacent auxiliary caller also has signed arithmetic beyond the bounded multiply, which remains unimplemented here. Existing failed precision/heading/coefficient sweeps remain stopped.

Only the previously decoded software files and synthetic section/object data were read for execution. No ISO, protected class body, semantic reserve, or POI body was opened or modified. No application reader/writer or current cost model was changed. REA's tool output is evidence, not an automatically trusted disassembly or a functional-map generator.

Reproduce from the repository root:

```sh
PYTHONPATH=work python3 -m unittest work/test_rea_quantity_tables.py -v
PYTHONPATH=work python3 work/rea_quantity_tables.py --out /tmp/rea-quantity-contract.json
```
