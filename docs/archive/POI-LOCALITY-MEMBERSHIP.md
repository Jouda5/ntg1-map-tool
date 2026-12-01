# FBB locality membership through MMI links (analysis 0.40)

September 26, 2026. **A scoped source-linked membership rule resolves all 44 AU0N failures from 0.39 and passes the reserved Italian trial.** A POI belongs to an existing FBB locality tree when its city ID equals the tree's locality value **or the indexed `ZE-NAMEN-MMI` row points directly to that value**. Category and raw-prefix filtering then predict the stored first-match anchor on all **1,010 leaves / 204 trees** in four fixed members.

This establishes a useful direct-parent relationship for the tested locality rows. It does not establish every MMI flag, the complete hierarchy, the maximum parent-field width, or which trees to generate for a new map.

## Fixed cohorts and reservation

[Selection](../../work/poi-locality-selection-v40.json) promotes AU0N's retained failures to discovery and keeps Vatican/Monaco as regression. Before interpreting another member's locality relationships, it reserves the minimum `(declared POI count, member name)` with count greater than 100, excluding known Monaco, from the v30 header inventory. This selects **`ED722_IT6X_1.xac`, 101 POIs**. Historical structural/text use is disclosed; the reservation is for this interpretation.

[Freeze](../../work/poi-locality-freeze-v40.json) records the source-associated candidate, nine tests, discovery/regression results, source fixtures and dependencies before the single Italian trial. No candidate changes or cohort expansion followed validation. Export and both independent Swift audits each admit the verified ISO with all nine vendor-manifest payloads checked.

| Cohort | POIs | Name/MMI rows | MMI bytes | FBB trees | Leaves | Equality-only failures | New-rule failures |
|---|---:|---:|---:|---:|---:|---:|---:|
| Discovery: AU0N | 100 | 236 | 708 | 74 | 205 | 44 | 0 |
| Regression: VA01 + MO00 | 586 | 334 | 1,002 | 60 | 632 | 0 | 0 |
| Reserved: IT6X | 101 | 397 | 1,191 | 70 | 173 | 8 | 0 |
| Total | 787 | 967 | 2,901 | 204 | 1,010 | 52 | 0 |

The eight Italian equality failures are a control result in this trial, not historical 0.39 failures. Counts are tree-leaf occurrences; the same POI can participate in an unfiltered tree and a category tree.

## The explicit name-indexed relationship

`ZE-NAMEN-MMI` payload headers in this scope have version 2 and declare:

| Payload offset | Field | Check |
|---|---|---|
| `+4` | Row count | Equals `ZE-NAMEN`'s declared name count |
| `+8` | Row-table offset plus 20 | Resolves to payload offset 40 |
| `+12` | Row-table byte size | Exactly three times the name count |

The row for name ID `i` is the **big-endian 24-bit word at `tableStart + 3*i`**. This ordinal relationship selects the source row directly; neither display-text equality nor geography selects a target.

The analysis decoder preserves the entire word and represents it as:

```text
rawTarget = word & 0x3ffff
opaqueMetadata = word >> 18
parentNameID = absent if rawTarget == 0x3ffff, otherwise rawTarget
```

All nonterminal targets are inside the same name table. Each selected member has one terminal row, and all chains used by the study reach it without cycles. The six upper bits remain opaque. For non-locality rows, the complete relationship semantics are not promoted merely because the target is in range.

**Field-width ambiguity remains:** masks of 16, 17 and 18 bits produce identical links and terminal classifications on all 967 rows. All observed nonterminal IDs fit in 16 bits; the low two bits of the preceding byte are zero for those rows and both set on the terminal. The 18-bit representation is a reversible candidate split, not proof that 18 bits is the vendor's full target field. A 19-bit mask produces 68 out-of-range nonterminal interpretations and fails. Preserve full words and reject unsupported mutations rather than inventing wider IDs or metadata meanings.

Examples of independently checked source rows:

| Member | Child name ID / stored text | Raw MMI word | Target name ID / stored text |
|---|---|---|---|
| AU0N | 90 / `KATSCHBERGHÖHE` | `64 00 9A` | 154 / `RENNWEG AM KATSCHBERG` |
| AU0N | 78 / `KATSCHBERG` | `64 00 B2` | 178 / `SANKT MICHAEL IM LUNGAU` |
| AU0N | 151 / `RENNWEG` | `68 00 9A` | 154 / `RENNWEG AM KATSCHBERG` |
| IT6X | 96 / `CHIOSO` | `54 01 57` | 343 / `SCOPELLO` |
| IT6X | 281 / `RIMA` | `54 01 1D` | 285 / `RIMA SAN GIUSEPPE` |
| IT6X | 319 / `SAN GIUSEPPE` | `58 01 1D` | 285 / `RIMA SAN GIUSEPPE` |

The names are source-decoded labels for the numeric relationships, not external geographic validation. There are **eight distinct used child→parent edges in AU0N and three in IT6X**. The compact evidence retains all eleven rows, source addresses and exact decoded name records.

## Frozen membership rule and controls

For an existing tree with locality value `r`, include POI `p` if:

```text
p.cityNameID == r
or MMI[p.cityNameID].parentNameID == r
```

