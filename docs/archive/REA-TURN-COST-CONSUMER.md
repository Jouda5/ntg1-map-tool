# Runtime summary accumulation and turn arithmetic

October 21, 2026. The auxiliary ETA lead now yields a complete source-backed operation: **initialize a 44-byte runtime summary, concatenate two summaries, and add their boundary heading penalty**. An independent integer model agrees with original SH execution through the real primary/auxiliary coefficient helpers and the initializer's real memset/fill callees. This supplies runtime aggregation; it does not establish a serializer, coarse-quantity compiler, exponent choice, physical time/distance units or legal turn rules.

The [implementation](../../work/rea_turn_cost_contract.py), [tests](../../work/rea_turn_cost_tests.py), [report](../../outputs/rea-turn-cost-2026-10-21/report.json), and [execution audit](../../outputs/rea-turn-cost-2026-10-21/test-execution-audit.json) are new isolated research artifacts. They do not modify the current map models or production writer. Inputs are synthetic quantity objects and synthetic framed ETA sections; the original section loader populates the coefficient cache before the original initializer/merge code runs. Both decoded software images are hash-checked and all declared code/data spans agree.

## Actual entries and input association

Offsets are decimal decoded-file offsets; runtime addresses remain conditional on `file + 0x0C002000`.

| Entry | Established operation and actual call association |
|---:|---|
| **2,228,144** | Summary initializer; actual JSR at 2,226,810 through pointer word 2,226,852 |
| **2,228,624** | Summary merge; actual JSR at 2,226,822 through pointer word 2,226,856 |
| **2,229,588** | Primary cost lookup/cache selection followed by fixed signed scaling; called by the initializer at 2,228,168 |
| **2,229,664** | Boundary heading/category penalty; called by merge at 2,228,684 or 2,228,718 |
| **2,474,308** | Signed16 heading difference and single circle adjustment; called at 2,229,704 |
| **2,442,060** | Real auxiliary coefficient multiply; called at 2,229,718 |
| 651,444 → 666,020 | Original memset wrapper and fill implementation used to clear all 44 summary bytes |

The outer observed caller initializes its stack summary and merges it into a runtime destination at `[R8]+16`. No serializer or packing call is established by that caller. The standalone harness begins at the associated initializer/merge entries; it does not model or assign semantics to the enclosing runtime object.

The initializer's input is the same quantity-object layout established in [the serialized vector-to-ETA chain](REA-QUANTITY-ORIGIN.md). That independent chain associates object+44 with detailed geometry or a precomputed coarse scalar, +48 with the cached/precomputed primary cost, +52 with normalized source orientation, +16 with expanded attribute bits, and mode bits 9–10 at +28 with the vector header. This note composes those established runtime fields; it does not reread maps or claim to derive the stored coarse numbers.

## Initializer and category selection

| Summary offset | Initial source value |
|---:|---|
| +0, u32 | Quantity-object+44 scalar |
| +4, u32 | Signed fixed-point conversion of the cached/computed primary cost |
| +8, u32 | Zero; subsequently accumulates boundary penalties |
| +12 / +14, signed16 | Both copied from quantity-object+52 orientation |
| +16, signed8 | `attribute & 7`, minus eight when the encoded mode is not one |
| +17 | Zero padding from the initializer; merge preserves destination padding |
| +18…+42 | Thirteen u16 counters, initialized from raw predicates and then added by merge |

The primary cost helper uses nonzero object+48 unchanged; otherwise it runs the real primary lookup/product using object+44 and the established three attribute index fields. It does not write the computed product back to that object. In both cases it returns:

```text
converted = unsigned32((signed32(primaryProduct) * 92594) >> 16)
```

The shift denotes extraction of bits 16–47 of the actual signed64 multiplication. Negative fractions round downward. This conversion occurs **before** summary accumulation; summing converted per-record terms is not generally equivalent to converting their unrounded sum once. No physical conversion factor is inferred from the numeric constant.

Encoded mode one is the detailed case in the existing origin contract. Other modes store category−8 and mark counter +24. This establishes the source of the turn helper's negative-category case: it recovers the same auxiliary index by adding eight, then quarters the product. Category is an attribute index, without a newly assigned road-class or access meaning.

The complete counter predicates are retained in the independent model and checked with one-bit inputs and all selector branches. +18 starts at one. +20 tests attribute bits 10–12 for zero; +22 tests object+20 bit 10; +24 tests mode≠1. +30/+32/+34/+36 test object+20 bits 9/28/27/16; +38/+42 test attribute bits 18/26. +40 is set when attribute low3≥6 or bits 3–4 are both one. +26/+28 use the two source selector fields in object+24 and its byte +54; +26 additionally honors object+20 bit 8. These are raw field predicates, not assigned feature, permission or restriction categories.

