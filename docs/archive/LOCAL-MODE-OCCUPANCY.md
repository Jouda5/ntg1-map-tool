# Local-mode generation and endpoint-degree exclusions — v92/v93

Completed October 5, 2026. This follows the [FI2G foundation checkpoint](FI2G-FOUNDATION-CONTEXT.md) and addresses an unchecked Phase 2 prerequisite: choosing which ends of a new link have local relationship groups. Earlier [target-set models](LOCAL-TARGET-APPLICABILITY.md) supplied modes as inputs; they did not generate them.

## Contract and fixed candidates

Predict from the complete graph's node identities and physical edge endpoints only. Actual modes are a separate scoring file. References, quantities, attributes, control fields and mode labels are forbidden in the forward schema. Count physical incidences; loops contribute two and parallel edges remain distinct.

An occupied `from` end contributes bit 0; an occupied `to` end contributes bit 1. These are stored endpoint groups, with no assigned travel-permission meaning. The selected FI2G paths motivated a fixed primary rule and three controls:

| Model | Occupancy at the selected end | Exact modes / 34,093 edges |
|---|---|---|
| Opposite degree not two | Opposite node degree ≠ 2 | 15,426 |
| Own degree not two | Own node degree ≠ 2 | 11,842 |
| Primary boundary rule | Own degree = 2 and opposite degree ≠ 2 | 20,695 |
| Zero control | No occupied ends | 29,799 |

**All four fail complete discovery.** No mode generator is admitted. A higher approximate score does not pass the contract. Every edge and mismatch is retained; there is no graph-size, class or desirable-output filter. This is reused FI2G discovery, not fresh semantic validation. Reserved predictions remain unscored.

Swift and Python independently generate every prediction. A separate implementation rebuilds incidence lists and uses direct bit expressions; all degrees, predictions, confusion cells and mismatches agree. Current whole-member SHA and all **34,093 raw first-payload mode fields** match the pinned native/production/raw source inventory.

## V93 — exclude every degree-only deterministic rule

After V92 fails, separately freeze an input-domain audit of every ordered `(from degree, to degree)` profile, preserving orientation and all four possible modes. One implementation groups verified prediction rows; another rebuilds degrees from the original graph and independently sorts/groups records. Complete partitions, counts and physical identities agree.

There are **29 profiles**, of which **17 contain conflicting modes**, covering **33,966 records**. For example:

| Ordered degrees | Stored mode distribution |
|---|---|
| `(2,2)` | mode 0: 11,796; mode 1: 60; mode 2: 61 |
| `(2,3)` | mode 0: 4,461; mode 1: 1,227; mode 2: 22; mode 3: 3 |
| `(3,2)` | mode 0: 4,402; mode 1: 19; mode 2: 1,207; mode 3: 7 |

Identical ordered endpoint degrees with different modes exclude **any deterministic function of those degrees alone**, beyond the four tested candidates. This does not exclude full chain topology, attribute transitions, metadata, external inputs or another encoding choice. No source-identity lookup or fitted threshold is admitted.

## Verification and artifacts

- [V92 declaration](../../work/local-mode-occupancy-selection-v92.json), [label-free graph](../../work/local-mode-graph-v92.json), [separate labels](../../work/local-mode-labels-v92.json), [Python candidates](../../work/local_mode_occupancy_v92.py), [Swift predictor](../../work/LocalModeOccupancyV92.swift), [independent source/prediction verifier](../../work/verify_local_mode_occupancy_v92.py), [complete scores](../../outputs/local-mode-occupancy-v92/verification.json), [final ledger](../../work/local-mode-occupancy-v92-evidence.json): **4,152 bindings**.
- Six meaningful tests cover orientation, adding a junction, relocation, isolated nodes, loops/parallel incidences, duplicate/missing identities, widths/types, forbidden labels, complete scores and continued export refusal. Native hand-chain and four schema refusals pass. The full Python suite passed **867 tests in 8.093 seconds**. Five included v89 prototype unit tests do not validate its unexecuted source trial.
- [V93 declaration](../../work/local-mode-degree-domains-selection-v93.json), [two independent domain reconstructions](../../work/local_mode_degree_domains_v93.py), [all partitions](../../outputs/local-mode-degree-domains-v93/report.json), [final ledger](../../work/local-mode-degree-domains-v93-evidence.json): **4,157 bindings**. This read-only partition audit adds no new synthetic test or source-body admission; it inherits the complete V90/V91 source proof.

Use fresh output paths:

```sh
work/ntg-local-mode-occupancy-v92 work/local-mode-graph-v92.json NEW_NATIVE.json
PYTHONPATH=work:webapp python3 work/verify_local_mode_occupancy_v92.py mbndvdca-entg1v19_valid.iso work/local-mode-occupancy-selection-v92.json NEW_NATIVE.json NEW_VERIFICATION.json
PYTHONPATH=work:webapp python3 work/local_mode_degree_domains_v93.py work/local-mode-degree-domains-selection-v93.json NEW_DOMAINS.json
```

## Then-current Phase 2 question — completed by v94/v95

Inventory **complete maximal degree-two chains and their attribute transitions** in the same source graph, using physical incidence rather than supplied local modes to choose boundaries. Retain dead ends, junctions, parallel edges, cycles, every source edge and all same-degree mode conflicts. Check chain position/extent and neighboring expanded attributes, pairs/lists/shared-payload context before declaring another mode rule. Modes remain labels; they cannot be used to construct the proposed input domain. The failed degree-only and mode-0-closure families stay stopped.

This seeks independently associated inputs for local-group applicability. It is not permission to fit a threshold to the reused labels or construct a lookup of the source. A supported forward rule still needs independent informative validation, controlled graph changes and the remaining relationship-field/travel gates. Phase 2 is incomplete; no production writer, app, source image or export changed. Protected CZ00/PO00 class bodies and POIs remain parked.

## Subsequent result and current handoff

[V94/v95](LOCAL-CHAIN-MODE-CONTEXT.md) completes the maximal-chain/context inventory and excludes all three declared domains. Its richest domain retains 39 records in 17 conflicting groups. The next source capture covers omitted node layouts, coordinates and own payload fields for every retained conflict; use the implementation plan for current execution. No mode generator or phase exit follows.