Apply the tree's category filter, then its raw byte-prefix path using the 0.39 convention. The stored leaf value must equal `floor(firstMatchingPOIOrdinal / 16)` and point to the exact source anchor text start. Every tree's leaf paths must cover its included POIs, and category/locality group sets must agree within the **declared unfiltered FBB root set**. That last condition is source-conditioned; it does not derive root-tree selection from scratch.

All **44 retained AU0N leaves** now acquire source-linked matches, and the eight previously unexplained category/locality groups at locality 154 are explained. All **173 reserved Italian leaves** pass unchanged, including eight that equality alone misses. Group-set and coverage checks also pass in all cohorts, not just the leaf first-match check.

| Membership model | AU0N exact leaves / 205 | Regression / 632 | Reserved / 173 |
|---|---:|---:|---:|
| Exact city-ID equality | 161 | 632 | 165 |
| **Self or direct MMI parent** | **205** | **632** | **173** |
| Self or any MMI ancestor | 205 | 632 | 173 |
| Shared ZE-NAMEN area byte | 154 | 594 | 129 |
| Numerically adjacent city IDs | 161 | 632 | 165 |
| Reversed parent direction | 156 | 632 | 165 |
| Read the next MMI row instead | 185 | 632 | 161 |

The shared-area, reversed and shifted-row controls additionally fail coverage or group-set checks. Adjacent IDs add no explanatory power for the retained failures.

**One-hop inclusion and unrestricted ancestry remain indistinguishable here.** The source table contains longer chains, but the selected FBB roots do not exercise a discriminating membership case. The supported new result is inclusion through the eleven observed direct edges. No general transitive search rule, hierarchy level meanings, or alias/tag expansion is claimed.

Leaf values remain **starting anchors**, with the multi-block limitations documented in 0.39. This analysis does not supply a search stopping rule or change raw-prefix/character folding.

## Independent verification and decoder scope

[Candidate](../../work/poi_locality_probe.py) reuses the frozen 0.39 FBB storage decoder and preserves every model's predictions, membership sets and failures. Its MMI inverse reconstructs all **2,901 row bytes** from fields.

[Swift MMI/name audit](../../work/POILocalityAudit.swift) independently reads all four original members, decodes their names, checks the name-indexed table headers and reconstructs the row words. The unchanged [0.39 Swift FBB audit](../../work/POIFBBAudit.swift) separately scans the four FBB regions, totaling **5,600 bytes**, and exports source POIs and exact anchor text starts.

[Independent verifier](../../work/verify_poi_localities.py) imports no candidate functions. It rereads original ISO bytes; compares 967 independent name records and MMI rows; reconstructs source spans; follows the explicit links; recomputes every model, membership set, leaf match and control; and retains all 52 equality failures with their newly associated matches. Both Swift audits and source verification pass. All **217 Python tests** pass, including nine new tests for direct versus transitive membership, area controls, packed-field preservation, malformed bounds, invalid targets and cycles.

This advances the analysis decoder and supplies an unchanged-field inverse. Production readers/viewers are unchanged by 0.40, and historical 0.38/0.39 candidate files and evidence remain intact. Broader MMI interpretation, root selection, trie construction and a general new-map encoder remain incomplete.

## Evidence and reproduction

[Compact evidence](../../work/poi-locality-evidence-v40.json) includes all eleven source parent edges and all 52 equality-failing leaves, with raw node bytes and ISO positions. Full [discovery](../../outputs/poi-locality-discovery-v40.json), [regression](../../outputs/poi-locality-regression-v40.json), [reserved](../../outputs/poi-locality-reserved-v40.json) and [verification](../../outputs/poi-locality-verification-v40.json) reports stay under `outputs/`.

With canonical fixtures and audit outputs present:

```sh
python3 work/poi_locality_probe.py discovery outputs/poi-locality-discovery-v40-replay.json
python3 work/poi_locality_probe.py regression outputs/poi-locality-regression-v40-replay.json
python3 work/poi_locality_probe.py reserved outputs/poi-locality-reserved-v40-replay.json
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/POIFBBAudit.swift -o work/ntg-poi-fbb-audit
work/ntg-poi-fbb-audit mbndvdca-entg1v19_valid.iso work/poi-locality-selection-v40.json outputs/poi-locality-fbb-swift-v40-replay
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/POILocalityAudit.swift -o work/ntg-poi-locality-audit
work/ntg-poi-locality-audit mbndvdca-entg1v19_valid.iso work/poi-locality-selection-v40.json outputs/poi-locality-swift-v40-replay
python3 work/verify_poi_localities.py outputs/poi-locality-verification-v40-replay.json
python3 -m unittest discover -s work -p 'test_*.py'
```

Writers refuse existing outputs. The verifier reads canonical paths; replays are not new validation. Recreate missing fixtures with `python3 work/export_poi_zero.py mbndvdca-entg1v19_valid.iso work/poi-locality-selection-v40.json outputs/poi-locality-fixtures-v40`, requiring frozen hashes to agree. Source ISOs remain read-only.

## Next bounded investigation

Investigate **FBB prefix selection and sibling ordering** for the declared locality/category groups, using decoded POI names and the supported membership relation. Compare generated prefix paths, first-match anchors and node order with stored trees; separate semantic trie structure from integer widths and physical layout. Reuse known small groups for discovery and reserve another table by header properties before interpreting its trees. Freeze before one trial and retain mismatches. Root-tree selection remains an explicit supplied input, not a solved generation rule; do not fold broader ancestry, metadata, collation or search stopping behavior into this task.
