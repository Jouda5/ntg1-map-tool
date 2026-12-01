# Junction pair categories and fixed arithmetic — analysis 0.23

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

Follow-up [analysis 0.24](INTEGER-COST-AND-PRECISION.md) finds an exact conditional integer cost relationship, tightens shared-vertex length bounds and inspects the raw ordering cases. Use its next experiment and the implementation plan for current work.

September 14, 2026. Continues Phase 1C/1D of the [implementation plan](IMPLEMENTATION-PLAN.md), following the [side-link minimum](SIDE-LINK-MINIMUM.md). A pair-category lookup narrows the junction coefficient hypothesis and selects both DE1W exceptions. A separate arithmetic experiment rules out a broad uniform-heading-grid explanation for FR9N. Neither result establishes an exact cost encoder.

## Pair categories before coefficient lookup

Analysis 0.22 establishes that the summary's low three bits store a biased **minimum side-link category**, not a direct auxiliary-table index. Comparing equal side minima shows why the old cap misbehaves:

| Incoming low3 | Later incident low3 | Floor of category mean | Auxiliary value |
|---:|---:|---:|---:|
| 0 | 4 | 2 | 77 |
| 1 | 4 | 2 | 77 |
| 1 | 6 | 3 | 96 |
| 2 | 4 | 3 | 96 |
| 3 | 4 | 3 | 96 |
| 3 | 6 | 4 | 181 |

These are numerical categories from `expandedAttribute & 7`; their road/access meanings remain unassigned. Average the two category numbers **before** table lookup. Averaging the coefficients gives different results.

The fixed candidate keeps the original path and all cost terms except the final turn:

```
incomingCategory = lastInteriorAttribute & 7
later = physical incident descriptors strictly after the target descriptor
candidateFactor = max(baseFactor,
    auxiliary[floor((incomingCategory + (incidentAttribute & 7)) / 2)]
    for each later descriptor)
newCost = baselineCost + (candidateFactor - baseFactor) * abs(lastTurnDegrees)
```

Physical addresses are the forward or reverse descriptors **at the destination node**, not sorted forward-link identities. The first summary word is not an input. Physical order and the maximum remain hypotheses; the experiment does not infer a vendor route at a branch or establish an encoder ordering rule.

The discovery case `SW00 24314 → 24070`, with incoming category 0 and side category 4, now keeps factor 77. The old cap added about 482 units despite equal stored reciprocal costs. Conversely, category 1 with side category 6 selects 96 rather than 181, explaining why several observed differences were much smaller than the old correction.

## DE1W: context selection improves, numerical differences remain

Both four-incidence DE1W junctions have incoming category 2 and a later category-4 link. The new factor is 96. A minimum-side cap misses that later link because another side link has category 3.

| Source → target | Stored / reciprocal cost | Original prediction | Pair prediction |
|---|---:|---:|---:|
| 110378 → 110222 | 34,016 / 33,984 | 33,985.58 | 33,993.32 |
| 223612 → 223530 | 15,112 / 15,056 | 15,150.97 | 15,190.65 |

This closes the previous **binary selection** exceptions, not their numerical decoding. The first correction is only 7.74 units versus a stored reciprocal difference of 32; the second is 39.67 versus 56. Neither cost becomes exact, and the second absolute prediction worsens. Unknown reverse vendor paths and coordinate/arithmetic inputs still prevent interpreting the difference as a directly observed coefficient.

## Frozen fresh audit

The Swift audit verifies all nine vendor MD5 files, reconstructs the cost table, checks complete geometry and independently validates path incidences. The frozen selection contains **48 fresh detailed members**, sorted detailed-member index modulo 61 equal to 19, excluding 359 members from eleven prior local/discovery/junction/side-minimum reports. Four regressions are separate: DE1W, FR9N, FR65 and FR01. Residue 17 was already entirely excluded, so 19 was selected using catalog membership only, before numerical evaluation. The verified catalog and every exclusion report are hashed.

| Cohort | Evaluated | Baseline tolerance passes | v21 cap passes | Pair passes | Pair failures |
|---|---:|---:|---:|---:|---:|
| Discovery | 56,924 | 56,777 | 56,791 | 56,791 | 133 |
| Fresh | 161,287 | 160,954 | 160,971 | **160,974** | 313 |
| Fresh + regression | 175,907 | 175,553 | 175,578 | **175,581** | 326 |

