# Short local records: branched path context — v46

October 4 follow-up: [v47](LOCAL-SHORT-NODE-PAIRS.md) completes the bit-9-only question, retains word-input conflicts and identifies an ordinary node-pair association in eight equal-physical-path cases. Use the [plan](IMPLEMENTATION-PLAN.md) for the current next task; the v46 next paragraph below is historical.

October 4, 2026. **The five unequal reciprocal groups are not forced walks.** They lie in small networks of mode-0 links, with two or four vertex-simple paths between the selected endpoints. Complete enumeration and raw/native checks reject all sixteen declared path-field/multiplicity/filter models. Record selection and legal travel semantics remain unresolved; Phase 2 is incomplete.

## Selection and discovery limits

The [declaration](../../work/local-short-context-selection-v46.json) retains all ten directed exceptions from [v45](LOCAL-SHORT-MULTIPLICITY.md), plus both directions of previously inspected AU18 **14102 ↔ 14164**, ends **0,0**, as a balanced control. Graph paths, ISO metadata and physical incidence turns were explored before this declaration; this is disclosed reused discovery, not untouched validation. No new source members were selected. AU19/BE0K reserved bodies remain unopened.

Build the graph from links whose payload local mode is zero. These have no local-reference tail; this is a storage distinction, not an internal-road or permission class. Enumerate every vertex-simple path between selected source/target nodes without stored controls, costs or lengths. Keep parallel edges distinct, stop at the target, and reject searches exceeding **64 nodes, 256 edges, 10,000 paths or 100,000 states**. No limit is hit. Completeness applies to this specified graph/path domain, not every possible consumer walk or route.

## Source-addressed contexts

| Member / descriptor pair | Selected ends forward | Component nodes / links | Simple paths per direction | Short records forward / reverse |
|---|---|---:|---:|---:|
| FRAX 28310 → 28440 | 1,1 | 4 / 4 | 2 | 2 / 1 |
| FRAX 49594 → 49696 | 1,0 | 6 / 6 | 2 | 1 / 2 |
| FRAX 50252 → 50468 | 0,1 | Same six-node component | 2 | 1 / 2 |
| GR0C 68172 → 68342 | 1,0 | 4 / 4 | 2 | 1 / 2 |
| PO0V 53186 → 53718 | 1,0 | 7 / 8 | 4 | 2 / 1 |
| AU18 14102 → 14164, balanced control | 0,0 | 12 / 13 | 3 | 2 / 2 |

There are **12 directed contexts / 30 paths** in five distinct components. [Complete context](../../outputs/local-short-context-v46/source-context/contexts.json) retains coordinates, selected endpoints, raw node bytes/backlinks, metadata/padding/optional words, physical incidence order, complete forward payload words, expanded attributes, shared bases, pair/list extensions and all references on selected links and their attribute bases. Component links, incident boundary links and supplied shared bases stay separate. Record roles are not inferred from addresses alone.

## Closed model family and result

For each path, take attribute bits **3–4** as a two-bit code; swap its internal bits when traversing against stored orientation. Predict short-control fields **10–11 / 6–7** using the AND / OR of those codes. Two alternatives aggregate interior links alone or include source/target boundary links in traversal orientation. These are diagnostic field candidates, not semantic names or complete control encoders.

Combine each aggregation with four fixed filters: none, exclude a physically ordered turn listed in node pair metadata, exclude its reversal, or exclude either. The physical incidence ordinal interpretation is hypothetical. Optional words remain outside the pair stream; unresolved FE/count layouts refuse filtering. Finally, emit either one result per simple path or deduplicate equal field pairs. This gives **2 × 4 × 2 = 16** models, compared against the complete observed field **multiset**, including missing and extra records.

**No model matches all twelve directions; the best matches five.** Every direction of the five exception pairs with only one stored record fails all models. AU18 has three paths but two records; field deduplication explains that count for this example without establishing universal deduplication or actual path assignment. Boundary inclusion changes AU18 fields incorrectly while helping some exception fields. Do not promote whichever interpretation matches an individual example.

