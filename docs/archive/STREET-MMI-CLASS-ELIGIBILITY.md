# Non-POI MMI class eligibility — v38, October 4, 2026

## Result

The declared class/hierarchy study resolves **all three Slovenian v37 failures** and passes its fixed reserve: **2,288/2,288 discovery leaves** and **527/527 reserved leaves** agree with their stored anchor values. Independent producer, raw and native calculations agree completely. **674 Python tests** pass (11 new), alongside **23 native/raw synthetic cases** and **15 report/gate refusals**.

Four numerical models remain supported by these anchor observations; none uniquely establishes the complete eligible-name set, a universal parent depth, returned name, root selection or search-tree generation. Production member export remains refused. This advances the shared search dependencies needed for Phase 5; it does not complete the [Phase 5 exit](PHASE-5-STATUS.md).

The user has explicitly deferred hardware testing until obtaining an NTG1. Phase 5 now targets integrated software validation and derived-image readback in the implemented viewers; device acceptance is a later, unproven requirement.

## Declaration, selection and order

[The declaration](../../work/mmi-class-hypotheses-v38.json) fixes twelve models before scoring. All ten previously exposed MMI cases are discovery, including IR0L/SI04. [The selection](../../work/mmi-class-selection-v38.json) and [selector](../../work/mmi_class_select_v38.py) use only the saved v32 headers: require at least two street anchors, exclude the listed prior non-POI cohorts, sort by `(FBB envelope bytes, anchor count, member)`, reserve the first and last of **200 eligible headers**.

| Fixed reserve | Names | Anchors | FBB envelope bytes | Exposure |
|---|---:|---:|---:|---|
| Croatian HR0O | 19 | 2 | 32 | Opened only after discovery/freeze |
| Estonian EE04 | 442 | 28 | 2,324 | Opened only after discovery/freeze |

This is an experiment-local reservation, not a globally untouched-member claim. No body filtering selected these cases.

1. Declare models/selection; run 23 synthetic cases with full producer/raw/native agreement.
2. [Freeze 2,350 bindings](../../work/mmi-class-freeze-v38.json) before discovery scoring, preserving predecessor evidence/code/output.
3. Independently re-decode complete discovery sections, compare with the pinned source-native projections, and score all twelve fixed models.
4. Four exact models pass complete discovery. Run the full suite and report/gate refusals.
5. [Freeze 2,384 bindings](../../work/mmi-class-reserved-freeze-v38.json) before either new reserved body is opened.
6. Read original sections, verify headers/locations and nine vendor manifest payloads, run fresh source-native ISO readback, compare complete producer/raw/native input projections, and score unchanged models.
7. [Retain the result](../../work/mmi-class-result-v38.json), [variant/counterexample witnesses](../../outputs/mmi-class-v38/variant-witnesses.json) and [evidence](../../work/mmi-class-v38-evidence.json), without post-scoring changes or new samples.

Both new reserves are now exposed discovery material for future work.

## Twelve fixed models

Retain frozen v37 terminal-tag normalization and raw-parent traversal. Compare the normalized root with normalized self/direct parent (`direct`), self/parent/grandparent (`depth2`), or all raw ancestors (`ancestors`). Sentinel/self-target stop; longer cycles and invalid targets remain unknown unless a visited node supplies a positive root witness. Do not inspect past a finite depth limit. Full unknown paths/targets remain in reports; no source unknown occurs in this cohort.

For **group 11**, every filter requires `code & 3 == 3`. Other group values remain unknown. Four alternatives apply to **group 10**:

| Filter | Group-10 admission |
|---|---|
| `partition` | `code & 3 != 3`; retained v37 control |
| `zero10` | `code & 3 == 0` |
| `two10` | `code & 3 == 2` |
| `even10` | `code & 1 == 0`; admits low-two-bit classes 0 and 2 |

These are numerical hypotheses, not assigned place/road/class meanings. Use complete raw decoded names. Find the earliest eligible name beginning with each retained source leaf prefix and predict its **actual containing anchor**. Earlier uncertain names block prediction; no known/uncertain match fails explicitly. Prefixes, roots, topology and node widths remain source supplied.

## Scores

| Model | Discovery matches / 2,288 | Discovery failures | Reserved matches / 527 | Reserved failures |
|---|---:|---:|---:|---:|
| Depth2 / two10 | **2,288** | **0** | **527** | **0** |
| Ancestors / two10 | **2,288** | **0** | **527** | **0** |
| Depth2 / even10 | **2,288** | **0** | **527** | **0** |
| Ancestors / even10 | **2,288** | **0** | **527** | **0** |
| Depth2 / partition | 2,285 | 3 | 524 | 3 |
| Depth2 / zero10 | 2,096 | 192 | 494 | 33 |
| Direct / two10 | 1,919 | 369 | 465 | 62 |
| Direct / even10 | 1,921 | 367 | 466 | 61 |

All source models have zero unknowns. All Croatian leaves belong to group 11, so Croatia alone does not discriminate group-10 filters. Estonia contains **38 group-10 / 483 group-11 leaves** and rejects the retained class-partition, class-zero and direct-parent alternatives. The informative reserve supplies validation beyond the reused Slovenia counterexamples.

Across all twelve source cases: **2,590 names / 29,936 MMI bytes / 167 anchors / 451 trees / 3,759 nodes / 2,815 leaves / 8,876 tree-body bytes**. The survivors match all **288 group-10** and **2,527 group-11** leaf anchors.

