# Side-link minimum field and FR9N inspection — analysis 0.22

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

Follow-up analysis 0.23: [pair categories and fixed arithmetic](JUNCTION-PAIR-ARITHMETIC.md) tests the next junction coefficient hypothesis and rejects a family of FR9N heading-grid explanations. This minimum-field decoder remains valid; current next tasks are in the follow-up and implementation plan.

The DE1W counterexamples reveal a new numerical field relationship: the first summary word's low three bits store **one less than the minimum low-three-bit attribute value among side links**, or **7 when there are no side links**. The relationship passes a separate 47-fresh-plus-four-regression audit. It explains the DE1W field values; it does not complete their cost calculation.

This continues [JUNCTION-COSTS.md](JUNCTION-COSTS.md) and Phase 1 of the [implementation plan](IMPLEMENTATION-PLAN.md). A limited decoder and inverse have been added to the analysis toolkit. Production Explorer and the source images are unchanged.

## What the DE1W bytes show

Both DE1W exceptions are four-incidence junctions without extra node metadata. After excluding the arriving path edge and target boundary edge, their two side links have attribute low-three-bit values **3 and 4**:

| Reference | Side-link descriptors | Side values | Stored summary code |
|---|---|---|---:|
| 110378 → 110222 | 110694, 110236 | 3, 4 | 2 |
| 223612 → 223530 | 223746, 223548 | 3, 4 | 2 |

The stored code is `min(3,4) - 1 = 2`. In the earlier FR65 and FR01 examples, the single side link has value **6**, so the stored code is **5**. Paths without a side link use **7**.

Consequently the analysis-0.21 use of `auxiliary[rawSummaryCode]` is not justified as a direct lookup of this minimum attribute value: its representation is biased by one. The previous candidate remains a historical numerical experiment, not a known vendor generation rule.

The source exporter retains the complete node words, physical forward/reverse descriptor addresses, all incident payloads and local relationships for these two junctions. Node records are at DE1W member bytes **110214** and **223524**; their ISO addresses are **2422414982** and **2422528292**. All are checked against the verified source.

## Field contract and scope

Given an independently established path, including its source/target boundary links:

1. Collect links incident to its interior-path nodes, including the selected boundary endpoints.
2. Exclude every interior path link and both boundary links.
3. Take the minimum of `expandedAttributeWord & 7` over the remaining side links.
4. Encode that minimum minus one; if the set is empty, encode 7.

```
sideValues = [attribute(sideLink) & 7 for sideLink in sideLinks]
code = min(sideValues) - 1 if sideValues else 7
firstSummaryWord & 7 == code
```

The tested forced walks have no internal branches; their extra incidences occur at the destination. The Swift implementation collects the side-link set over the entire known path, and also compares the reciprocal summary against it. That reciprocal check reuses this same known path: it does not establish a uniquely forced reverse walk through a branch.

The field decodes to numeric values **1–7**, with code 7 representing no side link in the supported data. No side value 0 occurred in these checks. The inverse explicitly rejects a supplied minimum of 0 because its representation is not established. Unknown paths, legal travel, road-category meanings and applicability to all branching summaries remain outside this contract.

## Independent validation

Python discovery uses all 56,924 prior topology-forced paths, independently resolving destination incidences from the retained graph. All **56,924** match, including all **1,306** paths with side links. There are zero field counterexamples.

A separate Swift implementation reopens the ISO with normal strict admission, verifies all nine vendor MD5 files, decodes actual member geometry, checks path incidences, constructs the side-link set and reconstructs the summary word. Its frozen fresh selection uses detailed-member index modulo 61 equal to 13, excluding every prior discovery/local/junction/raw-input cohort. Four regression members are DE1W, FR9N, FR65 and FR01.

| Coverage | Evaluated paths | With side links | Field matches | Exact unchanged summary words |
|---|---:|---:|---:|---:|
| Discovery, 19 tiles | 56,924 | 1,306 | 56,924 | Not this script's inverse check |
| Fresh only, 47 tiles | **159,895** | **2,417** | **159,895** | **159,895** |
| Fresh + regression, 51 tiles | **174,515** | **2,817** | **174,515** | **174,515** |

Every evaluated reciprocal summary also matches. The full audit examines 239,510 longer references; **64,995** stop at branches and remain excluded. Fresh-only coverage is 217,036 references with 57,141 branch exclusions. There are zero mismatches and zero unsupported side-value cases. Counts include directional records and regression overlap, not independent physical routes or whole-disc coverage.

`LocalSideMinimum` in `explorer/Sources/LocalSideMinimum.swift` supplies:

