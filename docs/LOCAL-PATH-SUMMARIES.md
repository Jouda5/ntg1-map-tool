# Local path summaries — analysis 0.16

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

**Analysis 0.17 update:** [LOCAL-SUMMARY-ATTRIBUTES.md](LOCAL-SUMMARY-ATTRIBUTES.md) extends the packed-field rule to a five-bit source boundary attribute mask, validates branching references and adds a limited encoding primitive. Simple cost models for the second quantity still fail.

Longer local-reference records have strong empirical evidence of a path summary: their third extra word expands to a metre-scaled length of the connection between the selected link ends. Bits 11–12 of their first extra word match the same bits of every expanded link attribute along topology-forced connecting paths. The complete packed word, second quantity, exact length calculation and selection at branches remain unresolved.

This extends [LOCAL-ENDPOINT-GROUPS.md](LOCAL-ENDPOINT-GROUPS.md). It does not identify legal turns or provide a replacement-map encoder.

## Independent path construction

Starting at a reference's selected source end, exclude the source boundary link and follow the sole remaining graph incidence. Continue without immediately backtracking. Stop successfully at the selected target end; never traverse the target boundary link. Stop unresolved at a branch, dead end, cycle or excluded edge. Parallel edges and self-loops retain their incidences and cannot be silently collapsed into a unique choice.

The tracer uses topology and endpoint tags only. It does not use the stored quantities, road attributes, street names or desired distance to select a path. Therefore the subsequent quantity comparison is independent of path selection. These are **conditional forced walks**, not proof that the navigation unit executes the same route or that travel is permitted.

The Python implementation examines the existing 19-tile discovery fixtures. The separate Swift implementation decodes the verified ISO through the real geometry loader and examines 47 fresh tiles plus CZ00, NL01 and FI01 regressions. Fresh tiles are sorted detailed-member indices congruent to 47 modulo 61, excluding the 19 discovery tiles. They are disjoint from the previous modulo-17 and modulo-37 audits.

| Coverage | Longer references | Forced walks | Stop at a branch | Length within tolerance |
|---|---:|---:|---:|---:|
| Python discovery, 19 tiles | 84,762 | 56,924 | 27,838 | 56,924 |
| Swift fresh only, 47 tiles | 205,804 | 151,571 | 54,233 | 151,563 |
| Swift fresh + regression, 50 tiles | 220,642 | 160,911 | 59,731 | 160,903 |

The Swift walks contain 959,164 interior edge traversals, counting both reference directions. Each traversal is independently checked against its two recorded node incidences and boundary exclusions. There are zero structural audit errors. Dead ends and cycles are tested synthetically; neither occurs in this real sample. Discovery/regression overlap and reciprocal directions must not be counted as independent new physical paths.

## Third extra word: metre-scaled path-length evidence

After removing outer continuation, expand the third u15 value using the existing base-four quantity candidate:

```
lengthCandidate = (word & 0x0FFF) << (2 * (word >> 12))
```

Compare it with the sum of ground-distance chords between successive decoded nodes, using the independently established ED722 geographic transform. The analysis uses a local equirectangular calculation with 111,195 metres per degree and the cosine of the mean latitude for longitude. This is an approximate ground-distance measurement, not Web Mercator screen distance or the vendor's exact metric. Unknown shape detail, coordinate quantization, geodetic conventions and per-edge rounding can all matter.

The tolerance fixed in the discovery experiment is `max(2 metres, 5% of the chord sum)`. It remains unchanged for the fresh audit. The full Swift sample gives:

| Interpretation/control | Matches among 160,911 forced walks |
|---|---:|
| Base-four third value vs summed path chords | 160,903 |
| Unexpanded raw third value vs summed path chords | 160,247 |
| Base-four third value vs direct endpoint chord | 60,380 |

Most values are small enough that raw and expanded representations coincide. The additional 656 matches distinguish the packed representation on longer connections. Direct endpoint distance fails much more often, supporting a path-length interpretation rather than a simple endpoint separation.

For the expanded third value minus the path chord sum, the median residual is **−0.403 m**; the 1st and 99th percentiles are **−3.970 m** and **+1.737 m**. These absolute residuals include long paths whose tolerance is greater than 2 m. The median value/chord-sum ratio is **0.99909**. This is strong evidence for metre scaling, but it does not establish an exact integer-generation rule for a writer.

Example: CZ00 descriptor 3890 selects descriptor 4014. Its interior descriptors are `[3870, 4038, 3994]`; the reciprocal walk reverses that list. The three extra values are `[2151, 11064, 1223]`. The third value is 1,223; the measured path chord sum is 1,224.50 m, while the direct endpoint chord is 1,200.94 m. The source and target boundary links are excluded from the sum.

### Retained counterexamples

