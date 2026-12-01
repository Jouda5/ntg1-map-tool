# Local cost formula — analysis 0.18

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

Analysis 0.21: [junction context and local costs](JUNCTION-COSTS.md) adds a separately audited partial correction for FR65/FR01, with explicit context and numerical counterexamples.

Analysis 0.20 follow-up: [geometry inputs and precision bounds](GEOMETRY-INPUTS.md) rules out several simple explanations on source-addressed fixtures; exact quantity generation remains unresolved.

The second longer-record quantity now has a strongly supported **approximate formula**: a sum of length-weighted primary-table costs plus a heading-change term weighted by the auxiliary table. The primary-table selector comes from each link's attributes, rather than one globally chosen profile.

The formula matches 159,495 of 159,711 topology-forced paths in an independent 50-tile audit under the unchanged comparison tolerance. It is not yet a byte-exact cost encoder: geometric precision, arithmetic and rounding remain unresolved, and the quantity's physical units are not identified.

## Formula and table addresses

For each interior link with expanded attribute word `w`, address the 512-entry primary table as:

```
index(w) = 64 * ((w >> 10) & 7)
         +  8 * (w & 7)
         +      ((w >> 5) & 7)
```

The selected coefficient multiplies that interior link's measured ground-distance chord in metres. At every change of heading, add the magnitude of the angle in degrees multiplied by an auxiliary-table coefficient:

```
linearPart  = sum(interiorChordMetres[i] * primary[index(attribute[i])])
angularPart = auxiliaryFactor * sum(abs(headingChangeDegrees[j]))
predictedSecondQuantity = linearPart + angularPart

storedSecondQuantity = (secondExtraWord & 0x0FFF)
                     << (2 * (secondExtraWord >> 12))
```

In every evaluated discovery and fresh path, `auxiliary[attribute & 7]` has the **same value on all interior links and both boundary links**. Those independently decoded values are `[77, 77, 77, 96, 181, 181, 181, 181]`. Consequently, the data does not distinguish choosing the incoming value, outgoing value, minimum or maximum at a junction. The estimator requires agreement and rejects mixed-factor paths instead of selecting an unsupported rule.

### Boundary handling matters

Orient the source boundary link toward its selected endpoint, traverse the forced interior path, and orient the target boundary link away from its selected endpoint.

- **Exclude both boundary-link lengths** from `linearPart`.
- **Include both boundary transitions** in `angularPart`, as well as every interior transition.
- Compute each heading change as the absolute wrapped angle between consecutive vectors, between 0 and 180 degrees. A straight continuation contributes zero.

The analysis converts native coordinates with the established ED722 transform and uses local east/north metre vectors, including latitude's cosine. It does not use raw native-coordinate angles or Web Mercator screen angles. These are approximate chords and headings from decoded points; unknown shape detail and original coordinate precision can matter.

## Why the earlier model failed

Length-only predictions omitted a substantial angular component. For example, CZ00 descriptor 3890 → 4014 has:

| Component | Candidate units |
|---|---:|
| Stored second quantity | 45,952 |
| Primary-table weighted interior lengths | 42,857.49 |
| Auxiliary-table weighted heading changes | 3,208.87 |
| Combined prediction | 46,066.36 |

The three primary indices are `[131, 131, 131]`, and the common angular factor is 77. No coefficient was fitted to this path.

CZ00 4282 → 74326 gives another independent example: stored 76,864 versus predicted 76,866.16, split into 73,790.20 linear and 3,075.96 angular units. Its primary indices change along the path, so copying one boundary link's entire table index would be incorrect.

Attribute bits 10–12 explain major residuals from using a constant primary group. For example, `0x64092028` addresses primary index 1, while `0x410118C6` addresses index 438. The former had been overestimated by the fixed-group model and the latter underestimated. Table groups 1–4 have identical numeric values, so numerical agreement cannot distinguish arbitrary permutations among those aliases; the implementation retains the observed attribute fields and does not normalize them.

## Independent validation and controls

The discovery analysis uses the 56,924 forced paths preserved in the 19-tile fixtures. Paths are constructed from topology and decoded endpoint tags, excluding boundary links and immediate backtracking; the quantity never selects the path. No one- or two-interior-edge longer-record paths occur in that discovery set. Homogeneous-attribute regressions remain as rejected diagnostics; the accepted candidate uses existing table entries without learned coefficients.

The new Swift audit selects sorted detailed-member indices congruent to 7 modulo 61, excludes all 19 discovery tiles, and adds CZ00/FRDX regressions. Its 48 fresh tiles are disjoint from the earlier modulo-17/37/47/57 samples. It verifies complete geometry counts and every path incidence independently before estimating costs.

The comparison tolerance is unchanged from analysis 0.17: `max(64 candidate units, 5% of the stored expanded quantity)`.

