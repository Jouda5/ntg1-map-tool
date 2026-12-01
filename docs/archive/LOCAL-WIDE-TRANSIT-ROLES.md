# Physical wide-reference transit roles — v50, October 4, 2026

Follow-up: [v51](LOCAL-WIDE-JUNCTION-CONTEXT.md) now completes the all-pair exit-context audit queued below. Every raw/native physical context agrees; matched numeric pair values provide the subsequent input-domain question. V50 evidence and limits are unchanged. Final v50 evidence retains **3,349 verified bindings**.

## Result and scope

The [v49 target-set audit](LOCAL-TARGET-APPLICABILITY.md) established wide references whose independently forced physical paths include nonzero-mode links. V50 audits every such context and its actual opposite reference group. It identifies a near/far reference association but does not establish a universal target generator, permissions or legal turn behavior.

The declared scope contains **2,132 independently forced cases**, **2,128 additional derived reverse cases**, and **63 members**. Four original cases also have independently forced reverse paths. A mechanically reversed path is retained with its original branch status; it is not promoted to a separately forced vendor path.

The main declaration and **3,331 bindings** were frozen before complete role/source capture. All original source/target/interior short and wide references are counted separately. No record is selected as a semantic partner using its fields. All **4,268 traversal rows** agree between Python, independent source verification and native Swift. Current complete source-member hashes match the pinned raw/native inventories. This reuses the v48/v49 full source proofs rather than claiming a new whole-disc admission scan.

## Physical roles and exceptions

A forward traversal enters stored end 0 and leaves end 1; a reverse traversal enters end 1 and leaves end 0. A nonzero-mode link is:

- `source_facing`: only its entry endpoint group exists;
- `target_facing`: only its exit endpoint group exists;
- `both`: both groups exist.

These labels describe storage relative to the given physical path. They are not access directions.

| Independently forced traversal role | Last interior link? | Source references its entry? | Count |
|---|---|---|---:|
| Source facing | Yes | Yes | 2,091 |
| Source facing | No | No | 5 |
| Target facing | Yes | No | 22 |
| Target facing | No | No | 5 |
| Both | Yes | Yes | 15 |

The total is **2,138 traversals**. The source-facing-only and last-interior-only universal hypotheses both fail. All **47 exceptional traversals / 42 cases** are indexed, including the five nonterminal source-facing cases. Every primary entry node has physical degree two; ten exits also have degree two. A local mode is not a universal stopping boundary.

There are **2,106 source-to-entry wide records**, each with an actual entry-to-source wide record. No primary source-to-exit, target-to-entry/exit, interior-to-target, or exit-to-source record is present in these endpoint-exact comparisons. The derived reverse rows show the corresponding target-to-exit/exit-to-target association. Missing records are observations about this corpus, not statements that physical travel is prohibited.

## Near/far field association

After role scoring, a separate declaration froze **all 2,106 qualifying rows** before comparing fields. Each source/end has one actual near wide reference to the interior link's entry and one actual far wide reference to the original target. The farther physical path appends that interior link and reaches the target at its exit junction.

| Field comparison | Equal pairs / total |
|---|---:|
| Complete normalized control word | 2,106 / 2,106 |
| First extra/summary word | 0 / 2,106 |
| Raw second quantity | 0 / 2,106 |
| Raw third quantity | 0 / 2,106 |

All thirteen normalized control bits remain unchanged. The known source-linked summary mask `0x1C18` matches the source attribute in both records. First-summary bit changes are: bit 0: 572; bit 1: 1,351; bit 2: 284; bit 5: 84; bit 6: 60; bit 7: 39; bit 8: 36. All other first-summary bits remain unchanged.

Post-score direction inspection finds **1,898 pairs with bit 8 clear in both**, **172 set in both**, and **36 clearing from near to far**. No pair changes clear to set. In **31 of the 36 clearing pairs**, source, near-target and far-target expanded attributes are identical. For example, AU18 source 19270 references near link 19370 and far link 18574; first words change `5431 → 5169` while all three attributes are `0x64081431`.

This rejects simple monotone OR propagation of bit 8 over these extensions. It does not establish why the bit clears, whether a turn or record role causes it, or a global rule. The raw quantity changes do not supply geometry-to-quantity generation. Control equality is an association conditional on actual source records, not independent generation from a new graph.

## Verification and retained artifacts

- [Main declaration](../../work/local-transit-roles-selection-v50.json), [freeze](../../work/local-transit-roles-freeze-v50.json), and [final evidence](../../work/local-transit-roles-v50-evidence.json).
- [Role implementation](../../work/local_transit_roles_v50.py), [complete capture](../../work/local_transit_roles_probe_v50.py), [independent verifier](../../work/verify_local_transit_roles_v50.py), and [native audit](../../work/LocalTransitRolesAuditV50.swift).
- [Complete exception index](../../outputs/local-transit-roles-v50/exceptions.json), [separate pair declaration](../../outputs/local-transit-roles-v50/field-pair-selection.json), and [all field pairs](../../outputs/local-transit-roles-v50/field-pairs.json).
- [Verification report](../../outputs/local-transit-roles-v50/verification.json) and [tests](../../work/test_local_transit_roles_v50.py): **734 full-suite Python tests**, seven new tests, a native hand fixture and five schema refusals pass.

All previous evidence is retained and bound. Reserved AU19/BE0K bodies remain unopened. Production writer, apps and source ISO are unchanged; export remains refused. Phase 2 is incomplete.

## Next bounded question

Capture complete physical exit-junction incidence, node metadata and boundary geometry for every near/far pair, retaining unchanged-bit controls alongside all 36 bit-8 clearing cases. Verify the contexts against current source and independent native inventories before proposing a field rule. The added junction is a concrete source-linked input to examine; do not retune the failed word-only or simple extension families, choose a branch by the desired summary, or reopen FE operands without a new relationship. Full applicability, occupancy, widths, ordering, multiplicity, controls and travel semantics remain required by the Phase 2 exit.