Eight directional records fail the fixed tolerance, comprising four reciprocal pairs:

| Member | Descriptor pair | Third value | Path chord sum | Interior edges |
|---|---|---:|---:|---:|
| FR8Y | 227004 ↔ 698004 | 37 | 39.078 m | 4 |
| IT5M | 265716 ↔ 266268 | 30 | 32.320 m | 5 |
| IT5M | 314632 ↔ 315176 | 39 | 41.064 m | 7 |
| SP91 | 691068 ↔ 691126 | 19 | 16.991 m | 3 |

All are short connections, with discrepancies of approximately 2–2.3 m. Coordinate quantization or accumulated rounding could explain them, but that explanation has not been proved. The tolerance was not widened, no paths were changed to fit the numbers, and all eight source records are retained in the JSON and geographic export.

## First extra word: a path attribute consistency rule

In every discovery forced walk and all **160,911** Swift forced walks:

```
(firstExtraWord & 0x1800) == (expandedAttributeWord & 0x1800)
```

The equality holds separately for every interior edge, not merely an aggregate min/max. Thus these two bits are homogeneous over the tested connections and agree with the summary. Their semantic meanings remain unassigned. This is a constraint a future writer should preserve; it does not establish which new roads can be grouped or how to generate the rest of the word.

Other simple aggregation hypotheses fail. In the 56,924 discovery walks, copying the minimum or maximum attribute low-three-bit value to summary bits 8–10 each matches only 1,037 cases. Copying minimum/maximum attribute bits 5–7 matches 52,565/52,700, not all cases. The low three bits of the summary are 7 in 55,618 cases, so they cannot be treated as a universal constant.

## Reciprocal fields and remaining controls

After stripping the structural block/list continuation flags, every longer-record control word is `0x0700` in both samples. Every longer record has exactly one reciprocal with compatible endpoint tags, even where an address pair contains multiple records.

| Reciprocal equality, 50-tile Swift audit | Equal records / total |
|---|---:|
| First extra word | 217,696 / 220,642 |
| Second extra word | 218,306 / 220,642 |
| Third extra word | 220,642 / 220,642 |

The symmetric third value is consistent with a geometric length. First/second-word asymmetry prevents copying the complete forward summary into its reverse. Expanding the second quantity is supported as a numeric experiment, but its units and cost formula remain unestablished; the report does not call it travel time or derive speed limits from it.

The short-record control experiment also rejects a simple reciprocal transform that swaps bits 6–7 with 10–11 while accounting for the source-end bit. Only 6,825 of 48,010 short records with one endpoint-compatible reciprocal satisfy it. The control histogram, residual masks and concrete failures are retained. No universal short-control generator has been added.

## Implementation and outputs

`explorer/Sources/LocalPaths.swift` contains the reusable analysis tracer. `LocalPathAudit.swift` performs strict source admission, fresh-tile selection, independent incidence checks, quantity reconstruction, distance comparisons, packed-bit comparisons and geographic example export. Synthetic tests cover reversed storage orientation, forced chains, branches, parallel links, disconnected targets, target-boundary exclusion, coincident endpoints and self-loops.

This work adds analysis tools and derived path exports. It does not change Explorer's production routing/display interpretation or promote the quantity hypotheses into road permissions. The existing app continues to export the raw fields and decoded endpoint tags.

Run from the project root:

```sh
python3 work/local_fields_probe.py
python3 work/local_path_probe.py
sh explorer/test-local-paths.sh --self-test
sh explorer/test-local-paths.sh
```

Derived outputs:

- `outputs/local-fields-probe-v16.json`: reciprocal comparisons, control histograms, packed-field differences and source examples.
- `outputs/local-path-probe-v16.json`: discovery walks, measured quantity comparisons and rejected attribute aggregations.
- `outputs/local-path-validation-v16.json`: fresh/regression cohorts, all counts, quantiles, structural errors and all eight distance failures.
- `outputs/local-path-candidates-v16.geojson`: 58 geographic examples—one forced walk per audited tile plus all eight directional outliers. Features retain descriptor paths, raw extra words, measured lengths and an explicit conditional-status label.

Both Python probes require the fixture's nine-file verification provenance. The Swift audit reopens `mbndvdca-entg1v19.iso` through strict admission and verifies all nine vendor MD5 files anew. Source ISOs and recovery maps are unchanged.

## Next blockers

First resolve the remaining first-word flags and the second quantity using pairs with identical forced geometry but asymmetric summaries. For the metre-scaled third quantity, test independent coordinate/rounding models against the retained short-path failures and exponent transitions before choosing a writer formula. Then use established summary fields to investigate the 59,731 branching references, without choosing a path merely because its length fits. Class-01/class-10 list construction, legal travel, complete curves, names and broader encoding consistency remain required.
