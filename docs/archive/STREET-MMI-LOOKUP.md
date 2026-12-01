# Non-POI MMI root/group and lookup-start trial — October 4, 2026

Subsequent result: [v37](STREET-MMI-SCAN.md) resolves all 73 discovery failures through normalized parent/grandparent membership, then retains three reserved group-10 counterexamples. IR0L/SI04 are now exposed. This v36 record retains its earlier discovery-stop scope; follow the live [plan](IMPLEMENTATION-PLAN.md).

## Result and bounded stop

**V36 stops on reused discovery: none of forty declared models explains every leaf.** Independent raw Python/native Swift agree on eight source cases / **1,807 names / 19,568 MMI bytes / 1,813 leaves**. Tag-chain normalization with the declared class partition predicts **1,740 leaf anchors**, retaining **73 failures**: 57 missing eligible prefix matches and sixteen different-anchor predictions. This is a diagnostic partial result; it is not an accepted lookup rule.

**644 Python tests pass**, including twenty new tests. Twelve native/raw synthetic cases cover successful, failed and unknown interpretations; twelve hash-rebound report controls refuse. The [discovery stop](../../work/mmi-lookup-stop-v36.json), [2,268-input freeze](../../work/mmi-lookup-freeze-v36.json) and [evidence](../../work/mmi-lookup-v36-evidence.json) retain fixed implementations and all failures. **Reserved IR0L/SI04 bodies remain unopened. No reserved validation is claimed.** Opening them cannot validate a complete model when none survives discovery; retain the reservations for a separately declared follow-up supported by the counterexamples.

Apps, production writer/verifier and source ISO are unchanged. No app UI or device test was run, no POI body was interpreted, and member export still refuses. Production whole-member regeneration remains **4,313 / 48,514 bytes**. V35's necessary raw-prefix/range relationship remains supported; this new trial tests the stronger earliest-match interpretation.

## Declaration and retained reservations

The [selection](../../work/mmi-lookup-selection-v36.json), [hypotheses](../../work/mmi-lookup-hypotheses-v36.json) and [selector](../../work/mmi_lookup_select_v36.py) are separate from frozen v35. All eight v35 cases become reused discovery.

From the pinned 219-member header inventory, exclude listed prior cohorts and require at least two street anchors. Sort **202 eligible headers** by `(FBB envelope bytes, anchor count, member)` and reserve the first and last:

| Member | Names from header | Anchors from header | FBB envelope bytes | Body exposure in v36 |
|---|---:|---:|---:|---|
| `ED722_IR0L_1.xac` | 21 | 2 | 28 | Unopened |
| `ED722_SI04_1.xac` | 301 | 19 | 2,400 | Unopened |

No body-pattern/agreement filtering or globally untouched-member claim is made. Discovery source readers independently verify nine vendor manifest payloads, locations, saved sections and exact header/byte identity. Only street, MMI and XAC sections are interpreted. The preserved grammar/anchor audits cover **116 anchors / 272 trees / 2,304 nodes / 5,579 body bytes**.

## Forty fixed lookup models

The declaration fixes **five normalizations × four class filters × two text models**. No rule was changed after scoring discovery. Model labels are numerical hypotheses, not assigned format meanings.

### Normalization and membership

| Model | Mapping |
|---|---|
| `all` | Admit every name; no root filtering |
| `literal` | Keep each name ordinal unchanged |
| `one_hop_parent` | Map to its stored masked parent, or itself at the sentinel |
| `parent_terminal` | Follow parent rows until sentinel or self-loop |
| `tag_terminal` | Follow stored name tags until absent or self-loop |

For filtered models, normalize the tree root, candidate name and candidate's **direct parent** through the selected map. Admit the name when its normalized own ordinal or normalized direct-parent ordinal equals the normalized root. The inherited parent mask is the scoped 18-bit convention; no full semantic-width claim is added.

Longer cycles and out-of-range links are **unknown**, preserving the traversed path and offending target. None occurs in these eight source tables; synthetic cases verify this handling. Terminating numeric tag chains do not alone establish that every tag has alias semantics. The Vatican observation motivating this candidate is the city chain **5 → 3 → 7 → 38 → 44**; its parent rows form different links, including name 5 → 39.

### Group/class filters

| Filter | Group 10 | Group 11 |
|---|---|---|
| `unfiltered` | Every class | Every class |
| `partition_low2` | `class_code & 3 != 3` | `class_code & 3 == 3` |
| `primary_low2` | `class_code & 3 == 0` | `class_code & 3 == 3` |
| `secondary_low2` | `class_code & 3 == 2` | `class_code & 3 == 3` |

