# Integer geometry and rounding order — analysis 0.25

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

September 15, 2026. Continues Phase 1C of the [implementation plan](IMPLEMENTATION-PLAN.md) and the [integer arithmetic targets from 0.24](INTEGER-COST-AND-PRECISION.md).

Follow-up: [analysis 0.26](VECTOR-METRICS.md) identifies the stored block-scale word and generates all 59,886 values exactly. It does not replace this cost candidate: exhaustive constant-scale constraints retain concrete length/heading failures, including two small source-checked SP3A paths. Use the updated implementation plan for the next experiment.

**The new result is a much stronger, still incomplete geometry candidate.** A fixed pipeline generates the exact integer length and compatible angular contribution on **89,660 of 126,050 eligible records in 47 previously unused members**. Both stored quantity words regenerate on those records. All 36,390 mismatches remain explicit; this is not a complete cost encoder or a production Explorer change.

The same arithmetic also admits joint length/angular witnesses for all ten retained short physical paths inside strict half-unit coordinate cells. This keeps calculation before coordinate storage rounding viable. The witnesses are constructed from the targets, not recovered original coordinates.

## Candidate arithmetic

The empirical display transform uses X units of `1/72000` degree and Y units of `9e-6` degree. Their ratio is exactly `125/81`. Normalising X to the native Y unit gives the following candidate for each oriented link, including both boundary links:

```
latitude = (y_start + y_end) / 2 * 9e-6 degrees
sx = (125/81) * cos(latitude)
vx = sign(dx) * floor(abs(dx) * sx + 0.5)
vy = dy
edgeLength = nearestInteger(sqrt(vx*vx + vy*vy))
heading = nearestInteger(atan2(vy, vx) in degrees modulo 360) modulo 360

L = sum(edgeLength for interior links only)
A = sum(min(abs(h_next-h_prev), 360-abs(h_next-h_prev)))
```

All decoded coordinates are integers, so `vy` is already integral. Zero integer vectors have no heading and must remain unsupported. None occurs in the eligible fresh sample.

Length rounding is implemented with integer square-root comparisons: for `n = vx² + vy²` and `r = floor(sqrt(n))`, choose `r+1` exactly when `4*n >= (2*r+1)²`. Heading rounding happens **before** taking heading differences. Rounding each relative turn is a different control.

This normalisation does not introduce an independently measured Earth-radius constant. It expresses distance in the native Y unit, which earlier analysis found to be approximately metre-scaled. It does not establish the vendor's CRS, physical distance unit, trigonometric implementation or original coordinate precision.

The arithmetic contract remains the restricted 0.24 subset: nonempty forced path, no side links after excluding interior and boundary links, constant interior primary coefficient `w`, common auxiliary coefficient `a`, and third-word exponent zero. Given the candidate's `L` and `A`, use `w*L + a*A` and the existing source exponent for floor packing. No new-value exponent rule is inferred.

## Discovery separated the arithmetic stages

The first screen tested 3,888 labelled pipelines, including equivalent rounding variants:

- Six vector conversions: the previous varying-latitude ground metric, a common path plane, truncated/nearest metric vectors, and floor/nearest absolute plane coordinates with fixed origin zero.
- Three norms: Euclidean and two fixed max/min linear controls.
- Per-edge versus final length rounding, with floor/nearest/ceiling.
- Exact, uniform-grid or fixed octant-linear headings, followed by per-turn or final angular rounding.

Every candidate was judged against **both integer inputs**, rather than the former 5% cost tolerance. Ambiguous angular residual intervals remained intervals. All models and the discovery leader's failure identities are retained in `outputs/integer-geometry-v25.json`.

The first leader used nearest metric vectors, nearest Euclidean edge lengths and nearest integer absolute headings: **34,530 / 48,656** joint matches, and **14 / 20** short directional controls. No tested first-screen pipeline produced FR9N's integer pair.

A second, explicitly adaptive discovery screen tested 192 fixed scale controls: three stated normalisations, binary quantisation of scale or cosine, and fixed latitude quantisation. This was motivated by vector rounding thresholds, not new source fields. The strongest discovery result used the unquantised native-unit ratio above, improving to **37,532 / 48,656** joint matches and **18 / 20** short controls. Simple coarse scale tables did not provide a universal explanation.

These are reused discovery/regression data. Selecting the best of these controls is not independent validation; the selected rule was then frozen before the fresh audit.

## Independent source audit

Fresh membership is sorted verified detailed-member index modulo 61 equal to 23, excluding all preceding integer/local cohorts. The frozen selection contains 47 fresh members and three separate regressions: FR9N, NL10 and IT4U. The audit verifies all nine vendor MD5 files, complete decoded graphs, coefficient-table reconstruction and actual absence of side incidences.

| Cohort | Eligible directional records | Exact integer length | Compatible integer angular value | Both integers and packed cost exact |
|---|---:|---:|---:|---:|
| Reused discovery | 48,656 | 40,958 | 42,436 | **37,532** |
| Fresh only | 126,050 | 100,416 | 106,460 | **89,660** |
| Fresh + regressions | 135,948 | 108,936 | 115,252 | **97,560** |

Fresh scope starts with 206,662 longer records. Greedy tracing stops at 57,849 branches, leaving 148,813 forced paths. Sequential exclusions remove 1,073 nonzero length exponents, 2,432 paths with side links, and 19,258 mixed-coefficient paths. The remaining 126,050 are all evaluated. Reciprocal directions are not independent physical paths.

The conditional integer relationship itself still holds on **all 126,050 fresh records**, with 122,496 unique angular residuals and 3,554 ambiguous intervals. That does not imply the geometry candidate generated them correctly.