- Checked decoding of the low-three-bit field to an optional numeric minimum.
- Generation from an already established side-link attribute set.
- A limited inverse that changes mask `0x0007` while preserving every other summary bit.

For example, updating `0x1082` to minimum 6 gives `0x1085`; clearing the side set gives `0x1087`. This is not a full attribute editor: other words, relationships or hierarchy structures may need regeneration. The existing production `LocalWideSummaryWord` export remains unchanged; this new primitive is used by analysis tools pending wider integration.

## A decoded field does not solve coefficient selection

Replacing the old cap index with `rawCode + 1` for non-sentinel values was tested on the discovery paths. Keeping the rest of the order-sensitive rule unchanged gives **56,780 / 56,924** tolerance matches, compared with **56,791** for the old raw-code cap and **56,777** for the original continuous formula. These small tolerance differences do not establish an exact cost rule.

The structurally correct field interpretation therefore must not be conflated with the empirical cap formula. The remaining task is to determine how, or whether, this side minimum participates in junction costs and why physical incidence order correlated with earlier asymmetries. No modified cost formula was promoted or adjusted using the new fresh field-validation cohort.

## FR9N: a separate precision/geometry case

The source inspection confirms that FR9N **356244 ↔ 360920** has independently forced paths in both directions with exactly reversed sequences of **24 interior links**. The stored cost is **52,160** in both directions, and the stored length is **185**. There are no side links, agreeing with summary code 7.

All 24 interior payloads are the single word **`[354]`**, selecting expanded attribute `0x010110C4`. There is no scalar, pair/list extension or local tail in them. None of the interior or boundary nodes has extra metadata. Those specific local storage areas therefore do not contain hidden per-edge shape or heading extensions. This does not exclude other sections or pre-encoding information.

In the same fixed local metric used by analysis 0.20:

- Interior chord sum: **178.4290 m**, versus stored 185.
- Individual interior segments: **6.0123–9.1772 m**.
- Total absolute heading changes, including boundary transitions: **140.5826 degrees**.
- Candidate cost: **43,288.35**, leaving **8,871.65** unexplained units.

The uniform auxiliary factor is already 181, so the prior upward destination-junction adjustment does not apply. A hypothetical half-native-unit coordinate cell produces very broad relaxed bounds: **143.49–213.74 m** for length and **14,349.06–153,648.77** for cost. Both stored values lie inside. Those bounds relax shared-point dependencies and are only necessary feasibility tests; they neither recover original coordinates nor prove coordinate rounding caused the discrepancy.

The short, densely sampled segments make this a useful input-precision fixture. It remains unresolved and must not be “fixed” by choosing new coordinates to fit its stored quantities.

## Reproduction and checks

```sh
sh explorer/test-geometry-inputs.sh --junction > outputs/geometry-input-audit-v22.log 2>&1
python3 work/junction_context_probe.py > outputs/junction-context-discovery-v22.log
python3 work/junction_cases_probe.py
sh explorer/test-side-minimum.sh --self-test
sh explorer/test-side-minimum.sh > outputs/side-minimum-audit-v22.log 2>&1
python3 work/verify_side_minimum.py
```

Selection files are `work/geometry-input-selection-v22.json` and `work/side-minimum-selection-v22.json`. The latter records hashes of ten exclusion reports. Source hashes and addresses are retained in the derived outputs:

- `outputs/geometry-input-fixtures-v22.json`
- `outputs/junction-context-discovery-v22.json`
- `outputs/junction-cases-analysis-v22.json`
- `outputs/side-minimum-validation-v22.json`
- `outputs/side-minimum-verification-v22.json`

The Swift field tests cover concrete DE1W/FR01 values, all representable minima, changed-field preservation, the absent-side sentinel, multiple-side minima and invalid/zero inputs. Independent Python verification checks report totals, field arithmetic in exported examples, raw regression cases and FR9N's reversed descriptor sequence. All checks pass. Source ISOs and recovery maps remain read-only; no production app rebuild or cost writer was added.

## Next work

Separate the two remaining investigations:

1. **Junction costs:** use the decoded side minimum to compare full incident context across equal-minimum junctions with differing cost asymmetry. Treat the order/cap heuristic as unproven; test a new rule on a new cohort rather than recycling this field-validation sample as untouched evidence.
2. **FR9N precision:** compare a fixed set of distance/heading arithmetic models on the intact minimal-payload path and matched short-segment controls. Distinguish possible original-coordinate precision from integer arithmetic, and avoid fitting vertex positions as a supposed decoder result.

The low-three-bit field is a completed partial decoding/inverse milestone. Phase 1's complete quantity rule, exact arithmetic and production writer gates remain open.