Tolerance is unchanged: `max(64 candidate units, 5% of stored cost)`. The fresh audit examines 221,408 longer references; 60,121 branch and remain unevaluated. Including regressions: 243,882 references and 67,975 branches. No structural errors or unsupported cost inputs occur in this sample. These are separate cohorts, not additive whole-disc coverage.

On discovery, the pair rule changes 120 predictions, selecting all 98 asymmetric records and changing 22 equal-reciprocal records. The old cap changed 126, including 28 equal-reciprocal records. Only 41 of the 120 new corrections even satisfy the conditional difference of the two source-exponent floor intervals under a shared-path assumption; that assumption is not proven for these asymmetric cases.

On fresh members, it changes 195 predictions: **all 164 asymmetric records** and 31 equal-reciprocal records. The old cap also selected those 164 fresh asymmetries. Across fresh plus regression, the new rule selects **207/207**, against 205/207 for the old cap because of DE1W. There are still 36 changed equal-reciprocal records. Zero binary misses does not imply exact cost differences.

The fresh exact-interval scores remain low: **10,867/161,287** for the pair rule's source-exponent floor interval and 9,952 for the nearest interval. The old cap's floor score is slightly higher, at 10,869. The pair rule cannot be promoted based on its tolerance gains.

All 3,265 destination-junction or numerical-failure records are retained. The three fresh tolerance gains over v21 occur at AU06 89576 → 89700, FRD9 200000 → 200142 and SW29 18498 → 19772; each changes factor 181 to 96 from a base of 77.

## FR9N: heading grids cannot explain the residual

The source-addressed reciprocal FR9N 356244 ↔ 360920 pair still has 24 one-word interior payloads, uniform expanded attribute `0x010110c4`, no path/boundary node metadata, and no side links. The independent forward and reverse topology walks are exact reversals. Stored cost is 52,160; the current ground-metric estimate is 43,288.3366. Stored length is 185, versus 178.429 metres from decoded chords. See [the raw inspection](SIDE-LINK-MINIMUM.md) for source offsets.

Analysis 0.19 rounded relative turn angles and edge lengths. This experiment instead tests **18 fixed models**: baseline; a common latitude plane; floor/nearest absolute headings on 64, 128, 256, 360, 512 and 1,024-bin circular grids; native-coordinate headings with ground lengths; truncation or nearest rounding of metric vector components; and nearest integer absolute coordinates in a common plane with origin zero. The last three can change angles through vector arithmetic, not just final angle rounding. Collapsed zero headings are unsupported, not assigned an arbitrary direction.

No tested model resolves FR9N. Nearest metric vector components predict **44,991.84**; rounding absolute plane coordinates predicts **54,894.18** and length 179.969. Neither matches the cost or length source-exponent intervals. The latter result illustrates that changing coordinates is a materially different hypothesis from rounding headings; it does not recover original positions.

There is also a family-level rejection. A common uniform circular heading grid with `N >= 256` bins has step `δ <= 360/256` degrees. With floor or nearest rounding and any common grid phase, errors occupy an interval of width δ, so each absolute turn changes by at most δ. FR9N has 25 turns, coefficient 181, and 24 interior length weights of 100. Even allowing **every edge length to increase by a full metre**, the upper bound is:

```
43,288.336621 + 25 × 181 × (360 / 256) + 24 × 100
= 52,051.617871
```

That is below both the source-exponent floor interval `[52,160, 52,176)` and nearest interval `[52,152, 52,168)`. Thus any such fine uniform heading grid, together with ordinary per-edge metre rounding, is insufficient **under the existing vertices, metric, coefficients and cost terms**. Different coordinate precision, nonuniform heading tables, changed metric or additional terms are outside this rejection.

A separate finite sweep evaluates all grid-phase intervals for selected coarser grids. Even the maximum cost over any phase of the 32- or 64-bin grids is only 48,386.65 with unchanged chord lengths; the 128-bin maximum is 46,859.46. These are phase envelopes, not selected phases presented as a decoder. The report retains the complete possible turn sums, including the much coarser 16-bin control.

## Broad arithmetic controls and their limits

All 56,924 discovery paths are evaluated without changing the path or adding the junction correction. All 147 original baseline failure identities are reproduced.

