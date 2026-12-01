# Enclosing ZE name lookup

October 21, 2026. Original entry **3,332,266** now composes type preparation, physical FBB tree selection, traversal, ordered text scanning and the next-character post-filter. [Twelve synthetic tests and sixty entry runs](../../outputs/rea-name-lookup-2026-10-21/operation-report-mmi.json) agree with an independent composition model in both software images. The audit covers all 2,861 executed offsets with retained byte-checked REA evidence. This is bounded operation evidence; whole-source and changed-candidate validation have separate gates below.

The [implementation](../../work/rea_name_lookup.py) reuses the [source text reader/scanner](REA-NAME-SCANNER.md), [FBB traversal](REA-FBB-TRAVERSAL.md), [class/parent predicate](REA-MMI-ELIGIBILITY.md) and [post-filter](REA-NAME-POSTFILTER.md). No returned text, selected identifier, predicate, comparator or bitset is hooked.

## Inputs and tree choice

Registers supply query, optional minimum encoded ID, selector and section. The four stack arguments are a group placeholder, encoded root ID, bitset pointer and byte extent. The actual preparation helpers derive ZE kind8 and **group11 from selector1**, or **group10 from selector2**. The admitted fixture uses section1, a valid physical root, NUL-free queries up to223 bytes, a32-byte bitset for source validation and initialized ownership/context/default collation.

The real envelope scanner chooses the first physical tree matching both root and group. A missing tree has selector-dependent behavior: selector2 falls back to direct scanning; selector1 fails. A missing character inside a selected tree fails without that fallback. Thus the rename's class `0x040b` uses group11/selector1 and cannot assume a missing-tree fallback.

The selected FBB result determines the scan anchor. A supplied valid minimum ID can raise that anchor. Proper-prefix type0 returns retain the tree-produced bitset; leaf types1/2 run the real post-filter, with type2 selecting first-match-only filtering. The return is an encoded name ID or `0xffffffff`. Some failures leave the caller's original bitset bytes untouched; the contract does not assume a zeroed result on every failure.

Tests include both selectors, physical duplicate-tree ordering, missing tree/character behavior, minimum ID clamping, proper prefixes, type2 filtering, invalid extents and actual MMI header origins. These finite controls do not prove every malformed envelope or runtime state.

## Source field origins

The source fixture executes original MMI getter **2,394,420** and header slices **2,131,684…2,131,716** / **2,131,724…2,131,762**. They derive the parent-table pointer/count and FBB pointer/extent from the actual `ZE-NAMEN-MMI` section. This extends the actual ZE header-derived text context; source parent/FBB decisions are not supplied as desired lookup answers.

The admitted MMI envelope contains `FBBT`, `FBB1` and `FBBx`, version2, with a matching physical name count. Other kinds are explicitly unsupported. Initialized section collection/owner/epoch and context materialization remain modeled runtime boundaries; this is not a full loader/device execution claim.

## Runtime option: explicit zero profile, serialized initial value one

REA capture [runtime-option.rea.json](../../outputs/rea-name-lookup-2026-10-21/runtime-option.rea.json) shows getter **2,149,112** loads signed byte **0x0c4596e0**. The decoded software contains the initial byte pair **1,0** at this cell and its companion. Setter **2,149,136** writes its argument to the first byte and the zero-test result to the second. These are mutable runtime state, not constant-return instructions. The serialized initializer alone does not establish which configuration a real device selects later.

Earlier reader/scanner/post-filter studies fixed the getter to zero. Their evidence remains valid for that explicit configuration; it must not be described as the serialized initial profile. The new [profile adapter](../../work/rea_name_runtime_profile.py) executes the original setter/getter, removes the getter hook and admits explicit values0/1. Both configurations now pass complete retained-source lookup. Configuration1 reaches an additional [actual FE LD membership consumer](REA-FE-GROUP-LOOKUP.md), source-validated and composed without a group-return hook. Four synthetic composition tests and the separately frozen complete source trial pass. This does not universally establish every runtime/root/global-data state or metadata behavior.

