# Non-POI MMI leaf anchors and name ranges — October 4, 2026

Latest follow-up: [v37](STREET-MMI-SCAN.md) resolves discovery failures but stops on three reserved group-10 leaves; scoped group-11 relationships pass. The v36 unopened-reserve statement below is historical.

## Result

Subsequent October 4 result: [v36](STREET-MMI-LOOKUP.md) retains the necessary range result but stops on stronger earliest-anchor/root/group interpretation: no complete model among forty; both planned reserves remain unopened. The v35 counts/trial below retain their scope. Follow the live [plan](IMPLEMENTATION-PLAN.md).

**V35 resolves the numeric leaf targets to street-anchor ranges within the tested scope.** Independent Python/native Swift source audits agree on **eight cases / 1,807 names / 19,568 MMI bytes**. All **116 anchor pointers** resolve uniquely to decoded prefix-reset name starts; all **1,392 anchor bytes** reconstruct exactly. Treating each leaf as a **zero-based street-anchor ordinal** yields a raw-byte prefix match somewhere in that anchor's name range for **all 1,813 leaves**, including **302 leaves in two newly header-reserved cases**.

Of the 36 declared combinations of units, text rules and root scopes, only `anchor_ordinal/raw/all` is complete across all eight cases. This establishes a necessary prefix/range relationship, **not the exact lookup target or a search-tree constructor**. **1,696 leaves match multiple names** in their range. Literal root/self-or-parent filtering fails, and the existing restricted ASCII text subset leaves 65 checks unknown. Root normalization, group selection, exact leaf selection and full search behavior remain open. Member export remains refused.

**624 Python tests pass**, including sixteen new tests. Seven native/raw synthetic cases preserve positive, failed and unknown models; six malformed-anchor fixtures and thirteen hash-rebound report controls refuse. The [1,863-input freeze](../../work/mmi-anchor-freeze-v35.json) precedes reserved body access. [Evidence](../../work/mmi-anchor-v35-evidence.json) retains exact source coordinates, all model failures/unknowns and earlier frozen hashes. Apps, production writer/verifier and source ISO are unchanged; no UI or device test occurred. Production whole-member regeneration remains **4,313 / 48,514 bytes**. POIs remain parked.

## Declaration and reservation

The [selection](../../work/mmi-anchor-selection-v35.json), [hypotheses](../../work/mmi-anchor-hypotheses-v35.json) and [header selector](../../work/mmi_anchor_select_v35.py) are separate from frozen v34. Reuse all six v34 cases for discovery. From its pinned 219-member header inventory, exclude declared prior cohorts and require at least two street anchors. Sort the **204 remaining candidates** by `(anchor count, framed MMI +40 FBB envelope bytes, member)` and retain the first and last. No body or model-agreement filtering occurs.

| Member | Role | Names | MMI bytes | Anchors | Leaves | Restricted-text unsupported names |
|---|---|---:|---:|---:|---:|---:|
| `ED722_VA01_1.xac` | Reused discovery | 48 | 460 | 3 | 70 | 2 |
| `ED722_MO00_1.xac` | Reused discovery | 286 | 2,472 | 18 | 377 | 48 |
| `ED722_CS0P_1.xac` | Reused discovery | 15 | 144 | 1 | 4 | 9 |
| `ED722_AU1L_1.xac` | Reused discovery | 489 | 6,948 | 31 | 312 | 86 |
| `ED722_DE8H_1.xac` | Reused discovery | 20 | 140 | 2 | 1 | 9 |
| `ED722_LV09_1.xac` | Reused discovery | 440 | 5,712 | 28 | 747 | 2 |
| `ED722_DE8I_1.xac` | Header reserve, minimum | 20 | 140 | 2 | 1 | 9 |
| `ED722_SK0M_1.xac` | Header reserve, maximum | 489 | 3,552 | 31 | 301 | 11 |

Reserved FBB envelopes are **20 / 1,564 bytes**. Both pass the unchanged frozen code. Reservation concerns this interpretation; general-reader or other-field exposure is not excluded, and no globally untouched-member claim is made.

The reused v34 grammar and source inverse also agree on **272 trees / 2,304 nodes / 5,579 body bytes** across the eight cases. Producer, raw and native readers each verify nine vendor manifest payloads, exact source locations/headers, complete saved section bytes and independent source name/inventory readback. Only street, MMI and XAC sections are interpreted.

## Anchor storage and ranges

Framed street +24 counts anchors; +28/+32 bound their region. Each twelve-byte row contains an eight-byte key and a big-endian u32 pointer. The key remains preserved context. The pointer resolves against independently decoded **compressed-stream byte starts with prefix length zero**, rather than a decoded-text address or section-relative address.

For anchor ordinal `a`:

1. Resolve its pointer uniquely to a decoded name ordinal.
2. Require strictly increasing name ordinals, beginning at name zero.
3. Define the range from this name to the next anchor's name, exclusive; the last range ends at record count.
4. Reconstruct the complete key/pointer region and verify exact source bytes.

