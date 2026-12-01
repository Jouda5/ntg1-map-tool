# Geometry arithmetic and missing precision — analysis 0.27

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

Follow-up: [analysis 0.28](COORDINATE-CELL-LIMITS.md) completes the planned broader X-only screen, adds shared-vertex continuous solving, and finds three source-checked FI2G cases that also reject both-axis half-cell uncertainty. The experiments below remain frozen; the implementation plan records the new arithmetic/input blocker.

Phase 1 follow-up to [the block-scale analysis](VECTOR-METRICS.md), using the verified `mbndvdca-entg1v19.iso`. Source files remain read-only. This analysis narrows the remaining input/arithmetic problem; it does not establish a complete quantity generator.

## Small counterexamples distinguish length from heading

The diagnostic set contains 14 physical paths: the six raw 0.26 cases and ten earlier short controls, with two overlaps. Both directions are evaluated. These are reused cases, not untouched validation. The integer angular targets remain conditional on the 0.24 cost lattice and the admitted uniform-coefficient subset.

For the two SP3A paths, replace nearest projected-X magnitude with ceiling, retain native integer Y differences, round Euclidean edge lengths to nearest integers, and round absolute headings to nearest degrees:

| SP3A descriptor pair | Source `(L,A)` | Ceiling-X prediction |
|---|---:|---:|
| 230414 ↔ 230542 | `(28,102)` | `(28,102)` |
| 146962 ↔ 147014 | `(18,183)` | `(18,187)` |

This resolves both selected length discrepancies but fails the second angular target. It is an arithmetic control, not a promoted replacement for the 0.25 candidate.

A stronger certificate allows **every heading independently to choose floor or ceiling**, rather than requiring one rounding policy throughout. On 146962 ↔ 147014 the angular envelopes are:

| Projected X input | Minimum A | Maximum A |
|---|---:|---:|
| Unrounded | 191 | 197 |
| Magnitude floor | 190 | 196 |
| Magnitude nearest | 198 | 204 |
| Magnitude ceiling | 184 | 190 |

All exclude 183. The unwrapped headings retain turn signs `+, −, +, +`, so the total has the exact expression

```
A = -h0 + 2*h1 - 2*h2 + h4
```

The middle heading `h3` cancels. The coefficient vector `[-1,2,-2,0,1]` supplies a direct extremum certificate, independently checked against all combinations. For 230414 ↔ 230542 the headings remain monotone and `A = h4 - h0`; changing interior headings alone cannot change that total.

The envelope includes ordinary floor, ceiling, nearest and truncation when converting between signed/unsigned angles and east/north origins. It deliberately excludes biased negative truncation such as `int(angle + 0.5)`, which can fall outside floor/ceiling. That behavior was tested separately, including calculations in the source's physical descriptor orientation.

## Bounded arithmetic families rejected

All labelled controls and factorized predictions, including failures and duplicate models, are retained.

| Family | Labelled controls | Scope | Result |
|---|---:|---|---|
| Native vector/length/heading stages | 2,112, including 528 with the same vector model for length and angle | 14 physical paths, both directions | None solves both SP3A cases; best 11/14 |
| Stored-orientation signed arithmetic | 300 | Six source-addressed physical paths | None solves both SP3A cases |
| Octant arctangent lookup | 1,008 | 14 physical paths, both directions | None produces SP3A 146962's angular target; best 11/14 |
| Angles from rounded norms and dot products | 324 | 14 physical paths, both directions | Neither SP3A angular target appears; best 1/14 |

The first family covers raw/floor/nearest/ceiling X magnitudes; per-edge versus final length rounding; per-turn versus final angular rounding; signed/unsigned headings; cardinal origins; and biased truncation. Its enlarged cross-product also allows length and heading to use different vector conversions.

The lookup family quantizes octant slopes at 8, 16, 32, 64, 128, 256 or 1,024 bins, with floor/nearest bin selection and floor/nearest degree conversion before or after octant reconstruction. This addresses a different mechanism from the previously tested uniform heading grids. Ceiling-X lookup totals can fall below 183, but the retained values still skip 183.

The rounded-norm family evaluates `acos(dot / (roundedNorm1 * roundedNorm2))`. It retains pre-clamp ratios for clamped turns and explicit clamp counts. This differs from `atan2(cross,dot)`, whose heading is independent of norm rounding. It performs poorly; no such rule enters the decoder.

