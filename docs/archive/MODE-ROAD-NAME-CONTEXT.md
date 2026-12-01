# Road-name context for local modes — v98/v99

October 5, 2026. This follows the [omitted-field source audit](MODE-CONFLICT-SOURCE.md). The active objective remains Phase 2 relationship generation and supported travel semantics; source captures and failed input domains do not complete that exit.

## V98 — complete containing table and association occurrences

Retain all **39 original query records / 17 original conflict groups** and every existing chain, terminal alternative and direct shared owner: **164 selected edges**. Include separated controls from v97, rather than selecting only its remaining failures.

| Source inventory | Count |
|---|---:|
| Complete street records / catalog words | 1,041 / 25 |
| Full association occurrences / named graph edges | 10,890 / 10,494 |
| Selected edges / named selected edges | 164 / 121 |
| Query records / named queries | 39 / 37 |
| Selected association occurrences / distinct names | 123 / 55 |
| Selected names with tags / trailers | 0 / 55 |

The native reader and Python reader freshly admit all nine expected vendor MD5 payloads and full global/member SHA-256. Every full canonical graph field agrees with the current raw scanner and pinned native inventory. The independent raw street reader checks exact forward-descriptor targets against complete raw vector traversal.

Native/production/raw agreement covers **every containing street-section byte**, dictionary/text stream and name word, record boundary/prefix, literal text bytes, catalog/class word, B5, optional tag, arbitrary-width trailer value/width/bytes, all association records/counts/positions and the full graph's name lists. Source class codes and optional fields remain literal storage values, with no new external entity or travel meaning assigned.

Association occurrence order and duplicates remain intact. The apps' `nameIDs` lists are separately checked as sorted, deduplicated occurrence IDs on every edge. Unnamed edges remain explicit empty lists; no unknown descriptor or out-of-range name is silently dropped. Complete table bytes include opaque/header context without claiming semantic generation or extra integrated writer coverage.

Six tests cover unnamed edges, order/duplicates versus reader IDs, invalid descriptors/name ranges, duplicate graph identities, large-trailer/class/metadata preservation and unsupported catalog ordinals. Full suite: **897 tests in 7.821 seconds**.

Artifacts: [selection](../../work/mode-name-source-selection-v98.json), [native source](../../work/ModeNameSourceV98.swift), [complete occurrence/record projection](../../work/mode_name_source_v98.py), [independent raw/production verifier](../../work/verify_mode_name_source_v98.py), [tests](../../work/test_mode_name_source_v98.py), [native table/graph names](../../outputs/mode-name-source-v98/native.json), [full verification](../../outputs/mode-name-source-v98/verification.json), [final ledger](../../work/mode-name-source-v98-evidence.json): **4,213 bindings**.

## V99 — anonymous name input domains

Freeze two domains before checking their partitions. Both extend the v97 **nongeometry** source-layout/scalar domain with ordered own/direct-owner name associations along the complete oriented chain and all terminal alternatives:

1. **Record coassociation:** equal source name records receive the same anonymous first-use alias.
2. **Text/class coassociation:** equal raw text/class pairs receive the same anonymous alias, even when their source record IDs differ.

Each occurrence retains literal class code, B5 and tag/trailer presence. Actual spellings, absolute name IDs, numerical tag/trailer values, physical addresses and geometry do not enter signatures. Text bytes participate only in the second domain's equality relation. These are declared storage-context domains, not validated semantic entity identities or a new-map name generator.

Terminal incidences are an unordered multiset. Canonicalize every permutation tied on non-name structural fields before choosing anonymous first-use aliases, so record/descriptor order cannot decide the result. Preserve all within-edge occurrence order, duplicates, empty lists and shared-name relationships across the selected context.

| Domain | Query records | Distinct inputs | Conflicting groups | Conflicting records |
|---|---:|---:|---:|---:|
| Anonymous record coassociation | 39 | 34 | 4 | 9 |
| Anonymous text/class coassociation | 39 | 34 | 4 | 9 |

**Both domains remain insufficient.** Identical declared inputs still carry different modes in four complete groups. These are complete retained-cohort partitions, not a fresh whole-FI2G or semantic validation trial. No model, probability, geometry threshold or mode formula is fitted or admitted.

Independent projection rebuilds orientation from graph endpoints/vertex walks; separate backtracking enumerates canonical terminal orders and separately groups every signature. All signatures, partitions, labels and retained records agree. Current complete member SHA, all containing name-section bytes and every query's raw mode word agree again. Native source fields are pinned to fresh v98 capture; no new native partition implementation or reserve validation is claimed.

Six tests cover ID/spelling changes, separate record/text-class equality, association order/duplicates/unnamed edges/class flags, terminal-tie address swaps, reversed cycles/shared-owner context, malformed input/forbidden labels and continued generator refusal. Full suite: **903 tests in 7.723 seconds**.

Artifacts: [declaration](../../work/mode-name-domains-selection-v99.json), [mode-free names](../../work/mode-name-input-v99.json), [signatures and canonicalization](../../work/mode_name_domains_v99.py), [independent projection/source proof](../../work/verify_mode_name_domains_v99.py), [tests](../../work/test_mode_name_domains_v99.py), [all complete partitions](../../outputs/mode-name-domains-v99/report.json), [final ledger](../../work/mode-name-domains-v99-evidence.json): **4,222 bindings**.

## Then-current foundation question — completed by v100

Capture **logical vector-block and XAC partition/subpartition membership** for every node/edge/direct owner in the same 39-query contexts. [The established partition reader](VECTOR-PARTITIONS.md) identifies six source cutoffs and their structural ordinal relationship, but their meaning and generation remain unresolved. Existing mode signatures omitted block/subpartition membership; this is a separate stored relationship, not a request to fit a deeper graph or geometry threshold.

Require full native/production/raw source agreement on XAC fields, all containing block headers and every selected membership/cross-block role. Retain all original queries and separated controls, including the nine remaining conflicts. A later domain may use normalized block-equality roles and literal band membership; absolute block IDs, section addresses and source-mode lookups must stay excluded. Capture first and separately declare any input domain or forward rule afterward. Do not infer routing/access meaning from a partition band or treat source-supplied partition selection as generation.

[V100/v101](MODE-BLOCK-CONTEXT.md) now completes this capture. Both declared block domains retain the same four conflicts / nine records. Next capture descriptor ordinals within nodes, excluding byte positions and payload sizes; use the implementation plan for current execution. No band/ordering semantics or mode rule follows.

The earlier [v53 shared-list/name-ID failure](SHARED-LIST-NAME-IDENTITY.md) stays stopped. V99 does not establish that namespace, character/collation rules, legal routing or a mode generator. Phase 1 remains evidence-gated; Phase 2 is incomplete. Production/apps/source images/export refusal remain unchanged. POIs and protected class bodies remain parked; hardware validation remains deferred.

## Reproduction

Use new output paths; existing captures/reports refuse overwriting:

```sh
work/ntg-mode-name-source-v98 mbndvdca-entg1v19_valid.iso work/mode-name-source-selection-v98.json NEW_NATIVE.json
PYTHONPATH=work:webapp python3 work/verify_mode_name_source_v98.py mbndvdca-entg1v19_valid.iso work/mode-name-source-selection-v98.json NEW_NATIVE.json NEW_SOURCE.json
PYTHONPATH=work:webapp python3 work/verify_mode_name_domains_v99.py mbndvdca-entg1v19_valid.iso work/mode-name-domains-selection-v99.json NEW_DOMAINS.json
```
