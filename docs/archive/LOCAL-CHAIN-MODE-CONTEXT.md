# Complete chain inputs for local modes — v94/v95, October 5, 2026

This follows the [v92/v93 endpoint-degree stop](LOCAL-MODE-OCCUPANCY.md) and addresses Phase 2 mode/endpoint-occupancy generation. It completes source input inventories and exclusions; it does not admit a mode generator or complete Phase 2.

## V94 — every maximal chain, independent of modes

Physical incidence alone selects boundaries at nodes whose degree is not two. Trace through degree-two nodes, preserving loops, parallel incidences, junction returns, dead ends and pure cycles. Every physical edge belongs to exactly one chain. Modes, references, control words and quantities are forbidden in the forward schema.

Python independently traces paths. Swift instead unions edges at degree-two nodes into components and orders each component from its physical boundary incidences. Their complete outputs agree on:

| Inventory | Count |
|---|---:|
| Nodes / physical edges | 32,768 / 34,093 |
| Maximal chains | 13,972 |
| Longest chain | 31 edges |
| Returns to the same junction | 39 |
| Pure cycles / isolated nodes | 0 / 0 |
| Expanded-attribute transitions | 670 |
| Pair/list transitions | 90 |
| Shared-owner transitions | 18,991 |
| Metadata word appearances in chain vertices | 254 |

Metadata appearances can repeat a junction record across chains; they are distinct from the source's 200 unique metadata words recorded in [v90/v91](FI2G-FOUNDATION-CONTEXT.md). Input pairs use u15 values and lists u14 values, with continuation bits normalized as previously validated. Direct/shared owner identities remain provenance; they are not established external entity IDs or semantic generator inputs.

Fresh Python/raw admission checks all nine expected vendor MD5 payloads, full global/member identity, every raw graph/attribute/reference and node-metadata record, and the exact input projection. Complete chain incidence, ordering, endpoint degrees, edge positions, transitions, sharing and metadata agree with native. All **33,966** previously conflicting degree-domain records remain represented. Existing modes join only after chain construction.

Six tests cover reversed storage orientation, junction insertion, loops/parallel cycles, junction returns, relocation, isolated nodes, transitions/sharing/metadata, malformed identities/widths and forbidden labels. Native hand fixtures and four schema refusals pass. The full suite passed **873 tests in 7.820 seconds**. Pure-cycle behavior is synthetic here; the source has none.

Artifacts: [declaration](../../work/local-chain-context-selection-v94.json), [label-free inputs](../../work/local-chain-input-v94.json), [Python tracer](../../work/local_chain_context_v94.py), [independent Swift components](../../work/LocalChainContextV94.swift), [source/context verifier](../../work/verify_local_chain_context_v94.py), [tests](../../work/test_local_chain_context_v94.py), [complete native output](../../outputs/local-chain-context-v94/native.json), [verification](../../outputs/local-chain-context-v94/verification.json), [final ledger](../../work/local-chain-context-v94-evidence.json): **4,172 bindings**.

## V95 — three complete input-domain exclusions

Declare the following domains before inspecting their partitions. Orient a chain to each queried edge's stored `from → to` direction. For a pure cycle, rotate to the queried edge rather than using the smallest physical address. Neither stored orientation nor mode occupancy implies legal travel.

1. **Chain layout:** cycle status, total extent, edge position from each end and boundary degrees.
2. **Chain fields:** layout plus the complete oriented sequence of expanded attributes, normalized pairs/lists, stored directions and literal vertex metadata.
3. **Chain fields and boundary context:** the preceding fields plus direct/shared ownership represented by first-occurrence equality and relative in-chain roles, and complete terminal alternative incidences with their attributes/extensions, opposite-node degrees and metadata.

Absolute node, descriptor and shared-base addresses never enter signatures. Multiplicity and ordered chain fields remain intact; alternative boundary incidences use a sorted multiset. Physical identities only identify retained source records. Coordinates, names, own scalar fields and coordinate-prefix metadata flags are outside these domains.

| Domain | Distinct inputs | Conflicting groups | Conflicting records |
|---|---:|---:|---:|
| Chain layout | 1,111 | 178 | 26,749 |
| Chain fields | 7,693 | 322 | 8,527 |
| Fields and boundary context | 28,357 | 17 | 39 |

**Every domain conflicts.** Identical declared inputs with different stored modes exclude any deterministic mode function over those inputs. Adding inputs can split one mixed group into several smaller mixed groups, so the middle group's higher count is consistent with fewer conflicting records. An almost unique input set does not establish a rule.

Independent projection rebuilds stored orientation and chain positions from original graph endpoints and vertex walks, rather than trusting the producer's direction/position fields. Separate sorting/grouping reconstructs every complete partition, mode distribution and record. All serialized signatures and partitions agree. Current whole-member SHA and every raw first-payload mode word agree again; native chain context and the full v94 source admission remain pinned. This is reused discovery, not fresh semantic validation or a new native source capture.

Six additional tests cover position distinctions, separate attribute/sharing inputs, boundary alternatives, address/anchor independence, pure-cycle query anchoring, complete conflicting-record coverage, malformed labels and forbidden target inputs. The full suite passed **879 tests in 7.984 seconds**. No new mode formula, mask or threshold is scored. Reserved predictions remain unscored.

Artifacts: [declaration](../../work/local-chain-mode-domains-selection-v95.json), [mode-free signatures](../../work/local_chain_mode_domains_v95.py), [independent projection/grouping](../../work/verify_local_chain_mode_domains_v95.py), [tests](../../work/test_local_chain_mode_domains_v95.py), [all partitions/records](../../outputs/local-chain-mode-domains-v95/report.json), [final ledger](../../work/local-chain-mode-domains-v95-evidence.json): **4,180 bindings**.

## Then-current source question — completed by v96

Select **all 39 records in all 17 richest-domain conflicts**. Capture their complete chain and terminal-neighbor node layouts, coordinates and own payload fields, including omitted coordinate-prefix/optional metadata flags and scalar presence/value. Require complete native/production/raw agreement and preserve every member of each conflicting group before evaluating a new input domain or forward rule. Do not choose a favorable example or fit a length threshold to reused labels.

The selected contexts can reveal missing inputs; they cannot supply a source-ID lookup or establish travel semantics. The failed degree-only, declared chain-field and mode-0-closure families stay stopped. Phase 1 remains evidence-gated, Phase 2 remains incomplete, and production/apps/source images/export refusal are unchanged. Protected class reserves and POIs remain parked; hardware validation remains deferred.

[V96/v97](MODE-CONFLICT-SOURCE.md) now completes that capture. Layout/scalar inputs retain eight conflicts / 18 records; adding relative geometry yields 39 unique inputs without establishing a rule. Next capture own road-name associations on the complete existing contexts, retaining all queries and controls. Use the implementation plan for current execution.

## Reproduction

Use fresh paths; saved outputs refuse overwriting:

```sh
work/ntg-local-chain-context-v94 work/local-chain-input-v94.json NEW_NATIVE.json
PYTHONPATH=work:webapp python3 work/verify_local_chain_context_v94.py mbndvdca-entg1v19_valid.iso work/local-chain-context-selection-v94.json NEW_NATIVE.json NEW_PYTHON.json NEW_VERIFICATION.json
PYTHONPATH=work:webapp python3 work/verify_local_chain_mode_domains_v95.py mbndvdca-entg1v19_valid.iso work/local-chain-mode-domains-selection-v95.json NEW_DOMAINS.json
```