These finite screens reject the stated families on counterexamples. They do not exclude arbitrary lookup tables, other source inputs or pre-storage geometry. No fresh cohort was spent validating a model that already fails its diagnostic cases.

## Independent companion search

The strict source exporter inspected every declared vector section in `.xac` and `.b` members:

- **5,843 members and 66,800 vector-section headers**.
- **12 blocks** whose declared bounds overlap the twelve SP3A path/boundary vertices within ±2 native units in each axis.
- **10,956 nodes** decoded in those blocks, including three higher-level blocks in `ED722_12_3.b`.

Python independently re-read every header, verified block selection and hashes, walked raw node backlinks, and reconstructed coordinates in the selected blocks. The nearby set contains **only the original twelve physical vertices**. There are no additional exact copies or alternative nearby vertices. Five targets have nearby nonidentical nodes, but these are other vertices on the same two original paths, not companion precision.

This eliminates the proposed nearby decoded-vector source for these particular cases. Selection uses declared bounds and the known integer coordinate representation. Unknown formats, non-vector sections, displaced geometry and unknown associations remain outside this conclusion. The search does not prove that original precision is absent from the database.

## Axis isolation: X-only witnesses, continuous Y-only exclusion

The follow-up keeps the **unchanged 0.25 native integer pipeline** and asks which missing coordinate component could explain the two small cases. This is a conditional model test, not recovery of original coordinates.

| Allowed latent coordinate changes | 230414 ↔ 230542 `(28,102)` | 146962 ↔ 147014 `(18,183)` |
|---|---|---|
| X only, grid offsets `−0.49, 0, +0.49` | Joint shared-vertex witness | Joint shared-vertex witness |
| Y only, all continuous positions in closed ±0.5 cells | Impossible | Impossible |
| Both axes, grid offsets `−0.49, 0, +0.49` | Joint shared-vertex witness | Joint shared-vertex witness |

Every witness uses one position per shared vertex, reproduces the integer length and angular target together, and resnaps exactly to the source coordinates. For the second path, one X-only witness produces the integer vectors

```
boundary: (32,-3)
interior: (2,6), (7,5), (2,2)
boundary: (-4,14)
```

Its interior lengths are `[6,9,3]` and turns are `[77,36,9,61]`, giving exactly `(18,183)`. These vectors are **target-conditioned constructions**, not independently decoded data.

The Y-only result is stronger than absence on a finite grid. Exact rational intervals enclose cosine and projected X over the entire coordinate cells, including latitude changes. Rounded X stays fixed at `[0,−9,−1,−3,−13]` for the first path and `[32,1,7,1,−4]` for the second. Every possible rounded Y component is enumerated. Endpoint consistency is then relaxed, enlarging the allowed set; failure even in that enlarged set excludes every shared-vertex continuous solution under the candidate.

- **230414 ↔ 230542:** the first heading is 90; the last can only be 189, 193 or 197. A sum of integer circular turn magnitudes has the parity of its endpoint heading difference. Every possible angular total is therefore odd, excluding the even target **102**, regardless of interior changes.
- **146962 ↔ 147014:** the relaxed angular minimum is **185** over all lengths, and **189** among sequences matching length 18. Both exclude **183**.

Each Y-only exclusion checks all 243 relaxed integer-vector sequences. At radius 0.49, the X-only and combined enclosures check 768 and 186,624 sequences per case respectively. Dynamic-programming reachable pairs agree with direct Cartesian enumeration. Machin's identity bounds π; alternating rational Taylor sums bound sine/cosine; exact cross-product intervals certify each proposed half-degree heading bin; integer squared comparisons round norms. Rational singleton coordinate bounds independently certify the selected floating-point witnesses.

**Implication:** within this candidate and nearest-cell hypothesis, varying Y alone is insufficient; X-only variation is sufficient for these two paths. It does not prove that the vendor used hidden X precision, that Y was already quantized, or that the same explanation works across the remaining failures. A different arithmetic kernel or another input remains possible.

## Existing totals cannot be deconvolved in this subset

A separate audit paired all 135,948 v25 directional records into **67,974 physical paths**. Cost/length words, weights, factors and angular intervals agree reciprocally. Source-linked first-word flags differ in 627 pairs and are correctly excluded from the quantity comparison.

