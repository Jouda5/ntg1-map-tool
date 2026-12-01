# Local target-set applicability and wide transit — v49

Follow-up: the [v50 complete role audit](LOCAL-WIDE-TRANSIT-ROLES.md) now finishes the bounded next task below, retaining every exception and separating forced from derived reverse paths. All 2,106 qualifying near/far controls match; 36 bit-8 clearing pairs provide the subsequent exit-junction context question. V49 results and evidence remain unchanged.

October 4, 2026. **Connectivity through mode-0 links does not generate the complete local relationship target sets.** All four predeclared closure models fail the complete retained inventory. The subsequent source audit identifies a concrete missing input domain: some wide relationships traverse nonzero-mode links internally. Supplied endpoint occupancy and mode are still inputs, not generated meanings. Phase 2 remains incomplete.

## Frozen contract and hypotheses

Following the [v48 field stop](LOCAL-SHORT-PAIR-GENERATION.md), the [declaration](../../work/local-target-sets-selection-v49.json) tests applicability independently of unresolved controls and record multiplicity. Use every node and physical edge in all 65 retained v43 members, with **no graph/component/path size exclusion**. Input edges supply only descriptor identity, both endpoint nodes and local mode; references, attribute words, controls and labels are forbidden in the prediction schema.

Mode 0 defines the initial connector graph. Existing storage evidence supplies occupancy: mode 1 has a from group, mode 2 a to group, mode 3 both. An occupied slot is a descriptor plus selected end. Boundary self-loops retain two separate slots. This tests targets **conditional on supplied classification/occupancy**; it does not derive which new roads should have those groups.

Four fixed target-set models:

1. **Component occupied:** every occupied nonzero-mode slot in the source node's mode-0 component, including the identical source slot.
2. **Node occupied:** occupied slots at the same node only, a control against traversing interior connectors.
3. **Component all nonzero:** both endpoint slots of every nonzero-mode edge in the component, ignoring target occupancy.
4. **Component without identical slot:** the first model with the exact source descriptor/end excluded.

Generate complete target sets as component/node catalogs, then query every occupied source slot. Factorization avoids repeating enormous Cartesian products; it does not truncate them. Compare stored target descriptor/end **sets**, retaining all physical records, widths and duplicates in separate labels. Regenerating a target set is not generating width, multiplicity, ordering or a complete record.

## Complete results

The retained inventory has **318,498 occupied source slots / 482,157 physical records**: **191,637 short + 290,520 wide**. There are **440,858 distinct source-slot/target-slot relationships** and **41,299 additional physical records sharing an already counted target slot**. These may differ in widths/fields; they are not discarded or declared redundant. Every source slot has its complete nonempty physical group.

| Candidate | Exact source groups / 318,498 | Predicted targets absent from source | Stored targets outside prediction |
|---|---:|---:|---:|
| Component occupied | 14,626 | 5,451,858 | 45,742 |
| Node occupied | 15 | 331,774 | 425,594 |
| Component all nonzero | 14,564 | 14,493,968 | 45,742 |
| Component without identical slot | 214,564 | 5,148,528 | 60,910 |

**No complete survivor exists.** Stop all four hypotheses without retuning or reserved access. Excluding the identical slot changes the score substantially but is not a valid universal exclusion: **15,168** stored target sets include that same slot. All those physical self-slot records are short; no wide self-slot record occurs. Source grouping and complete set comparison do not identify legal U-turns or maneuver permissions.

Of the source groups, **317,112** have at least one mode-0 component edge. Every stored target end is marked occupied by its own supplied mode. Nevertheless **45,742 distinct targets** lie outside the source's mode-0 component. The [manifest](../../outputs/local-target-sets-v49/discovery/manifest.json) indexes complete graphs, labels, catalogs and all per-source scores. The [independent report](../../outputs/local-target-sets-v49/verification.json) rechecks every count and every per-source missing/extra value; [witnesses](../../outputs/local-target-sets-v49/witnesses.json) preserve explicit set differences. Complete differences can be reconstructed from the factorized catalog and physical labels without an omitted-target cap.

## Post-score width and full-graph association

After the frozen discovery/independent checks, a [separately frozen context scope](../../outputs/local-target-sets-v49/context-selection.json) selects **all** 45,742 cross-component targets. No case is selected for a desirable field or cost. Separate the record widths and trace only **independently forced physical full-graph walks**: exclude the incoming incidence, require one remaining incidence at every step, stop at the selected target node, and preserve branch/dead-end/cycle/target-exclusion statuses. This walks through every local mode; it neither chooses among branches nor matches desired quantities.

Results:

- All **45,742** cross-component targets are wide records, one physical record each. No short reference crosses mode-0 components in this cohort.
- **2,132** have a forced full-graph walk. The independent legacy raw-graph walk agrees on admission and every physical descriptor/direction/mode. All of them contain at least one **nonzero local-mode interior link**, with **2,138** such edge traversals in total.
- **43,610** stop at a branch and are retained without an assigned path. No partial path is promoted. This audit does not show what walk the vendor consumer selects for them.
- All **2,484,845 graph links** have their local-mode bits independently checked against the current raw first payload word at the native-confirmed forward descriptor. Modes are link-local, including when shared attributes come from another descriptor. This prevents treating a cached mode or shared-base assumption as the evidence for the new association.

