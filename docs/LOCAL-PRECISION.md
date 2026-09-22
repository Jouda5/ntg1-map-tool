# Local quantity precision and reciprocal-path audit — analysis 0.19

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

[Analysis 0.24](INTEGER-COST-AND-PRECISION.md) distinguishes a reverse greedy branch from an alternative simple graph path: 92 inspected cases have unique simple paths under the boundary exclusions, despite 72 reverse greedy branches. Vendor walk/legality semantics remain unknown. It also finds exact conditional integer residuals and stronger shared-vertex length bounds. The 0.19 measurements below remain historical evidence.

Analysis 0.20 follow-up: [geometry inputs and precision bounds](GEOMETRY-INPUTS.md) rules out several simple explanations on source-addressed fixtures; exact quantity generation remains unresolved.

This starts Phase 1 of the [implementation plan](IMPLEMENTATION-PLAN.md). It freezes the existing discrepancy fixtures, tests fixed rounding controls, and corrects an overstatement about reciprocal geometry in analysis 0.18. It does not produce an exact cost encoder.

## Reciprocal cost differences do not yet prove a directional term

The 56,924 discovery records contain **27,809 endpoint-matched reciprocal pairs** for which both directions independently have topology-forced walks. Reconnecting their descriptor sequences proves that every pair follows the same reversed interior edges. All 27,809 pairs have identical stored second and third words.

The remaining **1,306 directional records** have no independently forced reverse walk. Re-tracing their reverse references against the original graph confirms that all stop at a branch. Exactly **98** have unequal forward/reverse cost words, and all 98 encounter that branch immediately at the reverse start.

This matters because the earlier tracer stops as soon as it arrives at the destination. A branch there does not prevent a forward forced walk, but it creates alternatives when leaving in reverse. Merely reversing the forward path is a geometrically valid candidate; it is not independent evidence that the reciprocal record summarizes that same route.

For example, `ED722_NL00_1.xac`, descriptor **186894 → 186704**, stores second words 9494 and 8159 in the reciprocal records, expanding to **20,832** and **16,252**. The forward interior path is forced. Reverse tracing starts at node index 8719 with two alternatives, descriptors **186782** and **186798**. The 4,580-unit difference therefore must not be used to fit a directional penalty while assuming a uniquely established reverse path.

All 98 asymmetric pairs have disjoint source-exponent intervals under both candidate flooring and nearest rounding. Thus a common latent scalar followed only by either of those final quantizers cannot explain them. But different route selection, different geometric inputs or additional terms remain alternatives; this test neither proves nor rules out a directional term.

The previous statement about unequal costs on “identical forced geometry” was too strong. The independently forced two-direction subset provides no such counterexample. This result covers the reused 19-tile discovery fixtures, not all local records or the whole disc.

## Fixed rounding controls

The experiment reproduces all **147** original discovery cost discrepancy identities and the original **56,777 / 56,924** tolerance matches before testing alternatives. It preserves the attribute-driven table selection and auxiliary coefficients; no coefficients are fitted.

The 32 controls combine four per-edge distance policies (unchanged, floor, nearest integer, ceiling), four absolute-turn-angle policies with the same choices in degrees, and two accumulation policies (unchanged components or floor each weighted component). Final comparison tests the interval that would reproduce each source word using its **existing exponent**. Nearest means `floor(x + 0.5)` for nonnegative inputs. Intervals are lower-inclusive and upper-exclusive.

| Discovery control | Source-exponent floor interval matches | Within original tolerance | Mean absolute error, candidate units |
|---|---:|---:|---:|
| Original continuous lengths and angles | 3,609 / 56,924 | 56,777 | 228.16 |
| Floor each weighted continuous component | 3,715 / 56,924 | 56,774 | 226.15 |
| Nearest metre per edge and nearest degree per turn | **9,532 / 56,924** | 56,774 | 246.64 |

The increased interval score for integer lengths/angles is an exploratory clue, not a solved rule: more than 83% still fail that comparison, and mean absolute error worsens. No control is promoted to the decoder or writer. Choosing an exponent for a new value remains a separate unsolved operation.

For the metre-scaled third quantity:

| Interior-distance input | Source-exponent floor interval matches | Mean absolute error, metres |
|---|---:|---:|
| Sum of continuous node chords | 25,668 / 56,924 | 0.880 |
| Sum of per-edge floors | 8,004 / 56,924 | 2.701 |
| Sum of per-edge nearest metres | 26,488 / 56,924 | 0.811 |
| Sum of per-edge ceilings | 1,443 / 56,924 | 4.269 |

These controls exclude boundary lengths. They do not test a vendor geodetic model, original unquantized coordinates, intermediate shapes, tangent metadata or quantized absolute bearings. A rounding search cannot substitute for locating those inputs.

## Initial optional-scalar inspection

The discovery paths contain **9,071 distinct interior links** with the optional local scalar, appearing in 18,009 edge traversals across 14,723 paths. Presence is taken from payload bit 14, so present-zero is kept separate from absence. All observed scalar values are in **0–29**. Only **364 / 9,071** agree with the edge's chord metres within `max(2 m, 5% of chord length)`.

This rejects directly substituting the raw scalar for metric edge length in this sample. It does not establish that the scalar is an index, speed or shape pointer. The retained asymmetric fixtures contain raw boundary/interior/branch-edge payloads and point record offsets for the next source-level inspection. Node metadata and complete intermediate shapes have not been decoded in this analysis.

## Persistent outputs and reproducibility

`work/local_precision_probe.py` reads the existing reports and graph fixtures, requires matching source identity and nine-file verification provenance, and hashes all seven input files with SHA-256. It does not reopen or modify the ISO; verification provenance is inherited from the recorded audits, not a new disc verification. Reproduction checks that the cost table and paths regenerate the original discrepancy set.

- `outputs/local-precision-validation-v19.json`: input hashes, reciprocal classifications, all 32 cost controls, four length controls and scalar inventory.
- `outputs/local-precision-fixtures-v19.json`: all 98 asymmetric records with reverse-branch graph context; six symmetric-pair examples; all 147 discovery cost failures, 216 earlier fresh/regression cost failures and eight earlier length failures.
- `outputs/local-precision-v19.log`: execution log.
- `work/test_local_precision_probe.py`: tests for a forward-forced/reverse-branch graph, parallel-edge ambiguity, target-boundary exclusion and quantizer aliases/boundaries.

The earlier fresh/regression failures are retained intact for source inspection. They are not a new held-out test of these 32 controls, and their sparse failure exports cannot stand in for a complete validation cohort.

From the project root:

```sh
python3 -m unittest discover -s work -p 'test_local_precision_probe.py'
python3 work/local_precision_probe.py > outputs/local-precision-v19.log
```

The standard-library-only analysis replaces its own two derived reports and log when rerun. No source images, recovery maps or production app files are written.

## Exact next experiment

Continue Phase 1C with a source-addressed geometry-input inventory. Extract raw node metadata and any referenced shape/tangent records for the four short reciprocal length-failure pairs (FR8Y, IT5M twice, SP91), the largest cost outliers, and matched control paths. Use decoded descriptor/node addresses to distinguish stored geometry from display chords. Test the scalar's relationship to those structures rather than assigning it physical units.

In parallel within the same analysis, inspect the 98 reverse-start branches using structural constraints independent of cost fitting. Do not select the reverse path because it matches the desired cost. Any surviving geometry/arithmetic rule then needs an untouched-tile audit and an independent implementation before Phase 1D/1E can complete.
