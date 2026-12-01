# Source-backed geometry arithmetic

October 21, 2026. The geometry dependency of the [ETA quantity consumer](REA-QUANTITY-CONSUMER.md) now has an independent integer model and a harness that executes the original SH instructions through **every invoked math callee**. This covers scaled deltas, integer norms, quadrant dispatch and interpolated orientation. Root's serialized-vector/cache investigation supplies their input association; this note establishes the arithmetic. Physical length units and coordinate projection are not assigned here.

The [implementation](../../work/rea_geometry_math_contract.py), [tests](../../work/rea_geometry_math_tests.py), [report](../../outputs/rea-geometry-arithmetic-2026-10-21/report.json), and [execution audit](../../outputs/rea-geometry-arithmetic-2026-10-21/test-execution-audit.json) are separate from production map models. No callee is replaced by a Python hook. Runtime mapping remains conditional on `address = file offset + 0x0C002000`; this is bounded execution of software words, not firmware boot or hardware verification.

## Actual call chain

All offsets below are decimal file offsets. Actual PC-relative literals and subsequent calls establish these entries:

| Entry | Arithmetic and invoked source callees |
|---:|---|
| **1,996,420** | Scaled signed delta; multiplication/carry arithmetic inline |
| **2,016,072** | Norm; small signed32 sqrt wrapper **2,096,696**, or signed64 sqrt **2,096,980** |
| **2,016,948** | Norm plus orientation; sign-class jump table and first-quadrant helper **2,016,856** |
| 2,016,856 | Calls the norm helper when its norm output pointer is non-null, then calls ratio/table helper **2,016,726** |
| 2,016,726 | Fixed ratio through unsigned32 division **616,674** or unsigned64 division **2,097,464**; interpolates a 257-entry table |
| 2,096,696 | Rejects nonpositive signed32 input; calls unsigned square-root core **2,096,588** otherwise |
| 2,097,464 | Complete original unsigned64 divide, including compiler shift-left **615,392**, shift-right **615,900**, and unsigned32 divide **616,674** |

The associated geometry wrapper at **1,996,656** calls the scaled-delta helper at 1,996,702. It supplies point u32 X values and zero-extended u16 scale words from point+10. It forms the signed32 difference of the points' u32 values at +4, then calls norm or norm-plus-orientation according to the supplied output pointers. The broader serialized source/cache association belongs to the separate origin investigation; no new map records were used here.

## Exact integer behavior

For scaled delta, let `d = signed32(x1-x2)`, `a = abs(d)`, and `k = unsigned32(scale1+scale2)`. Zero d returns zero. Otherwise the source computes:

```text
numerator = a*k + floor(k/2)
if a <= 32767: numerator = unsigned32(numerator)
magnitude = unsigned32(numerator >> 16)
if magnitude == 0: magnitude = 1
return unsigned32(-magnitude if d < 0 else magnitude)
```

The large branch retains the full unsigned64 product plus carry before extracting bits 16–47. With the actual callers' u16 scales, `k <= 131070`; the narrow branch's numerator fits u32. Tests also preserve raw-register sum/product wrapping beyond that caller domain. This rule is more specific than rounding a floating-point distance: it adds half the **scale sum**, then shifts, and forces every nonzero delta to a nonzero result. Coordinate subtraction wraps at 32 bits before the sign test.

The norm helper first takes the signed32 absolute magnitudes a and b. Its small equal-coordinate shortcut is:

```text
if a == b and a <= 32767:
    return (a*92682 + 32767) >> 16
```

Otherwise it computes the sum of squares and rounds its square root to the nearest integer. The independent model uses integer `isqrt`: for floor root r, increment when `N-r*r > r`. Integer N cannot produce an exact half-integer square root. The unsigned core implements this remainder comparison; it does not simply truncate. The large sqrt wrapper treats the pair as signed64 and returns zero for `N >= 2**63`. Consequently the two signed32-minimum inputs produce zero; the harness preserves that boundary rather than inventing saturation.

The fixed sqrt2 shortcut can differ from the nearest exact Euclidean result: **(1189,1189) produces 1682**, while nearest integer sqrt(2×1189²) is **1681**. This is observed original-instruction behavior and is retained in the model. Replacing the entire norm with a floating-point library expression would lose this source behavior.

