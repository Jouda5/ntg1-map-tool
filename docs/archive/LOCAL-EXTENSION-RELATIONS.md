# Summary bit-8 extension trial — v44 discovery stop

October 4, 2026. **None of the 33 fixed pair/list relation models explains all 56,924 retained forced paths.** Keep bit 8 unassigned. This closes the tested simple equality/subset/overlap family; it does not show that the extension values are irrelevant or that bit-8 generation is impossible.

## Declared experiment

The [v43 source audit](LOCAL-SUMMARY-BIT8.md) excludes word-only inputs and preserves cases where list context differs. The [v44 declaration](../../work/local-extension-selection-v44.json) tests source-attribute bit 19 as a baseline, and that flag AND each of sixteen fixed extension predicates or its complement:

- Pair, ordered-list and list-set equality at the boundaries or over the complete boundary/interior sequence.
- Boundary list overlap, either boundary list being a nonempty subset of the other, and common list values over the complete sequence.
- Either boundary's list being a nonempty subset of every sequence list; either boundary's terminal value belonging to every list.
- All pairs absent and all lists absent, treated as separate controls. Empty intersections/subsets do not count as continuity.

Inputs contain the source flag and decoded extension sequences. Observed output labels and source identities are saved separately; they are not generator inputs. The fixed rules assign no vehicle, access or road-name meanings to extension values.

The [freeze](../../work/local-extension-freeze-v44.json) pins **2,493 bindings** before complete discovery scoring. Directory-selected AU19/BE0K reserves were fixed before scoring, with an informative-control requirement. All discovery data is reused and already corroborated by v43. Because no complete candidate survives, neither reserved body was opened in this trial; no fresh validation is claimed.

## Result

| Fixed model | Matches / 56,924 | Old failures corrected | Previously matching controls broken |
|---|---:|---:|---:|
| Original source-bit-19 baseline | 56,891 | 0 | 0 |
| Boundary pairs equal | 56,444 | 2 | 449 |
| All sequence pairs equal | 56,377 | 3 | 517 |
| Lists not all absent | 55,921 | 0 | 970 |
| Boundary lists overlap | 55,468 | 3 | 1,426 |
| All sequence lists share a value | 55,458 | 3 | 1,436 |

These are the six highest fixed scores, not a fitted rule. The [complete report](../../outputs/local-extension-v44/discovery/report.json) and [all failure indices](../../outputs/local-extension-v44/discovery/failure-indices.json) retain the other models and every failure. The strongest new model damages far more controls than it repairs. No candidate, conditional exception or fallback is integrated.

## Verification and handoff

Independent Python relation calculations use sorted values/frequency counts; the producer uses set operations; Swift separately scores the fixed predicates. All **1,878,492 predictions** agree. Twelve synthetic cases exercise empty lists, changed interior context, list order, duplicates and source-flag controls. Native input-schema refusals cover boolean flags and supplied observed-output fields. Six new tests and all **689 Python tests** pass at v44. The [final evidence](../../work/local-extension-v44-evidence.json) retains **2,498 bindings**. Apps, production writer and source ISO are unchanged.

The experiment stops here. The subsequent [short-record audit](LOCAL-SHORT-MULTIPLICITY.md) investigates another Phase 2 requirement: identifying physical reciprocal records and their multiplicity before interpreting controls. Bit-8 generation requires another discriminating source relationship or independent semantics, rather than more tuning of this family. Phase 2 remains incomplete.

Code: [producer](../../work/local_extension_v44.py), [independent verifier](../../work/verify_local_extension_v44.py), [native scorer](../../work/LocalExtensionAuditV44.swift), [probe](../../work/local_extension_probe_v44.py) and [tests](../../work/test_local_extension_v44.py). Reproduction: `python3 work/local_extension_probe_v44.py /tmp/local-extension-v44-discovery`; the pinned native executable is required. Its build uses `swiftc -parse-as-library -swift-version 5 -O` with the v44 scorer. Preserve the frozen output directories.
