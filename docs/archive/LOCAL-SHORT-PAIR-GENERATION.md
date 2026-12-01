# Ordinary node-pair field trial — v48

October 4 follow-up: [v49](LOCAL-TARGET-APPLICABILITY.md) completes the independent target-set applicability trial, rejecting all four fixed closures and corroborating nonzero-mode wide interiors. The next-task section below records the v48 handoff; use the implementation plan for the current queue.

October 4, 2026. **The ordinary node-pair association does not complete short-field generation.** All twelve predeclared pair/path/multiplicity models fail both the complete supported sample and its unambiguous-path subset. Even ordered ordinary metadata and physical turn ordinals leave conflicting stored fields for identical declared inputs. Phase 2 remains incomplete; the rule family stops without reserved access or tuning.

## Question, fixed candidates and scope

The [v47 association](LOCAL-SHORT-NODE-PAIRS.md) supplied eight reused French/Lithuanian cases in which direct ordinary pairs contribute code 1 and reversed pairs code 2. The [v48 declaration](../../work/local-short-pair-selection-v48.json) freezes twelve candidates before complete field scoring:

- At every selected source, interior and target node, map actual incoming/outgoing **physical descriptor identities** into raw incidence order. Match the ordinary pair directly as code 1, reversed as code 2, both as 3 and neither as 0. A reflected assignment is a competing control. Self-loops retain their distinct forward and reverse incidences.
- Orient interior attribute bits 3–4 by traversal direction. Three first-field models for control bits 10–11 use OR of bit-9-clear links plus turn codes, OR of all links plus turns, or AND of nonzero bit-9-clear/turn codes, with an empty set giving zero.
- Predict the second field, control bits 6–7, with OR of all interior link and turn codes. The two pair assignments apply independently to each aggregate.
- Emit either one tuple per enumerated path or distinct tuples only. Compare the complete stored field **multiset**, including duplicates. Never select a record or path because its desired field matches.

Capture every complete v47 topology group: unique paths, multiple paths and zero-interior-link paths. An empty path still has a boundary turn. Preserve the original limits of 64 nodes, 256 links, 1,000 paths and 50,000 states; do not enlarge or partially admit a bounded-out search. Compact metadata-free nodes and extended ordinary pair streams with optional terminal `FF` are supported. Optional fields, `FE` and extended-count metadata refuse the **entire group** if present on any path; all physical records and raw facts remain retained.

| Retained scope | Groups | Short records |
|---|---:|---:|
| Historical complete source inventory | 150,344 | 191,637 |
| Complete topology groups captured | 146,984 | 187,951 |
| Supported ordinary-metadata groups scored | 144,809 | 185,550 |
| Supported empty/unique conditional subset | 44,585 | 44,585 |
| Component/search-limited groups retained outside capture | 3,360 | 3,686 |

The captured topology split is 15,102 empty, 29,642 unique and 102,240 multiple-path groups. Within capture, 2,151 groups refuse optional metadata and 24 refuse escapes, totaling 2,401 records. No extended-count group occurred. Unsupported counts are refusals, not additional decoded meanings. The conditional subset excludes 159 groups because of unsupported metadata; it is not a field-fit filter.

## Complete result

Each row below represents two multiplicity policies. Full matches use the denominator **144,809**; conditional matches use **44,585** and are identical for both policies because those paths are unambiguous.

| First aggregate / pair assignment | Full exact: each path | Full exact: distinct fields | Conditional exact |
|---|---:|---:|---:|
| Ordinary OR / direct 1, reverse 2 | 36,525 | 36,911 | 6,953 |
| Ordinary OR / direct 2, reverse 1 | 36,505 | 39,361 | 6,933 |
| All OR / direct 1, reverse 2 | 39,215 | 39,759 | 8,057 |
| All OR / direct 2, reverse 1 | 39,187 | 44,267 | 8,037 |
| Nonzero ordinary AND / direct 1, reverse 2 | 36,525 | 36,911 | 6,953 |
| Nonzero ordinary AND / direct 2, reverse 1 | 36,505 | 39,361 | 6,933 |

**No exact full or conditional survivor exists.** Equal aggregate scores do not establish equal predictions or identical algorithms. The larger scope and included empty paths also prevent interpreting these totals as a simple improvement over v47's unique nonempty-only scores. No model is promoted; AU19/BE0K reserved bodies remain unopened.

The [manifest](../../outputs/local-short-pair-v48/discovery/manifest.json) indexes per-member label-free inputs, physical labels, raw node facts, complete predictions and all failure indices. The [independent report](../../outputs/local-short-pair-v48/verification.json) and [failure witnesses](../../outputs/local-short-pair-v48/witnesses.json) preserve both conditional and branched counterexamples for every model.

## Input-domain exclusion and expanded source context

On supported empty/unique paths, define the input signature as both boundary attribute words and endpoint tags, ordered interior attribute words/directions, and ordered node metadata grammar flags/raw words, degrees and physical incoming/outgoing ordinals. Source addresses and coordinate prefix nibbles are excluded. Among **31,197 distinct inputs**, **96** have conflicting first fields and **11** have conflicting second fields. There are 106 conflict groups in their union. Thus these declared inputs still cannot determine a single field pair universally. Geometry, neighboring road context and further record roles remain possible missing inputs; this audit does not establish their meanings.

The [complete conflict list](../../outputs/local-short-pair-v48/discovery/domains.json) contains 100 empty-path and six nonempty-path conflict groups. All six nonempty groups concern the first field and form three reciprocal comparisons, twelve directed cases total. After main scoring/corroboration, boundary cache fields were printed for all twelve cases. A [separate post-score selection](../../outputs/local-short-pair-v48/context-selection.json) then fixed capture of every such group, including complete mode-0 components, all incident boundary edges and both endpoint node facts. This exploration did not alter the frozen field models.

