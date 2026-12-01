# Coordinate precision does not complete the cost formula — analysis 0.28

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

**The frozen 0.25 integer geometry rule still fails even after admitting continuous coordinate-rounding uncertainty in both axes.** Three source-checked FI2G paths exclude every vector sequence in a conservative half-cell enclosure. This rejects coordinate quantization alone as a complete explanation under that rule. It does not identify the vendor's replacement arithmetic or prove that particular original coordinates are absent.

This continues [analysis 0.27](GEOMETRY-PRECISION-DIAGNOSTICS.md) and Phase 1 of the [implementation plan](IMPLEMENTATION-PLAN.md). All source images and recovery maps remain read-only. The only Explorer source change adds a `--precision` mode to the analysis exporter; no candidate costs or invented coordinates enter the app.

## Complete screen of the retained failures

The input is the existing v25 audit, not a new untouched validation cohort. Reciprocal geometry and quantities are checked before counting physical paths. The 38,388 directional failures comprise 19,194 physical paths, including 18,195 from the cohort originally labelled fresh and 999 regression paths.

Hypothesis: each stored vertex may vary continuously by ±0.5 native units in X, with Y fixed, before the unchanged native integer vector/norm/heading calculation. The first screen deliberately allows adjacent edges to choose their endpoint positions independently. This enlarges the feasible set: rejection proves that a shared-vertex solution is impossible, while acceptance is only a necessary condition.

| Reused cohort | Physical failures | X-only rejected | Survive necessary test |
|---|---:|---:|---:|
| v25 fresh | 18,195 | 55 | 18,140 |
| Regression | 999 | 1 | 998 |
| Total | 19,194 | 56 | 19,138 |

Every path was evaluated, with **zero skipped or unsupported cases**. The longest has 87 interior links. The maximum dynamic-programming dictionary contains 259 `(heading,length)` keys, with reachable angular totals represented by bitsets. Ten paths admit a zero-vector alternative, but all ten survive; no rejection depends on how a zero heading would be handled.

The 56 rejected paths were then tested with **both X and Y variable** inside closed half-unit cells. Fifty-three survive the enlarged necessary test; three fail. Since the X-only cells are contained in the two-axis cells, repeating the necessary two-axis test on the other 19,138 paths would not yield a rejection. This containment is not evidence of a shared geometry witness for those paths.

Fixed-point rational cosine bounds generate component enclosures. A separate implementation uses directed 60-digit Decimal bounds, independently certified π and heading bins, and a backward bitset traversal. It reproduces every X-screen outcome, target-limited angular set, length bound and option count; it also verifies all 56 two-axis cases. The checks include 8,609 small Cartesian enumerations in the X audit and 24 in the two-axis audit.

## Small X-only obstruction: DE3X

`ED722_DE3X_1.xac`, descriptors **92434 ↔ 92466**, has three interior links, source prefix `[4263,7876,207]`, primary weight 63 and auxiliary factor 77. The source lattice admits only `L=207, A=27`.

Under X-only half-cell variation, all three interior lengths remain `[34,70,103]`. At length 207 the complete angular set is:

```
26, 28, 29, 30, 31, 32, 33, 34
```

The required 27 is absent. All 243 relaxed vector combinations were independently checked.

A shared-vertex **Y-only** witness within ±0.49 changes the final boundary vector from `(1,10)` to `(1,11)`, retaining the three interior lengths. Its turns become `[7,7,12,1]`, giving 27. The resulting cost is `63*207 + 77*27 = 15120`, which reconstructs source word 7876 at exponent 1. The witness resnaps to the source coordinates. It is a constructed possibility, not decoded precision.

The six vertices have no node metadata. Unlike the earlier SP3A cases, the interior attributes here share the opaque list `[49959,49682,667]`; the first payload owns it and subsequent one-word payloads reference it. This list has not been interpreted as geometry.

Together with SP3A, DE3X shows that a single-axis missing-precision explanation is insufficient: the SP3A cases reject Y-only variation, whereas this DE3X case rejects X-only variation under the same candidate.