Orientation classifies the signs/zeros of x and y, producing table indices 0,1,2,4,5,6,8,9,10. The source table at **2,017,000** contains signed-byte displacements relative to that address; `BRAF` at 2,016,996 performs the dispatch. Its entries are data, not instructions. Axis results are 0 on +X, 23040 on +Y, 46080 on −X and 69120 on −Y; (0,0) yields zero norm and zero orientation. These establish the source's **92160-tick circle** and direction relative to its X/Y inputs. Geographic bearing or map projection is not established by those constants.

For the non-axis case, the first-quadrant helper uses the smaller/larger positive magnitudes:

```text
ratio = floor((smaller << 16) / larger)
index, fraction = divmod(ratio, 256)
angle = table[index]                         # fraction == 0
angle = (table[index]*(256-fraction)
         + table[index+1]*fraction + 127) >> 8  # otherwise
```

The 257 source u16 table values run monotonically from 0 to 11520. Equal positive magnitudes directly return 11520. Swapping magnitudes reflects the result about 23040; the outer dispatcher applies the remaining quadrant offsets/reflections. The `+127` interpolation rounds half ties downward. The table is a literal input to the independent model; no coefficient or heading fit against map data occurred.

The norm and orientation output pointers are independently optional. The routine always returns the orientation in R0; null output pointers suppress the corresponding stores. The supported orientation contract excludes **signed32 minimum** in either input because source negation cannot represent its positive magnitude; the harness does not repair that overflow or claim this excluded case is safe firmware behavior. The norm-only and scaled-delta contracts separately include their full raw signed32 edge cases.

## Verification and REA limitation

The [twelve passing tests](../../outputs/rea-geometry-arithmetic-2026-10-21/python-tests.log) perform **6,840 bounded executions**, including four deliberate source/table mutations, over both software images. This includes 1,245 scaled-delta executions, 1,157 norm executions, 2,058 norm/orientation executions, 1,326 direct square-root executions, 380 direct divide executions, 660 compiler-shift executions and 14 direct ratio/table executions. The deterministic cases cover narrow/wide transitions, rounding thresholds, fixed-sqrt2 differences, register overflow, all quadrants and axes, interpolation boundaries, unsigned high-bit division, all shift counts 0–32, optional stores, saved registers and stack restoration. The dynamic union executes 1,238 instruction offsets and all ten invoked math entries. These counts include repeated checks and are not exhaustive32/64-bit input proofs.

Twelve retained REA captures contain **4,716 row byte strings**. Every row is independently checked against the hashed source; **439 structured `pdj.jump` branch targets** agree with independent raw branch arithmetic. All declared executable and supporting data spans agree in the paired images. The source image bytes remain unchanged.

Rizin's textual `opcode`/`disasm` branch destinations do have errors: the retained audit records **82 textual disagreements**, including eight occurrences at five distinct declared executable offsets. For example, word `A1A5` at 2,097,758 displays a branch to **2,097,580**, while the raw 12-bit displacement, structured `jump`, ESIL and executing harness all give **2,098,604**. The model/harness never follows that erroneous display text. Repeated captures and decoded data rows are included in the textual-disagreement total; they are not promoted into admitted code or separate semantic findings.

The [declaration](../../outputs/rea-geometry-arithmetic-2026-10-21/declaration.json) records this software-only question and discovery exposure. Source code/literal bytes, tool observations, report, tests and documentation are bound in the output manifest. Root owns the shared interpreter and added independently tested carry, multiply, divide, rotate and computed-branch instructions required by these original routines.

This establishes a source arithmetic operation suitable for composition with the actual quantity-input producer. It does not choose base-four exponents for new map quantities, provide physical units, infer legal travel/turn rules or prove changed-disc/head-unit operation. No ISO, semantic reserve or POI body was opened. Stopped empirical precision/heading/coefficient families remain stopped, and production readers/writers and current cost models are unchanged.

Reproduce:

```sh
PYTHONPATH=work python3 -m unittest work/rea_geometry_math_tests.py -v
PYTHONPATH=work python3 work/rea_geometry_math_contract.py --out /tmp/rea-geometry-math.json
```
