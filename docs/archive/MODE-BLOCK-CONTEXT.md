# Local modes and logical block context — v100/v101

October 5, 2026. This follows the [road-name mode exclusions](MODE-ROAD-NAME-CONTEXT.md). All studies retain the original 39 query records and controls. The Phase 2 exit still requires supported relationship generation and travel semantics; source agreement and input exclusions do not complete it.

## V100 — complete headers and memberships

Fresh native/Python admissions check all nine expected vendor MD5 payloads and complete global/member SHA-256. Independently parse the full XAC header, every vector header and the six cutoffs from [the established partition format](VECTOR-PARTITIONS.md). Retain empty bands using their literal positions. No road-class, access or routing interpretation follows from a band number.

| Inventory | Count |
|---|---:|
| Complete vector headers | 18 |
| Complete nodes / physical edges | 32,768 / 34,093 |
| Original query records / groups | 39 / 17 |
| Selected nodes / edges | 202 / 164 |
| Blocks containing selected nodes | 12 |
| Cross-block edges: full / selected / query | 3,121 / 8 / 1 |

Selected nodes occupy partition bands **0: 2, 1: 16, 2: 3, 4: 181** and subpartition bands **1: 2, 2: 16, 4: 3, 6: 181**. These are storage memberships, not inferred hierarchy or permission labels.

Complete native/production/raw agreement covers every XAC header byte and named count/base/span/cutoff field, every full 76-byte vector header, cutoff/subcutoff ordinals, global-ID sequences, aggregate counts, all node memberships, all edge endpoint/direct-owner memberships and cross-block roles. The complete current canonical graph matches the pinned native inventory. Every original selected node/edge and separated control remains included.

Six tests cover literal nonempty/empty bands, boundary ordinals, interior cutoffs, noncontiguous bases/global IDs, empty-region sentinels, cross-block/direct-owner roles and missing/duplicate endpoints. Full suite: **909 tests in 7.667 seconds**.

Artifacts: [selection](../../work/mode-block-source-selection-v100.json), [native source](../../work/ModeBlockSourceV100.swift), [independent raw partitions/memberships](../../work/mode_block_source_v100.py), [production/raw verifier](../../work/verify_mode_block_source_v100.py), [tests](../../work/test_mode_block_source_v100.py), [native capture](../../outputs/mode-block-source-v100/native.json), [complete verification](../../outputs/mode-block-source-v100/verification.json), [final ledger](../../work/mode-block-source-v100-evidence.json): **4,234 bindings**.

## V101 — two declared logical input domains

Both domains retain v97 nongeometry layout/scalar context and v99 anonymous record coassociation, and preserve complete chains and terminal alternatives:

1. **Anonymous block equality:** every oriented chain vertex/direct-owner block and each terminal edge's stored-from/stored-to/owner block, normalized to first-use aliases.
2. **Block equality and literal bands:** additionally retain partition/subpartition band pairs.

Absolute block ordinals/global IDs, section/node/descriptor addresses, literal spellings, geometry and modes/controls do not enter signatures. Source block assignment and band selection remain supplied context, without a new-map generator or semantic meaning.

Canonicalize **name and block aliases jointly** over every terminal structural tie. This preserves which anonymous name belongs to which anonymous block; independently sorting two projections could lose that relationship or let source addresses decide aliases. Within-edge name occurrence order and duplicates remain intact.

| Domain | Records | Distinct inputs | Conflicting groups | Conflicting records |
|---|---:|---:|---:|---:|
| Anonymous block equality | 39 | 34 | 4 | 9 |
| Equality plus literal bands | 39 | 34 | 4 | 9 |

**Neither domain distinguishes the remaining conflicts.** All nine records in four conflicting groups remain. This excludes deterministic mode generation from these declared inputs, rather than establishing a formula from the separated cases. Scope is the complete retained 39-record cohort, not fresh whole-FI2G domain validation.

Independent projection rebuilds orientation from original graph endpoints and vertex walks, separately enumerates terminal orders and name/block aliases, and separately groups every signature. All signatures, partitions and records agree. Current full member SHA, all XAC/vector header bytes and each query's raw mode word agree again. Native memberships are pinned to the fresh v100 capture; no new native partition binary or semantic reserve validation is claimed.

Six tests cover block renumbering, separate equality/band inputs, joint terminal-tie relocation, preservation of name/block relationships, reversed cycles/shared owners, consistent literal bands, malformed IDs/labels and continued generator refusal. Full suite: **915 tests in 7.713 seconds**.

Artifacts: [declaration](../../work/mode-block-domains-selection-v101.json), [mode-free memberships](../../work/mode-block-input-v101.json), [signatures](../../work/mode_block_domains_v101.py), [independent projection/source readback](../../work/verify_mode_block_domains_v101.py), [tests](../../work/test_mode_block_domains_v101.py), [all partitions](../../outputs/mode-block-domains-v101/report.json), [final ledger](../../work/mode-block-domains-v101-evidence.json): **4,243 bindings**.

## Source question completed by v102–v104

Capture **ordered descriptor ordinals and descriptor-kind sequences within each node** for all 164 selected edges / 202 nodes and all 39 original queries/controls. Map each edge's forward and reciprocal descriptors to their ordinal positions in the independently parsed node incidence sequence. Preserve loops/parallel incidences and local versus cross-block reciprocal kinds; require complete native/production/raw agreement.

Do not use raw byte positions, offsets between descriptors, payload sizes or raw payload words as forward features: their layout can depend on the target mode. Ordinals are supplied storage ordering, without a claim that a new map must use that order. Capture first, then separately declare any ordering input domain. Keep all nine remaining conflicts and every separated control.

This does not reopen the parked [FE/incidence semantic branch](NODE-INCIDENCE-ESCAPES.md), resolve its metadata or promote an incidence-order generator. The new question concerns previously omitted ordinal context for modes. No geometry/depth sweep or source-address lookup is admitted.

Phase 1 remains evidence-gated and Phase 2 incomplete. Production/apps/source images/export refusal remain unchanged. POIs and protected class bodies stay parked; hardware validation remains deferred.

## Reproduction

Use fresh paths; existing captures and reports refuse overwriting:

```sh
work/ntg-mode-block-source-v100 mbndvdca-entg1v19_valid.iso work/mode-block-source-selection-v100.json NEW_NATIVE.json
PYTHONPATH=work:webapp python3 work/verify_mode_block_source_v100.py mbndvdca-entg1v19_valid.iso work/mode-block-source-selection-v100.json NEW_NATIVE.json NEW_SOURCE.json
PYTHONPATH=work:webapp python3 work/verify_mode_block_domains_v101.py mbndvdca-entg1v19_valid.iso work/mode-block-domains-selection-v101.json NEW_DOMAINS.json
```

## Subsequent completed incidence question

[V102–v104](MODE-INCIDENCE-CONTEXT.md) completes this capture on every 68,186 incidence. Rich selected ordinal contexts become 39 singletons, while simpler full-graph ordinal domains retain 33,804 / 31,266 conflicting records. No mode/order/travel generator follows. The current next question is complete FI2G chain/attribute context plus ordinals; use the implementation plan as the execution queue.