## Three counterexamples survive neither-axis restriction

All three two-axis exclusions occur in `ED722_FI2G_1.xac`:

| Descriptor pair | Interior links | Source L | Required A | Complete relaxed A set at source L |
|---|---:|---:|---:|---|
| 234462 ↔ 234578 | 5 | 265 | 410 | 261–270, 297–306, 315–324, 351–360 |
| 239700 ↔ 240928 | 5 | 778 | 142 | 134–138, 140 |
| 285148 ↔ 285918 | 8 | 667 | 225 | Every integer 241–324 |

These are full angular sets at the required length, not just values below a search cutoff. The independent vector relaxation includes every allowed continuous shared-vertex configuration. None of the three enclosures permits a zero vector.

The largest gap, 234462 ↔ 234578, has these source vertices, including the two outside boundary endpoints:

```
(1973541,7161209)
(1973625,7161289)
(1973649,7161301)
(1973650,7161299)
(1973753,7161350)
(1973948,7161359)
(1973985,7161374)
(1974012,7161400)
```

Even all relaxed combinations reach at most A360, below the source's A410. No choice of grid resolution or better shared-vertex search can overcome this enclosure.

### Raw source checks and scope

The strict Swift exporter re-admitted the source through all nine vendor MD5 checks. Python independently re-read **45 raw node records and backlinks across 12 directional cases**: DE3X, both SP3A regressions and the three FI2G pairs. It checked coordinates, descriptor paths, prefix words and attribute-table weights against the v25 records.

For FI2G:

- All 18 interior links have one-word payloads: `[387]`, `[354]` or `[358]` throughout their respective paths. They have no scalar, pair, list, local tail or shared-payload reference supplying extra interior geometry.
- All 27 path and boundary vertices have no metadata or node tails. The first two paths use compact two-word coordinates; the third uses extended three-word coordinates. This is not exclusively a compact-coordinate case.
- The first and third paths contain very short interior vectors, but the second does not: its shortest native-candidate interior length is 30. Tiny-segment handling alone cannot explain all three.
- The first two paths lie entirely in vector block 230732, whose Q15 scale is 21816. The third lies entirely in block 261788, scale 21776. No cross-block join occurs along these paths or their boundary vectors.

A separate control also permits a **common translation of the one-unit coordinate cells by up to ±0.5 native units per axis**, covering nearest, floor and ceiling conventions. Translation cancels in vector differences; its effect on latitude-dependent scale is enclosed separately. Every FI2G angular set remains unchanged. Merely changing the storage cell's rounding origin therefore does not fix these counterexamples under the frozen kernel.

This does not exclude nonstandard geometry inputs, omitted shape information, different arithmetic or a different meaning/aggregation of the quantities. The angular targets themselves are conditional on the established-in-scope integer cost decomposition.

### A universal extra positive penalty is also insufficient

Keep the current primary/auxiliary weights, stored length and candidate angle interpretation. For the first two paths, even the maximum admitted angle leaves the raw cost at least **9,046** and **348** below the source interval's lower endpoint. They would require a positive correction under this contract.

The third requires the opposite sign. Its minimum admitted A241 gives `189*667 + 181*241 = 169684`, already above the entire stored cost interval `[166784,166848)`. Adding a nonnegative junction or turn penalty cannot explain all three. This rejects that simple extension, not arbitrary conditional or signed cost rules.

## Shared-vertex continuous solver

An independent-edge screen is intentionally permissive. The new `shared_x_precision.py` retains the reachable interval of the actual shared X offset at each successive vertex, indexed by heading, accumulated length and angular total. It merges interval unions without erasing open/closed boundaries.

The cosine coefficient is bounded rather than replaced by a fitted rational midpoint:

- An outer preimage includes all coefficients in the certified interval; an empty outer result proves rejection.
- An inner preimage guarantees the selected rounded vector for every coefficient in that interval; a reconstructed rational path is a witness.
- Resource limits and unresolved coefficient-boundary cases are explicitly inconclusive.

