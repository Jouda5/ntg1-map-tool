# Junction context and local costs — analysis 0.21

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

Current follow-up: [analysis 0.24](INTEGER-COST-AND-PRECISION.md) inspects the raw ordering cases, tightens precision bounds and validates a conditional integer cost relationship on 48 new members. The implementation plan tracks the remaining geometry-to-integer task.

Analysis 0.23: [pair categories and fixed arithmetic](JUNCTION-PAIR-ARITHMETIC.md) replaces the exploratory summary cap with a separately tested pair-category hypothesis. It selects both DE1W exceptions but leaves exact costs unresolved. That note and the implementation plan contain the current next tasks.

Analysis 0.22: [side-link minimum field](SIDE-LINK-MINIMUM.md) resolves three more summary bits with independent validation and a limited inverse; exact costs remain unresolved.

This continues Phase 1C of the [implementation plan](IMPLEMENTATION-PLAN.md). A destination-junction factor candidate accounts for most of the FR65/FR01 residuals and improves a separate fresh audit. It remains approximate and has explicit counterexamples. No production cost writer or routing interpretation is added.

## FR65's missing angular contribution

FR65 377466 → 196574 ends at a three-link junction. The traced links use auxiliary coefficient **96**, but incident link 377980 uses **181**. The final measured turn is 33.118479 degrees:

```
additional candidate cost = (181 - 96) * 33.118479 = 2,815.0707
old prediction = 30,529.2057
revised prediction = 33,344.2764
stored value = 33,296
```

The remaining discrepancy is −48.28 candidate units. For FR01 103052 → 102668, the same coefficient change at the final 38.513299-degree turn changes the prediction from 29,780.28 to **33,053.91**, against stored **33,024** (−29.91 residual).

Both changes use existing table values and unchanged graph paths. They add junction context; they do not recover more precise coordinates. The residuals still miss exact source-exponent rounding, so neither case is byte-exactly solved.

At the FR65 destination, physical descriptor addresses are:

| Forward-link identity | Descriptor at this node | Auxiliary value |
|---|---:|---:|
| 196598, final interior link | 196598 | 96 |
| 196574, target boundary link | 196604, reverse descriptor | 96 |
| 377980, other incident link | 196606, reverse descriptor | 181 |

Physical descriptor order differs from sorting forward-link identities. That distinction is preserved in the experiment. The earlier nearest-cell bound still correctly rejects coordinate rounding alone under the old formula; changing the junction factor changes that formula's inputs.

## Rejected blanket rule

Always taking the maximum auxiliary value at the destination junction changes 489 of 56,924 discovery records and reduces tolerance matches from **56,777 to 56,727**. Applying that maximum to every path angle performs still worse (56,382 matches). These are rejected generation rules even though they fit the two motivating examples.

Every one of the 98 asymmetric discovery records has a higher-coefficient incident descriptor **later than the target descriptor** at the destination node. This suggests a narrower order-sensitive candidate. Order alone still overcorrects other records, so a further exploratory control caps the factor using the first summary word's low three bits. This interpretation was chosen on discovery data and fixed before the fresh audit; it is not a decoded vendor algorithm.

## Fixed candidate tested independently

Keep analysis 0.18's common auxiliary factor `base` and attribute-selected length sum. Only change the last arrival turn:

```
after = max(base, auxiliary factors on incident descriptors after target)
cap = auxiliary[firstSummaryWord & 7]
finalFactor = max(base, min(after, cap))
newCost = oldCost + (finalFactor - base) * abs(lastHeadingChange)
```

“After” means ascending member-relative address of the physical forward or reverse descriptor **at the destination node**. Empty suffixes leave `base` unchanged. The candidate does not select or alter the connecting path. Mixed-factor paths and zero-length headings remain unsupported by the underlying estimator.

This is a proposed numerical use of previously unassigned summary bits, not an assignment of road class or driving permission. Descriptor ordering might be causal or might correlate with another unresolved field or build process. Do not reorder real records or regenerate summary bits from this hypothesis alone. Source-junction handling on general branched reverse paths is also not established.

## Discovery and fresh validation

The discovery script reproduces all 56,924 existing paths using the prior verified fixtures, then compares fixed candidates:

| Candidate | Matches within unchanged tolerance |
|---|---:|
| Original formula | 56,777 / 56,924 |
| Maximum across destination incidences | 56,727 / 56,924 |
| Maximum only after the target descriptor | 56,780 / 56,924 |
| Later maximum with summary cap | **56,791 / 56,924** |

The final candidate modifies 126 discovery predictions, including all 98 asymmetric records. The other 28 changed records have equal stored reciprocal costs; this remains a limitation rather than evidence that those values should change. The discovery source-exponent floor-interval score is unchanged at **3,609 / 56,924**.