### Retained Slovenia resolutions

The new `two10` and `even10` models exclude the earlier class-1 matches and retain later class-2 names. With parent/grandparent membership, the three former failures now predict the stored anchors:

| SI04 root / prefix | Previous earliest name / predicted anchor | New `two10` first name / anchor |
|---|---|---|
| 176 / `SP` | 213 / 13 | 226 / 14 |
| 176 / `ZGORNJI` | 287 / 17 | 298 / 18 |
| 272 / `S` | 181 / 11 | 251 / 15 |

The original v37 trial remains unchanged. The [witness artifact](../../outputs/mmi-class-v38/variant-witnesses.json) preserves the old/new complete matching lists and source offsets.

### Ambiguity remains

Estonian tree offset **1,563**, node offset **12**, root **419**, prefix `V`, stored anchor **26** demonstrates why anchor agreement is weaker than returned-name agreement:

- `two10` first/matching name: **420**.
- `even10` first name: **419**, matching names **419 and 420**.
- Both predict anchor **26**.

Thus the validated anchor relationship does **not** decide whether the class-0 root itself is eligible. The source data likewise do not decide whether membership must stop after two parent edges: depth2/all-ancestor variants agree here. Synthetic deeper ancestry distinguishes those implementations but does not establish vendor semantics. Keep these variants and constraints explicit in writer work; do not silently select one as the unique class rule.

## Implementation and verification

- [Producer](../../work/mmi_class_v38.py), [independent raw calculation](../../work/verify_mmi_class_v38.py), [native scorer](../../work/MMIClassAuditV38.swift).
- [Discovery runner and exact gate](../../work/mmi_class_probe_v38.py) re-decode full source bytes with frozen producer/raw record/inventory/FBB/anchor readers and compare the complete input projection with the preserved v37 source-native audits. These ten source audits are reused evidence, not fresh untouched validation.
- [Reserved runner](../../work/mmi_class_reserved_v38.py) validates every frozen binding and exact complete discovery gate before opening the ISO. A fresh pinned [v36 source-native audit](../../work/MMILookupAuditV36.swift) independently reads source sections, headers, parents, names, anchors and FBB nodes and verifies nine manifest payloads. Its old semantic calculations are compatibility overhead, not model selection.
- Native v38 scoring receives an independently source-verified JSON projection; it is a separate semantic implementation, not an additional ISO parser. Both producer and raw readers independently reconstruct that projection from the saved source bytes.
- [Eleven tests](../../work/test_mmi_class_v38.py) distinguish class-0/1/2 eligibility, direct/grandparent/deeper ancestry, invalid parent unknowns, fixed group-11 masks, unknown groups, declared selection/model coverage and export refusal. The 23 synthetic cases include earlier cycle, invalid-tag/parent, boundary and uncertainty cases.
- [Fifteen controls](../../work/mmi_class_controls_v38.py) reject coherent producer/native alterations to paths, first/matching/uncertain names, predicted/allowed anchors, model kinds, group counts and device/export claims; incomplete discovery and non-exact-only success cannot authorize access.
- [Retention tool](../../work/mmi_class_result_v38.py) recomputes both complete stages with the independent raw implementation before accepting scoped reserved agreement or retaining ambiguity witnesses.

No app/production writer changes, candidate member/ISO, new app smoke test or hardware test occurred in this study. The source ISO and earlier code/evidence remain unchanged. Production whole-member byte coverage remains **4,313 / 48,514**.

## Reproduction

```sh
python3 -m unittest discover -s work -p 'test_*.py'
PYTHONPATH=work:webapp python3 work/mmi_class_select_v38.py NEW_HEADERS_JSON
PYTHONPATH=work:webapp python3 work/mmi_class_probe_v38.py NEW_DISCOVERY_DIR
PYTHONPATH=work:webapp python3 work/mmi_class_controls_v38.py NEW_DISCOVERY_DIR NEW_CONTROL_DIR
PYTHONPATH=work:webapp python3 work/mmi_class_reserved_v38.py mbndvdca-entg1v19_valid.iso NEW_RESERVED_DIR
```

Compile the native scorer in Swift 5 mode with `-O -parse-as-library`, module cache `work/swift-cache-parity`, source `work/MMIClassAuditV38.swift`, and a **new** binary output path. Preserve the frozen `work/ntg-mmi-class-v38-audit`; checked-in runners bind that original binary. Output entry points refuse existing destinations, and the result tool refuses overwriting its retained note. Reserved replay reuses its declared original cohort; it does not create new independent validation.

## Next work toward Phase 5

Integrate the supported **MMI physical storage inverse** and audit the complete **controlled street-edit search/index/value dependencies**, using the validated anchor relationship and explicit model ambiguity. Preserve/source-supply unassigned fields and refuse unsupported changes rather than assigning meanings. Account for roots, prefixes/topology, parent/class/tag/name ordinals, auxiliary index/value references and internal section addresses before admitting edits. Complete root/prefix generation remains necessary wherever an edit changes those fields; no further automatic body-selection sweep follows this trial. Then advance the integrated dependency/empty-POI/container/viewer gates in [the completion audit](PHASE-5-STATUS.md). Hardware remains deferred; POI semantics remain parked.
