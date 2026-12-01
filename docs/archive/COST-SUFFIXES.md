# Cost tables and higher-level quantities — analysis 0.8

**Source-consumer confirmation, October 6, v163:** [An actual detailed local-record numeric helper](SOFTWARE-LOCAL-RECORD-CONSUMER.md#numeric-helper-exact-stored-word-expansion) implements `(word & 0x0FFF) << (2 * ((word >> 12) & 7))`, independently checked over all 65,536 loaded words. This confirms the existing base-four storage decoder for that associated consumer. It does not establish higher-level quantity units, aggregation, geometry inputs, rounding or forward exponent generation; the historical higher-level comparisons below retain their original scope.

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

**Analysis 0.18 update:** the detailed local-reference second quantity now has an independently tested approximate formula using attribute bits 10–12 to select the primary-table group, plus an auxiliary-table angular term. See [LOCAL-COST-FORMULA.md](LOCAL-COST-FORMULA.md). That result applies to detailed local summaries; the same complete formula has not yet been validated for the higher-level suffixes discussed below.

## Confirmed storage: ETA-KOSTEN

The version-1 section contains a 2,100-byte payload. Its header uses big-endian values:

| Payload offset | Field | Observed value |
|---|---|---:|
| 0 | u16 version | 1 |
| 2 | Reserved u16, preserved | 0 |
| 4 | Primary region's section-relative byte offset | 40 |
| 8 | Primary region byte length | 2,048 |
| 12 | Auxiliary region's section-relative byte offset | 2,088 |
| 16 | Auxiliary region byte length | 32 |

The section-relative offsets include the 20-byte section header. Thus the primary region starts at payload byte 20 and contains 512 u32 values. The auxiliary region starts at payload byte 2,068 and contains eight u32 values. Both regions end exactly at the payload boundary. The identity and dimensions of the indices and the values' units remain unresolved.

`CostTables.parse` validates this layout. `CostTables.encode` reconstructs it and preserves the reserved word. The real section passes byte-for-byte reconstruction. Synthetic tests cover changing the last primary entry without affecting the auxiliary region, unsigned32 limits, malformed offsets, truncation and incorrect dimensions. Results are exported in `cost-tables-v08.json`.

## Evidence for cost-table indexing

A five-member sample contains 3,419 matched mode-0 higher-level links. Among 1,161 pairs with a positive first value below 4,096 and a second value below 4,096, **918** satisfy:

```
second raw value = first raw value * some primary-table value
```

A more specific indexing hypothesis explains **884** of those 1,161 records:

```
row = expandedAttributeWord & 7
column = (expandedAttributeWord >> 5) & 7
index = 64 * profile + 8 * row + column
```

Profiles 1–4 give the same 884 matches because those four 64-value spans are byte-identical. Profiles 6 and 7 are also identical. This does not identify the selected profile or establish row/column meanings. The remaining cases may involve aggregation, additional costs, different profiles or an incorrect hypothesis. Do not infer road class, speed, legal access or elapsed time from these fields yet.

## Supported numeric packing candidate

All 6,838 sampled suffix values initially fit a normalized base-four representation:

```
mantissa = code & 0x0FFF
exponent = code >> 12
candidateValue = mantissa * 4**exponent
```

The outer payload continuation bit is removed before interpreting the 15-bit code. The three-bit exponent ranges from 0 to 7; the 12-bit mantissa ranges from 0 to 4,095. This candidate spans 0 through 67,092,480, with increasingly coarse spacing. For example, `0x1666` gives 1,638 × 4 = 6,552. In the Vatican sample, the pair `(39, 0x1666)` then satisfies 6,552 = 39 × 168, matching the proposed table lookup.

This is stronger evidence than treating all words as raw integers, but it does not establish physical units, path aggregation, geographic projection, rounding or a complete cost formula. With profile 1, the simple product agrees exactly for only 1,040 of the 3,419 pairs after this candidate expansion. Long-link endpoint comparisons also require a confirmed geographic transform: a native-coordinate chord is not a verified physical distance.

September 11 update: [FORMAT-NOTES.md](FORMAT-NOTES.md) now supplies an empirical ED722 geographic transform validated against OSM in six regions. This enables independent geographic endpoint-distance checks in follow-up analysis. It does not establish route length along missing curves, suffix units, cost semantics or path aggregation. Web Mercator rendering distances must not be treated as ground metres without the appropriate geographic distance calculation.

## Important counterexamples: preserve the exponent

The whole higher-level mode-0 scan examines 2,763,857 links, containing 5,527,714 suffix values. It found 201 exceptions to the initial normalization rule, all with mantissa 1,023:

| Raw code | Physical occurrences, including duplicate blocks |
|---|---:|
| `0x23FF` | 53 |
| `0x33FF` | 103 |
| `0x43FF` | 43 |
| `0x53FF` | 2 |

Under the candidate formula, `0x23FF` represents 16,368. A canonical representation of that same integer would be `0x1FFC`. Replacing the source code with that canonical code would change bytes unnecessarily. The old normalization audit and exact locations are preserved in `quantity-normalization-counterexamples-v08.json`.

`Base4Quantity.encodePreservingExponent` keeps the stored exponent and rejects values that cannot be represented exactly at that exponent. `encodeExact` produces a canonical exact representation and rejects values requiring rounding, such as 4,097. Neither function chooses a rounding policy for newly computed navigation quantities. Retaining these aliases is necessary for unchanged-data reconstruction; their cause and runtime treatment remain unverified.

The test suite covers exponent transitions, the maximum representable value, observed aliases, overflow and every 15-bit code's exponent-preserving reconstruction. The broad audit is `quantity-validation-v08.json`. This mathematical reconstruction validates the proposed fields and preservation behavior, not the physical meaning of their decoded numbers.

The revised audit completed with **5,527,714 exact field round trips, all 201 alternate encodings preserved, and zero errors**. Cost-table reconstruction and the synthetic suite also pass.

## Reproduce and continue

- `sh explorer/test-suffixes.sh`: cost-section reconstruction, five-member suffix sample and comparison report.
- `sh explorer/test-quantities.sh`: all readable mode-0 suffixes in `_2.xac` and `.b` members; duplicate physical copies included.
- `sh explorer/test.sh`: malformed-input and encoding tests.

The comparison report is `suffix-analysis-v08.json`; its source records and native endpoints are in `suffix-sample-v08.json`. They retain the input paths and recovery-map hash. No inferred distance or travel-time values have been promoted into the map view.

The next useful test is an independently established path contraction: match a higher-level link to its lower-level path and compare both stored quantities against sums of the lower-level records. That can test aggregation and rounding without guessing from endpoint distance alone. The original ISO and ddrescue map were only read.