| Geometry/arithmetic model | Tolerance passes | Cost floor-interval matches | Mean absolute cost error |
|---|---:|---:|---:|
| Baseline | 56,777 | 3,609 | 228.16 |
| Common plane | 56,777 | 3,618 | 228.17 |
| Nearest whole-degree absolute heading | 56,751 | 4,367 | 230.35 |
| Nearest metric vector components | 56,777 | **4,672** | **183.08** |
| Nearest absolute plane coordinates | 56,289 | 3,173 | 320.85 |
| Native headings, ground lengths | 52,958 | 1,598 | 1,118.29 |

Rounding vector components improves average error and the length nearest-interval count (27,675 versus 23,150), but remains far from exact. Truncating components collapses three discovery headings and is explicitly unsupported there. These controls do not replace the earlier 0.19 controls or establish a particular vendor arithmetic pipeline.

The fresh audit also exports short-path controls chosen without quantity residuals: no destination side links; at least eight interior links; each interior chord in `(0,12]` metres; and identical expanded attributes across interior and boundary links. It finds **18 directional records, nine reciprocal pairs, in two fresh members** (IT4U and NL10). The small geographic scope limits generalization.

Baseline passes tolerance on 16/18; nearest vector components and native headings each pass 18/18. Yet **every one of the 18 models has zero cost floor- or nearest-interval matches** on these controls. Native headings also perform badly on the broad discovery cohort. FR9N appears in the short-control export too; it is the same pair, not additional independent evidence.

## Reproduction and verification

Analysis-only source files:

- `explorer/Sources/JunctionPairCosts.swift`: guarded pair-category coefficient candidate.
- `explorer/Sources/JunctionPairAudit.swift`: verified catalog, frozen source audit and residual-independent short controls.
- `work/select_junction_pairs.py`, `work/junction_pair_probe.py`: selection/provenance and discovery comparison.
- `work/heading_arithmetic_probe.py`: fixed arithmetic models and phase/bound analysis.
- `work/verify_junction_pairs.py`, `work/verify_heading_arithmetic.py`: independent checks of counts, arithmetic, source hashes, retained failures and the FR9N bound.

```
sh explorer/test-junction-pairs.sh --catalog
python3 work/select_junction_pairs.py
python3 work/junction_pair_probe.py
sh explorer/test-junction-pairs.sh > outputs/junction-pair-audit-v23.log 2>&1
python3 work/verify_junction_pairs.py
python3 work/heading_arithmetic_probe.py > outputs/heading-arithmetic-v23.log 2>&1
python3 work/verify_heading_arithmetic.py
python3 -m unittest discover -s work -p test_junction_pair_analysis.py
```

Swift self-tests and eight Python tests pass, including the real DE1W four-incidence fixture, the Swedish false correction, physical-order permutations, missing/ambiguous inputs, boundary-length exclusion, circular heading wrap, reversal symmetry, independent dense phase sweeps and zero-heading rejection. Both report verifiers pass. Reports live under `outputs/` with `junction-pair-*-v23.json` and `heading-arithmetic*-v23.json` names. Source images/maps and production Explorer behavior are preserved.

## Exact next work

1. **Explain junction ordering and residual differences.** The post-audit comparison retains 51 cases where using only the final physical descriptor differs from taking the suffix maximum; 37 have unequal reciprocal costs. Start with AU06 394042 → 395586 and CH14 220194 → 220122, plus the two DE1W fixtures. Export complete raw node metadata and all endpoint-selected local relationships. Determine whether descriptor order correlates with relationship grouping, rather than assuming a vendor maximum loop. The 31 fresh equal-reciprocal changes remain essential negative controls. These tiles are now discovery/regression inputs; a changed hypothesis requires a different fresh cohort.
2. **Separate altered coordinates from arithmetic on the stored vertices.** Retain FR9N and the nine new short reciprocal pairs with full payloads and boundary headings. The fine uniform heading-grid family is rejected; repeating those controls is low value. Look for independently stored higher-precision coordinates/tangents or corresponding duplicate geometry, and tighten joint shared-vertex bounds under the nearest-native-cell hypothesis. A fitted set of hidden coordinates would be a feasibility witness only, never a decoded geometry source or a new-map generation rule.

Phase 1C remains active. Phase 1D now has another independently implemented partial-candidate audit, but no exact quantity rule. The limited summary-field inverse from 0.22 is still the latest proven new encoding primitive.