On the first **1,000 lexicographically selected fresh-cohort three-interior-link paths that survived the relaxed X screen**, all 1,000 admit shared continuous X witnesses. Both SP3A controls also admit witnesses; DE3X is rejected. Closed half-unit cells are used for the rejection scope. All **1,002 witnesses** separately resnap to the source and reproduce the frozen binary64 calculation, with a minimum certified projected-component margin above 0.000114 from a rounding boundary.

This prefix is reused and nonrepresentative. No universal X-only rule follows; the 55 fresh X-only rejections remain. The selected chains have no repeated coordinate pairs; graph-wide constraints between different relationships are not inferred. The solver's synthetic tests include a case accepted by independent edge choices but rejected when shared endpoints are enforced.

## Reproduction and checks

```
python3 work/x_precision_screen.py > outputs/x-precision-screen-v28.log
python3 work/verify_x_precision_screen.py
python3 work/xy_precision_screen.py > outputs/xy-precision-screen-v28.log
python3 work/verify_xy_precision_screen.py
sh explorer/test-geometry-inputs.sh --precision > outputs/geometry-input-audit-v28.log 2>&1
python3 work/precision_counterexamples_v28.py > outputs/precision-counterexamples-v28.log
python3 work/fi2g_context_probe.py
python3 work/shared_x_precision.py --screen-input outputs/x-precision-screen-v28.json --screen-limit 1000 --closed-cells --stop-first-shared-rejection > outputs/shared-x-precision-v28.log
python3 work/verify_shared_x_precision.py
python3 -m unittest discover -s work -p test_x_precision_screen.py
python3 -m unittest discover -s work -p test_xy_precision_screen.py
python3 -m unittest discover -s work -p test_shared_x_precision.py
python3 -m unittest discover -s work -p test_precision_counterexamples_v28.py
```

Twenty-two focused tests pass: seven X-screen, three two-axis, nine shared-vertex and three raw-counterexample/cell-origin checks.

Reports under `outputs/` bind their inputs and algorithms by SHA-256. `precision-counterexamples-v28.json` retains full raw-source provenance, the DE3X witness, complete FI2G angular sets and cell-origin controls. The corresponding X, XY and shared-X verification reports retain independent checks. `fi2g-context-v28.json` retains both source block headers, all outer-incidence fields, five neighboring controls and necessary signed cost-correction intervals; its probe independently re-read all 139 exported FI2G node records. Existing v25–v27 reports and hypotheses remain frozen.

## Exact next experiment

Start with the three FI2G counterexamples, prioritizing **234462 ↔ 234578** for its 50-degree gap and **239700 ↔ 240928** as the control without a tiny segment. Revisit the geometry/heading inputs and quantity aggregation together; neither half-cell coordinate recovery nor a blanket nonnegative penalty can complete the present formula.

Use the structurally associated neighboring summaries as local controls: **233884 ↔ 234484**, **239830 ↔ 239898**, **285214 ↔ 288432**, **285958 ↔ 286168**, and **286114 ↔ 286260**. Export their raw paths and compare incidence, attribute selection, turn contributions and source quantity intervals before testing a replacement stage. These associations come from decoded outer-junction incidence, not a cost-selected path. A new rule must explain the opposite-sign FI2G discrepancies and retain the exact neighboring control, **286114 ↔ 286260**.

Do not enlarge cells per case, infer original positions from target costs for production, or promote a tolerance fit. Phase 1 remains active; no complete geometry-to-cost generator is established.

## Subsequent foundation checkpoint

[V90/v91](FI2G-FOUNDATION-CONTEXT.md) completes the full eight-path FI2G audit without a new quantity input. Phase 1 remains evidence-gated. [V92/v93](LOCAL-MODE-OCCUPANCY.md) then tests Phase 2 mode generation and excludes degree-only inputs; the live plan now selects complete mode-independent chain/context work. Earlier next-task text is historical.
