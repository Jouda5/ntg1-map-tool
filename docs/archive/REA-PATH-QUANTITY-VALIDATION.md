# Fixed source quantity trials and V16 counterexamples

October 21, 2026. The newly established [runtime geometry kernel](REA-GEOMETRY-ARITHMETIC.md) explains all twenty retained V19 short-control lengths. A separately declared V16 test **rejects its universal use as a stored-path length generator**: 1,059 of 4,077 topology-certified zero-exponent records disagree. The original runtime scalar operation remains established; the offline compiler's aggregation is unresolved.

## Fixed V19 trials

The [length declaration](../../outputs/rea-quantity-origin-2026-10-20/fixed-path-trial-declaration.json) selects all twenty unchanged `short_controls` from v23. It fixes one rule before scoring: decode each actual point and its own block+22 scale, apply source scaled-delta/norm per edge and sum the interior edges, excluding the two boundary links. Desired lengths do not enter the arithmetic. Current full-member hashes and retained point coordinates are rechecked.

The [result](../../outputs/rea-quantity-origin-2026-10-20/fixed-path-trial.json) matches **20/20 zero-exponent lengths**, including FR9N's 185 and NL10's 98. Both original software images execute the math on the exact inputs: 1,064 entry calls. These paths were independently forced in earlier topology work; this trial neither selects paths nor generates local relationships. They are reused discovery controls, not new validation reserves.

After the actual [turn/summary operation](REA-TURN-COST-CONSUMER.md) was established, a [separate declaration](../../outputs/rea-quantity-origin-2026-10-20/fixed-path-heading-declaration.json) froze one heading pipeline on the same twenty cases. It uses original integer orientation, `(angle+127)>>8` with circle wrap, and absolute signed16 circle differences at every join, including the boundary joins. No fitted headings, subcell offsets or target residuals supply inputs.

The [verified heading result](../../outputs/rea-quantity-origin-2026-10-20/fixed-path-heading-trial-verified.json) agrees with all **20/20 conditional angular intervals** and **20/20 conditional stored-cost intervals** under the earlier constant-primary/common-auxiliary, zero-length-exponent scope. Current own-dictionary attributes and own-release ETA coefficients are checked. Original instructions execute 1,064 geometry calls, 492 difference calls and 1,024 initializer/merge calls. The full runtime summaries agree with an independent model.

Those intervals assume floor quantization; their compatibility does **not** prove that packing policy or the offline compiler. The raw hypothesis sums primary terms on interior edges and auxiliary terms on all joins. The actual runtime summaries instead convert each term by 92594/65536 before accumulating and include the full supplied edge sequence. No inverse conversion or source association between a runtime summary and stored cost encoding is claimed. Exponents and physical units remain unresolved.

## Separate all-wide V16 validation

The [frozen declaration](../../outputs/rea-path-quantity-validation-2026-10-21/declaration.json) selects every physical wide local record in ED423 VA01, MO00 and FI2G: **6,606 records**, including duplicates and reciprocal directions. These members were previously exposed, but they are outside the twenty-case arithmetic trial. ED423 uses its own complete ATTRIBUTE dictionary; every raw node, endpoint, attribute and ordered local record agrees with production decoding. Current global/member hashes and the earlier complete original point-decoding digest are checked.

Path certification accepts only a topology-forced continuation from the selected source endpoint to the selected target endpoint, excluding both boundary edges. A branch is retained as unsupported; no desired quantity, attribute or closest matching route chooses a continuation. A separate static degree/continuity certificate checks successful paths. Source scalar sums wrap at u32, as independently checked against the actual summary merge.

| Member | Physical wide records | Certified paths | Unsupported branches | Exact zero-exponent matches | Zero-exponent failures |
|---|---:|---:|---:|---:|---:|
| ED423 VA01 | 10 | 10 | 0 | 10 | 0 |
| ED423 MO00 | 308 | 114 | 194 | 114 | 0 |
| ED423 FI2G | 6,288 | 3,972 | 2,316 | 2,894 | 1,059 |
| Total | 6,606 | 4,096 | 2,510 | 3,018 | 1,059 |

The remaining nineteen certified paths have nonzero stored exponents: six equal the decoded stored number exactly; twelve lie in the separately labeled conditional floor-resolution interval and seven fall outside it. These diagnostics establish no packing policy. They must not be added to the exact zero-exponent success count.

The [complete report](../../outputs/rea-path-quantity-validation-2026-10-21/report.json) retains every physical record, path/stop, exact word location, scalar and mismatch. The [summary](../../outputs/rea-path-quantity-validation-2026-10-21/summary.json) retains the error histogram and first failure. That failure is FI2G source **2278**, target **2790**, physical local ordinal **1**, stored length at member byte **2298**: stored **3711**, predicted **3712**, on an eleven-edge certified interior path. Zero-exponent errors range from −8 to +11; their small size does not authorize changing the arithmetic.

Both images execute scaled-delta and norm on **19,104 distinct directed edge inputs**, totaling **76,416 original math entry calls**, with no arithmetic errors. Eleven focused controls check topology independence from desired fields, reversal, branches, dead ends, excluded boundaries, empty paths, certificate corruption, u32 wrapping and the distinction between exact values and conditional intervals. Together with the new turn and ZE predicate controls, **33 tests pass** in the [integrated log](../../outputs/rea-path-quantity-validation-2026-10-21/integrated-controls.log).

## Decision and reproduction

Keep this fixed universal generation hypothesis stopped. The evidence now distinguishes a proven runtime per-edge quantity operation from an incompletely explained compiler aggregation. Next seek an actual producer/serializer association or a new independently established compiler input. Do not tune another rounding, precision or heading family against these failures. Phase 1 remains incomplete; no writer or geographic admission changes.

```sh
PYTHONPATH=work python3 -m unittest work/rea_path_quantity_validation_tests.py -v
PYTHONPATH=work python3 work/rea_path_quantity_validation_audit.py --declaration outputs/rea-path-quantity-validation-2026-10-21/declaration.json --out /tmp/rea-v16-path-replay.json
PYTHONPATH=work python3 work/rea_fixed_path_heading_trial.py --out /tmp/rea-short-heading-replay.json
```

Use a new output path. The scripts refuse overwriting retained results. These studies preserve the source ISOs, protected reserves, POI scope and production writer.
