# Short local records: reciprocal fields and multiplicity — v45

October 4 follow-up: [v46](LOCAL-SHORT-PATH-CONTEXT.md) independently captures the node/path contexts of all five exceptions, rejects sixteen generation models and retains a metadata-free reverse-path witness. The next task is in the [plan](IMPLEMENTATION-PLAN.md); the v45 next paragraph below is historical.

October 4, 2026. **Endpoint-compatible records are not necessarily individual reciprocal partners.** Five source-checked bidirectional groups contain one short record in one direction and two in the other. None of four fixed transformations explains the two selected control fields universally, even in the unique-compatible-partner subset. Record roles and generation remain unresolved; Phase 2 is incomplete.

## Physical input and disclosed discovery

This audit uses all **191,637 short records** in the 65 reused v43 members. Their complete node/attribute/reference inventories were independently compared with raw ISO bytes in [v43](LOCAL-SUMMARY-BIT8.md). The [declaration](../../work/local-short-reverse-selection-v45.json) tests short-control bits **6–7** and **10–11**, mask **0x0CC0**, without naming their semantics.

The earlier transpose experiment only exchanges the positions of those two fields. Common controls such as `0x0650` and `0x0AB0` also suggest reflecting the internal two bits. Four fixed candidates were tested: identity, transpose, internal reflection, and transpose plus reflection. Other control bits, including source-end bit 5, are outside these predictions. A changed field-only value is not an entire regenerated control word.

Complete reused discovery scoring preceded the **2,507-binding pre-native-corroboration freeze**. This ordering is disclosed; no pre-discovery freeze or fresh rule validation is claimed. Subsequent independent Swift scoring and source-identity verification reproduce all counts and failures. AU19/BE0K reserved bodies were not opened for this trial. No model was adjusted after freezing.

## Multiplicity: verified source relationship

Group each directed short reference by member, source descriptor, target descriptor and both stored endpoints. Reverse the addresses and endpoint tags to obtain its opposite group.

| Forward records in group | Opposite records in group | Directed groups |
|---:|---:|---:|
| 1 | 1 | 109,046 |
| 2 | 2 | 41,288 |
| 1 | 2 | 5 |
| 2 | 1 | 5 |

Across individual source records, **109,056** have one endpoint-compatible opposite record and **82,581** have two. The unequal groups form five bidirectional cases: three in FRAX, one in GR0C and one in PO0V. They are source observations, not proof of travel direction, duplicate routes or allowable maneuver counts.

Example: `ED722_FRAX_1.xac`, descriptors **28310 ↔ 28440**, both selected ends **1**. The 28310 side contains short controls `0x0270` and `0x0231`; the 28440 side contains only `0x0231`. Every physical record is retained. Do not manufacture a missing partner or remove a record to impose a one-to-one model. All ten directed exception inventories, including control-word positions, are in [multiplicity evidence](../../outputs/local-short-reverse-v45/discovery/multiplicity.json).

## Field transformation result

| Model | Records with every compatible partner matching | Records with at least one compatible partner matching | Unique-compatible records matching |
|---|---:|---:|---:|
| Identity | 35,269 | 114,546 | 35,269 |
| Transpose | 20,387 | 99,776 | 20,387 |
| Reflect internal bits | 93,914 | 176,495 | 93,914 |
| Transpose + reflect | 92,523 | 173,360 | 92,523 |

The first two columns each cover all 191,637 source records; the last covers the 109,056 records with a single endpoint-compatible partner. The strongest reflection model still fails **15,142 unique-compatible records**. An “at least one match” score cannot identify a semantic partner among multiple candidates. Failure of the stricter every-partner criterion also does not prove that all compatible records should share these fields.

The [full scores and failure indices](../../outputs/local-short-reverse-v45/discovery/scores.json), [physical cases](../../outputs/local-short-reverse-v45/discovery/cases.json) and [independent verification](../../outputs/local-short-reverse-v45/discovery/verification.json) preserve the scope. No universal reversal primitive or record-generation rule is admitted.

## Checks and next work

Python decodes two-bit values and swaps/reflections; Swift independently permutes the corresponding bit positions. Native scores and multiplicity counts agree, and the verifier rechecks every physical identity against the pinned v43 inventories. Six new tests include field-boundary/refusal checks and exhaustive transform involutions. A pre-freeze hand fixture originally used fields `(1,2)`, which have two distinct transform results; it was corrected to `(1,0)` for four results without changing models or source scores. All **695 Python tests pass**.

Files: [field candidates](../../work/local_short_reverse_v45.py), [complete probe](../../work/local_short_reverse_probe_v45.py), [native audit](../../work/LocalShortReverseAuditV45.swift), [verifier](../../work/verify_local_short_reverse_v45.py), [tests](../../work/test_local_short_reverse_v45.py), [freeze](../../work/local-short-reverse-freeze-v45.json) and [final evidence](../../work/local-short-reverse-v45-evidence.json). Apps, production writer and source ISO are unchanged; export remains refused.

**Next:** inspect explicit node/path and extension context of the five unequal groups. Establish which additional observable distinguishes record roles and multiplicity before assigning a reciprocal partner or generating new relationships. Keep unsupported branching/ordering and travel-permission meanings explicit. No additional reflection or bit-8 relation model is the automatic next task.

Reproduction: the pinned native audit takes `outputs/local-short-reverse-v45/discovery/cases.json` and a new output path; build it with `swiftc -parse-as-library -swift-version 5 -O` and the v45 Swift file. `python3 work/verify_local_short_reverse_v45.py` verifies existing frozen results and writes `verification.json`, so use a copied output directory or a separately versioned verification runner if repeating it. Do not overwrite frozen evidence.