[Fifteen focused tests](../../outputs/rea-name-lookup-2026-10-21/lookup-profile-tests.log) combine twelve enclosing-operation tests with three profile tests: both original accessor configurations, zero-profile agreement with the prior hook and independence of the setter's local step budget from earlier header execution. The [initial startup failure](../../outputs/rea-name-lookup-2026-10-21/source-startup-correction.json) is preserved. It exceeded the setter's local budget using an inherited step counter before any source query was scored; the corrected declaration was frozen separately.

## Declared source and rename trials

The [source declaration](../../outputs/rea-name-lookup-2026-10-21/source-declaration-v2.json) freezes all7,025 retained queries across the same twelve exposed ZE/MMI source pairs, with both original firmware images. The [complete source report](../../outputs/rea-name-lookup-2026-10-21/source-report.json) records **14,050 original entries /505,605,590 instructions**, all7,025 queries matching and no refusals. Returned IDs and all bitset bytes agree through actual envelope choice, scanning and post-filtering. All3,096 executed offsets have retained byte evidence. Independent frozen physical text supplies model comparisons only. Runtime option0 is selected by original instructions; all63 corrected-declaration bindings verify.

The [configuration1 declaration](../../outputs/rea-name-profile-one-2026-10-21/declaration.json) replays this same complete query set with actual option accessors and exact source FE data. The [completed report](../../outputs/rea-name-profile-one-2026-10-21/report.json) passes all7,025 queries /14,050 original entries /530,387,982 instructions, including5,630 actual FE membership entries, with no failures/refusals or missing executed byte coverage. All76 frozen bindings were independently rechecked before advancing. Results match both the independent model and configuration0. The initialized section1 alias remains explicit in both studies; neither establishes physical tile/loader identity.

A separately [declared namespace probe and full source trial](REA-NAME-NAMESPACE.md) now validate the explicit public namespace under initialized collection/cache preconditions. The complete source trial passes14,050 paired queries /28,100 original entries at each member's actual header ID, under both options. With its full gate verified, the fixed physical-ID/both-option rename trial has started. Source results and partial candidate checkpoints do not establish complete renamed search, loader population or image acceptance.

The separately [frozen rename declaration](../../outputs/rea-rename-lookup-2026-10-21/declaration.json) retains the exact saved v31 baseline/edit, unchanged source MMI, all ten stored root/group contexts and644 queries. Its query set contains every byte prefix of all48 original names and the fixed renamed name, complete-name suffix controls and explicit missing/case controls. The [complete report](../../outputs/rea-rename-lookup-2026-10-21/report.json) now passes **12,880 paired queries /25,760 original entries /501,217,852 instructions**, with no failures or refusals. All2,938 executed offsets have byte-checked REA coverage. This closes the declared configuration0/section1-alias query closure for the exact saved candidates.

The [separate semantic audit](../../outputs/rea-rename-lookup-2026-10-21/semantic-audit.json) recomputes the complete case/query matrix and checks20 concrete target outcomes across all five street roots and both images. Baseline old-name lookup is terminal and the new name is absent. After the edit, the old-name prefix offers a space with no terminal bit, while the full new name is terminal at the same name ordinal1. Four corruption controls reject a missing image, changed target ID and wrong terminal/space bits. These direct postconditions supplement model agreement; the [audit implementation](../../work/rea_rename_lookup_semantic_audit.py) reads completed evidence only.

The passing rename trial proves only this fixed edit's declared query/configuration behavior. The [both-option physical-section source and rename trials](REA-NAME-NAMESPACE.md), general FBB construction, upstream query/locale preparation, metadata independence outside that operation, allocation/integrity, integrated member/image readback and all implementation-phase exits remain separate. The source ISO, existing POIs and production mutation guard remain unchanged.

```sh
PYTHONPATH=work python3 -m unittest work/rea_name_runtime_profile_tests.py work/rea_name_lookup_tests.py -v
PYTHONPATH=work python3 work/rea_name_lookup_source.py NEW_SOURCE_REPORT.json
PYTHONPATH=work python3 work/rea_rename_lookup_validation.py NEW_RENAME_REPORT.json
```

Use new report paths and preserve declarations, logs and any existing checkpoints. The runners verify frozen code/source bindings before execution. The rename trial's canonical source-report gate must exist and pass before its command can run; do not treat pending output as a result.
