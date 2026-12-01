# Vector-block scale and integer-geometry constraints — analysis 0.26

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

Follow-up: [analysis 0.27](GEOMETRY-PRECISION-DIAGNOSTICS.md) carries out the SP3A arithmetic and companion-geometry experiments below, adds heading-envelope certificates and audits the independent information in the retained summaries. The 0.26 results remain frozen; consult the implementation plan for the current next step.

September 15, 2026. Continues [integer geometry analysis 0.25](INTEGER-GEOMETRY.md) and Phase 1 of the [implementation plan](IMPLEMENTATION-PLAN.md).

**A previously uninterpreted vector-header word is now decoded and generated exactly.** All **59,886 vector blocks across 5,810 XAC members** match the same Q15 horizontal-scale formula, with **119,772 bytes** regenerated from block bounds. Explorer geometry exports now include this field and its latitude context.

Separately, exhaustive coefficient constraints reject scale adjustment alone for thousands of paths under the current integer geometry rules. Two small, source-checked SP3A cases now isolate the remaining rounding/geometry problem. The routing-cost generator remains incomplete.

## Newly decoded header field

The field is an **unsigned big-endian u16 at section offset +22**, or payload offset +2, immediately after the version-3 word. Interpret it as a Q15 coefficient, dividing by 32,768. Observed words range from 16,612 to 44,769; values above 32,767 are valid and must not be treated as signed.

Its exact source relationship is:

```
middleY = floor((minimumY + maximumY) / 2)
latitudeRadians = middleY * 0.000009 * pi / 180
scaleWord = floor(32768 * (125/81) * cos(latitudeRadians))
horizontalScale = scaleWord / 32768
```

`minimumY` and `maximumY` are the block bounds at payload offsets +8 and +16. The ratio `125/81` normalises the empirical native X angular unit to the native Y angular unit. This identifies the stored numerical scale; it does not establish its role in routing-cost calculation or the physical distance unit.

**The midpoint must be floored before evaluating the cosine.** Using the unrounded midpoint misses 76 source words. For example, AU1B block 220772 has Y bounds 5,390,403 and 5,442,172. The unrounded midpoint gives 33,343.998383…, which floors to 33,343; flooring the midpoint first gives 33,344.001369…, matching stored **33,344**.

| Generation control | Exact words / 59,886 |
|---|---:|
| Floor integer midpoint, then floor Q15 coefficient | **59,886** |
| Unrounded midpoint, then floor coefficient | 59,810 |
| Nearest integer midpoint, then floor coefficient | 59,722 |
| Block reference Y, then floor coefficient | 2,183 |
| Floor midpoint, then nearest coefficient | 30,082 |

Python independently reads every raw header against the verified whole-disc inventory. A separate Swift audit opens the source through all nine vendor MD5 checks, independently walks the sections and regenerates every field. Another Python check re-reads all 59,886 headers, compares their SHA-256 hashes with both implementations and verifies all 119,772 encoded bytes. The smallest observed distance of the unrounded coefficient from an integer boundary is about `9.11e-6`; floating implementation differences were not observed in this corpus.

The inverse currently accepts ordered, nonnegative northern Y bounds below 10,000,000. The source establishes midpoint flooring on those coordinates; negative-hemisphere rounding is not inferred. Changed-value tests regenerate a different coefficient after moving the latitude bounds. Malformed bounds are rejected.

## Explorer integration

`VectorBlockMetric` in `explorer/Sources/Geometry.swift` exposes:

- `sectionOffset`
- `minimumY`, `maximumY`, and `latitudeMidpointY`
- `horizontalScaleQ15`

`DecodedMap.vectorBlockMetrics` carries one entry per decoded block into geometry JSON exports. The stored coefficient is preserved directly; exporting it does not replace any coordinates or assert a routing interpretation. `VectorBlockMetric.generateWord` and `encode` are limited generators for this two-byte field.

Production-decoder checks on FR9N and NL10 preserve all **100,230 points and 112,210 links**, and export all 57 block metrics through a JSON round trip. Existing decoder/provenance tests pass. The app was rebuilt; restart an older running instance to get the new export field. The build also exposed one malformed key-path escape in the existing sidebar change handler; replacing it with `map { $0.id }` preserved its intended behavior and restored compilation.

