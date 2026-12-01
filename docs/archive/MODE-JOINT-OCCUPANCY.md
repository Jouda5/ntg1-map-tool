# Joint name-presence and incidence-order candidates — v107

October 5, 2026. The [v105/v106 input audit](MODE-CHAIN-NAME-PRESENCE.md) found no conflicts after adding own street-name presence. That observation did not establish a generator. The eight candidates declared in its handoff have now been executed; **all eight fail**.

## Frozen experiment

The [selection](../../work/mode-joint-selection-v107.json) freezes 4,298 bindings before source prediction/scoring. Each candidate observes either the selected endpoint or its opposite, requires another incidence with different link-name presence, and places the query at the first/last ordinal among all incidences or only its descriptor kind. Selected `from`/`to` occupancy contributes bits 0/1. These are stored-group hypotheses, without travel-permission meanings.

The [mode-free input](../../work/mode-joint-input-v107.json) contains all 32,768 nodes, 34,093 physical edges and 68,186 incidences, retaining loops and parallel edges. Source IDs are joins only. Literal name IDs, byte spacing, payload sizes, geometry and desired modes are excluded as features. Incidence order and name associations remain supplied source inputs.

## Complete discovery results

| Candidate | Exact modes | Mismatches |
|---|---:|---:|
| own-first-all | 26,632 | 7,461 |
| own-first-kind | 23,948 | 10,145 |
| own-last-all | 27,202 | 6,891 |
| own-last-kind | 24,593 | 9,500 |
| opposite-first-all | 27,151 | 6,942 |
| opposite-first-kind | 24,592 | 9,501 |
| opposite-last-all | 27,167 | 6,926 |
| opposite-last-kind | 24,783 | 9,310 |

All 34,093 edges and modes 0–3 are scored for each candidate. Complete predictions, confusion cells and every mismatch are retained in the [verification report](../../outputs/mode-joint-occupancy-v107/verification.json). Approximate match counts do not admit a candidate. Stop this finite family without retuning, additional candidates or reserved scoring.

## Independent checks and evidence

- [Python](../../work/mode_joint_occupancy_v107.py) precomputes mixed-name nodes and ordinal extrema; [Swift](../../work/ModeJointOccupancyV107.swift) independently scans physical incidences.
- The [third implementation](../../work/verify_mode_joint_occupancy_v107.py) rebuilds descriptor catalogs from pinned native v102 sequences/current raw kinds and name presence from every current raw v98 name association. It independently generates predictions and reconstructs all scores and mismatches.
- Current complete member SHA-256, name-section bytes, every raw name occurrence and every raw mode agree. Native input SHA and every prediction agree across all three implementations. Native v98/v102 admissions are inherited; this is not a new native source capture or vendor-manifest audit.
- [Six Python tests](../../work/test_mode_joint_occupancy_v107.py), native hand loop/rank/orientation checks and six native schema/coverage refusals pass. The recorded full suite passes **951 tests in 7.918 seconds**. Native compilation uses `-parse-as-library`; its initial omitted-flag failure was corrected before freezing without changing hypotheses.
- The [final ledger](../../work/mode-joint-occupancy-v107-evidence.json) binds **4,303 files**, all rechecked. Protected class bodies, POIs and semantic reserves remain unopened/unscored.

No mode generator, generated incidence ordering, FE meaning, legal travel rule, export or phase completion follows. Production apps/writer are unchanged; no new GUI smoke test or hardware test was performed.

## Next foundation decision

Prioritize the missing Phase 1/2 rules according to the [all-phase review](PHASE-DEPENDENCY-REVIEW.md). Before another mode formula, seek an independently linked source relationship or producer/consumer contract explaining why endpoint groups are present. First inventory available source/member signatures and existing explicit reference associations; a filename, numeric coincidence or additional storage inverse is insufficient. Record the precise association and scope before freezing another candidate. If no such evidence is available, retain the research gap rather than expand arbitrary combinations of already failed inputs.

Phase 1 likewise requires a new independently associated quantity input or aggregation relationship before reopening its stopped precision/rounding families. The subsequent [v108/v109 inventory](CONSUMER-SOURCE-INVENTORY.md) completes the initial directory/package-prefix capture and identifies four software-package leads. [V110](SOFTWARE-PACKAGE-FRAMING.md) now completes full capture and stops at the E5V boundary. Next validate wrapper/loader ISA associations before compression or actual map-field consumers. No required quantity or mode input has yet been established.

## Reproduction

Existing outputs refuse overwriting. Build into a fresh path, then supply fresh native and verification output paths:

```sh
swiftc -parse-as-library -O -module-cache-path work/swift-cache-parity work/ModeJointOccupancyV107.swift -o NEW_NATIVE_BINARY
```

Consult the executable argument handling and frozen selection before running; retain original evidence unchanged.
