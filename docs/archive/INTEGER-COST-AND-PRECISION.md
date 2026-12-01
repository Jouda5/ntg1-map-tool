# Integer cost residuals and shared-vertex precision — analysis 0.24

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

September 15, 2026. Continues the [implementation plan](IMPLEMENTATION-PLAN.md) after [analysis 0.23](JUNCTION-PAIR-ARITHMETIC.md).

Follow-up: [analysis 0.25](INTEGER-GEOMETRY.md) tests geometry-derived integers directly. Native-unit vector, length and absolute-heading rounding matches both inputs on 89,660 / 126,050 fresh records, and joint subcell witnesses cover all ten short physical controls. This does not complete the input derivation; the bounds below retain their stated rounding-order assumptions.

The main advance is an exact **conditional integer relationship** between the two stored local quantities. It passes all 122,054 eligible records in 48 fresh members. A limited decoder returns the compatible integer angular residual, retaining ambiguity, and a limited packer regenerates costs from supplied integer inputs and a specified exponent. Deriving those integers from geometry is still unresolved.

Separately, shared-vertex bounds reject coordinate rounding alone for selected length failures. Raw junction inspection clarifies why a reverse greedy branch does not necessarily imply multiple simple graph paths.

## Integer arithmetic contract

For the supported subset, define:

- `L`: the third quantity, with source exponent **zero**, so its decoded integer is the stored word itself.
- `w`: the common primary-table coefficient across all interior links.
- `a`: the common auxiliary-table coefficient across interior and both boundary links.
- `C`: the expanded second quantity, with source exponent `e` and step `q = 4**e`.

There is a nonnegative integer `A` satisfying:

```
C <= w*L + a*A < C + q
packedCost = (e << 12) | floor((w*L + a*A) / q)
```

The compatible integer interval is:

```
A_min = max(0, ceil((C - w*L) / a))
A_max = floor((C + q - 1 - w*L) / a)
```

An empty interval rejects the relationship. A singleton gives one compatible angular residual; a wider interval remains ambiguous. `A` is inferred from stored quantities, **not independently recovered from the coordinates**. Its approximate correspondence with summed absolute turns motivates the angular interpretation, but its exact geometric kernel and units are not yet decoded.

Scope is checked explicitly in the fresh source audit: a topology-forced nonempty path, no side links at any path node after excluding interior/boundary links, constant interior primary coefficient, common auxiliary coefficient, and zero third-word exponent. Boundary lengths remain excluded from the interpretation. The audit derives side absence from complete graph incidence and checks the previously decoded summary sentinel as a consistency check.

The packer requires the exponent as input, rejects overflow or an unrepresentable mantissa, and does not choose a canonical exponent. Mixed coefficients, side junctions, branching paths and quantized third quantities are outside this primitive's contract.

## Exact source matches on fresh members

The 48 fresh members use sorted detailed-member index modulo 61 equal to 21, excluding prior local-quantity cohorts and the current raw-inspection members. The choice was frozen before numerical evaluation. FR9N, NL10 and IT4U are separate regressions. The source audit verifies all nine vendor MD5 files, complete geometry, and cost-table reconstruction.

| Cohort | Eligible directional records | Floor-compatible | Unique integer residual | Ambiguous interval |
|---|---:|---:|---:|---:|
| Existing discovery | 48,656 | **48,656** | 46,826 | 1,830 |
| Fresh only | 122,054 | **122,054** | 118,946 | 3,108 |
| Fresh + regressions | 131,952 | **131,952** | 128,748 | 3,204 |

All compatible intervals' endpoints regenerate the exact source cost word. There are **zero failures** in these scoped samples. The reconstruction follows from the integer inequality; its nontrivial evidence is that every eligible source value admits a compatible nonnegative integer. It is not independent validation of a geometry-to-cost generator.

Fresh scope: 201,492 longer records; 57,057 stop at branches, leaving 144,435 forced paths. Sequential exclusions remove 777 with nonzero length exponent, 2,394 with side links, and 19,210 with mixed coefficients. The remaining 122,054 are all evaluated. These samples are not whole-disc coverage and reciprocal directions are not independent physical paths.

Other final packing policies fit substantially fewer fresh records under the same integer-input assumption:

| Policy | At least one compatible integer residual |
|---|---:|
| Floor | **122,054 / 122,054** |
| Nearest, half upward | 63,728 / 122,054 |
| Ceiling | 15,390 / 122,054 |