A separate Swift implementation decodes a frozen selection from the verified ISO. The 48 fresh members use sorted detailed-member index modulo 61 equal to 11, excluding the previous local-reference, endpoint, path, summary, cost and geometry-input cohorts and discovery tiles. FR65 and FR01 are added separately as regressions. The selection file records hashes of all eight exclusion reports. No candidate was adjusted using the fresh results.

| Cohort/model | Evaluated paths | Tolerance matches | Failures |
|---|---:|---:|---:|
| Fresh only, original formula | 153,978 | 153,774 | 204 |
| Fresh only, blanket junction maximum | 153,978 | 153,660 | 318 |
| Fresh only, ordered summary cap | 153,978 | **153,800** | **178** |
| Fresh + regression, original formula | 161,588 | 161,376 | 212 |
| Fresh + regression, ordered summary cap | 161,588 | **161,408** | **180** |

Tolerance remains `max(64 candidate units, 5% of stored expanded cost)`. The full audit examines 223,870 longer references and leaves 62,282 branching paths unresolved. The fresh-only portion contains 211,780 references and 57,802 branches. There are zero structural errors or unsupported geometry/factor cases in this sample.

The candidate changes 212 fresh predictions and selects 176 of 178 asymmetric fresh records (248 changes and 205/207 asymmetries including regressions). Selecting an asymmetric record is a binary context test; it does **not** mean its exact cost difference was regenerated.

Only **10,299 / 153,978** fresh estimates fall into the source-exponent floor interval, and 9,449 into the nearest interval. Approximate tolerance gains are therefore insufficient for an encoder. All 180 numerical failures and the changed/asymmetric examples are retained with their actual physical descriptor addresses and both cost components.

## Two fresh context counterexamples

Both missed asymmetries occur at four-incidence junctions in `ED722_DE1W_1.xac`:

| Source → target | Forward / reverse costs | Summary low three bits | Candidate factor |
|---|---:|---:|---:|
| 110378 → 110222 | 34,016 / 33,984 | 2 | 77, unchanged |
| 223612 → 223530 | 15,112 / 15,056 | 2 | 77, unchanged |

Each has incident coefficients 77, 77, 96 and 181. A summary index of 2 caps the candidate at 77, missing the observed asymmetry. Both predictions nevertheless satisfy the broad numerical tolerance; retaining a separate asymmetry-context check exposes what that tolerance hides. Exact nodes and descriptors are in `junction-cost-verification-v21.json`. These counterexamples prevent promoting the order/cap combination to a general generation rule.

A separate numerical blocker is the reciprocal FR9N 360920 ↔ 356244 pair: stored cost **52,160**, predicted **43,288.34**. Its path coefficient is already 181, so this upward junction correction cannot help. Keep that pair for the remaining geometry/arithmetic investigation.

## Implementation, evidence and checks

- `work/junction_cost_probe.py`: discovery context extraction, input hashes and five candidate comparisons.
- `explorer/Sources/JunctionCosts.swift`: analysis-only factor candidate with physical-address ordering and explicit guards.
- `explorer/Sources/JunctionCostAudit.swift`: independent source decoding, frozen fresh selection, path-incidence checks and retained failures.
- `work/verify_junction_costs.py`: independently recomputes the candidate and component sums on 436 distinct exported records, verifies cohort counts and retains both missed-asymmetry cases.
- `work/junction-cost-selection-v21.json`: persistent selection and exclusion-report hashes.

Reproduce from the project root:

```sh
python3 work/junction_cost_probe.py > outputs/junction-cost-discovery-v21.log
sh explorer/test-junction-costs.sh --self-test
sh explorer/test-junction-costs.sh > outputs/junction-cost-audit-v21.log 2>&1
python3 work/verify_junction_costs.py
```

Reports: `outputs/junction-cost-discovery-v21.json`, `junction-cost-validation-v21.json` and `junction-cost-verification-v21.json`. The Swift audit verifies all nine vendor MD5 files and reconstructs the source cost table before use. Its tests cover the existing index/geometry safeguards plus later-versus-earlier factor selection, summary capping, input-array reordering and absent target rejection. The report verifier checks arithmetic, component labeling, cohort membership and retained exceptions.

Only analysis tools and derived reports changed. Source ISOs/maps and production Explorer behavior remain unchanged.

## Exact next task

Inspect the two DE1W four-incidence junctions with complete raw node records, all incident payloads and local relationships. Compare their ordering and summary fields with supported three-incidence cases; establish what controls coefficient selection before revising the candidate. Preserve these fresh counterexamples as regressions and use a different cohort for any next hypothesis.

Then inspect FR9N's independently retained reciprocal cost failure to separate the remaining geometry/arithmetic problem from the junction-context correction. Exact rounding, original precision, branch execution and complete routing semantics remain open. Phase 1C continues; Phase 1D has a completed candidate audit, but no exact formula to validate or promote in Phase 1E.