All 116 pointers resolve uniquely. Their name ordinals equal `16 * anchor_ordinal` in these sources. That stride is a diagnostic observation here; the study uses actual pointer resolution and does not modify anchor selection/generation. Synthetic anchors at name ordinals 0 and 3 demonstrate that range logic does not assume a stride of sixteen.

| Pointer control | Source result |
|---|---|
| One-based pointer (`pointer - 1`) | No anchor resolves in any source |
| Word units (`pointer * 4`) | Only the zero pointer resolves in each source; fails all multi-anchor cases |
| Payload base twenty (`pointer + 20`) | No anchor resolves in any source |
| Section stream base (`pointer + street_stream_offset`) | No anchor resolves in any source |
| Name stride sixteen | All 116 anchor positions agree; no generator integration |

CS0P has one zero pointer, so byte and word units are equivalent there. The seven multi-anchor cases, including both reserves, provide informative unit discrimination. Anchor key meanings, full street collation and canonical selection remain separate dependencies.

## Finite leaf relationship models

The declaration fixes a Cartesian product of **six units × two text rules × three scopes = 36 models**. Each leaf retains its source tree/node offsets, group, root, value and raw prefix. Unit conversion produces explicit candidate name ordinals, and every model retains all matching and unsupported names.

Units:

- `anchor_ordinal`: the actual range resolved from anchor `value`.
- `name_ordinal`: name `value` alone.
- `stream_byte_offset`: names whose compressed stream start equals `value`.
- `root_plus_anchor_ordinal`: the range at anchor `root + value`.
- `anchor_byte_offset`: range at `value / 12`, only for twelve-byte-aligned values.
- `one_based_anchor`: range at anchor `value - 1`.

Text rules:

- `raw`: compare the retained tree prefix against the beginning of decoded name bytes.
- `restricted_comma_delete`: require the **entire name** to contain only uppercase ASCII letters, space and comma, then remove commas. This reuses the existing street-key subset; unsupported or empty folded text remains unknown. The stored tree prefix is compared as raw bytes.

Scopes:

- `all`: any name in the candidate range.
- `self`: the name ordinal must equal the literal tree root.
- `self_or_parent`: name equals the root or its inherited masked MMI parent value equals the root.

A known match yields `matched`. With no known match but unsupported scoped candidates, report `unknown`. Otherwise report `failed`. Unsupported candidates are retained even when another known name matches. First failures/unknowns preserve source coordinates. These are existential checks; they do not establish ordering, earliest-match selection or search termination.

### Unrestricted-scope results

| Unit / text rule | Matched | Failed | Unknown |
|---|---:|---:|---:|
| Anchor ordinal / raw | **1,813** | **0** | **0** |
| Anchor ordinal / restricted comma deletion | 1,748 | 0 | 65 |
| Name ordinal / raw | 45 | 1,768 | 0 |
| Name ordinal / restricted comma deletion | 41 | 1,654 | 118 |
| Stream byte offset / raw | 44 | 1,769 | 0 |
| Stream byte offset / restricted comma deletion | 40 | 1,754 | 19 |
| Root + anchor ordinal / raw | 0 | 1,813 | 0 |
| Root + anchor ordinal / restricted comma deletion | 0 | 1,805 | 8 |
| Anchor byte offset / raw | 85 | 1,728 | 0 |
| Anchor byte offset / restricted comma deletion | 83 | 1,683 | 47 |
| One-based anchor / raw | 601 | 1,212 | 0 |
| One-based anchor / restricted comma deletion | 587 | 680 | 546 |

Whole-cohort comparisons discriminate anchor ordinals from the declared numeric rivals. Individual zero/small-value cases remain ambiguous: CS0P has only anchor zero. Raw byte-prefix agreement does not establish a Unicode code page or general vendor collation.

The restricted model's **65 unknown checks are not mismatches**. They include eighteen Monaco, forty Austria, one reserved DE8I and six reserved SK0M leaves. Across all source names, **176 records** fall outside the restricted text subset. Some unsupported names coexist with known prefix matches, so the unknown-leaf count differs from the unsupported-name count. Synthetic comma data distinguish the declared folds; no full-source comma rule is inferred.

### Literal root scopes fail

| Anchor-ordinal model | Matched | Failed | Unknown |
|---|---:|---:|---:|
| Raw / literal root only | 135 | 1,678 | 0 |
| Raw / literal root or parent root | 981 | 832 | 0 |
| Restricted / literal root or parent root | 914 | 823 | 76 |

The first raw parent-scope failure is Vatican group 10, tree offset **210**, node offset **2**, root value **3**, prefix byte **`56` (`V`)**, leaf value **2**. Anchor 2 resolves to names **32–47**. Ten names **35–44** match the raw prefix, but none belongs to literal root 3 under the declared self/direct-parent check. Root name 3 is `CITE DU VATICAN`; matching names include several Vatican aliases with parent targets 39 or 5. This counterexample is retained; no alias normalization or fitted membership rule was added.