| Model / cohort | Matches | Evaluated paths |
|---|---:|---:|
| Discovery: fixed primary group 1 plus angular term | 54,369 | 56,924 |
| Discovery: attribute-selected primary group plus angular term | 56,777 | 56,924 |
| Fresh tiles only: attribute-selected primary group plus angular term | 153,948 | 154,157 |
| Fresh + regression: attribute-selected lengths only | 7,401 | 159,711 |
| Fresh + regression: fixed primary group 1 plus angular term | 155,251 | 159,711 |
| Fresh + regression: full candidate | **159,495** | **159,711** |

The full fresh/regression result is approximately **99.865%** within tolerance. The audit inspects 221,872 longer references; 62,161 stop at graph branches and are excluded from numerical prediction. There are zero structural errors and zero unsupported mixed-factor or zero-length-heading cases in this sample. The implementation nevertheless rejects those unsupported inputs, with synthetic coverage.

All 147 discovery discrepancies and all **216 fresh/regression discrepancies** are retained. The fresh-only subset has 209 discrepancies. Counts refer to directional records; reciprocal paths and regression overlap are not independent new physical routes.

For the fresh/regression audit, the median signed residual `stored − predicted` is −57.05 candidate units and the median absolute error is 147.93. The 99th percentile of absolute error is 1,123.05. Every failure includes its source/target descriptors, interior descriptor path, attributes, table indices, raw prefix, angular factor, heading changes and both cost components.

## Approximate agreement is insufficient for a writer

Retaining each record's source exponent gives a representable step of `4**exponent`. Only **10,876** of 159,711 estimates lie in the interval that would reproduce the stored integer by flooring at that step; only **10,213** lie in the nearest-rounding interval. These are diagnostic interval tests, not selected rounding policies.

Therefore the high tolerance-based score does **not** establish a reproducible unchanged-cost round trip. Remaining differences may involve original shape/tangent precision, coordinate quantization, distance and heading arithmetic, additional terms or rounding stages. Those explanations are hypotheses. The data does not yet justify labeling the result as seconds or interpreting it as proof of legal travel.

The candidate is symmetric when the same interior path is reversed with a common auxiliary factor. Analysis 0.19 qualifies the reciprocal comparison: all 27,809 pairs with independently forced paths in both directions have equal cost words. The 98 asymmetric discovery records have a forced forward candidate but branch immediately in reverse; the reciprocal vendor path is not independently established. See [LOCAL-PRECISION.md](LOCAL-PRECISION.md). Different paths, inputs or directional terms remain possibilities.

The next useful step is to investigate exact tangent/heading inputs, especially short segments where small coordinate differences change angles materially, and resolve reverse-path ambiguity before assuming identical vendor paths. Do not tune a general cost constant merely to remove those failures.

## Implementation and reproduction

`CostTables.primaryIndex(attribute:)` decodes the nine-bit table address from the three attribute fields. `replacingPrimaryIndex(_:in:)` provides a limited inverse, preserving all attribute bits outside `0x1CE7`. Tests cover concrete addresses, all 512 index values, preservation of unrelated bits and invalid widths. Updating an index alone is not a complete attribute or map rewrite.

`LocalCostCandidate` in `explorer/Sources/LocalCosts.swift` implements the analysis estimate and exposes its linear/angular breakdown. It requires an independently supplied oriented path and common auxiliary factor. Tests verify boundary-length exclusion, a known 90-degree transition, reversal, zero-length rejection and mixed-factor rejection. It deliberately provides no new-cost rounding or serialization policy. Production Explorer routing and quantity labels are unchanged.

Run from the project root; the Python exploratory reports use NumPy:

```sh
# Reuse the version-17 forced-path fixtures, or regenerate with local_summary_probe.py.
python3 work/local_formula_probe.py
python3 work/local_turn_probe.py
python3 work/local_turn_models.py
python3 work/local_cost_formula.py
sh explorer/test-local-costs.sh --self-test
sh explorer/test-local-costs.sh
sh explorer/test.sh
```

Derived outputs:

- `outputs/local-formula-probe-v18.json`: homogeneous-attribute diagnostics and hop-count inventory.
- `outputs/local-turn-fixtures-v18.json`: oriented heading changes, raw scalar fields, path lengths and attributes.
- `outputs/local-turn-models-v18.json`: fixed-group and auxiliary-selection comparisons, including rejected boundary-angle exclusion.
- `outputs/local-cost-formula-v18.json`: discovery results for the attribute-indexed formula and all 147 discrepancies.
- `outputs/local-cost-validation-v18.json`: fresh/regression selection, controls, quantization interval counts, errors and all 216 discrepancies.

The source is `mbndvdca-entg1v19.iso`; the Swift audit verifies all nine vendor MD5 files and reconstructs the cost table exactly before using it. Python reports check the matching verified fixture provenance. Source ISOs and ddrescue maps remain unchanged.