| Comparison, one direction shown | Stored first / second fields | Retained distinction |
|---|---|---|
| DE1H `269514 → 270228` vs NL00 `570932 → 571718`, ends 0,1 | (2,0) vs (0,0) | Selected boundary attributes, modes 1/2 and empty extensions agree; other incident road attributes and geometry differ |
| PL0I `175838 → 175804` vs `298304 → 298678`, ends 1,1 | (1,1) vs (3,1) | Selected boundary attributes agree; modes are 3/3 vs 2/2, neighboring attributes/scalars and geometry differ |
| SP48 `107628 → 107972` vs SW01 `74988 → 74962`, ends 0,0 | (3,2) vs (2,2) | Selected boundary attributes and modes 1/1 agree; neighboring attributes, extensions, remote endpoint metadata and geometry differ |

Every selected component is exactly **two nodes / one mode-0 link**; its selected nodes have **no pair metadata**. The interior attribute word is `0x010111A4`. These are useful controls against making ordinary pair metadata the sole repair of the missing first field. The expanded context covers five members, 92 node appearances and 80 incident-edge appearances, with overlap counted explicitly. It includes complete raw node bytes, physical descriptors/payloads, cached attributes/extensions/reference lists and source identities. Fresh raw Python extraction agrees with the already independently captured native source facts. See [all twelve contexts](../../outputs/local-short-pair-v48/collision-contexts.json) and the [capture tool](../../work/local_short_pair_context_v48.py). Different neighboring inputs identify further context to inspect; they do not isolate a causal field or prove a generator.

## Verification and evidence

- [Candidate/parser](../../work/local_short_pair_v48.py), [source producer](../../work/local_short_pair_probe_v48.py), [independent verifier](../../work/verify_local_short_pair_v48.py) and [Swift predictor](../../work/LocalShortPairAuditV48.swift). Independent bit-position arithmetic agrees on all twelve predictions/statuses for every captured group. Raw/native physical incidence mapping, complete inherited paths, all scores/failures, excluded topology counts and all input conflicts agree.
- Fresh native source capture checks nine vendor MD5 payloads and exports all 65 members: **2,276,316 nodes / 4,969,690 physical descriptors / 49,035 metadata records**. Complete native coordinates/owners agree with the pinned v43 inventory. Current raw member hashes, selected full node bytes/backlinks, metadata and incidence orders agree independently. The cohort remains reused discovery, not untouched rule validation.
- [Eight new tests](../../work/test_local_short_pair_v48.py): direct/reversed/unlisted pairs, bit-9 handling, OR/AND controls, empty-path boundary turns, duplicate/self-pair behavior, unknown-layout refusal and invalid schema/ordinals. **719 full-suite tests pass** (8.195 seconds). Native mixed hand fixture and four schema refusals pass; source prediction corroboration supplies the substantive check.
- [Pre-discovery freeze](../../work/local-short-pair-freeze-v48.json): **2,571 bindings**. [Final evidence](../../work/local-short-pair-v48-evidence.json) retains every inherited binding, the frozen code/selection and all capture/prediction/verification/context outputs. The later context stage is explicitly disclosed. Historical evidence/output bytes remain intact.

Production writer, apps and original ISO are unchanged. Mutation export stays refused. This research does not establish permissions, record ordering, full multiplicity, remaining controls or complete Phase 2 generation.

## Next bounded work

Keep this twelve-model field family stopped. Test the independent **relationship target-set applicability** question using predeclared mode-0 component/boundary-closure candidates against complete source endpoint groups and every physical target. Treat supplied mode/endpoint occupancy as explicit inputs; do not claim to generate them merely by regenerating a target set. Preserve self-targets, missing/extra targets, width/endpoint distinctions and duplicate records. Complete field values, multiplicity, ordering and travel meanings remain separate obligations. This advances another required Phase 2 gate without fitting further field aggregates.

Retain the six metadata-free nonempty collision groups for a future field study justified by an explicit neighboring-road or geometry association. No further body selection, field tuning or FE reopening follows automatically.

## Reproduction

Use new output paths; never overwrite frozen results. From the repository root:

```sh
python3 work/local_short_pair_probe_v48.py mbndvdca-entg1v19_valid.iso work/local-short-pair-selection-v48.json NEW_DISCOVERY
work/ntg-short-context-v46-source-audit mbndvdca-entg1v19_valid.iso outputs/local-short-pair-v48/native-source-requests.json NEW_NATIVE_SOURCE
work/ntg-local-short-pair-v48-audit NEW_DISCOVERY/ED722_AU18_1-inputs.json NEW_AU18_NATIVE_JSON
python3 work/verify_local_short_pair_v48.py mbndvdca-entg1v19_valid.iso NEW_DISCOVERY NEW_NATIVE_SOURCE NEW_NATIVE_FIELDS work/local-short-pair-freeze-v48.json NEW_VERIFICATION_JSON
```

Run the field predictor once for each of the 65 manifest members, using the `<stem>-native.json` filenames under `NEW_NATIVE_FIELDS`. Build it with `swiftc -parse-as-library -swift-version 5 -O -module-cache-path work/swift-cache-parity work/LocalShortPairAuditV48.swift -o NEW_BINARY`. The contextual capture command is `python3 work/local_short_pair_context_v48.py ISO outputs/local-short-pair-v48/context-selection.json NEW_CONTEXT_JSON`; it reuses the pinned original discovery/native inputs. Replays remain reused checks.