No source image or recovery map was modified.

## The stored scale is not a complete routing-cost input rule

An adaptive screen reused all 135,948 eligible records from 0.25. It supplied the real header scale to the existing nearest-integer vector, Euclidean length and absolute-degree heading pipeline, testing several block selectors and coordinate origins.

| Candidate on the same reused records | Joint length/angular matches |
|---|---:|
| 0.25 native-unit scale at each edge's mean latitude | **97,560 / 135,948** |
| Stored scale from the block containing each forward descriptor | 86,096 / 135,948 |
| Stored scale from the first interior descriptor's block for the whole path | 86,139 / 135,948 |
| Stored scale from the source boundary's block for the whole path | 85,640 / 135,948 |
| Stored scale from the target boundary's block for the whole path | 85,640 / 135,948 |

Additional floor/nearest absolute-X projection controls used origin zero, block reference X, minimum X, or the compact-coordinate biased origin. They produced only 41,166–41,808 joint matches. Flooring the magnitude of the scaled X displacement produced 14,062 matches and two zero-heading cases. All 13 labelled controls and every prediction are retained.

These results separate a **proven stored field** from an **unproven use of that field**. The source block scale does not replace the 0.25 baseline. Its exact role in rendering or other engine calculations remains to be established. This screen is not another untouched validation cohort.

## Exhaustive coefficient constraints

For each physical path, keep integer Y differences and the current nearest-vector/norm/absolute-heading rules, but allow one arbitrary horizontal coefficient `s` for all its links. Search the interval **`0 <= s < 2`**, which contains the empirical native-unit cosine range.

The projected X magnitude changes only at rational breakpoints:

```
roundedX = floor(abs(dx)*s + 1/2)
breakpoint = (2*k+1)/(2*abs(dx))
```

Summed rounded interior length is monotone in `s`. The solver isolates its exact target interval using an integer dyadic search fine enough to separate every distinct rational event, then recovers the exact breakpoint fractions. It enumerates every vector state within that length interval, including both boundary headings, and retains the full union of compatible angular intervals. Ties belong to the interval on their right under the stated symmetric magnitude rounding.

The 135,948 records reduce to **67,974 reciprocal physical paths**. Every pair has identical reversed points and the same stored length/cost targets.

| Constraint result | Physical paths |
|---|---:|
| Stored length attainable under some coefficient | 67,420 |
| Both length and angular target attainable | **63,381** |
| Length unattainable | **554** |
| Length attainable, angular target unattainable | **4,039** |

This visits 226,148 integer vector states within attainable length intervals. Independent verification uses full direct event enumeration, midpoint evaluations, a different integer norm identity and north-referenced headings. It checks every returned interval and exhaustively sweeps the entire `[0,2)` domain for all 554 empty-length claims. No per-record fitted scale becomes a decoder input.

For **47,471 physical paths**, every interior and both boundary **forward descriptors** belong to one physical block. This is the exact block-membership definition; it does not assert that every opposite endpoint is stored in that block. Among these:

- **381** cannot attain the length with any shared coefficient.
- **3,198** cannot attain both integers with any shared coefficient, including those 381.
- The actual stored header coefficient matches both integers on 30,208.

Across 1,003 blocks represented by such paths, only 95 have a nonempty intersection satisfying every selected path. **890 blocks contain two individually feasible paths whose coefficient intervals are disjoint.** All 890 pair certificates are independently checked. A constant block coefficient cannot resolve these under the specified arithmetic; changing block-selection heuristics cannot fix the cases where all selected descriptors already share one block.

## Small source-checked counterexamples

The raw export retains 12 directional cases, representing six physical paths from four previously used members. Python independently checks **64 distinct node records and backlinks**, chain coordinates, boundary coordinates and descriptor identities against the source. The two SP3A paths below have compact two-word coordinates at all six nodes, no metadata on either path or boundary nodes, and identical one-word payloads on their three interior links.

### SP3A 230414 ↔ 230542: length jumps over 28

Stored prefix is `[4263, 9639, 28]`; the compatible angular target is 102. Interior payloads are `[366]`, `[366]`, `[366]`. Interior native vectors are:

```
(-7,20), (-1,2), (-2,0)
```

