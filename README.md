# NTG1 Explorer

Current status: [current capabilities and app check](docs/CURRENT-STATE.md), [implementation plan](docs/IMPLEMENTATION-PLAN.md), [encoder readiness](docs/ENCODER-READINESS.md), and [algorithm status](work/README.md). The [September 17 approach review](docs/APPROACH-REVIEW.md) is historical context.

The native Swift app and [Python web app](webapp/README.md) now display complete street names, local/global POIs, addresses, categories and cuisines. Both expose experimental road hints and stored local references. [Merged PR #2](docs/PR-2-MERGE-REVIEW.md) also adds linked house-number ranges to the Python viewer; the native viewer does not yet display them. [Reader parity](docs/READER-PARITY.md) records the shared features and remaining gap. The final app/platform choice remains open; SwiftUI currently targets macOS, while the Python reader/web app also runs on Linux.

Non-POI encoder work includes exact unchanged-member reconstruction and standalone [locality](docs/LOCALITY-SECTION-GENERATION.md) and [street](docs/STREET-CLASS-CATALOG.md) storage prototypes. The street generator now derives catalog entries and name metadata indexes from explicit class codes, validated on five source tables and synthetic boundaries. The [current edit contract](docs/STREET-EDIT-CURRENT.md) now validates one renamed street in memory, including its corrected trailing fields and unchanged road/house/MMI relationships. The [restricted street key inverse](docs/STREET-SEARCH-KEYS.md) also matches all 30 admitted source keys, including informative reserved comma cases. The [standalone key integration](docs/STREET-KEY-GENERATION.md) now generates keys from text/explicit anchor ordinals; complete Vatican baseline/edit and synthetic storage pass, while unsupported whole tables refuse. The [record-count follow-up](docs/STREET-RECORD-COUNT.md) derives the street +60 word and removes that supplied input, validated on four tables including two header-reserved cases. The [dictionary generator](docs/STREET-DICTIONARY-GENERATION.md) also removes supplied dictionary bytes for its literal-only streams, validated with opcode-aware and complete section audits. **674 tests pass**, with independent Python/Swift checks.

Production member edits remain gated by class-code meanings, opaque metadata/references, search and container/integrity dependencies. New road quantities/hierarchy and device validation are incomplete. POIs, exact-cost sweeps and the stopped key/address-count branches remain parked. The [member dictionary/edit refresh](docs/STREET-EDIT-DICTIONARY.md) now passes known dependencies with separately isolated dictionary replacement; unknown consumers remain blockers. The [MMI inventory](docs/STREET-MMI-INVENTORY.md) now accounts for four cases and retains unresolved search/metadata meanings. The [FBB audit](docs/STREET-MMI-FBB.md) now validates node storage/inverse across six cases; the [anchor audit](docs/STREET-MMI-ANCHORS.md) now resolves ranges and raw-prefix membership for all 1,813 sampled leaves. The [class/hierarchy follow-up](docs/STREET-MMI-CLASS-ELIGIBILITY.md) resolves those lookup failures and validates all 2,815 discovery/reserved anchors, retaining eligibility/depth ambiguity. The [plan](docs/IMPLEMENTATION-PLAN.md) now prioritizes unfinished local routing semantics after the [phase dependency review](docs/PHASE-DEPENDENCY-REVIEW.md); MMI storage/edit dependencies remain pending toward the full [Phase 5 software exit](docs/PHASE-5-STATUS.md); hardware testing is deferred at the user's request; [work history and evidence](work/README.md) retain earlier results.

Latest numerical evidence: [analysis 0.28](docs/COORDINATE-CELL-LIMITS.md) rejects the fixed cost kernel plus both-axis half-cell uncertainty on three source-checked paths. Constructed precision witnesses are not recovered map inputs. The [0.26 Q15 header generator](docs/VECTOR-METRICS.md) remains a validated field rule. Experimental cost kernels are not part of the app build.

Versioned sections below retain feature history and then-current next steps. Use the implementation plan for current execution, especially before running older recovery-default audit commands. The current writer reconstructs unchanged Vatican/Monaco members and rejects edits; it cannot generate a new map. POI work is parked for Phase 7.

## Automatic OpenStreetMap background — September 11

The Map view now needs only the **OpenStreetMap background** On/Off toggle for recognized ED722 tiles. No anchor, latitude/longitude or scale entry is required. The preference persists across sectors and launches. Pan, zoom, node selection and neighboring tiles share the same geographic viewport; switching the background does not reposition the decoded geometry.

The native formula is `longitude = x / 72000`, `latitude = y * 0.000009`. It was checked with fixed constants against OSM in Monaco, Vatican, Krumlov, Lerwick, Turku and Paris, yielding 339 filtered junction correspondence candidates. This is an empirical ED722 interpretation, not a decoded vendor CRS or a guarantee of uniform accuracy. Unknown or unreadable dataset identities keep automatic alignment unavailable. Curved roads still appear as straight links between decoded nodes.

The app requests visible public OSM tiles only when the toggle is enabled, caches responses, identifies itself with a contactable User-Agent, shows ODbL attribution on the map, links to the OSM issue reporter, and offers Retry for failed requests. The source ISO and recovery map remain read-only. Native geometry exports retain their original X/Y and now identify recognized coordinates as `ED722-angular-v1`; they are still not GeoJSON.

See [FORMAT-NOTES.md](docs/FORMAT-NOTES.md) for the formula, methodology, unfiltered errors, limits and reproduction commands; `outputs/projection-validation.png` provides the six-region visual comparison. The rebuilt app and existing tests pass, as does `sh explorer/test-projection.sh`. Live UI checks covered OSM loading, zoom and switching from Monaco to Vatican with the background still enabled. Restart an already-running older build to load the changes.

## Further encoder analysis

[LOCAL-COST-FORMULA.md](docs/LOCAL-COST-FORMULA.md) identifies the missing angular term and attribute-driven primary-table selector for the second local summary quantity. The approximate formula passes the fixed tolerance on 159,495 of 159,711 fresh/regression paths, with all 216 discrepancies preserved. Exact geometry/arithmetic and rounding remain unresolved, so the estimator is an analysis tool rather than a byte-exact cost writer.

[LOCAL-SUMMARY-ATTRIBUTES.md](docs/LOCAL-SUMMARY-ATTRIBUTES.md) identifies five first-summary-word bits that match the source link's expanded attributes. All 215,238 references in a separate 48-tile audit pass exact field and unchanged-source record reconstruction. Explorer exports the decoded mask, and a limited encoding primitive updates it while preserving unknown fields. The second quantity's cost model and 1,167 failures of a nearby bit-8 hypothesis remain unresolved.

[LOCAL-PATH-SUMMARIES.md](docs/LOCAL-PATH-SUMMARIES.md) finds strong evidence that the longer local record's third extra word is a metre-scaled path length. A fresh/regression audit reconstructs 160,911 topology-forced walks; 160,903 meet the fixed distance tolerance, with all eight failures retained. Two bits of the first extra word match every interior edge's attributes. The analysis exports 58 geographic examples; exact rounding, the second quantity and branching paths remain unresolved.

[LOCAL-ENDPOINT-GROUPS.md](docs/LOCAL-ENDPOINT-GROUPS.md) resolves detailed local payload modes as ordered stored-end groups, with reciprocal endpoint tags. A 51-tile audit validates 336,910 references and 217,976 regenerated modes without errors. Explorer geometry exports now include endpoint selections; these do not establish legal turns or driving directions. Other control fields and longer-record values remain unresolved.

[LOCAL-LINK-REFERENCES.md](docs/LOCAL-LINK-REFERENCES.md) decodes the local tails as structured references to other forward link descriptors. All 159,728 records in the 19-tile fixtures resolve; a separate 50-member audit checks 396,330 references and 1,574,792 exact word reconstructions. The rebuilt Explorer exports resolved `localReferences` alongside preserved raw tails. Control semantics, the three longer-record values and complete block-list generation remain unresolved.

[VECTOR-PARTITIONS.md](docs/VECTOR-PARTITIONS.md) adds two vector subpartition boundaries and the empty-region sentinel. All 5,810 XAC members pass, with 209,160 header bytes reconstructed exactly. Restricting candidate paths to their explicit-plus-class-01 node-block domain narrows 161 of 358 ambiguous paths to one walk; 197 remain ambiguous. These additional candidates are separately exported and retain the unproven domain assumption. Eight counterexamples prevent using immediate-neighbor blocks as a complete class-01 generation rule.

[REFERENCE-BLOCK-LISTS.md](docs/REFERENCE-BLOCK-LISTS.md) resolves the ordered reference groups, two delta-coded block lists and their XAC partition bounds. All 491,182 paths pass whole-disc checks; 1,978,363 compact bytes regenerate exactly. Whole-path constraints now produce 4,063 unique conditional candidates and 358 ambiguous paths in the 19-tile sample. The block lists' engine role and legal routing remain unresolved.

[REFERENCE-PATH-CONSTRAINTS.md](docs/REFERENCE-PATH-CONSTRAINTS.md) adds fresh-tile validation and exact path constraints. All 4,421 anchors match across 19 tiles. Of 786 adjacent-reference segments, 658 have a unique graph walk under the candidate count rule and 128 remain ambiguous. Geographic exports retain that conditional status; no heuristic has been added to the map decoder.

[REFERENCE-COMMANDS.md](docs/REFERENCE-COMMANDS.md) adds verified-image command experiments across 11 tiles: 2,028 exact path anchors, evidence for an additional-link count, and 16 concrete continuation counterexamples. Geographic exports mark the failed heuristic walks explicitly; compact commands remain unresolved. Reproduce with `sh explorer/test-reference-commands.sh`.

[HIERARCHY-REFERENCES.md](docs/HIERARCHY-REFERENCES.md) documents the newly decoded companion path indexes and absolute references. All 491,182 indexed higher-level links match their paired vector descriptors; 653 sampled path starts match detailed-map coordinates. Compact path commands still need decoding before complete paths or aggregate costs can be reconstructed.

[COST-SUFFIXES.md](docs/COST-SUFFIXES.md) documents the checked cost-table layout, a candidate suffix number representation, and 201 boundary encodings that require preserving the source exponent. The analysis tools export raw tables and reproducible comparison fixtures. Distance units, travel-time calculations and aggregation remain unresolved; these candidates are not presented as physical quantities in the map view.

## Version 0.7

Geometry exports now separate shared attribute records from each link's local fields. They include expanded dictionary words, shared source addresses, optional pair/list fields and the preserved local tail under `attributeDecoding`. A structural encoder exactly rebuilt 893,582 direct records in the 66-member sample. Meanings such as road class, travel permissions, shapes and route costs remain unresolved. See [SHARED-ATTRIBUTES.md](docs/SHARED-ATTRIBUTES.md) for evidence and limits. Restart Explorer to load the rebuilt decoder.

## Version 0.6

The reader now identifies backward references within link payloads and exports their target addresses as `payloadReferenceOffset`. A new encoding primitive recalculates these distances when records move, preserving the unresolved header bits. The address rule and its limits are documented in [PAYLOAD-REFERENCES.md](docs/PAYLOAD-REFERENCES.md). This adds structural decoding; it does not yet produce new road shapes or routing data. Restart Explorer to load the rebuilt app.

## Version 0.5

The reader now respects link payload boundaries, fixing all 27 prior one-link discrepancies in tiles without omitted blocks. Extended X/Y coordinates now use their explicit upper bits instead of a bounds-based guess. Across 59,100 readable blocks, all 98,882,183 nodes passed group-bound checks: 54,179 previously omitted nodes are recovered. All 7,797,632 extended-coordinate records also passed byte-for-byte inverse encoding. This encodes coordinate fields only, not complete map records or a replacement disc.

The app includes the decoder improvements while retaining the existing map controls and neighboring-tile view. Restart an already-open Explorer to load the rebuilt reader. Geometry exports include raw link payload words and reverse-reference offsets. Details and remaining limits are in [FORMAT-NOTES.md](docs/FORMAT-NOTES.md) and [ENCODER-READINESS.md](docs/ENCODER-READINESS.md).

All 98.9 million readable node records also pass exact structural reconstruction. Geometry exports include boundary peer-node slots; all 1,618 references in a six-tile target-resolution sample match coincident reciprocal nodes. A separate audit validates all 65 higher-level container directories. These checks preserve opaque fields and do not imply complete routing, name or shape decoding.

Open **outputs/NTG1 Explorer.app**. It is a native macOS application compiled for this Mac, with no third-party runtime dependencies. The optional OpenStreetMap background uses network access. It remembers the last chosen ISO and retains legacy automatic filename candidates; choose the verified local `mbndvdca-entg1v19_valid.iso` explicitly when needed. You can choose an ISO and its ddrescue map from the toolbar.

The source ISO and map are read-only. Exports create new files and refuse to overwrite existing files, including the recovery inputs. A damaged file can be exported, but its unresolved bytes remain damaged. Keep the corresponding map and audit with any extracted material.

## Using the app

Version 0.4 adds **street-name ID highlighting** in Map and a **Tiles** view for recorded neighbor relationships. Names remain numeric IDs until complete text decompression is verified. See [ENCODER-READINESS.md](docs/ENCODER-READINESS.md) for the current format contract and gaps before new maps can be encoded.

The version 0.4 full-disc audit inspected all 5,810 XAC members: 98,828,004 accepted nodes, 107,752,628 visible links and 68,324,496 name/link associations. All accepted street-association regions passed unchanged-data serialization. No supported name-table or association parser errors were reported; unreadable sections are omitted. There are still 46 tiles with link-count mismatches. See [full-disc.md](docs/validation/full-disc.md) and the detailed JSON for coverage and exceptions. These figures do not imply complete semantic decoding.

Map now draws direct outgoing `NACHBARN` neighbors in purple behind the cyan main tile (orange still marks main-tile block links). Initial framing and **Fit** use only the main tile. Zoom out or pan to explore surrounding geometry. **Neighbors** selects sparse `_2` (default), detailed `_1`, or hidden; the two levels are never overlaid together. Selecting a sparse main file keeps that file as the main map. Node inspection, highlighting, counts and export remain scoped to the selected main file. Neighbor loading failures and omitted geometry appear under **Neighbor coverage**. No neighbors of neighbors or inferred inter-tile connecting roads are added.

The level choice is based on local decoded samples: Monaco has 2,332 / 289 links in `_1` / `_2`, Vatican 178 / 15, and CZ00 39,398 / 648. Their native coordinate extents are comparable, so neighbors use the same transform without per-tile normalization. These observations support treating `_2` as a sparse network, not proof of its exact routing hierarchy or lower coordinate precision.

Tile borders are not drawn: the available header rectangles do not describe actual tile boundaries. Hover and right-click use intact version-9 XAC header extents (file offsets 84–96, signed native min X/Y and max X/Y) to identify candidate tiles. These extents may overlap or differ between detail levels. Hover lists matching visible tiles in the upper-right corner. Right-click (or Control-click) opens a context menu with their filename, level, node/link counts and omitted-block count; **Open sector** selects that displayed file as the main map. Left-click only marks the nearest node within eight screen points in yellow; hover adds a white ring. This works for main and visible neighbor nodes and does not open panels or resize the map. Hidden neighbors and tiles with unreadable headers are excluded from tile hit testing.

Neighbor geometry loads in the background with a non-blocking indicator in the map corner. Sparse `_2` tiles appear first, followed by detailed tiles as each finishes decoding. Pan, zoom, node selection and the context menu remain available during loading. Changing sectors discards stale results and stops scheduling their remaining neighbors.

1. The app opens on the **Map** tab with `ED722_MO00_1.xac`, the Monaco example, when available. Drag to pan, use +/− to zoom, or **Fit** to reset. Hover a node to highlight it, left-click to mark it, or right-click for tile details and **Open sector**. Orange links connect different blocks within the tile; toggle **Block links** to compare.
2. Use **All internal files** and search for another `.xac` tile. `ED722_VA01_1.xac` is a small Vatican example; `ED722_CZ00_1.xac` contains a much larger network. Search for `ED722.xah` and choose **Structure** to inspect the global map header.
3. **Names** lists every street name, decoded street/POI search anchors and 250-token dictionaries with source offsets. **Map** shows names on road hover, orange local POIs and pink global POIs; hover a POI for its address, category, cuisine and linked road. Click a road to draw its stored local references. Experimental road toggles are statistical hints, not driving permissions. **Structure** includes vector partitions and raw cost tables. **Strings** displays observed ASCII text in a 64 KiB window.
4. Turn on **Only files with unresolved bytes** to find affected members. The Bytes view substitutes `??` for unresolved bytes so they cannot be mistaken for observed zero values.
5. Choose **ISO files / checksums** and **Compute MD5** to compare an outer file with the embedded manifest. Internal files have no confirmed reference hash; their computed MD5 is provided for comparisons.
6. **Export file** copies an internal file to a new location. This does not modify or rebuild the DVD.
7. **Export geometry JSON** saves the accepted nodes, reciprocal internal links, source record offsets, and decoder coverage. Coordinates are native database integers, **not longitude/latitude or GeoJSON**. The source ISO/map and member are identified in exports made by the app.

## What works

- ISO9660/Joliet file discovery with bounds, endian and metadata-readability checks.
- FLDB archive directories: 5,955 internal members in this image.
- Named section framing inside XAC, XAH, ORT, PLZ, POI, RAS and TLT files.
- Experimental version-3 vector geometry: backwards node-record traversal, bounded coordinate reconstruction, and reciprocal internal links.
- Interactive map view with zoom, pan, node display and geometry export.
- Recovery-map intersections at file and section level.
- Byte inspection, printable-string inspection, MD5 verification and exact extraction.
- A reusable Swift reader and a command-line audit tool.

The map shows a **partial node/link graph** from the database, including connections between blocks within a tile and decoded street names. Curved shape records, links between tiles, confirmed road classes, driving restrictions, editing, map import and a working replacement DVD are **not implemented**. ED722 has the empirical geographic display transform described above. Neighbor selection explores stored connectivity; it does not calculate a legal driving route. Damaged vector blocks and ambiguous nodes are omitted, and coverage is shown.

Version 0.3's audit covers 66 tiles: 554 intact vector blocks, 896,529 accepted nodes, 664 omitted nodes, and 977,701 visible links (88,089 across blocks). Another 972 reciprocal links lack accepted endpoint coordinates. Matched counts equal declared counts in 64 tiles; damaged DE28_1 lacks 1,555 matches and IT6P_2 has one unexplained missing match. Two damaged blocks were omitted. These are sample results, not whole-disc coverage. The retained images are rendered directly from decoded data, not application screenshots.

## Repository layout

- `explorer/` — Swift source, app metadata and build/test entry points.
- `docs/` — versioned format notes, research records and validation summaries.
- `outputs/` — generated audits, exports and app bundles; intentionally ignored by Git.
- `work/` — local build caches and temporary analysis files; reusable scripts and fixtures live here.

Durable project knowledge is kept under version control, while generated outputs remain reproducible and disposable.

## Source selection and integrity

Explorer now admits only fully verified source images. It rejects an image if its ISO9660/Joliet metadata is malformed, a supplied ddrescue map contains any unresolved bytes, an MD5 manifest is absent or incomplete, or any vendor MD5 differs. The manifest itself is the one exception: it is parsed to validate every other ISO file.

The current local `mbndvdca-entg1v19_valid.iso` passes this policy: all nine vendor MD5 checks pass and 5,955 internal members load. The earlier study of `mbndvdca-entg1v19.iso` recorded a passing 7-Zip full image test and no unresolved ranges; that historical evidence is not a new check of the local filename. The older recovered `ntg1.iso` is deliberately no longer accepted.

## Build and reproduce

From the project folder:

```sh
sh explorer/build.sh
sh explorer/test.sh
./outputs/ntg-audit mbndvdca-entg1v19_valid.iso --checksums
```

The audit prints JSON to standard output. It traverses all supported member sections and, with `--checksums`, reads all outer files to recompute manifest checks. `ntg-geometry-audit` additionally requires a matching ddrescue map path and a new output directory; do not pass a placeholder map. The source code is in `explorer/Sources/`. The app is locally ad-hoc signed, not notarized for distribution to other Macs. A rebuild uses the architecture and deployment defaults of the installed Swift toolchain.

The geometry audit samples every 97th XAC tile plus six named examples, saves `geometry-validation.json`, a Monaco geometry export, and three PNG renders. Check its current CLI arguments and output destination before rerunning it; versioned historical reports must retain their original source provenance.

Automated validation covers synthetic parsing, bad metadata, out-of-bounds reads, mismatched map extents, damaged section headers, damage propagation, exact extraction, and overwrite protection. Geometry tests cover node backlinks, attributes that resemble backlinks, reciprocal links, source offsets, malformed records, ambiguous coordinate wraps and damaged-block omission. The sample renders were visually inspected. A brief September 28 native and web UI smoke check is in [CURRENT-STATE.md](docs/CURRENT-STATE.md); there is no comprehensive UI regression suite.