The [scores](../../outputs/local-short-context-v46/source-context/scores.json) retain every ordered path, physical turn, predicted multiset, missing field and extra field. No candidate changed after the pre-independent-corroboration freeze.

### Metadata-free counterexample

FRAX **28440 → 28310**, ends **1,1**, has path:

`28420 —[28424 forward]→ 28406 —[28410 forward]→ 28282`

Both interior words are `0x01001394`; oriented codes are `[2,2]`. **All three nodes have empty pair metadata**, including both selected boundary nodes. The group stores only `(0,0)`. Neither listed-pair direction, reversal, nor any incidence permutation can remove this path through an explicit pair match. This rejects relying on such a filter to repair the declared generators. It does not prove that the path represents a missing semantic record, establish a legal maneuver, or exclude implicit attribute/geometry rules and dependencies beyond these nodes.

## Independent checks and provenance

- Python captures source bytes at pinned v43 allocations and requires complete member SHA-256 equality with the corroborated source. The producer uses the existing node-layout reader for metadata and incidences.
- The existing [Swift source audit](../../work/IncidenceEscapeAudit.swift), freshly compiled for v46, opens the ISO with **nine vendor MD5 checks** and extracts **171,736 nodes / 373,772 descriptors / 3,369 metadata records** from four reused members. Complete native node coordinates agree with v43; selected metadata and physical incidence order agree with raw bytes.
- A [separate verifier](../../work/verify_local_short_context_v46.py) rereads source hashes, independently parses selected raw metadata/payloads/backlinks and descriptor addressing, and enumerates paths with a queue instead of recursive search. Independent bit-position/multiset scoring agrees on all sixteen models, thirty paths and turns.
- **Eight new tests / 703 full-suite tests pass** (8.220 seconds). Tests cover parallel edges, cycles/self-loops, reverse traversal, target stopping, missing/empty paths, all search-limit refusals, duplicate/boolean identities, pair-filter direction and unsupported metadata, and path counts versus field deduplication.
- [Pre-independent freeze](../../work/local-short-context-freeze-v46.json): **2,529 bindings**; [final evidence](../../work/local-short-context-v46-evidence.json): **2,536 bindings**, including every prior v45 binding. Initial exploration output and fuller final context capture are preserved. [Verification](../../outputs/local-short-context-v46/verification.json) retains the metadata-free witness and native hashes.

Apps, production writer and source ISO are unchanged. No changed member/image was exported. Agreement is implementation/source corroboration, not fresh vendor-rule validation or device evidence.

## Next evidence question

The nonzero direction-code links in the unequal cases carry attribute **bit 9**; the direct balanced AU18 path does not. AU18's other paths supply mixed bit-9 contexts. This is a concrete supplied field to inspect alongside the first short field; no meaning, exclusion rule or generator follows from this small selection. A separately declared audit should distinguish the association on independently constructed path contexts before fitting a rule. Preserve all thirty paths and missing/extra classes, and examine explicit boundary/whole-component context for record selection. Repeating these sixteen models or assigning partners by field matches is not the next task.

## Reproduction

Use new output paths; frozen files must not be overwritten. The [producer](../../work/local_short_context_probe_v46.py) takes `ISO SELECTION NEW_DIRECTORY`; [helpers](../../work/local_short_context_v46.py) and [tests](../../work/test_local_short_context_v46.py) specify the path domain and limits. Build `IncidenceEscapeAudit.swift` with the source files in the [v42 reproduction](NODE-INCIDENCE-ESCAPES.md#reproduction), choosing a new binary path. Run it with `ISO NEW_DIRECTORY/native-requests.json NEW_NATIVE_DIRECTORY`. The verifier takes `ISO NEW_DIRECTORY NEW_NATIVE_DIRECTORY FREEZE NEW_VERIFICATION_JSON`. Replays are regression checks, not new validation.
