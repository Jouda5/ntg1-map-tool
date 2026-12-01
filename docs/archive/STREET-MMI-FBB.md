# Non-POI MMI FBB node grammar — October 4, 2026

## Result

Subsequent October 4 result: [v35](STREET-MMI-ANCHORS.md) resolves actual street anchor/name ranges and validates necessary raw-prefix membership for all 1,813 leaves across eight cases. Exact lookup/root/group/search meanings remain open. The v34 counts and trial below retain their historical scope; follow the live [plan](IMPLEMENTATION-PLAN.md).

**V34 validates a bounded physical node grammar and source inverse.** Independent Python traversal, raw physical scan and native Swift agree on **six source cases / 1,298 names / 15,876 MMI bytes**, including two members reserved by headers before body interpretation. All **198 trees / 1,912 nodes / 1,511 leaves / 4,615 body bytes** are consumed and reconstructed exactly. **608 Python tests pass**; seven native/raw synthetic positives, eleven malformed refusals and ten hash-rebound report refusals also pass.

All leaf values are within the street-anchor count. They also fit the larger name-count and compressed-stream-size bounds, so numeric fit alone cannot establish their meaning. **Anchor-to-name resolution, prefix/text relationships, root/group selection and search generation remain unresolved. Edited-member export remains refused.** Source widths and topology are supplied; this is a source inverse, not a text-to-tree constructor.

The [declaration](../../work/mmi-fbb-selection-v34.json), [hypotheses](../../work/mmi-fbb-hypotheses-v34.json), [1,522-input freeze](../../work/mmi-fbb-freeze-v34.json) and [evidence](../../work/mmi-fbb-v34-evidence.json) retain the fixed trial and all earlier hashes. No POI body was interpreted, and apps, production writer/verifier and source ISO are unchanged. No UI or hardware test was run. Production whole-member regeneration remains **4,313 / 48,514 bytes**.

## Selection and source exposure

The [selector](../../work/mmi_fbb_select_v34.py) uses the pinned v32 inventory of 219 sixty-byte MMI headers. Excluding the declared prior cohorts, including all four reused MMI cases, leaves **207 candidates**. Sort by `(framed +40 FBB envelope byte size, name count, member)` and retain the first and last; no body-pattern or agreement filtering occurs.

| Member | Role | Names | MMI bytes | Trees | Body bytes | Nodes | Leaves |
|---|---|---:|---:|---:|---:|---:|---:|
| `ED722_VA01_1.xac` | Reused discovery | 48 | 460 | 10 | 140 | 70 | 70 |
| `ED722_MO00_1.xac` | Reused discovery | 286 | 2,472 | 18 | 974 | 432 | 377 |
| `ED722_CS0P_1.xac` | Reused discovery | 15 | 144 | 2 | 8 | 4 | 4 |
| `ED722_AU1L_1.xac` | Reused discovery | 489 | 6,948 | 52 | 1,039 | 429 | 312 |
| `ED722_DE8H_1.xac` | Header reserve, smallest envelope | 20 | 140 | 1 | 2 | 1 | 1 |
| `ED722_LV09_1.xac` | Header reserve, largest envelope | 440 | 5,712 | 115 | 2,452 | 976 | 747 |

The reserved envelopes are **20 / 3,388 bytes**. DE8H has no branches and cannot discriminate pointer bases. LV09 has 229 branches, including 146 with extensions, and supplies informative reserved pointer checks. Reservation is local to this interpretation; prior general-reader or other-field exposure is not excluded, and no globally untouched-member claim is made.

Producer, native and raw readers each verify the nine vendor manifest payloads, exact source locations, saved section bytes and headers. Only street, MMI and XAC sections are interpreted. The complete v33 section inventory and source name readback are retained as context; the new audit does not reinterpret POI data.

## Declared node subset

The candidate comes from the existing shared binary grammar, separately implemented for non-POI MMI without importing or executing POI decoders or semantic models.

| Field | Declared storage |
|---|---|
| Character | First byte; kept as raw bytes |
| Value | Control low four bits |
| Control bit 4 | Exactly one following seven-bit byte; value becomes `low4 * 128 + extension` |
| Control bit 5 | Unsupported; refuse |
| Control bit 6 | Leaf; value retained as an unassigned numeric target |
| Control bit 7 | Last node in this sibling list |
| Branch child | `node_start + 2 + value`, including when an extension is present |
| Prefix | Accumulated parent character bytes plus this character |

Every child is forward, every visited node is unique, sibling lists terminate, and all body bytes are owned exactly once. Interior-byte targets, revisits, missing last-sibling markers, truncation, unreachable bytes, bit 5 and a second integer continuation refuse. The inverse preserves the original two/three-byte width, including nonminimal wide values. The supported subset permits values up to 2,047; it does not establish the full format's maximum width or a width-selection rule.

Source nodes comprise **1,121 two-byte / 791 three-byte records**. Of 401 branches, 233 have an extension. No structural source failure occurs in this fixed trial. Numeric-model failures are retained with their first source tree/node/value/root coordinates in reports and evidence.

## Pointer controls and discrimination

| Child base | Trees structurally accepted / 198 | Interpretation |
|---|---:|---|
| Node start + 2 | 198 | Declared candidate; full body inverse passes |
| Node start | 98 | All 100 trees with branches fail |
| Body start | 98 | All 100 trees with branches fail |
| Encoded node end | 141 | All 57 trees with extended branches fail; equivalent for narrow branches |

The 98 trees without branches give no pointer-base discrimination. Narrow branches cannot distinguish node +2 from encoded node end. The extended branches in Monaco, Austria and reserved Latvia reject the latter base. Passing an inverse does not prove a canonical trie layout or how source text selects the topology.

## Necessary numeric name-reference screens