All inferred ranges stay within the broad `180 × numberOfTurns` envelope. That is a sanity check, not a decoded heading algorithm.

## FR9N and NL10 now have precise integer targets

Both paths have one-word interior payloads `[354]`, expanding to `0x010110c4`, with primary coefficient 100 and auxiliary coefficient 181.

| Path | Stored integer length | Inferred integer angular residual | Unpacked integer cost | Stored expanded cost |
|---|---:|---:|---:|---:|
| FR9N 356244 ↔ 360920 | 185 | **186** | `100*185 + 181*186 = 52,166` | 52,160, step 16 |
| NL10 534978 ↔ 535292 | 98 | **26** | `100*98 + 181*26 = 14,506` | 14,504, step 4 |

FR9N's observed chord length is 178.429 and observed turn sum is 140.583 degrees. NL10's are 103.416 and 26.753. The remaining target is therefore to derive the integer pair `(185,186)` or `(98,26)` from actual source geometry/build rules. Merely reading `A` back from the stored cost does not solve that task.

The analysis-only Swift primitive tests changed inputs: increasing FR9N's angular input from 186 to 187 changes its preserved-exponent cost word from 11452 to 11463. This validates the conditional arithmetic inverse, not permission to regenerate other dependent fields or publish a modified disc.

## Shared vertices give stronger precision bounds

Earlier independent-edge bounds let the same vertex move differently for each incident edge. This analysis instead uses one position per vertex, initially within `±0.5` native X/Y units.

For a fixed positive metric, total path length is convex in all vertex coordinates. A maximum is attained at cell corners. Four-state dynamic programming computes the maximum over complete corner chains, respecting shared vertices. A lower bound comes from feasible unit vectors in the norm's dual representation: their linear objective is minimized exactly over every vertex cell.

To enclose the original varying-latitude metric, the lower and upper calculations use minimum/maximum horizontal scale over all possible edge mean latitudes. An explicit outward numerical margin is added. These are numerical enclosures checked with an independent implementation, not a formal interval-arithmetic proof.

| Physical path | Stored length | Shared half-cell length enclosure | Rejected single final packing policies |
|---|---:|---:|---|
| FR9N 356244 ↔ 360920 | 185 | **175.3751 … 184.0911** | Floor, nearest |
| NL10 534978 ↔ 535292 | 98 | **102.1075 … 105.2320** | Floor, nearest, ceiling |
| NL10 547918 ↔ 548176 | 72 | **67.7995 … 71.8544** | Floor |

FR9N's upper bound is below 184.5, so nearest rounding cannot produce 185; ceiling remains possible in this particular test. For NL10 534978, even doubling the coordinate-cell radius to **one full native unit** leaves a lower bound of **100.7991**, above the entire floor interval `[98,99)`, nearest interval `[97.5,98.5)`, and ceiling interval `(97,98]`.

These reject an unrounded chord sum followed by one final packing operation under the stated metric and coordinate cells. They do **not** exclude rounding each segment, a different metric, original geometry outside those cells, or other preprocessing. Adding curve points alone cannot shorten the fixed-metric NL10 chord sum.

Flooring each observed edge length happens to produce NL10's 98 exactly, but produces only 170 for FR9N, versus stored 185. It is a useful discriminating control, not a general solution. The report retains floor/nearest/ceiling per-edge totals separately from the geometric bounds.

The bounds cover 28 directional records: the 20 short-path records retained in 0.23 and the eight older length failures. Six reject final floor packing, four reject nearest and two reject ceiling. Those counts include reciprocal duplicates. The older four physical length-failure pairs remain compatible with these necessary bounds; overlap is not proof that one latent path satisfies all stored quantities.

## Raw junction ordering and path evidence

The verified raw export contains 92 selected cases from 33 existing members: all 51 maximum-versus-last-descriptor cases, the 31 fresh equal-reciprocal changes, DE1W regressions and the 20 short records, deduplicated where categories overlap. This is a regression/discovery inspection, not another fresh audit.

Every path node's physical descriptor sequence is independently parsed from its raw words and compared with the full incidence list. One-hop local-reference targets and reciprocal payloads are exported; 224 incident-relationship checks pass. Python independently re-reads **547 distinct selected node records and backlinks** from the ISO.