Other group values remain unknown under filtered models. No road/place meaning is established for these bits. Class codes are independently resolved through the street catalog.

### Text and exact anchor prediction

Use raw decoded name bytes or the existing restricted uppercase ASCII/space/comma subset with comma deletion. Full unsupported names remain unknown in the restricted model.

For each leaf, scan the **entire ordered name table** for all eligible names beginning with its retained raw prefix. Choose the earliest known matching name and predict the **actual resolved anchor containing it**, then compare that anchor with the stored leaf value. Earlier potentially eligible or unsupported names make the prediction unknown; no known/unknown matches produce a `no_match` failure. Known matches and all uncertain candidates are retained even on failure.

This tests exact earliest-match anchor selection. It does not execute the device's cursor, determine its search stopping condition or construct trie prefixes/topology/widths. Source anchor ranges are resolved through actual compressed-stream reset addresses, using frozen v35 code.

## Discovery scores

| Raw model | Matched / 1,813 | Failed | Unknown |
|---|---:|---:|---:|
| All names, unfiltered classes | 1,212 | 601 | 0 |
| Literal root, class partition | 947 | 866 | 0 |
| One-hop parent normalization, class partition | 1,565 | 248 | 0 |
| Terminal parent normalization, class partition | 1,270 | 543 | 0 |
| Terminal tag normalization, class partition | **1,740** | **73** | **0** |
| Terminal tag normalization, primary group-10 classes | 1,652 | 161 | 0 |
| Terminal tag normalization, secondary group-10 classes | 1,678 | 135 | 0 |

All forty full models fail or retain unknowns somewhere in discovery. Restricted-text variants do not supply a complete interpretation. The numerical ranking is descriptive; no partial candidate is promoted for reserved validation.

### Tag-terminal/class-partition result by source

| Source | Leaves | Matches | Failures |
|---|---:|---:|---:|
| Vatican `VA01` | 70 | 70 | 0 |
| Monaco `MO00` | 377 | 377 | 0 |
| Serbia `CS0P` | 4 | 4 | 0 |
| Austria `AU1L` | 312 | 283 | 29 |
| Germany `DE8H` | 1 | 1 | 0 |
| Latvia `LV09` | 747 | 721 | 26 |
| Germany `DE8I` | 1 | 1 | 0 |
| Slovakia `SK0M` | 301 | 283 | 18 |

Group 10 accounts for **137 / 140 matches** and group 11 for **1,603 / 1,673**. The three group-10 failures have different-anchor predictions; all 57 `no_match` failures occur in group 11. Exact agreement on small or reused tables does not supply independent validation.

## Retained failure atlas

[The source-addressed atlas](../../outputs/mmi-lookup-v36/failure-atlas.json) is reproduced from the independent raw report by [the stop/retention tool](../../work/mmi_lookup_stop_v36.py). It retains all 73 failures, context, predicted first name/anchor, boundary observations and matching names/classes from the already declared unfiltered tag model. No revised rule is evaluated in this atlas.

First failures:

| Source | Group/root | Prefix | Stored anchor | Predicted first name / anchor | Source tree/node offsets |
|---|---|---|---:|---|---|
| AU1L | 10 / 194 (`LÄNGENFELD`) | `E` | 3 | 64 (`ESPAN`) / 4 | 1,534 / 4 |
| LV09 | 11 / 102 (`GAILISU PAGASTS`) | `C` | 3 | 66 (`CIKSTES`) / 4 | 2,898 / 2 |
| SK0M | 10 / 461 (`VINODOL`) | `D` | 3 | 64 (`DOLNY VINODOL`) / 4 | 1,702 / 0 |

Of sixteen different-anchor failures, **seven** earliest matches lie exactly at an anchor's start and **nine do not**. A boundary-only correction is therefore insufficient as a complete explanation. The field may describe an earlier scan start; no such replacement model was implemented here.

Of 57 missing-match failures, **23** have matches under the declared unfiltered tag model. Those matches include class residues excluded by the group-11 partition, mainly low-two-bit value one. **34 still have no match under that unfiltered model**. Relaxing the class partition alone therefore cannot explain the complete cohort. Possible hierarchy/normalization/text dependencies remain discriminating follow-up topics, not established repairs.

## Root-set screens