The [complete context report](../../outputs/local-target-sets-v49/context.json) retains every selected group's records/status/path and four full source witnesses. The [capture/audit tool](../../work/local_target_context_v49.py) additionally compares native forward ownership and current member hashes. Source mode words and full-graph paths corroborate an association, not permissions or a new target rule.

### Source example: AU18

`19270 → 18574`, selected ends **0,1**, stores wide prefix `[5169, 9292, 439]`. The independently forced interior descriptors, all traversed in reverse, are:

```text
19258 → 19222 → 19302 → 19344 → 19332 → 19356 → 19370
```

The first six have mode 0; **19370 has mode 2**, verified from raw first payload word `0xA822`. Source 19270 has mode 1 (`0x9818`); target 18574 has mode 2 (`0xA7FF`). All three and the interior links expand to attribute word `0x64081431`, with full extensions/references preserved in the witness.

Source 19270 references both **19370** and **18574**, selected end 1 for each. The former belongs to its mode-0 closure; the latter requires passing through 19370. Thus a link with a local tail can simultaneously be an earlier target and an interior link of a farther relationship. Mode presence alone cannot be a universal stopping boundary. This observation does not identify a routing permission, target ordering rule or the applicable transit condition.

Other retained forced witnesses include `54086 → 54234`, ends 0,1, traversing mode-2 link 54192 internally, and `57070 → 650178`, ends 1,0, traversing mode-1 link 650150 internally. The association is not specific to one expanded attribute word. Opposite stored references remain present; a reversed physical path must not automatically be called independently forced when its starting node branches.

## Verification, tests and preservation

- [Python union-find predictor](../../work/local_target_sets_v49.py) and [producer](../../work/local_target_sets_probe_v49.py) use label-free graphs. [Swift](../../work/LocalTargetSetsAuditV49.swift) independently constructs components by queue traversal. All 65 complete catalogs, component sizes/edge counts, endpoint slots and node catalogs agree.
- [Independent Python verifier](../../work/verify_local_target_sets_v49.py) reconstructs every catalog and per-source score separately, checks all physical record identities/order/widths, and rereads current ISO member bytes. Pinned v43 field inventories and v48 native source facts bind the same members. Nine-MD5 admission is inherited from that complete v48 source capture; this trial does **not** claim another whole-ISO manifest audit.
- [Eight new tests](../../work/test_local_target_sets_v49.py) cover independent occupancy/connectivity, added/removed connectors, relocation, cycles/parallel edges, distinct self-loop endpoints, duplicate/width retention and label/schema/type refusal. **727 full-suite tests pass** (7.937 seconds). Native hand connectivity/self-loop fixture and four schema refusals pass. Complete source/native prediction agreement supplies the substantive real-data verification.
- [Pre-discovery freeze](../../work/local-target-sets-freeze-v49.json): **2,985 bindings**. [Final evidence](../../work/local-target-sets-v49-evidence.json) retains every inherited binding and all new code, source-derived inputs, predictions, scores and post-score context. The later association stage is disclosed. Candidate rules were not changed after freezing.

AU19/BE0K reserved bodies remain unopened. Production writer, apps and source ISO are unchanged; mutation export stays refused. Applicability, widths, multiplicity, ordering, controls and travel meanings remain unfinished Phase 2 requirements.

## Next bounded task

Audit the **physical endpoint-group roles of nonzero-mode interior links** across the 2,132 forced wide fixtures, retaining counterpart relationships and present/omitted targets. Compare supplied mode bits with actual traversal incidence and surrounding attributes/metadata. Seek an explicit transit/termination or record-role association before declaring another applicability generator. Keep the self-slot fixtures and same-component omissions as controls. Mode-0-only closure and blanket self-target removal remain rejected families; no desired-field path selection or automatic candidate expansion.

## Reproduction

Use new output paths; frozen files are never overwritten:

```sh
python3 work/local_target_sets_probe_v49.py work/local-target-sets-selection-v49.json NEW_DISCOVERY
swiftc -parse-as-library -swift-version 5 -O -module-cache-path work/swift-cache-parity work/LocalTargetSetsAuditV49.swift -o NEW_BINARY
NEW_BINARY NEW_DISCOVERY/ED722_AU18_1-inputs.json NEW_NATIVE/ED722_AU18_1-native.json
python3 work/verify_local_target_sets_v49.py mbndvdca-entg1v19_valid.iso NEW_DISCOVERY NEW_NATIVE work/local-target-sets-freeze-v49.json NEW_VERIFICATION_JSON
python3 work/local_target_context_v49.py mbndvdca-entg1v19_valid.iso outputs/local-target-sets-v49/context-selection.json NEW_CONTEXT_JSON
```

Create `NEW_NATIVE` and run the native predictor once for each manifest member. The context tool binds the original discovery/native inputs; replay does not create untouched validation.
