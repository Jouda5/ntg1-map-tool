# FBB prefix selection and ordering (analysis 0.41)

September 27, 2026. **Sibling ordering and physical list ordering are resolved in the fixed study; independent prefix selection is not.** All **938 sibling lists / 1,878 nodes** follow first occurrence in the filtered POI input and a sibling-list-first depth-first layout. The reserved Swedish table passes all 177 lists. Four prefix-stopping models fail, and two Monaco bodies demonstrate that neither globally narrow-start nor globally wide-start width packing reproduces every source tree.

The new conditional generator receives the stored branch-prefix set. Its success must not be described as generating a new tree independently from POI names.

## Cohorts and freeze

[Selection](../../work/poi-trie-selection-v41.json) uses Monaco/AU0N for discovery and Vatican/IT6X for regression. It reserves **`ED722_SW0K_1.xac`**, the minimum `(declared POI count, member name)` with count greater than 101, excluding known Monaco, in the historical v30 header inventory. This chooses 102 POIs before interpreting that table's prefix/order data. Historical text/structural coverage is disclosed.

The [pre-trial freeze](../../work/poi-trie-freeze-pretrial-v41.json) preserves the candidate, source fixtures, discovery/regression results and selection. The [replay freeze](../../work/poi-trie-freeze-v41.json) differs only by the explicitly documented synthetic-test correction below. No algorithm, source cohort or prediction changed after the one reserved trial. Export and both independent Swift source audits each reverify all nine vendor-manifest payloads.

| Cohort | POIs | Trees | Nodes | Sibling lists | First-occurrence order matches |
|---|---:|---:|---:|---:|---:|
| Discovery: MO00 + AU0N | 679 | 128 | 1,316 | 620 | 620 |
| Regression: VA01 + IT6X | 108 | 76 | 251 | 141 | 141 |
| Reserved: SW0K | 102 | 66 | 311 | 177 | 177 |
| Total | 889 | 270 | 1,878 | 938 | 938 |

The scope contains 1,210 leaves, 6,904 FBB region bytes and 4,186 tree-body bytes. Independent input checks cover 1,680 name/MMI rows. Existing source group headers and the scoped self/direct-parent membership rule from 0.40 remain inputs; root selection and broader ancestry are not derived here.

## Supported ordering rule

For each supplied locality/category group, visit POIs in source ordinal order. At each stored parent prefix, retain each next raw symbol on its **first occurrence** among matching names. That gives the exact sibling symbols and order on all 938 lists. Digits, punctuation, non-ASCII bytes and the zero end symbol remain raw bytes; no search-key folding is applied.

Alphabetically sorting those symbols matches only **809 / 938** lists; reversing first occurrence matches **612 / 938**. Single-symbol lists make many control matches nondiscriminating. The reserved counts are 177 first-occurrence matches versus 153 sorted and 127 reversed matches.

Physical order is:

1. Emit the complete current sibling list.
2. In that sibling order, emit each branch's child list and recursively its descendants.

This predicts the physical sequence of all 1,878 node prefixes independently of their source byte offsets and pointer widths. It is not a global breadth-first traversal or a character-by-character depth-first emission.

## Prefix selection remains unresolved

The conditional model receives only the source branch-prefix set and group headers; it regenerates symbols, sibling order, leaf anchors and physical list order from decoded POI inputs. It matches semantic topology and first-match anchors on **all 270 trees**. Its branch decisions are still source-conditioned.

Four bounded models instead choose branch decisions from the matching records, without source topology. They always stop at the explicit zero end marker:

| Model | Branch when… | Discovery exact trees / 128 | Regression / 76 | Reserved / 66 |
|---|---|---:|---:|---:|
| One symbol | Never; keep one-symbol leaves | 108 | 63 | 59 |
| Distinct name | More than one distinct matching complete name | 71 | 56 | 44 |
| Single anchor | Matching ordinals occupy more than one 16-record anchor block | 97 | 60 | 55 |
| Count 16 | More than 16 matching records | 109 | 63 | 59 |