For every observed group, compare its complete root set with four fixed source-name sets: tagged names, low-two-bit class zero, low class byte eight, and low class byte eight with a tag. Retain every missing and extra ordinal.

No screen works for all source/group sets. `class_code & 255 == 8` matches eight of thirteen observed source/group sets, including both Vatican/Monaco groups, but fails the Austrian group-11 set and both Latvian/Slovak sets. Full root/group generation remains unresolved. Leaf prediction agreement cannot establish that a root set is complete.

## Implementation, tests and evidence

- [Candidate](../../work/mmi_lookup_v36.py) computes finite numeric maps, class masks, memberships, complete matching/uncertain-name lists, earliest-anchor predictions, group summaries and root-set differences.
- [Raw verifier](../../work/verify_mmi_lookup_v36.py) independently implements maps, membership, masks, text comparisons and earliest selection; it reuses frozen raw records/inventory/FBB/anchor scans and imports no new producer or Python name decoder.
- [Native audit](../../work/MMILookupAuditV36.swift) independently reads the ISO/name/anchor context and computes the same forty candidates and complete root-set screens. Original native implementations/binaries remain frozen.
- [Twenty tests](../../work/test_mmi_lookup_v36.py) verify reservation, raw/producer agreement, alias discrimination, class selection, range-versus-earliest distinction, cycles/invalid links, uncertain earlier/later text, unknown groups, no-match failures, primary/secondary filters, sentinel/self-loop handling, memberships, complete group counts and continued device/export refusal.
- [Controls](../../work/mmi_lookup_controls_v36.py) run twelve native/raw synthetic cases and twelve altered source reports. Rebound digests cannot hide changes to normalization values/paths/reasons, earliest name/anchor, match/uncertainty lists, root sets, group summaries, native output, device claims or export claims. Synthetic semantic cycles/invalid links remain unknown rather than being fitted or silently dropped.

The freeze follows independent discovery agreement, tests/controls and the documented stop. It precedes any reserved body access. Evidence binds **203 implementation/audit/test/declaration files, 382 new outputs, 1,648 preserved prior outputs and 34 prior evidence files**. All earlier trials and failures are unchanged. This is retained research evidence; no production coverage increase or search-generation milestone is claimed.

## Reproduction

Run from the repository root with fresh destinations. The original fixed header paths are deliberate. Reproduce discovery; the stop artifact is retained and the reserved bodies are intentionally not scored.

```sh
python3 -m unittest discover -s work -p 'test_*.py'
python3 work/mmi_lookup_select_v36.py NEW_HEADERS_JSON
python3 work/mmi_lookup_controls_v36.py synthetic NEW_SYNTHETIC_DIR
python3 work/mmi_lookup_probe_v36.py mbndvdca-entg1v19_valid.iso discovery NEW_DISCOVERY_DIR
work/ntg-mmi-lookup-v36-audit mbndvdca-entg1v19_valid.iso outputs/mmi-lookup-v36/headers.json NEW_DISCOVERY_DIR/report.json NEW_DISCOVERY_DIR/native.json
python3 work/verify_mmi_lookup_v36.py mbndvdca-entg1v19_valid.iso NEW_DISCOVERY_DIR/report.json NEW_DISCOVERY_DIR/native.json NEW_DISCOVERY_DIR/independent.json
python3 work/mmi_lookup_controls_v36.py source mbndvdca-entg1v19_valid.iso NEW_DISCOVERY_DIR NEW_CONTROL_DIR
```

Compile Swift 5 mode with `-O`, module cache `work/swift-cache-parity`, reader sources `Core.swift`, `Geometry.swift`, `Attributes.swift`, `Costs.swift`, `Names.swift`, `Directory.swift`, and `work/MMILookupAuditV36.swift`; output `work/ntg-mmi-lookup-v36-audit`. Synthetic-only runs need no ISO. Preserve original frozen binaries when compiler differences prevent identical hashes.

## Next bounded task

Declare a **non-POI lookup scan-start, class inclusion and normalized parent-hierarchy study** from the failure atlas. Distinguish containing/preceding anchors and bounded scan intervals; test finite class/hierarchy alternatives using independently decoded fields. Reuse discovery counterexamples and the **already reserved, unopened IR0L/SI04 cases**. A boundary-only adjustment or class relaxation is insufficient on the retained evidence. Require a complete discovery candidate before reserved scoring; retain first failures and unknowns without automatic new reservations or rule sweeps. Exact device cursor behavior, full root selection, prefix construction, collation and member export remain separate gates. POIs stay parked.
