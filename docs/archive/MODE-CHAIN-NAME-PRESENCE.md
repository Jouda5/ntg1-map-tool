# Complete chain inputs and street-name presence — v105/v106

October 5, 2026. This follows the [complete incidence audit](MODE-INCIDENCE-CONTEXT.md). It tests all **34,093 FI2G physical edges**, including modes 0–3, loops, parallel and cross-block incidences. Complete input consistency is a prerequisite for a possible generator; it does not generate modes or establish routing permissions.

## V105 — full chain/attribute context with ordinals

Extend the strongest v95 domain: query-aligned maximal-chain layout/orientation, expanded attributes, normalized pairs/lists, raw vertex metadata, anonymous direct/shared-owner roles and every terminal alternative's attributes, opposite degree and metadata. Add forward/reciprocal descriptor ordinals for every chain, terminal and direct-owner edge. The second domain also supplies complete endpoint and chain-vertex descriptor-kind sequences.

Keep a terminal edge's fields and ordinal context in the same tuple before sorting. Absolute descriptor/node/shared-owner identities remain source joins; they do not enter signatures. Byte positions, spacing, payload sizes/words, geometry, names and mode/control labels are excluded.

| Domain | Distinct inputs | Conflicting groups / records | Repeated groups / records | Singletons |
|---|---:|---:|---:|---:|
| Full chain context and ordinals | 31,898 | 2 / 4 | 1,245 / 3,440 | 30,653 |
| Additionally descriptor kinds | 32,884 | 1 / 2 | 726 / 1,935 | 32,158 |

Both still exclude deterministic mode generation from their declared inputs. Independent reconstruction uses original graph endpoints rather than supplied chain direction fields, and looks up forward/reciprocal descriptors in the pinned native node sequence rather than trusting projected slots. Every joined signature and separately reconstructed complete partition agrees. Current complete member SHA and all 34,093 raw first-payload mode words match; complete fresh v94 chain and v102 native/production/raw incidence proofs remain bound.

The remaining cases are retained with physical addresses solely for provenance:

| Domain | Queries and modes | Chain layout |
|---|---|---|
| Both domains | `238532: mode 2`, `307924: mode 0` | One edge, boundary degrees 1 / 3 |
| Ordinals without kinds | `235170: mode 1`, `312460: mode 0` | One edge, boundary degrees 3 / 3 |

After the frozen v105 result, inspect **every** remaining conflict in the already exposed v96/v98/v100 captures. For the strongest pair, own/direct-owner scalar words are absent, endpoint coordinate widths are two, optional flags are zero, and literal bands are 4 / 6. The first query and its owner have no street-name associations; the second and its owner each have name occurrence 542. Those numeric IDs are provenance, not candidate features. This motivates the minimal presence test below; it is reused discovery, not untouched validation.

Six tests cover reversed chains/cycles, loops/parallel edges/junction returns, terminal attribute/ordinal joins, separate kind inputs, relocation/payload-spacing independence, external shared owners, complete conflicts and label/schema/coverage refusals. **939 tests pass in 7.873 seconds.**

Artifacts: [declaration](../../work/mode-chain-ordinals-selection-v105.json), [signatures](../../work/mode_chain_ordinals_v105.py), [independent native lookup/orientation and partitions](../../work/verify_mode_chain_ordinals_v105.py), [tests](../../work/test_mode_chain_ordinals_v105.py), [all complete partitions](../../outputs/mode-chain-ordinals-v105/report.json), [final ledger](../../work/mode-chain-ordinals-v105-evidence.json): **4,280 bindings**. The declaration discloses inspecting the historical v94 mode-label output before freezing; no v105 partition was examined before that freeze.

## V106 — minimal street-name presence

Separately declare two refinements of the strongest complete v105 domain:

1. Append only a boolean indicating whether the **queried edge** has any street-name association.
2. Additionally append the corresponding boolean for its **direct shared owner**.

Do not include literal name IDs, spelling, classes, tags/trailers, quantities, geometry or mode labels. Presence is supplied association context; it does not prove the link's external entity type, road class, legal access or the vendor's reason for choosing a mode.

| Domain | Distinct inputs | Conflicting groups / records | Repeated groups / records | Singletons |
|---|---:|---:|---:|---:|
| Own association presence | 32,910 | 0 / 0 | 711 / 1,894 | 32,199 |
| Own and direct-owner presence | 32,910 | 0 / 0 | 711 / 1,894 | 32,199 |

