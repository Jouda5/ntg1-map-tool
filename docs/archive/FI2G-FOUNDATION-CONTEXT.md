# FI2G foundation checkpoint — v90/v91, October 5, 2026

This completes the bounded source-context checkpoint requested by the [phase-order review](PHASE-DEPENDENCY-REVIEW.md). It extends [analysis 0.28](COORDINATE-CELL-LIMITS.md#exact-next-experiment), without reopening its rejected quantity models or completing Phase 1.

## Complete source scope

Select the three retained FI2G failures and all five neighboring controls previously associated through outer-junction incidence. Capture both directions of every path, without selecting a continuation from its desired quantity. The paths and earlier v25 quantities were already exposed discovery material.

Fresh Swift and Python admissions check all nine expected vendor MD5 payloads. The complete global/member hashes agree with earlier evidence. Native, production Python and an independent raw scanner agree on **32,768 nodes / 34,093 physical edges**, every canonical attribute/reference, all vector headers and the cost table. The raw metadata inventory contains **187 records / 200 words**. Selected context covers **16 directional paths / 91 raw nodes / 88 incident edges / 138 directional turns**. Every reverse path, selected node/backlink byte, payload, endpoint and incident-edge closure agrees.

## Retained quantity failures

The unchanged native-integer geometry baseline is checked independently at its vector, norm, heading, length and turn stages. Conditional angular intervals still use the source quantities and supported coefficient lookup; they are not independently generated angles.

| Physical descriptors | Baseline / stored length | Baseline / conditional source angle |
|---|---|---|
| 234462 ↔ 234578 | 267 / 265 | 300 / 410 |
| 239700 ↔ 240928 | 780 / 778 | 134 / 142 |
| 285148 ↔ 285918 | 668 / 667 | 289 / 225 |
| 233884 ↔ 234484 | 324 / 324 | 128 / 130 |
| 239830 ↔ 239898 | 597 / 597 | 109 / 113 |
| 285214 ↔ 288432 | 3599 / 3596 | 1033 / 1030–1031 |
| 285958 ↔ 286168 | 429 / 426 | 268 / 268 |
| 286114 ↔ 286260 | 1161 / 1161 | 158 / 158 |

Only the last path reproduces both stored quantities, in both directions. All eight paths have **no interior scalar, pair or list fields and no metadata on their path/boundary vertices**. Their coefficient inputs are uniform within each path. Neighbors share junction nodes with the failures, but share no physical edges with them; they do not supply overlapping per-edge quantity equations.

The full neighboring-path export therefore finds no new independent input or aggregation relationship that resolves the failures. Keep Phase 1 evidence-gated. Do not repeat rounding/cell searches or promote source-conditioned angular residuals to forward inputs. Other inputs, preprocessing and quantity semantics remain possible and unproved.

## V90 verifier stop and separate v91 correction

V90 captures the source successfully, but its verifier stops when comparing a Swift omitted optional `gradeHint` with Python's explicit `null`. Complete canonical graph, reference, cost-table and metadata checks had already agreed. That stop does not validate the remaining selected fields.

V91 freezes a separate corrected verifier before re-execution. It normalizes optional fields and compares declared physical payload/reference fields. Renderer hints and the apps' differently represented street-name UI objects are outside this inventory. Path selection, source capture, geometry baseline and quantity inputs remain identical. V90 source, verifier and failure log remain bound and unchanged. V91 re-admits the source in Python/raw; the native source capture is pinned from V90.

## Evidence and reproduction

- [Native source](../../work/FI2GSourceV90.swift), [v90 selection](../../work/fi2g-foundation-selection-v90.json), [failed verifier](../../work/fi2g_foundation_context_v90.py), [retained v90 ledger](../../work/fi2g-foundation-v90-evidence.json): **4,129 final bindings**.
- [Corrected verifier](../../work/fi2g_foundation_context_v91.py), [v91 selection](../../work/fi2g-foundation-selection-v91.json), [complete report](../../outputs/fi2g-foundation-v91/verification.json), [final ledger](../../work/fi2g-foundation-v91-evidence.json): **4,135 bindings**.
- Thirteen existing geometry kernel/input-bound tests pass. No tests were added to mirror this read-only capture. The subsequent [Phase 2 mode trial](LOCAL-MODE-OCCUPANCY.md) records the full 867-test run.

Use fresh output paths; the tools refuse overwriting saved outputs:

```sh
work/ntg-fi2g-source-v90 mbndvdca-entg1v19_valid.iso work/fi2g-foundation-selection-v90.json NEW_NATIVE.json
PYTHONPATH=work:webapp python3 work/fi2g_foundation_context_v91.py mbndvdca-entg1v19_valid.iso work/fi2g-foundation-selection-v91.json NEW_NATIVE.json NEW_VERIFICATION.json
```

No new quantity or relationship model, legal-routing behavior, member edit, image export or phase exit is established. Production/apps/source images remain unchanged; hardware and POIs remain deferred. The next active work addresses Phase 2 mode generation, which previously relied on source-supplied occupancy.