Fresh joint failures total **36,390**: 16,800 have the angular input compatible but the wrong length; 10,756 have the correct length but the wrong angular input; 8,834 miss both. Of the 25,634 length mismatches, 20,492 differ by only one integer unit. Angular errors of two units are common, consistent with—but not proof of—small changes to individually rounded headings.

The Swift audit exports every eligible record with coordinates, descriptor identities, targets and predictions. `joint_match=false` retains mismatches; `integer_lattice_failures` is a separate field. The Python verifier independently recomputes integer norms, north-referenced bearings, circular differences, residual intervals and packing for **all 135,948** records. All predictions and counts agree. It writes all 38,388 fresh/regression mismatch identities and predictions to `outputs/integer-geometry-failures-v25.json`.

## The short paths now isolate FR9N

On the unchanged stored vertices, the selected candidate exactly matches nine of ten physical short controls, including NL10 534978 ↔ 535292:

| Path | Stored/inferred target `(L,A)` | Generated from stored vertices |
|---|---:|---:|
| NL10 534978 ↔ 535292 | **(98,26)** | **(98,26)** |
| FR9N 356244 ↔ 360920 | **(185,186)** | **(171,152)** |

FR9N's unchanged candidate cost before packing is `100*171 + 181*152 = 44,612`, versus the compatible target `52,166`. Both reciprocal records remain failures. Matching NL10 does not resolve FR9N by changing parameters for that path.

## Joint precision evidence

The new finite-grid search retains the last two vertex choices, accumulated integer length, and a bitset of reachable angular totals. This respects shared vertices and solves the length/angular constraints simultaneously. It never picks an angular contribution independently of the geometry.

First, separate experiments used the previous ground metric with rounded edge lengths and relative turns. Continuous necessary length bounds partition each native vertex cell into subcells; adjacent edges share a subcell label but may use different positions inside it. Monotone rounded distance bounds and dynamic programming enclose the total. An outward numerical margin is included; this is not formal interval arithmetic. At 8×8 subdivision, FR9N's per-edge floor upper bound is 184, below stored 185. NL10's per-edge ceiling lower bound is 102, above stored 98. Nearest rounding remains compatible with the continuous bounds. Failure to find a finite-grid witness does not strengthen that into continuous impossibility.

The decisive follow-up uses **the same native integer candidate** for all ten paths. Each coordinate may move by `-0.49`, `0`, or `+0.49` native units. Fractional candidate displacements are rounded symmetrically in both axes; on unchanged integer vertices this is the selected candidate exactly. Length and absolute-heading rounding follow the fixed pipeline above.

All **10 / 10 physical paths** admit a joint witness. Each witness:

- Produces the exact stored integer length and an angular value in the source-compatible interval.
- Includes both boundary headings and excludes both boundary lengths.
- Uses one position per vertex across adjacent links.
- Rounds every coordinate back to the original stored integer, with room to spare before a half-unit tie.

For FR9N, one retained witness yields exactly `(185,186)` and hence packed cost word 11452. Independent Python verification checks every witness and re-reads **143 distinct source node records and backlinks**, including boundary nodes, from the ISO.

**This is a compatibility result, not recovered geometry.** The search conditions coordinates on known target quantities; using those coordinates as a decoder would be circular. It shows that prior bounds rejecting a final rounding of the unrounded length sum do not reject this different vector-first rounding process. It does not establish that the vendor computed summaries before storing coordinates, nor that all remaining fresh failures have such witnesses.

## Code and reproducibility

Analysis sources are `NativeIntegerGeometry.swift`, `IntegerGeometryAudit.swift`, `integer_geometry_kernels.py`, `fixed_scale_probe.py`, `rounded_length_bounds.py`, `joint_integer_geometry.py` and `verify_integer_geometry.py`. They are not included in the production app build.

```
python3 work/integer_geometry_probe.py > outputs/integer-geometry-v25.log
python3 work/fixed_scale_probe.py > outputs/fixed-scale-v25.log
python3 work/select_integer_geometry.py
sh explorer/test-integer-geometry.sh > outputs/integer-geometry-audit-v25.log 2>&1
python3 work/joint_geometry_probe.py > outputs/joint-geometry-v25.log
python3 work/native_precision_probe.py > outputs/native-precision-v25.log
python3 work/verify_integer_geometry.py
python3 -m unittest discover -s work -p test_integer_geometry_kernels.py
```

The selection refuses silent changes and binds discovery reports and the frozen kernel source by SHA-256. Eight focused Python tests cover integer norm boundaries, circular headings, excluded boundary lengths, malformed inputs, subdivision enclosure and exhaustive finite-grid comparisons. Swift candidate/packing self-tests and the independent source verifier pass. Source images/maps and production Explorer behavior remain unchanged.

## Exact next experiment

1. **Resolve the inputs to integer vector rounding.** Start with the retained 36,390 fresh mismatches and FR9N's one-word, metadata-free links. Compare independently stored duplicate/companion geometry and section/header context for information that could supply original precision or the horizontal coefficient. The `125/81` candidate is a useful baseline; neither a per-record fitted scale nor target-conditioned coordinates may choose an encoder's answer.
2. **Use necessary constraints before expanding the arithmetic search.** Derive coefficient/coordinate intervals that permit both integer targets under this fixed pipeline. Test whether one source-derived block/tile rule satisfies intersecting constraints. Preserve empty intersections, ambiguous intervals and zero-vector cases. A joint witness establishes possibility only.
3. **Validate any changed rule on another untouched cohort.** The 47-member 0.25 cohort is now used. Quantized lengths, mixed coefficients, junction selection and new-value exponent choice remain separate blockers; do not broaden this primitive by treating the 71% fresh exact rate as a complete formula.

Phase 1C and the general quantity inverse remain open. The current milestone is an independently checked integer geometry candidate plus an explicit remaining precision question.
