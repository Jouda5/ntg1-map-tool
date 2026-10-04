# Reader integration — September 22, 2026

September 28 writer follow-up: the web reader's 904 Monaco reference targets include two unresolved `00 00` records with no numbers. The [writer audit](MEMBER-REPACKER.md#house-number-coverage-v7) validates 902 actual own-street descriptor targets and preserves those two records as opaque. This corrects their interpretation without changing either app's display.

September 28 app smoke check: a new native build and the Flask app both admitted the same verified local image (nine MD5 checks, 5,955 members). Monaco showed 2,105 nodes, 2,332 links and 579 local POIs in both; the native Names view showed 286 names. The Python geometry endpoint returned house-number data on 904 links and 940 address entries. This checks a shared example, not full cross-language object parity. The Python suite passed 277 tests and the Swift synthetic suite passed. The native viewer still has no house-number display.

September 28 update: [merged PR #2](PR-2-MERGE-REVIEW.md) adds `HAUSNUMMERN`
decoding and road-hover display to the Python web app only. The native Swift
viewer has no house-number display yet. Earlier parity results below concern
street text, POIs and graph fields; they do not imply house-number parity.

September 27 order analysis: [0.41](POI-TRIE-GENERATION.md) verifies five members / 889 POIs with independent Swift FBB and name/MMI exports. Independent generation agrees on all 938 sibling orders and 1,878 nodes in physical order; prefix and packing failures remain explicit. No production reader/search change.

September 26 locality analysis: [0.40](POI-LOCALITY-MEMBERSHIP.md) independently checks 967 MMI/name rows and 2,901 reconstructed bytes, then recomputes all 1,010 FBB leaf links using self/direct-parent membership. All 44 retained and eight reserved equality failures resolve. Both Swift source audits pass; this is analysis tooling, with no production reader/search change.

September 26 FBB analysis: [0.39](POI-SEARCH-TREES.md) adds independent analysis decoders, with no production reader/search change. Python traversal and Swift physical scanning agree on 4,492 FBB bytes, 1,329 nodes and 45 exact anchor text starts across 686 POIs. The source verifier reproduces 44 reserved locality-filter failures; parity does not resolve them.

September 26 city-field update: [analysis 0.38](POI-CITY-REFERENCES.md) adds optional raw `cityReferenceExtra` in both readers. All 2,526 selected global POIs agree; 7,578 city-field bytes reconstruct independently. Global `cityNameID` semantics remain unverified and no city link/sentinel conversion is added. All 24,589 local regression POIs retain complete v37 output after excluding the new field; selected global records retain their prior snapshot fields. The v38 verifier is the current compatibility check; older full-object verifiers retain historical schemas.

September 25 extension update: [analysis 0.37](POI-EXTENSION-REFERENCES.md) adds raw-preserving `referenceExtension` to both readers. All 29,924 selected POIs agree; 46,729 additional reference targets independently verify and 26,816 reused records retain prior fields after excluding the added field. Swift whole-disc structural coverage parses 37,678 extensions / 629,466 references. Unknown layouts stay opaque with no partial links. The v37 verifier supplies the current compatibility check; older snapshots retain their historical schema.

September 25 update: [analysis 0.36](POI-ZERO-REFERENCES.md) adds raw optional `recordExtra` to both readers. Independent source/Swift/Python checks pass on 27,515 selected records and 1,337 extra bytes. All 26,816 reused records retain previous fields, and integrated local road targets remain unchanged. The v36 verifier compares historical snapshots after excluding only the added field; older full-object snapshot verifiers retain their historical schema.

September 24 update: [analysis 0.35](GLOBAL-POI-REFERENCES.md) corrects global ID/offset widths in both readers. All 15,383 global POIs agree across implementations; 6,241 nonzero targets in four fixed country members resolve independently to exact descriptor fields. Global `linkBlock` is always null; `linkPrefix` carries the global ID. Cross-member viewer navigation and zero/extension semantics remain open. Older results below retain their historical scope.

September 23 update: [analysis 0.34](POI-ROAD-REFERENCES.md) corrects short local references in both readers and guards resolved targets against actual road descriptors. All 24,589 POIs in four tiles agree, including 28 newly resolved short associations; 15,383 global entities retain the previous fields. The historical integration results below remain unchanged evidence. Call `PoiDecoder.decode(..., global_references=True)` / `POIDecoder.decode(..., globalReferences:true)` explicitly for global sections.

Local `master` merged `backup/local-0.31` after GitHub's PR #1 merge. Git merged
the only shared edit (`FORMAT-NOTES.md`) without a conflict. The substantive
reconciliation is that analyses 0.29–0.31 remain frozen research evidence while
the contributor's complete street/POI grammar becomes a production reader in
both implementations. The historical failures and reserved-cohort records are
preserved; current README, capability and planning documents describe the merged
state. No push is part of this integration.

## Feature comparison

| Capability | Python web app | Swift native app |
|---|---|---|
| ISO/FLDB reading, vendor MD5 admission, section/byte/string inspection, extraction | Retained | Retained |
| Geometry, cross-block links, neighboring tiles, ED722/OSM background | Retained | Retained |
| Every ZE-NAMEN name, duplicate reuse, tags/trailers, decoded anchors | Implemented by PR #1 | Ported into `NameDecoder` |
| Street names on road hover and name-ID highlighting | Yes | Yes |
| Local POIs, addresses/phones/brands, categories, signed positions, linked-road hover | Yes | Yes |
| Cuisines and inferred rest-area types; opaque extras retained | Yes | Yes |
| Global POIs, separate map toggle and source filename | Cached per ISO | Cached per ISO |
| Road-tier styling, speed/lane/direction hints, potential one-way/divided roads | Experimental | Same formulas and qualifications |
| Elevated/depressed node hints | Experimental | Same metadata high-byte rule |
| Clicked-road local-reference display | Yes | Yes, with stored endpoint details |
| Vector partitions and raw cost-table inspection, per-road cost lookup | Yes | Yes |
| Remember last ISO; geometry export | Yes | Yes; native export also includes global POIs |

The selected app/platform remains undecided. SwiftUI/AppKit currently targets
macOS. The Python core remains independent of Flask and runs on Linux; retaining
both readers and a cross-language regression check preserves options for a
future dedicated cross-platform application. This change does not introduce a
new framework or promise a Windows/Linux SwiftUI build.

## Implementation details that affect interpretation

- `Names.swift` contains the shared text primitive and street/POI readers so the
  existing standalone Swift audit/export build commands retain their source
  dependencies. It adds explicit bounds checks for every variable POI read.
- `Geometry.swift` attaches name text, local POIs and experimental hints;
  `App.swift` caches global POIs and cost tables for the opened disc.
- `MapView.swift` adds POI/road hit testing, overlays, tooltips and local-reference
  inspection. Native node selection and tile context menus remain available.
- Swift preserves trailers too large for `Int64` as `trailerBytes`. Example:
  AU05 name 785 has Python's numeric trailer `213733599649617527555`. Its meaning
  remains unknown. The parity checker reconstructs that integer solely for
  comparison; the reader never truncates those bytes or loses the name.
- Latin-1 is the contributor's display convention. Analysis 0.31 independently
  establishes only its stated byte subset and search weights; `ELTEN (AS)` still
  fails the frozen search-key candidate. Neither app claims a complete search
  index generator. Original frozen scripts/hashes/reports stay unchanged.
- Category and cuisine labels mirror the ED722 language-table mappings in the
  Python implementation. Rest-area labels remain inferred. Short local and
  global road-reference storage is decoded in the scoped 0.34/0.35 studies;
  zero-pair fallback, some flags, and tag/trailer semantics stay unresolved.
- Road hints are correlations, not vendor-confirmed travel permissions. Raw cost
  lookup is distinct from a geometry-derived cost generator; exact-cost research
  stays parked. Reader parity does not complete a map writer or hardware test.

## Reproduction and evidence

From the repository root:

```sh
sh explorer/test.sh
python3 -m unittest discover -s work -p 'test_*.py'
sh explorer/test-reader-parity.sh
# Use a new output directory for each source audit; outputs refuse overwrite.
sh explorer/test-reader-parity.sh mbndvdca-entg1v19_valid.iso outputs/reader-parity-run --all-names-pois
python3 work/compare_reader_parity.py mbndvdca-entg1v19_valid.iso outputs/reader-parity-run
sh explorer/build.sh
```

The source audit uses strict production admission (all nine vendor MD5 checks).
Its whole-disc Swift scan successfully reads **2,843 street sections / 10,958,419
names** and **2,812 local POI sections / 3,040,978 POIs**, matching the contributor's
reported counts with every stream/block consumed exactly. All **15,383 global
POIs** compare field-for-field against Python.

The selected comparison covers Monaco, Vatican, Belgrade, western coordinates in
UK00, the DE7Z search-key counterexample, AU0N, large/overflow-trailer AU05, SW1R,
PO0H and SP0H. Exact comparison passed for **14,230 street names, 14,492 local
POIs and 199,130 roads**, alongside all global POIs. It checks complete street tables, every POI field/subcategory,
geometry and grade hints, each road's names/attribute hints/raw cost, local
reference addresses/end bits, and vector partitions. It compares two independent
implementations of the same discovered rules, not independent vendor semantics.

Synthetic checks include duplicate street and POI names, tag/trailer boundaries,
oversized trailer preservation, Latin-1 literals, malformed controls/literal
runs, invalid prefixes/anchors, signed western coordinates, cuisines, inferred
rest areas, full/short/global references and truncated records/dictionaries.
The original Swift synthetic suite and all 130 Python research tests pass.
All three frozen 0.29/0.30/0.31 source verifiers still pass without rewriting
their reports, including the retained 161/162 search-key result.

The rebuilt, locally signed app opened the verified image, rendered Monaco with
579 local POIs and 15,383 cached global POIs, and exposed decoded names and the
cost/partition inspectors in a native UI smoke check. Automated pointer/scroll
interaction was unavailable in the computer-control service (`noWindowsAvailable`),
so hover/selection behavior has code and data coverage but no automated end-to-end
pointer assertion in this run. The app build succeeds with existing macOS API
deprecation warnings.

Build/test scripts use one absolute module-cache path (overridable with
`SWIFT_MODULE_CACHE_PATH`) to avoid the installed Swift compiler treating relative
and absolute references to the old cache as duplicate Foundation modules.
