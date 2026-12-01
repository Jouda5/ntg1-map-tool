# Descriptor ordinals and local modes — v102–v104

October 5, 2026. This completes the source question queued by the [block-context audit](MODE-BLOCK-CONTEXT.md). Phase 2 still lacks supported relationship generation and travel semantics. Descriptor storage order is supplied context; it has not been generated for a new map or assigned a routing meaning.

## V102 — complete incidence source capture

Fresh Swift and Python admissions verify all nine expected vendor MD5 payloads and complete global/member SHA-256. Independently parse every raw node descriptor sequence and reciprocal target, then compare native and production node layouts and edge endpoints. Require each physical incidence to be used exactly once; loops retain two incidences and parallel edges remain distinct.

| Inventory | Count |
|---|---:|
| Complete nodes | 32,768 |
| Complete physical edges | 34,093 |
| Complete incidences | 68,186 |
| Original query records / groups | 39 / 17 |
| Selected edges / nodes | 164 / 202 |
| All descriptors at selected nodes | 483 |
| Selected-node kind counts: local reverse / cross-block reverse / forward | 229 / 13 / 241 |

For each node, retain ordered descriptor addresses and kinds. For each edge, retain stored-from/stored-to nodes, the reciprocal descriptor, and its ordinal within each endpoint's sequence. Addresses are provenance used for source joins. **Only descriptor ordinals and kinds enter the later input projections; byte positions, spacing, payload sizes and raw payload words are excluded.** Native/production/raw agree on every field across the complete graph, not merely the selected contexts.

Six tests cover parallel ordering, loops, cross-block kinds, payload-spacing independence, complete coverage and corrupted identities/roles. Full suite: **921 tests in 7.876 seconds**.

Artifacts: [declaration](../../work/mode-incidence-source-selection-v102.json), [Swift source](../../work/ModeIncidenceSourceV102.swift), [raw incidence projection](../../work/mode_incidence_source_v102.py), [production/raw verifier](../../work/verify_mode_incidence_source_v102.py), [tests](../../work/test_mode_incidence_source_v102.py), [native capture](../../outputs/mode-incidence-source-v102/native.json), [full verification](../../outputs/mode-incidence-source-v102/verification.json), [final ledger](../../work/mode-incidence-source-v102-evidence.json): **4,255 bindings**.

## V103 — all original contexts with ordinal inputs

Declare two domains before inspecting their partitions. Both retain the strongest v101 anonymous name/block/band inputs and v97 nongeometry layout/scalar context:

1. Add stored-from/stored-to descriptor ordinals for every chain, terminal alternative and direct shared-owner edge.
2. Additionally retain full endpoint and chain-vertex descriptor-kind sequences.

Canonicalize names and blocks jointly with the additional terminal fields. Independently reconstruct chain orientation from physical endpoints, enumerate terminal structural ties and group complete signatures. Exact full mode-free native/raw projections, current member/header bytes and all 39 original raw mode labels agree.

| Domain | Records | Distinct inputs | Conflicting groups / records |
|---|---:|---:|---:|
| Rich context plus ordinals | 39 | 39 | 0 / 0 |
| Rich context plus ordinals and kinds | 39 | 39 | 0 / 0 |

**All inputs are singletons.** Ordinals distinguish the previously retained conflicts, but no repeated examples support a predictive rule. The result does not establish which field causes mode selection, whether ordering itself depends on mode, or how a new map should order descriptors. No formula, ordering generator, fresh semantic validation or phase exit follows.

Six tests cover descriptor relocation, changed ordinal placement, separate kind inputs, preservation of terminal name/block/ordinal joins, reversed cycles/parallel edges/loops/sharing, forbidden byte positions/labels and complete coverage. Full suite: **927 tests in 7.966 seconds**.

Artifacts: [declaration](../../work/mode-incidence-domains-selection-v103.json), [mode-free complete ordinal input](../../work/mode-incidence-input-v103.json), [signatures](../../work/mode_incidence_domains_v103.py), [independent projection and partition verifier](../../work/verify_mode_incidence_domains_v103.py), [tests](../../work/test_mode_incidence_domains_v103.py), [all partitions](../../outputs/mode-incidence-domains-v103/report.json), [final ledger](../../work/mode-incidence-domains-v103-evidence.json): **4,264 bindings**.

## V104 — complete FI2G ordinal domains

To check beyond the 39 singleton contexts, separately declare two simpler input domains over **all 34,093 physical edges**, without selecting by mode or outcome:

1. Ordered endpoint degrees and the stored-from/stored-to descriptor ordinal pair.
2. Complete ordered endpoint descriptor-kind sequences and the ordinal pair.

Neither includes names, attributes, geometry, chain fields, mode/control labels, absolute identities or byte-layout quantities. One implementation reads the mode-free ordinal projection. Another independently looks up each forward and reciprocal descriptor in the pinned fresh native node sequence, rechecks full incidence coverage, and separately groups every signature/label. Current complete member SHA and every raw first-payload mode agree. This inherits the fresh v102 native source proof; it does not claim a new native predictor or another vendor-manifest audit.

| Domain | Records | Distinct inputs | Conflicting groups | Conflicting records |
|---|---:|---:|---:|---:|
| Degrees and ordinals | 34,093 | 133 | 84 | 33,804 |
| Kind sequences and ordinals | 34,093 | 1,737 | 446 | 31,266 |

**Both domains conflict.** This excludes any deterministic mode function of these particular inputs alone. Richer chain/attribute context remains a separate question; the result does not contradict v103's all-unique rich signatures. All records and failures are retained, including loops, parallel and cross-block incidences. No partial mode generator is admitted.

Six tests cover independent complete lookup, kind-domain separation, identical-input/different-mode preservation, ordinal distinctions, address-spacing independence, complete label/schema refusal and continued generator refusal. Full suite: **933 tests in 7.803 seconds**. Final evidence binds all inherited sources, new declarations/code/logs/reports and previous ledgers.

Artifacts: [declaration](../../work/mode-incidence-full-selection-v104.json), [complete signatures](../../work/mode_incidence_full_v104.py), [independent native lookup/current raw mode verifier](../../work/verify_mode_incidence_full_v104.py), [tests](../../work/test_mode_incidence_full_v104.py), [all complete partitions](../../outputs/mode-incidence-full-v104/report.json), [final ledger](../../work/mode-incidence-full-v104-evidence.json): **4,272 bindings**.

## Foundation question completed by v105/v106

Audit **complete chain/attribute context plus descriptor ordinals across the full FI2G graph**. Use the already source-checked v94 maximal chains, the strongest v95 boundary/attribute/pair/list/metadata/shared-owner context, and the complete v102 ordinal inventory. Declare two domains—ordinal pairs, then additional kind sequences—before scoring. Keep terminal alternatives joined to their fields; independently reconstruct orientation and grouping. Retain every 34,093 edge and all repeated and conflicting cases, rather than extrapolating from v103's 39 singletons.

This bridges the rich selected-context audit and the simpler full-graph exclusions. It adds no fitted depth/geometry expansion. A conflict excludes its declared input domain; a conflict-free result still requires a forward hypothesis, informative independent validation, controlled new graph tests and the remaining Phase 2 field/travel gates. Avoid a source-ID or signature lookup presented as a generator.

The parked FE/incidence semantic branch stays parked. Phase 1 remains evidence-gated; Phases 1–5 remain incomplete. POIs, protected class bodies and semantic reserves remain unscored. Production/apps/source images and changed-member export refusal are unchanged; hardware testing remains deferred.

## Reproduction

Use new output paths; frozen captures and reports refuse overwriting:

```sh
work/ntg-mode-incidence-source-v102 mbndvdca-entg1v19_valid.iso work/mode-incidence-source-selection-v102.json NEW_NATIVE.json
PYTHONPATH=work:webapp python3 work/verify_mode_incidence_source_v102.py mbndvdca-entg1v19_valid.iso work/mode-incidence-source-selection-v102.json NEW_NATIVE.json NEW_SOURCE.json
PYTHONPATH=work:webapp python3 work/verify_mode_incidence_domains_v103.py mbndvdca-entg1v19_valid.iso work/mode-incidence-domains-selection-v103.json NEW_CONTEXT_DOMAINS.json
PYTHONPATH=work:webapp python3 work/verify_mode_incidence_full_v104.py mbndvdca-entg1v19_valid.iso work/mode-incidence-full-selection-v104.json NEW_FULL_DOMAINS.json
```

## Subsequent complete chain/name result

[V105/v106](MODE-CHAIN-NAME-PRESENCE.md) completes the queued full-graph chain/context audit. Ordinals leave two conflicting groups / four records; kinds leave one / two. Minimal own-name presence removes all conflicts across 34,093 edges, with 711 repeated groups / 1,894 records. This supplies an uncontradicted input domain, without a formula or semantics. The current next trial tests eight joint presence/order occupancy candidates; use the implementation plan for execution.
