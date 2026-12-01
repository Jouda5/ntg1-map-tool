# Local summary bit 8 — Phase 2 source audit, v43

**Software-consumer follow-up, October 6, v165:** [The class-7 source transfer](SOFTWARE-LOCAL-RECORD-CONSUMER.md#wide-summary-bit-8-reaches-internal-flag-17) copies summary bit 8 to internal row flag 17. All 524,288 bit-transfer cases per software variant pass. The meaning of flag 17 and summary-bit generation remain unknown; existing failed models remain rejected. Current work traces caller use of that flag; the next-work paragraphs below are historical.

Subsequent v44: [all 33 fixed simple extension relations fail](LOCAL-EXTENSION-RELATIONS.md) complete discovery, with no reserved body access or promoted rule. The current Phase 2 task follows the [short-record multiplicity audit](LOCAL-SHORT-MULTIPLICITY.md); the next-work paragraph below records the v43 handoff.

October 4, 2026. **Bit 8 is specific to a relationship; it cannot be generated solely from the source link and its stored endpoint.** The new source corroboration also excludes deterministic rules based only on the two boundary attribute words or the complete ordered path attribute words/directions. Its meaning and forward generation remain unresolved. Phase 2 is incomplete.

## Observation and declared scope

The old source-attribute bit-19 copy rule retained 33 discovery failures and 1,167 later source-audit failures in [analysis 0.17](LOCAL-SUMMARY-ATTRIBUTES.md). Reused discovery inspection found differing bit-8 labels for the same source descriptor/endpoint and for identical path attribute signatures. The [declaration](../../work/local-control-selection-v43.json) discloses that preliminary inspection. The [freeze](../../work/local-control-freeze-v43.json) pins 2,408 implementation/evidence bindings before new ISO corroboration; it is not a pre-discovery freeze or a fresh predictive-rule trial.

All 65 members are reused: the union of the 19 discovery fixtures and the 48-member v17 audit, with two overlapping members. No reserved cohort was opened. The test asks whether equal inputs under four fixed signatures can have unequal output labels. One source-verified conflict excludes every deterministic rule using that signature alone, independently of its fitting percentage.

## Independent source result

The new Swift exporter and a separate raw backlink/vector/payload/local-tail parser agree on complete inventories of **2,276,316 nodes, 2,484,845 forward links and 290,520 wider local records** across the 65 members. Both source readers require the nine vendor manifest payloads to pass. Complete member hashes, allocation, node coordinates, expanded/shared attributes, extension words, reference framing, targets and endpoint tags agree.

The raw parser independently reproduces all **56,924 retained topology-forced paths**, including path order/orientation and boundary/interior pair/list fields. It recovers exactly all **1,167 old failures** among the original **215,238** wider audit records. These are corroborated reused records, not additional fresh validation.

| Input signature | Discovery groups with conflicting bit-8 labels | Implication |
|---|---:|---|
| Same member/source descriptor/stored endpoint | 23 | Any single source-link flag, including an orientation-adjusted flag, is insufficient |
| Both boundary attribute words and both endpoint tags | 16 | Boundary-word-only generation is insufficient |
| Those boundary inputs plus the complete ordered interior attribute words and traversal directions | 17 | Even the complete attribute-word sequence is insufficient |
| Boundary/interior attribute words plus decoded pair/list extension values, endpoints and ordered directions | 0 | No contradiction in this cohort; this does **not** prove a function, interpretation or generator |

For the complete 65-member wider-record inventory, the first two signatures have **1,297** and **799** conflicting groups respectively. Branching paths remain included for these endpoint-only checks. They are not promoted to forced paths.

Concrete same-source example: `ED722_FRDX_1.xac`, source descriptor **45642**, stored source end **1**, has summaries to **47212** and **47308** with first words **0x14A8** and **0x15AF**. Their bit-8 values differ despite the identical source descriptor and endpoint. The full [report](../../outputs/local-control-v43/corroboration/report.json) retains every conflict; [77 complete discovery witnesses](../../outputs/local-control-v43/corroboration/witnesses.json) retain the checked attribute/extension/path context. Counts describe conflicting input groups, not newly decoded fields.

## Implementation checks and limitations

- [Native capture](../../work/LocalControlSourceV43.swift), [independent raw scan](../../work/raw_local_control_v43.py), [input-domain audit](../../work/local_control_v43.py), [source verifier](../../work/local_control_probe_v43.py), and [evidence](../../work/local-control-v43-evidence.json).
- Nine new tests cover collision/refusal behavior, endpoint/direction distinctions, extension controls, branch exclusion, raw framing and label tampering. All **683 Python tests pass**. The new native source executable builds and all 65 raw/native comparisons pass.
- All 2,401 earlier v38 evidence bindings remain unchanged. The final v43 evidence retains 2,478 bindings. Production/apps and source ISO are unchanged; export remains refused.
- No travel permission, turn restriction, bit-8 semantic meaning, relationship applicability or new-map generation rule follows. Additional unexamined inputs could matter. Empty collision sets only identify an input domain not yet excluded.

## Next bounded work

Use the retained conflicting word-only signatures to discriminate explicit **pair/list extension and relationship/path context**. Start with matched source cases, including the example above, and identify which additional observable differs. Declare a finite source-derived candidate, negative controls and an informative validation reservation before scoring a proposed forward rule. Keep the FE escape and exact-cost branches parked without new evidence. Do not invent an attribute-copy fallback or enlarge a sample simply to improve fit.

Reproduce the source corroboration using fresh output directories, while preserving frozen output/code:

```sh
work/ntg-local-control-v43-source mbndvdca-entg1v19_valid.iso work/local-control-selection-v43.json /tmp/local-control-v43-native
python3 work/local_control_probe_v43.py mbndvdca-entg1v19_valid.iso work/local-control-selection-v43.json /tmp/local-control-v43-native /tmp/local-control-v43-corroboration
```

The pinned native binary was built from `Core.swift`, `Geometry.swift`, `Attributes.swift`, `Names.swift`, `Costs.swift` and the v43 source exporter using Swift 5 mode and optimization. The exact selection, frozen inputs and source hashes are part of the evidence.