## Boundary penalty

The penalty entry sign-extends the low16 of all three inputs: category, first heading and second heading. Either negative heading returns zero without invoking the difference or coefficient helper. For source headings 0…359, the original difference helper computes the signed change in the interval **−179…180**, with an absolute magnitude at most 180:

```text
d = signed16(second - first)
if d > 180: d = signed16(d - 360)
else if d < -179: d = signed16(d + 360)
magnitude = abs(d)
```

The adjustment happens once. Inputs above the source circle domain are not silently normalized modulo 360: e.g. `(first=0, second=32767)` gives 32407 after adjustment. The model preserves this raw behavior.

For a nonnegative category, the real auxiliary helper selects index 0…7 and returns the low32 product of magnitude and that serialized ETA coefficient. A negative category adds eight to recover the index and marks quarter scaling. The exact remaining sequence is:

```text
product = low32(magnitude * auxiliary[index])  # invalid index gives zero
if originalCategory < 0:
    product = signed32(product) / 4, truncated toward zero
penalty = unsigned32((signed32(product) * 92594) >> 16)
```

The signed quarter operation adds three before arithmetic right shifts when the product is negative. It therefore differs from an unconditional arithmetic shift or scaling first and quartering afterward. High-bit products are reinterpreted as signed after the low32 multiplication. Tests preserve this overflow behavior; no saturation or floating-point replacement is introduced.

## Complete merge contract

The source takes a nonzero/zero prepend flag, destination summary and incoming summary. The admitted buffers are distinct, non-overlapping 44-byte runtime objects; the source does not validate this precondition.

- It adds incoming u32 fields +0, +4 and +8 into their destination fields, wrapping at 32 bits.
- **Append (flag zero):** the boundary uses destination last category/heading and incoming first heading. It replaces destination last heading/category with incoming last heading/category.
- **Prepend (flag nonzero):** the boundary uses incoming last category/heading and destination first heading. It replaces destination first heading with incoming first heading.
- It adds the computed penalty to destination+8, again wrapping at 32 bits, and adds every u16 counter at +18…+42, wrapping at 16 bits. The incoming summary is unchanged.

Thus +0 sums scalars, +4 sums converted primary terms, and +8 sums prior boundary terms plus the new join penalty. Tests compare both concatenation directions, exact call arguments, counter overflow and three-piece grouping. Ordered grouping agrees; reversing pieces can change the selected category/penalty. This is an actual runtime accumulator, without an established conversion from its fields into stored local/coarse quantity words.

## Verification and remaining boundary

[Twelve tests pass](../../outputs/rea-turn-cost-2026-10-21/python-tests.log), executing **23,750 bounded entry calls** across both images: 24 serialized ETA loads, 2,735 initializations, 423 merges, 4,562 direct difference calls and 16,006 direct penalty calls. The tests cover all 512 primary indices in detailed/coarse modes, every circle difference with all categories −10…10, mode/category conversion, negative-heading exits, signed/high-bit products, selector/stat branches, optional cached primary values, word/dword wrapping, stack/register preservation, input immutability and four source mutation controls. These counts include repeated cases and mutations; they are not exhaustive32-bit proofs or predictive map validation.

Nine new REA captures have **1,064 independently checked row byte strings and 92 checked structured relative branch destinations**. Seven reused ETA captures add 1,010 rows and 82 branch checks. All **648 dynamically executed original instruction offsets** have retained byte-checked REA rows; none is missing. Two erroneous textual branch labels occur in captured literal-pool rows, which remain data; the structured branch fields agree with raw arithmetic. The declaration, complete observations, test audit and manifest retain those scopes.

The first suite encountered a Python-version fixture error because `Random.randbytes` is unavailable. The deterministic fixture now uses `getrandbits(8)`; no arithmetic model change was needed. The [failure note](../../outputs/rea-turn-cost-2026-10-21/initial-fixture-failure.txt) and subsequent complete passing log are retained separately.

No ISO, map, semantic reserve or POI body was opened. Physical time/distance units, legal turn/access selection, graph-path applicability, the coarse offline aggregation/compiler and base-four packing remain open. In particular, **92594 scaling must not be inverted or identified with stored cost encoding without a source association**. The [complete runtime route-entry caller follow-up](REA-QUANTITY-PRODUCER-BOUNDARY.md) now executes actual entry insertion and summary merging, including the aliased count increment. That caller still supplies no stored-map serializer; the bridge from accumulated summaries to coarse stored quantity words remains unresolved.

Reproduce:

```sh
PYTHONPATH=work python3 -m unittest work/rea_turn_cost_tests.py -v
PYTHONPATH=work python3 work/rea_turn_cost_contract.py --out /tmp/rea-turn-cost.json
```