Immediately below `s = 3/2`, nearest integer edge lengths are `[22,2,3]`, totalling **27**. At `s = 3/2`, two components change together and the lengths become `[23,3,3]`, totalling **29**. The target **28 never occurs**. Monotonicity extends this particular length rejection beyond the search window to every nonnegative shared coefficient.

This is a direct obstruction to the current per-edge integer pipeline. It cannot be repaired by choosing a more precise constant cosine value. Different rounding/aggregation, different geometry, or another input must be tested.

### SP3A 146962 ↔ 147014: length fits, angle cannot

Stored prefix is `[4327, 10498, 18]`, with unique angular target **183**. The three interior payloads are all `[387]`.

Length 18 is possible only for `3/2 <= s < 17/10` within the tested domain. Exhaustive enumeration gives six vector states. Their angular totals are **194 or 195**, never 183. This rejects a coefficient adjustment for the joint target under the current heading rules.

### AU0A: individually feasible paths require disjoint scales

In block 111468, path 111866 ↔ 112732 permits `[61/60, 497/488)`, while 127058 ↔ 127160 permits `[49/48, 35/34)`. The intervals do not overlap. Both paths happen to match the 0.25 varying-latitude candidate, illustrating why a representative block scale cannot automatically replace per-edge inputs.

### FR9N and NL10 remain discriminating controls

FR9N 356244 ↔ 360920 permits `[9/8, 7/6)` for its target `(185,186)`. Its stored block scale is `36727/32768`, below the interval's lower bound `36864/32768`. NL10 534978 ↔ 535292 permits `[17/18, 19/20)` for `(98,26)`, and its stored scale `31105/32768` lies inside.

Target-conditioned ±0.49-unit precision witnesses also exist for both new SP3A cases using the unchanged 0.25 native integer pipeline before coordinate rounding. They resnap exactly to the raw stored coordinates and pass an independent arithmetic check. As in 0.25, these demonstrate compatibility only: they are not recovered source positions or evidence that the vendor used this processing order.

## Reproducibility

```
python3 work/coefficient_probe.py > outputs/coefficient-constraints-v26.log
python3 work/header_metric_probe.py > outputs/header-metric-v26.log
sh explorer/test-vector-metrics.sh > outputs/vector-metric-audit-v26.log 2>&1
python3 work/coefficient_context_probe.py > outputs/coefficient-context-v26.log
python3 work/verify_vector_metrics.py > outputs/vector-metric-verification-v26.log
sh explorer/test-geometry-inputs.sh --metric > outputs/geometry-input-audit-v26.log 2>&1
python3 work/metric_counterexamples.py > outputs/metric-counterexamples-v26.log
python3 -m unittest discover -s work -p test_coefficient_constraints.py
sh explorer/test.sh
sh explorer/build.sh
```

The raw-case selection is stored in `work/geometry-input-selection-v26.json`, bound to the source reports by SHA-256. Seven focused Python tests include full small-path event enumeration, breakpoint ties, reversal, empty lengths, zero headings and the simultaneous 27→29 jump. Swift tests cover source examples, midpoint order, changed latitude and malformed bounds. Whole-disc header reconstruction, independent coefficient verification, raw counterexample checks, the existing synthetic suite and the rebuilt app pass.

## Exact next work

1. **Start with SP3A's two three-link obstructions.** Establish which rounding/aggregation or geometry inputs can produce length 28 and angular target 183 without using stored quantities to choose an answer. The raw one-word payloads and metadata-free nodes sharply limit inline explanations. The two cases distinguish a length-stage failure from a heading-stage failure.
2. **Seek independent precision evidence.** Inspect companion/duplicate geometry or other source associations for pre-storage coordinates or per-link measurements. The current subcell witnesses leave this possible, but cannot prove it. A role for the block scale in rendering or another calculation needs its own evidence.
3. **Keep the validated header dependency in the future writer.** Changing block latitude bounds requires regenerating this field with midpoint flooring before cosine. This two-byte generator is complete for the admitted scope; general local costs, junctions, mixed coefficients and exponent selection are not.

Phase 1 remains active. One additional header field and its inverse are now established; the general geometry-to-cost pipeline is still blocked by the retained counterexamples.