The key AU06 394042 → 395586 and CH14 220194 → 220122 nodes have no metadata. Twelve selected destination nodes do have metadata; their existing packed-pair candidate parses, but ordinal semantics remain unknown. Identical pair patterns occur in both equal- and unequal-reciprocal cases, so metadata presence or that pattern alone does not explain coefficient selection. No new legal-turn meaning is assigned.

All **92 cases have a unique simple graph path after removing both boundary links**, including 39 with asymmetric costs. The certificate follows the chain backward from its leaf: each internal node has degree two, so any simple path to the leaf must use that chain. Seventy-two cases still report a branch when the older greedy tracer starts from the other endpoint. A branch at the start therefore does not demonstrate a second simple path.

This qualifies the interpretation of the 0.19 greedy-trace result. It does not establish vendor legality, permitted repeated-node walks, or that the vendor applies these boundary exclusions. Production path selection is unchanged.

Conservative half-cell bounds on the final turn make every selected reciprocal cost difference compatible with the v23 pair-coefficient correction under the additional shared-simple-path/symmetric-baseline assumption. No difference is rejected by that test. Because the two incident vectors' uncertainty is relaxed, compatibility is not a simultaneous geometry witness or proof of the junction algorithm. Ordering and general junction semantics remain open.

## Implementation and reproducibility

- `explorer/Sources/IntegerLocalCosts.swift`: guarded integer residual interval and preserved-exponent cost packer.
- `explorer/Sources/IntegerCostAudit.swift`: independent fresh-source audit and all eligible records.
- `work/integer_cost_probe.py`: discovery, independent inequality/packing checks and alternative packing controls.
- `work/shared_vertex_bounds.py`: corner-chain maximum and feasible-dual lower bound.
- `work/precision_ordering_probe.py`: raw node order, local relationships, path certificates and precision tests.
- `work/verify_precision_ordering.py`: source-byte recheck, reverse dynamic program, dual verification and retained-case counts.

```
python3 work/select_precision_ordering.py
sh explorer/test-geometry-inputs.sh --ordering > outputs/geometry-input-audit-v24.log 2>&1
python3 work/precision_ordering_probe.py > outputs/precision-ordering-v24.log
python3 work/verify_precision_ordering.py
python3 work/integer_cost_probe.py > outputs/integer-cost-discovery-v24.log
sh explorer/test-integer-costs.sh > outputs/integer-cost-audit-v24.log 2>&1
python3 work/integer_cost_probe.py --verify
python3 -m unittest discover -s work -p test_shared_vertex_bounds.py
python3 -m unittest discover -s work -p test_precision_ordering.py
python3 -m unittest discover -s work -p test_integer_cost_probe.py
```

The integer audit uses the frozen `work/integer-cost-selection-v24.json`. Twelve new Python tests and Swift integer-cost self-tests pass. Independent checks cover all 131,952 fresh/regression integer records, the retained length enclosures and raw node bytes. Reports are under `outputs/` with `integer-cost-*-v24.json` and `precision-ordering*-v24.json` names. No source image/map or production Explorer behavior is changed.

## Exact next experiment

1. **Derive the integer pair before packing.** Use the unique residuals as observed targets, retaining all ambiguous ranges. Start with FR9N `(185,186)`, NL10 `(98,26)`, and the other short pairs. Test fixed arithmetic pipelines for per-edge distance, heading and turn accumulation against both integers, then broader stored-vertex controls. Separate integer vector conversion, norm calculation, per-edge rounding and final accumulation. Do not infer a kernel merely because its packed cost meets the former 5% tolerance, and do not use the target cost to choose a heading.
2. **Test joint geometry feasibility only where it answers a specific hypothesis.** Ordinary nearest-cell precision plus a single final length packing is already rejected for the highlighted fixtures. Any latent-coordinate experiment must include the proposed per-edge rounding and satisfy length and angular targets simultaneously. A fitted coordinate set is only a feasibility witness; independent duplicate geometry or source fields are needed to claim recovered precision.
3. **Extend the arithmetic contract carefully.** Quantized third-word lengths, mixed primary coefficients and junctions need separate integer constraints. The 92 raw ordering cases and 31 equal-reciprocal controls remain the starting set for explaining descriptor order. Use another fresh cohort before promoting an extension.

Phase 1C continues. Phase 1E gains a conditional integer cost packing primitive, while exact geometry-derived inputs, new-value exponent choice and the general cost writer remain unresolved.