Each screen checks every leaf, using independently decoded counts and masked parent values. None performs text lookup or proves sufficiency.

| Screen | Matching leaves / 1,511 | Result |
|---|---:|---|
| Value within anchor count | 1,511 | Fits; anchor interpretation still unproved |
| Value within name count | 1,511 | Fits; weaker bound, not discriminated |
| Value within compressed stream byte size | 1,511 | Fits; exact record-start addresses not checked |
| Value within class-catalog count | 1,266 | Direct catalog-ordinal screen fails |
| Root + value within name count | 1,492 | Fails on nineteen Austrian leaves |
| Value equals root | 4 | Fails as a complete rule |
| Value as name index equals root or has parent root | 101 | Fails as a complete rule |
| Root + value as name index equals root or has parent root | 153 | Fails as a complete rule |

The last two screens deliberately apply unconverted numeric values as name ordinals. Their failure **does not refute parent membership after a correct anchor-to-name resolution**. The parent split remains the inherited scoped 18-bit convention; neither full semantic width nor upper-bit meanings are established. Bounds for roots are still the v33 necessary name-count check. Group values 10/11 remain unassigned.

The next task must resolve candidate leaf anchor ordinals through actual source anchor pointers and name ranges, then test declared prefix/name relationships. It must account for informative failures and unsupported text bytes. Numeric range fit cannot justify copying or regenerating search data after a rename.

## Implementation and controls

- [Producer](../../work/mmi_fbb_v34.py) follows child/sibling lists and checks byte ownership; its inverse preserves supplied widths.
- [Raw verifier](../../work/verify_mmi_fbb_v34.py) physically scans all nodes first, then traverses node-start addresses, independently rebuilds bytes and computes every numeric screen. It imports frozen v33 raw record/inventory functions, not the new producer or Python name decoder.
- [Native audit](../../work/MMIFBBAuditV34.swift) independently reads ISO sections and names, scans/traverses nodes, reconstructs bodies and computes scores. Its copied v33 inventory remains separate from the original frozen implementation.
- [Ten new tests](../../work/test_mmi_fbb_v34.py) cover header selection, width boundaries, nonminimal width preservation, malformed bodies, discriminating/equivalent bases, complete source framing, numeric failures and no-discrimination results.
- [Controls](../../work/mmi_fbb_controls_v34.py) run seven native/raw positives and eleven malformed bodies. Ten report mutations cover values, prefixes, child pointers, widths, scores, pointer controls, native disagreement, semantic claims and export claims. Digests are rebound, so refusals require semantic/report agreement rather than stale-hash rejection.

The freeze follows discovery/control/test success and precedes both reserved bodies. Source inputs are saved before grammar interpretation; a structural failure would retain its member, sections and reason and stop processing. Both reserves pass the unchanged frozen code. Evidence binds **181 implementation/audit/test files, 214 new outputs, 1,104 preserved prior outputs and 32 prior evidence files**. Earlier trials, including the v32 absent-table failure, are unchanged.

## Reproduction

Run from the repository root; use fresh destinations. The original fixed freeze and header paths are deliberate.

```sh
python3 -m unittest discover -s work -p 'test_*.py'
python3 work/mmi_fbb_select_v34.py NEW_HEADERS_JSON
python3 work/mmi_fbb_controls_v34.py synthetic NEW_SYNTHETIC_DIR
python3 work/mmi_fbb_probe_v34.py mbndvdca-entg1v19_valid.iso discovery NEW_DISCOVERY_DIR
work/ntg-mmi-fbb-v34-audit mbndvdca-entg1v19_valid.iso outputs/mmi-fbb-v34/headers.json NEW_DISCOVERY_DIR/report.json NEW_DISCOVERY_DIR/native.json
python3 work/verify_mmi_fbb_v34.py mbndvdca-entg1v19_valid.iso NEW_DISCOVERY_DIR/report.json NEW_DISCOVERY_DIR/native.json NEW_DISCOVERY_DIR/independent.json
python3 work/mmi_fbb_controls_v34.py source mbndvdca-entg1v19_valid.iso NEW_DISCOVERY_DIR NEW_CONTROL_DIR
python3 work/mmi_fbb_probe_v34.py mbndvdca-entg1v19_valid.iso reserved NEW_RESERVED_DIR
work/ntg-mmi-fbb-v34-audit mbndvdca-entg1v19_valid.iso outputs/mmi-fbb-v34/headers.json NEW_RESERVED_DIR/report.json NEW_RESERVED_DIR/native.json
python3 work/verify_mmi_fbb_v34.py mbndvdca-entg1v19_valid.iso NEW_RESERVED_DIR/report.json NEW_RESERVED_DIR/native.json NEW_RESERVED_DIR/independent.json
```

Compile the native audit with Swift 5 mode, `-O`, module cache `work/swift-cache-parity`, reader sources `Core.swift`, `Geometry.swift`, `Attributes.swift`, `Costs.swift`, `Names.swift`, `Directory.swift`, and `work/MMIFBBAuditV34.swift`; output `work/ntg-mmi-fbb-v34-audit`. Synthetic-only runs use no ISO. Compilation rebuilds must reproduce the frozen binary hash before reserved reproduction; do not change any frozen implementation to accommodate a compiler difference.

## Next bounded task

Declare a **non-POI MMI leaf-to-street-anchor/name-range and prefix relationship study**. Reuse v34 cases for discovery; reserve informative members by headers before interpretation. Resolve actual anchor pointers against independently decoded name-stream starts, distinguish numeric leaf units/bases, and test finite raw/restricted prefix relationships within anchor ranges and explicit root context. Preserve unsupported bytes and first failures. Root/group membership, folding, search construction and export admission remain separate gates; no automatic sweeps or POI work.