These failures concern the literal-root models. They do not establish that parent relationships are irrelevant after root normalization, or that unrestricted matching is the complete membership rule. Group values 10/11, root selection, ancestor depth and full parent-field width remain unresolved.

## Controls and implementation

- [Candidate](../../work/mmi_anchor_v35.py): unique pointer/reset lookup, ordered ranges, exact key/pointer inverse, six unit conversions and explicit match/unknown/failure accounting.
- [Raw verifier](../../work/verify_mmi_anchor_v35.py): independently scans anchor bytes, finds reset-name addresses, converts units, compares prefixes and aggregates summaries. It reuses frozen raw v33 records/inventory and v34 FBB scans, importing no new producer or Python name decoder.
- [Native audit](../../work/MMIAnchorAuditV35.swift): independent ISO/name/anchor readback, complete node/inventory readback and all 36 relationship models. Earlier native files/binaries remain unchanged.
- [Producer](../../work/mmi_anchor_probe_v35.py) saves source sections before interpretation and retains a first structural failure before stopping reserved processing.
- [Sixteen tests](../../work/test_mmi_anchor_v35.py): reservation, independent complete reports, actual non-sixteen ranges, inverse, units/bases, malformed pointers, ambiguous reset starts, comma discrimination, unsupported full text, mixed known/unknown candidates, root-relative controls, first failures, final range boundaries and unchanged export/search gates.
- [Control runner](../../work/mmi_anchor_controls_v35.py): seven native/raw cases, including necessary-model failures and unknowns; six structural refusals for stride/bounds/nonreset/duplicate/missing-first/reversed anchors. Thirteen rebound report controls cover anchor identity/pointer/range, leaf units, matches/unsupported names/status/summaries, pointer scores, native disagreement and search/export claims.

The freeze follows discovery and control/test success and precedes both reserved bodies. No structural source refusal occurs. Evidence binds **191 implementation/audit/test files, 330 new outputs, 1,318 preserved prior outputs and 33 prior evidence files**. V34 and all earlier failed trials/evidence stay unchanged. No candidate member or ISO was written.

## Reproduction

Run from the repository root with fresh destinations. Original fixed header/freeze paths are deliberate.

```sh
python3 -m unittest discover -s work -p 'test_*.py'
python3 work/mmi_anchor_select_v35.py NEW_HEADERS_JSON
python3 work/mmi_anchor_controls_v35.py synthetic NEW_SYNTHETIC_DIR
python3 work/mmi_anchor_probe_v35.py mbndvdca-entg1v19_valid.iso discovery NEW_DISCOVERY_DIR
work/ntg-mmi-anchor-v35-audit mbndvdca-entg1v19_valid.iso outputs/mmi-anchor-v35/headers.json NEW_DISCOVERY_DIR/report.json NEW_DISCOVERY_DIR/native.json
python3 work/verify_mmi_anchor_v35.py mbndvdca-entg1v19_valid.iso NEW_DISCOVERY_DIR/report.json NEW_DISCOVERY_DIR/native.json NEW_DISCOVERY_DIR/independent.json
python3 work/mmi_anchor_controls_v35.py source mbndvdca-entg1v19_valid.iso NEW_DISCOVERY_DIR NEW_CONTROL_DIR
python3 work/mmi_anchor_probe_v35.py mbndvdca-entg1v19_valid.iso reserved NEW_RESERVED_DIR
work/ntg-mmi-anchor-v35-audit mbndvdca-entg1v19_valid.iso outputs/mmi-anchor-v35/headers.json NEW_RESERVED_DIR/report.json NEW_RESERVED_DIR/native.json
python3 work/verify_mmi_anchor_v35.py mbndvdca-entg1v19_valid.iso NEW_RESERVED_DIR/report.json NEW_RESERVED_DIR/native.json NEW_RESERVED_DIR/independent.json
```

Compile Swift 5 mode with `-O`, module cache `work/swift-cache-parity`, reader sources `Core.swift`, `Geometry.swift`, `Attributes.swift`, `Costs.swift`, `Names.swift`, `Directory.swift`, and `work/MMIAnchorAuditV35.swift`; output `work/ntg-mmi-anchor-v35-audit`. Synthetic-only runs need no ISO. Reserved reproduction checks the frozen binary and every input hash; retain original binaries if a different compiler cannot reproduce their hashes.

## Next bounded task

Declare a **non-POI MMI root/group and exact leaf lookup-start study**. Reuse v35 counterexamples and resolved ranges for discovery. Test finite alias/parent normalization and candidate prefix search-start/selection rules with informative header reservation before interpretation. Distinguish necessary range membership from the exact chosen name or scan start. Preserve group-specific failures, unsupported text and unknown values; do not infer complete group selection, tree construction, collation or export admission from partial agreement. No automatic sweeps or POI work.