None is promoted. Full reports retain every missing/extra prefix and changed branch/leaf or anchor value for every tree and model. Simple counts cannot explain the observed decisions: some stored branches continue with one matching name, while some leaves contain many distinct names. For example, Monaco's unfiltered locality-160 tree continues through `MUSEE D'` with one matching POI; the preceding study already established leaves spanning multiple anchor blocks.

No further threshold sweep or cohort expansion follows this trial. A new independent source relationship or builder/device evidence is needed before treating another fitted stopping model as progress.

## Width packing has two retained ambiguities

Branch values are relative to `nodeStart + 2`, so selecting an extra integer byte changes the very distance being encoded. The conditional packer computes a fixed point from node order, child-list positions and first-match anchor values. Starting all branches narrow and growing them, or starting them wide and shrinking them, can reach different valid results.

Both strategies reproduce **269 / 270 source bodies**, but they fail on different bodies. Both reproduce all 66 reserved bodies. The two discriminating source cases are:

| Monaco tree | Branch prefix | Stored choice | Narrow-start body | Wide-start body |
|---|---|---|---:|---:|
| FBB offset 0, locality 160, no category filter | `MO` | 3-byte node, value 16 | 962 bytes, differs | 963 bytes, exact |
| FBB offset 2427, locality 170, category 46 | `LE` | 2-byte node, value 15 | 99 bytes, exact | 100 bytes, differs |

In each case, the alternative width gives another valid body with the same semantic prefixes, leaf anchors and node order. The source does not follow a universal smallest-fixed-point or largest-fixed-point policy. No hybrid policy chosen from the stored answer is introduced. Retaining source widths remains sufficient for unchanged reconstruction under 0.39; choosing vendor-identical widths for new layouts is unresolved.

## Verification and test provenance

[Candidate/generator](../../work/poi_trie_probe.py) contains the ordering rule, four independent prefix controls and both packing strategies. [Independent verifier](../../work/verify_poi_tries.py) imports no candidate functions. It constructs semantic child maps by prefix filtering, independently flattens them, and calculates relative distances by summing intervening node sizes. It checks all predictions, source addresses, differences, order controls and both ambiguous fixed points against original ISO bytes and independent Swift exports.

The unchanged [Swift FBB audit](../../work/POIFBBAudit.swift) supplies physical node boundaries, graph paths, source POIs and anchors. The [Swift locality audit](../../work/POILocalityAudit.swift) supplies the independent name/MMI relationships. Both pass on all five members. The verifier passes with every rejected prefix model and packing discrepancy retained; that pass does not complete prefix generation.

All **227 Python tests** pass, including ten new tests for first occurrence, duplicate names, layout, explicit topology dependence, stopping controls, raw symbols, unsupported widths and two valid fixed points. There is one recorded test-only correction: the synthetic boundary fixture initially used POI ordinal 16, which gives anchor 1, where anchor 16 required ordinal 256. That test failed before the trial, but the shell continued to the freeze/trial commands. Afterward, only that fixture was corrected. The [original test](../../work/poi-trie-test-pretrial-v41.py) and original freeze are preserved; the replay freeze records both hashes and the reason. The verifier proves that no other frozen field changed. Candidate code and all discovery/regression/reserved reports remain unchanged by this correction.

Production readers/viewers and source images are unchanged by 0.41. This is an ordering milestone with a documented stop on prefix selection and vendor width choice, not a complete FBB encoder or completed Phase 4.

## Evidence and reproduction

[Compact evidence](../../work/poi-trie-evidence-v41.json) retains cohort scores, representative complete prefix counterexamples, both width ambiguities, source node positions and hashes. Full [discovery](../../outputs/poi-trie-discovery-v41.json), [regression](../../outputs/poi-trie-regression-v41.json), [reserved](../../outputs/poi-trie-reserved-v41.json) and [verification](../../outputs/poi-trie-verification-v41.json) reports stay under `outputs/`.

With canonical fixtures and source audits present:

```sh
python3 work/poi_trie_probe.py discovery outputs/poi-trie-discovery-v41-replay.json
python3 work/poi_trie_probe.py regression outputs/poi-trie-regression-v41-replay.json
python3 work/poi_trie_probe.py reserved outputs/poi-trie-reserved-v41-replay.json
work/ntg-poi-fbb-audit mbndvdca-entg1v19_valid.iso work/poi-trie-selection-v41.json outputs/poi-trie-fbb-swift-v41-replay
work/ntg-poi-locality-audit mbndvdca-entg1v19_valid.iso work/poi-trie-selection-v41.json outputs/poi-trie-locality-swift-v41-replay
python3 work/verify_poi_tries.py outputs/poi-trie-verification-v41-replay.json
python3 -m unittest discover -s work -p 'test_*.py'
```

Build the two Swift audits with the commands in [0.40](POI-LOCALITY-MEMBERSHIP.md#evidence-and-reproduction). Writers refuse existing destinations. The verifier uses canonical paths; replays are not fresh validation. Recreate missing fixtures with `python3 work/export_poi_zero.py mbndvdca-entg1v19_valid.iso work/poi-trie-selection-v41.json outputs/poi-trie-fixtures-v41`, requiring frozen hashes to agree.

## Next Phase 4 investigation

Investigate **ZE-NAMEN word bit `0x20` (B5)** and its explicit relationship to the indexed MMI record and other name metadata. Reuse known name tables for discovery and reserve a different table by header properties before inspecting its metadata. Include bit-6/tag, area, reuse and duplicate-name controls; neither text equality nor shared area alone establishes semantics. Freeze before one trial and retain every counterexample. Prefix/width generation stays parked pending new independent evidence; do not extend threshold or packing-policy searches from these results.