After pairing, the paths have:

| Additive support | Distinct variables | Shared between physical paths |
|---|---:|---:|
| Interior links | 380,403 | 0 |
| Boundary links | 135,948 | 0 |
| Turns identified by member, incident-link pair and coordinates | 448,377 | 0 |

There is also no interior/boundary overlap. Every retained path has at least three interior links. Reciprocal observations therefore supply repeated totals, not independent overlapping measurements of individual links.

**If** length is an additive per-link quantity, its disjoint sum matrix has rank 67,974 and real nullity 312,429. Even fixing all angular intervals to exact totals would leave real nullity 380,403 for additive per-turn quantities; currently only 66,149 angular intervals are singletons. These are statements about unconstrained additive variables. Integer, nonnegative and geometric constraints can reduce the feasible set; rank alone neither identifies vendor arithmetic nor proves a count of admissible geometries.

The result is scoped to the retained side-free, uniform-coefficient, zero-length-exponent subset. Excluded relationships, short forms and higher-level summaries might provide independent equations. They must be associated structurally before their values can be used.

## Code and verification

Derived reports live in `outputs/`; no production cost rule was changed.

```
python3 work/arithmetic_extension_probe.py
python3 work/verify_arithmetic_extension.py
python3 work/heading_lookup_probe.py
python3 work/verify_heading_lookup.py
python3 work/norm_angle_probe.py
python3 work/companion_precision_probe.py --export
python3 work/axis_precision_probe.py
python3 work/quantity_observability_probe.py
python3 work/verify_quantity_observability.py
python3 -m unittest discover -s work -p test_arithmetic_extension_probe.py
python3 -m unittest discover -s work -p test_quantity_observability.py
python3 -m unittest discover -s work -p test_axis_precision_probe.py
```

Artifacts:

- `arithmetic-extension-v27.json` and `arithmetic-extension-verification-v27.json`: every model, both orientations, stored-direction controls and small heading certificates. The independent verifier reconstructs all 16 SP3A direction/vector envelopes with an alternative projection expression and `acos` headings, and checks all 2,112 model scores.
- `heading-lookup-v27.json` and `heading-lookup-verification-v27.json`: 674 anchor/tie/reversal checks; independently reconstructed 252 length summaries, 2,352 angular summaries and all 1,008 scores.
- `norm-angle-v27.json`: clamping provenance and 2,502 independent angle checks.
- `companion-precision-source-v27.json` and `companion-precision-v27.json`: strict Swift source export and independent Python raw-coordinate verification; all nine vendor manifest checks pass.
- `axis-precision-v27.json`: axis-specific necessary enclosures, exact parity/minimum certificates, shared-vertex witnesses, raw rational bounds and source/code hashes.
- `quantity-observability-v27.json` and `quantity-observability-verification-v27.json`: reciprocal support inventory and independent sorted-posting/rank verification.

Five arithmetic certificate tests, four observability tests and six axis-precision tests pass. Tests include signed-rounding exceptions, integer norm rounding, overlapping synthetic paths that must invalidate the disjointness claim, ambiguous totals, and malformed reciprocal data. Existing v25/v26 reports and their algorithms remain frozen.

## Exact next experiment

1. **Freeze the X-only half-cell hypothesis and screen the retained 36,390 fresh v25 failures with necessary integer-vector enclosures.** Do not fit a scale or widen the coordinate cells per path. Start with the shortest failures and retain the first minimal case that rejects X-only precision; a relaxed feasible result is not a witness or validation. Longer paths may need pruned interval/bitset reachability rather than Cartesian enumeration.
2. **For surviving small cases, require a shared-vertex witness and separate it from recovered input.** The two SP3A witnesses are now regression cases. An absent grid witness must not be reported as continuous impossibility.
3. **Seek an independently associated input once a discriminating case identifies what is missing.** The nearby-vector search and disjoint-summary audit close two specific avenues. Unknown fields, short relationships and higher-level aggregates still require explicit source associations before they can constrain original geometry. No source value may choose coordinates for a production decoder.

The validated Q15 header generator remains available for a future writer. Phase 1's complete quantity rule, original-input interpretation, general junction behavior, mixed coefficients and exponent selection remain open. No new cost formula or inferred coordinates were installed in Explorer.
