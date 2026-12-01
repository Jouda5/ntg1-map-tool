# ZE name lookup with explicit section namespaces

October21,2026. The earlier complete lookup studies use initialized section1 as an explicit alias for each source pair. The [namespace adapter](../../work/rea_name_lookup_namespace.py) executes the original ZE/MMI initialization and public lookup ABI with a supplied twelve-bit section ID. The [frozen synthetic probe](../../outputs/rea-name-namespace-2026-10-21/declaration.json) passes **528 original entries /264 paired queries**. The complete source trial below now also passes under actual source header IDs and both options. The fixed renamed-candidate trial is running; initialized ownership/collection assumptions remain explicit.

The exact retained [global tile catalog](../../outputs/group-tiles-v68/verification.json) supplies member-header IDs: Vatican `ED722_VA01_1.xac` is2904 and Monaco `ED722_MO00_1.xac` is1873. These values come from each recorded XAC header's BE16 field+76 and agree with the independently audited catalog. The synthetic probe does not substitute those headers for the actual upstream caller/loader; it tests whether the explicit IDs work under initialized collection preconditions.

## Operation and observations

The adapter initializes a flat runtime collection and selected MMI slot, passes the supplied ID through the original ZE header slice with R14, then reruns the actual MMI getter/header slices using that ID. The selected serialized ZE/MMI/FE bytes stay unchanged. Lookup receives the section argument in R7 and an encoded root in the declared ZE form:

```text
0x80000000 | (section_id << 16) | physical_name_id
```

The namespace projection helper's actual literals retain twelve section bits; the root classifier's kind mask is `0xf0000000`. The probe verifies IDs0,1,1023,1024,1873,2047,2048,2904,3071,3072 and4095, both selectors, both original option values and both firmware images. Each case uses the same two synthetic names/classes, missing/full/proper-prefix queries, actual option accessors and exact retained FE data. Query domain here uses the normal no-minimum sentinel; physical-namespace minimum-ID variants have not been independently scored.

The independent hypothesis model preserves the established lookup decision/bitset and replaces only a successful result's namespace. All declared outcomes agree. All3,073 executed offsets have retained byte evidence; the added FE branches have the separate raw/structured check. No new instruction semantics, returned text/ID/bitset/group hook or source/production mutation is introduced. Source immutability checks compare the same contiguous mapped byte arrays directly to avoid per-byte harness overhead; original instruction reads/writes still use the unchanged machine memory implementation.

This is bounded namespace behavior, not proof of full loader initialization. The fixture explicitly supplies the collection, its count and selected cached section. Source section/cache objects are not loaded through the complete real dispatcher. The probe demonstrates no mismatch for its declared cases; it does not establish every caller, locale, malformed state or generated map.

## Complete source trial, then fixed rename

The [physical-section source declaration](../../outputs/rea-name-physical-section-2026-10-21/declaration-v3.json) freezes the same twelve exposed source pairs and all7,025 retained queries under **both options and both images**:14,050 paired queries /28,100 original entries. Each member's source header supplies its ID; the retained directory supplies the initialized collection count. The actual configuration1 group-lookup call must receive that same ID, and all return IDs/bitsets must agree with the independent model and the prior alias-normalized source results. No new reserve, source ISO or POI body is opened.

The [runner](../../work/rea_name_physical_section_source.py) refused scoring until both complete alias-source option trials passed. Their63/76 frozen bindings were checked before launch. The [complete physical-section source report](../../outputs/rea-name-physical-section-2026-10-21/report.json) now passes **14,050 paired queries /28,100 original entries /1,038,813,804 instructions**, with5,630 actual physical-ID FE membership calls. All queries match, no failure/refusal or missing executed byte coverage remains, and all94 frozen bindings were rechecked before advancing. Unused earlier declarations are retained. Version2 corrected final-report error retention before source scoring; version3 uses [independently validated execution indexes](REA-MACHINE-ACCELERATION.md), preserving original opcode semantics, query selection and gates.

The [physical rename trial](../../outputs/rea-rename-physical-section-2026-10-21/declaration.json) has now started after both complete prerequisite reports passed and its103 frozen bindings were checked. It runs the same644-query closure with actual Vatican ID2904 and both options:51,520 original entries. The alias1 option0 prerequisite passes25,760 entries with [direct terminal/space-bit checks](../../outputs/rea-rename-lookup-2026-10-21/semantic-audit.json). Both images must still demonstrate concrete behavior at the physical ID for each option: the baseline old name is complete; after editing, that old-name prefix offers a space and no terminal byte, and the full new name is complete. Model agreement alone cannot substitute for these checks. Its complete candidate report remains pending. Keep affected-field, allocation/integrity and both-viewer requirements from R4/R6; partial checkpoints do not authorize export or complete a phase.

```sh
PYTHONPATH=work python3 work/rea_name_namespace_probe.py NEW_PROBE_REPORT.json
PYTHONPATH=work python3 work/rea_name_physical_section_source.py NEW_SOURCE_REPORT.json
```

Use new report paths; preserve frozen declarations and checkpoints. The second command remains gated on the canonical prior reports and should only be launched after verifying their completion.
