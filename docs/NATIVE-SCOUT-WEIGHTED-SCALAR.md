# Original scout weighted-scalar arithmetic — November 15, 2026

Complete original helper 3697176 now passes 18,432 predeclared arithmetic
controls per original software build. This resolves one contribution used by
node updater 3698072, while complete node construction and route costs remain
open. Physical units and application settings provenance are not established.

## Source-derived arithmetic

The helper receives scalar in r4 and an attribute word in r5. Define category
as attribute bits 0..2 and mode as bits 5..7. It chooses the immutable coefficient
75 when all of these conditions hold: signed 16-bit setting exceeds three,
category is zero, attribute mask `0x1c00` is clear, mode is at most one, and
signed 32-bit scale is at most 156. Otherwise it chooses one of two supplied
coefficients according to category being greater than a signed 16-bit threshold.

It keeps the low 32 bits of scalar times coefficient. If signed scalar exceeds
50,000 and mode exceeds four, it first shifts that product arithmetically right
by four, then multiplies by 19, again keeping the low 32 bits. If either supplied
override word is nonzero, it finally shifts the result arithmetically right by
five. Operation order, signed comparisons, overflow and arithmetic shifts matter.

This is a source-backed arithmetic rule. It does not assign meanings to the
settings or admit arbitrary attribute words into generated maps.

## Prospective controls and original execution

The fixed matrix uses six configuration profiles, 128 category/mode/masked-bit
combinations, eight scalar values and three override states. It covers setting
three/four, scale 156/157, signed setting/scale/threshold cases, scalar
49,999/50,000/50,001, zero, one, 65,535 and signed/overflow machine boundaries.
Negative/overflow inputs are arithmetic probes, not claimed legal map quantities.
Configuration coefficients are explicit inputs; the value 75 remains in ROM.

Both builds execute all 83 helper instructions across the matrix, 797,424
instructions per build, without hooks. Every result, register, operand-read
record, branch and write agrees between builds. Complete original returns,
callee registers, SP and PR pass. Every mapped byte is predicted; the sole
write is the original four-byte callee stack word containing the input attribute.
This is a CPU/RAM arithmetic kernel, not application boot or head-unit execution.

Two focused REA captures fill 44 missing instructions, 14 literal bytes and the
immutable coefficient word. The paired source audit checks 83 instruction
locations, 12 relative branches and ten literal references using 499 retained
captures including those two new captures. The earlier static audit remains
preserved. This new evidence follows a concrete producer; it does not reopen
the 1,059 stopped vendor runtime-sum fits.

## Retained full-scout integration

The rule matches all 33 helper calls in each retained complete coarse scout.
The original reads setting zero, threshold four, selected coefficient zero and
both override words zero. From observed scalar/attribute call inputs, the
independently generated contribution is zero in every case; exact original
caller reads and writes confirm the working-word delta. Both paired records
agree. These are reused observations of outer call/configuration inputs, not
independent settings construction or complete node generation.

Constructor 3704480 invokes updater 3698072, whose working copy spans node
+40..+59. The helper contributes to its last word. Primary quantity helper
3696114, coordinate/distance helper 1996576, seed/append modes, heading and
scalar accumulation, separate node +60/+64 producers and candidate short
transfers still need full prospective composition. Observed 12021/866 and
frozen 819/853 remain unresolved. The
[implementation goal](IMPLEMENTATION-GOAL-2026-11-15-V2.md) retains every
remaining phase exit and the actual licensed provider/derived-image deliverable.

Evidence includes the [declaration](../outputs/native-scout-primary-cost-generation-2026-11-15/scalar-native-declaration-v1.json),
[original execution verification](../outputs/native-scout-primary-cost-generation-2026-11-15/scalar-native-verification-0-v1.json),
[paired/full-scout verification](../outputs/native-scout-primary-cost-generation-2026-11-15/scalar-paired-and-full-scout-verification-v1.json)
and the [combined manifest](../outputs/native-scout-path-key-generation-2026-11-15/native-generation-v1/manifest.json).