**Own presence distinguishes the last conflicting pair; owner presence adds no further distinction here.** The repeated records comprise **1,825 mode 0, 32 mode 1 and 37 mode 2** examples. There are no repeated mode-3 examples. All 34,093 records remain represented; singletons and uninformative repetitions must not be presented as independent validation.

Complete current name-section bytes match both pinned source captures. Independently reparse the current section's associations and require exact native/raw agreement on all ordered occurrences, duplicates and unnamed edges. Recompute native descriptor lookup and chain orientation, check every raw current mode, verify every augmented signature reduces exactly to its original v105 signature, and separately reconstruct every partition. All checks pass. This inherits the v98/v102 native source admissions; no new native predictor or vendor-manifest audit is claimed.

Six additional tests isolate own versus owner presence, show spelling/IDs/duplicates do not enter features, preserve loops/parallel edges/cycles/relocation/conflicts, reject leaked labels and require complete coverage. **945 tests pass in 7.799 seconds; all 4,289 final evidence bindings verify.**

Artifacts: [declaration](../../work/mode-chain-names-selection-v106.json), [mode-free presence input](../../work/mode-chain-name-presence-input-v106.json), [signatures](../../work/mode_chain_names_v106.py), [independent current-name/native/refinement verifier](../../work/verify_mode_chain_names_v106.py), [tests](../../work/test_mode_chain_names_v106.py), [all complete partitions](../../outputs/mode-chain-names-v106/report.json), [final ledger](../../work/mode-chain-names-v106-evidence.json).

## What this permits

The declared rich inputs are **uncontradicted on this complete reused member**. No executable formula or generator has been established. A table mapping signatures to the observed modes would be a source lookup, not a supported encoder. Descriptor order, unknown node metadata and expanded road attributes remain supplied context; a new map still needs their generation and interpretation. The result also does not identify whether name presence or ordering causes the classification.

Phase 2 remains incomplete: mode generation, target applicability, ordering/multiplicity/widths, controls/summaries and supported travel semantics still need their explicit gates. No changed member or derived image is admitted. Phase 1 remains evidence-gated; FE semantics, protected class bodies, semantic reserves and POIs stay parked. Hardware acceptance remains deferred.

## Subsequent bounded generation trial

Move from input exclusions to **eight fixed joint name-presence/descriptor-order occupancy candidates**, with a declaration and implementation frozen before scoring. Each candidate uses only physical endpoints, complete incidence kinds/ordinals and own-link name presence:

- Observe either the selected endpoint or the opposite endpoint.
- Require at least one other physical incidence at that observed node whose link's name-presence boolean differs from the query link's.
- Require the query incidence to be either first or last, using either all node incidences or only incidences of the query descriptor's kind.

The two endpoint choices × two ordinal extrema × two ranking scopes give eight candidates. Emit occupancy bits for the original selected `from`/`to` ends; treat them as stored groups, without an access/turn interpretation. Preserve loop incidences separately, and never rank by byte spacing, payload size, literal name ID or desired mode. Name-only and kind-only families already excluded by earlier domains remain stopped; every new candidate explicitly joins presence with ordinal placement.

Test independently in Python and Swift, then score **all 34,093 edges and every mode** against a separate label file. Retain all predictions/confusion cells/failures. If all fail, stop that finite family without retuning or reserved scoring. A complete survivor would still require informative independent fixtures, generated-order/association dependencies, controlled new graphs and the remaining semantic gates. [V107](MODE-JOINT-OCCUPANCY.md) now executes all eight and rejects each on complete discovery, with independent Python/Swift/raw agreement. The finite family is stopped; see its next foundation evidence decision.

## Reproduction

Use fresh paths; existing reports refuse overwriting:

```sh
PYTHONPATH=work:webapp python3 work/verify_mode_chain_ordinals_v105.py mbndvdca-entg1v19_valid.iso work/mode-chain-ordinals-selection-v105.json NEW_CHAIN_ORDINALS.json
PYTHONPATH=work:webapp python3 work/verify_mode_chain_names_v106.py mbndvdca-entg1v19_valid.iso work/mode-chain-names-selection-v106.json NEW_NAME_PRESENCE.json
```
