# Current street edit dependency contract — October 4, 2026

## Subsequent v30 member audit (v31)

The [v31 whole-member audit](STREET-EDIT-DICTIONARY.md) completes the v30 dictionary/edit refresh with independently isolated dictionary replacement and known member dependencies. 575 tests and native/raw controls pass; unknown consumers and export gates remain unresolved. The historical results and then-next sections below remain unchanged; use the [live plan](IMPLEMENTATION-PLAN.md) for the non-POI MMI dependency task.

## Subsequent restricted key study (v27)

[STREET-SEARCH-KEYS.md](STREET-SEARCH-KEYS.md) completes the declared storage/necessary-order trial: 30/30 admitted keys and 340/340 admitted adjacent pairs agree with native/raw, including informative reserved commas; 498 tests pass. Complete vendor search and member export remain unproven. The [live plan](IMPLEMENTATION-PLAN.md) now follows standalone integration of scoped derived keys; the v26 record below retains its then-current next task.

## Result

**V26 completes the planned refresh of the bounded street-edit contract with the [v25 catalog generator](STREET-CLASS-CATALOG.md).** The same Vatican record-1 edit used in v22 now has valid generated trailing fields and unchanged catalog/ordinals. Independent raw Python and native Swift agree on the complete section layout, member framing, moved sections, 143 road links, two house references and 48 MMI parent rows. The stale v19 trailing pointer is no longer an export blocker for this scoped candidate.

**482 Python tests pass**, including sixteen new contract tests. Two synthetic sections pass native/raw generation checks; three structural corruptions refuse in both implementations. Six altered source reports refuse after recomputing their native report hash bindings. Only standalone street sections and audit artifacts were saved; complete member variants existed in memory. Production writer/verifier, both apps, source ISO and prior frozen code/evidence remain unchanged. **Edited-member export still refuses.**

This establishes physical storage and the listed relationships for one fixed edit. It does not establish class-code independence from renamed text, vendor search behavior, opaque-field independence or valid FLDB/ISO updates. The next task is a restricted street collation/search admission study with informative source validation; see the [live plan](IMPLEMENTATION-PLAN.md).

## Declaration and freeze

[The v26 declaration](../../work/street-edit-selection-v26.json) pins the reused Vatican/Monaco/Belgrade headers from v22 and declares the same first non-anchor printable ASCII record plus ` EXTENSION`. There is no fresh source cohort, new header selection or claim of untouched semantic validation. These are previously studied source bytes; the new work combines current generation with the bounded member dependencies.

After synthetic controls and all 482 tests passed, the [525-input freeze](../../work/street-edit-freeze-v26.json) pins prior implementations/evidence/outputs, the new producer/raw verifier/tests/control runner, declaration/headers/test log, both existing native binaries and synthetic controls. It precedes current source scoring. No code, selector, comparator or scope was changed after source scoring.

The producer, native member auditor and raw verifier each reopen the ISO and check all **nine vendor manifest payloads**. The fixed native member auditor also rereads the three reused source framing/footer/directory controls. These repeat established storage diagnostics; no wider checksum hypotheses or source-class meanings were investigated.

## Concrete edit and current storage

The chosen text is `CENTRO DEL BOSCO, VIALE` → `CENTRO DEL BOSCO, VIALE EXTENSION`, at ordinal **1** in `ED722_VA01_1.xac`. Record order and all other text, class codes, flags/tags/trailers, dictionary, reserved/stream words, anchors/keys/ordinals, association groups and graph context are fixed. The public generator receives explicit full u16 codes; it receives no source catalog, ordinal sequence or trailing header fields.

| Case | Member bytes | Street bytes | Compressed stream bytes | +88 count | +92 locator | +96 extent | Locator valid? |
|---|---:|---:|---:|---:|---:|---:|---|
| Source | 11,540 | 3,364 | 186 | 16 | 3,332 | 32 | Yes |
| No-edit recompression | 12,124 | 3,948 | 772 | 16 | 3,916 | 32 | Yes |
| Record-1 edit | 12,136 | 3,960 | 782 | 16 | 3,928 | 32 | Yes |

Recompression adds **584 member bytes**. The incremental text edit adds **10 stream bytes / 12 aligned section and member bytes**. V22's same-sized candidates had stale +92=3,332; current candidates derive the correct 3,916/3,928. Catalog bytes, all 48 ordinals and all explicit per-record codes are identical across source/baseline/edit. All generated padding and anchor stream pointers pass the independent complete byte ledger.

Standalone ledgers count **1,412 generated / 2,536 supplied bytes** for baseline and **1,424 / 2,536** for edited storage. Supplied class-code values remain semantic context even though their catalog/ordinal encoding is generated. Production whole-member regeneration remains the frozen v16 **4,313 Vatican / 48,514 Monaco bytes**; these diagnostic sections do not increase that coverage.

| Moved section | Source member offset | Baseline offset | Edited offset |
|---|---:|---:|---:|
| `ZE-NAMEN-MMI` | 6,848 | 7,432 | 7,444 |
| `HAUSNUMMERN` | 7,308 | 7,892 | 7,904 |
| `LOCAL POIS` | 7,512 | 8,096 | 8,108 |
| `RASTERINFOS` | 11,484 | 12,068 | 12,080 |

Every unselected section remains byte-identical. Vector sections precede the street table and do not move. House indexes/chains and the established MMI parent table retain their section-relative relationships. The candidate parse/repack check uses its own digest as source; this is a diagnostic round trip and grants no mutation permission against the original member.

## Text and anchor constraints

Both Python implementations independently enforce the exact selector and single-text change, fixed per-record metadata and every top-level context field. Anchor records **0, 16, 32** retain their original texts and eight-byte keys; only their generated stream addresses can change.

The declared comparison is unsigned decoded text byte order, allowing equality. The source and edited text both remain between immediate neighbors `BELVEDERE, VIA` and `CITE DU VATICAN`, and between anchor texts `BELVEDERE, VIA` and `OLIVI, VIA DEGLI`. All four source/edit neighbor/anchor-interval booleans are true.

These are bounded diagnostics, not a vendor comparator or search-index proof. Full sorting/key folding remains unknown, and other source names can contain digits, hyphens and non-ASCII bytes. Synthetic controls include a duplicate-neighbor crossing plus digit/hyphen/non-ASCII neighbors; results stay diagnostics. No global ordering, new anchor key, classification or text-dependent search metadata is generated by this contract.

## Exact remaining metadata and container gates

The non-street inventory uses the hash-pinned v22 diagnostic ownership partition, independently checks that no span is omitted, and rereads every range/hash/address coincidence. Current street bytes are covered separately by their complete generated ledger. This is **194 spans / 5,682 bytes**, partitioned as follows:

| Section | Spans | Preserved bytes | Remaining dependency |
|---|---:|---:|---|
| `XAC HEADER` | 3 | 128 | Member ranges [20,100), [140,164), [172,196); fields not supported by the known graph/count/partition checks |
| `ZF-NAMEN` | 1 | 164 | Whole payload remains fixed in this diagnostic's legacy ownership model; locality generation has separate evidence |
| `VEKTORBLOCK` | 183 | 954 | Unassigned header/record/metadata spans; exact byte preservation does not prove edit independence |
| `ZE-NAMEN-MMI` | 1 | 440 | Payload [6,868,7,308); 48 parent IDs and their table pointer are checked, other fields remain unresolved |
| `HAUSNUMMERN` | 4 | 8 | Unassigned flags/metadata/padding; known references/indexes checked independently |
| `LOCAL POIS` | 1 | 3,952 | Bytes remain opaque; no POI interpretation or address scan |
| `RASTERINFOS` | 1 | 36 | Unassigned payload metadata |

No naturally aligned u16/u32 BE/LE value in the scanned non-POI spans equals a declared moved member-address target. This excludes none of the packed, unaligned, section-relative or encoded-reference possibilities. The partition is frozen diagnostic ownership, not a fresh proof of field meanings. The complete source-preserved inventory is in `outputs/street-edit-v26/probe/report.json`.

Explicit street context still includes per-record class values/B5/tag/trailer data, three anchor keys, the 2,500-byte dictionary, reserved word 0, stream-record word 48 and three association group words 0. Storage consistency is established; their independence from arbitrary text or graph changes is not.

The raw verifier independently reads the FLDB directory directly; the producer computes its allocation interval from the parsed member list. Both identify:

- Parent `kN172EUx13_2.db_XAC`, ISO offset **16,650,240**, size **133,203,968**; table +544, 256 entries, stride 36.
- Vatican entry index **253**, ISO address **16,659,892**; member relative offset **133,187,584**, length **11,540**, unknown directory word **661,288,568**.
- Next member `ED722_VA01_2.xac` at ISO address **149,850,112**. The source interval has **748 bytes** beyond the member's declared length.
- Baseline growth +584 leaves **164 bytes** in that interval; edited growth +596 leaves **152 bytes**. Both fit the numerical interval; both disagree with the stored directory length.

The interval gap is not verified writable space or an archive mutation policy. Unknown directory-word generation, allocation/padding rules, parent archive integrity, ISO extents/manifests and device compatibility remain open. No entry length, archive byte or manifest was changed.

## Independent checks and refusals

[The current producer](../../work/street_edit_current.py) uses frozen v25 generation and the earlier in-memory relocation primitive. [The independent raw verifier](../../work/verify_street_edit_current.py) imports neither that producer, the catalog generator nor the Python name decoder. It reconstructs public inputs from raw source words/catalogs; independently computes the single edit, text-order diagnostics, complete generated recipe, source/candidate graph/house/MMI readback, relocation inventory, opaque partition and FLDB interval; compares the exact dependency contract and native reports.

The unchanged [native member auditor](../../work/StreetEditAudit.swift) independently builds member variants from source plus section bytes and uses Swift readers to check names, actual forward descriptors, house own-street targets, MMI rows and XAC fields. The unchanged [native catalog auditor](../../work/StreetCatalogAudit.swift) independently constructs class catalogs/ordinals, text compression, layout and complete section readback. Its two-section report uses synthetic mode (file-only); the member auditor supplies the independent source ISO checks. The frozen raw whole-member helper uses the 32-byte trailing subset for this Vatican case; the other two source tables are framing/footer/directory controls, not new full-member edit trials.

[Sixteen tests](../../work/test_street_edit_current.py) verify selector/context/anchor/metadata boundaries, current tail movement, catalog corruption, native tampering, omitted opaque ranges, interval/length controls and unconditional export refusal. [The control runner](../../work/street_edit_current_controls.py) adds:

- Three native/raw corruption refusals with recomputed file hashes: stale locator, changed catalog and changed ordinal.
- Six end-to-end raw source-report refusals after native report-hash rebinding: omitted opaque span, vendor-search claim, removed export gates, wrong container length, native catalog mutation and missing native house reference. Each reaches its intended validation check and writes no result.

[The executable export guard](../../work/street_edit_current.py) always refuses, including caller-supplied permission flags. Required unsupported gates remain in its contract; passing storage and the bounded ordering diagnostics cannot erase them.

## Evidence and reproduction

[Compact evidence](../../work/street-edit-v26-evidence.json) records **121 implementation/audit/test hashes**, **57 new output hashes**, **361 unchanged prior output hashes**, source/current storage, frozen declaration, container/metadata inventory and controls. Earlier production member/native/UI results are hash-rechecked; app UI and device tests were not rerun.

From the repository root, retain frozen files and use fresh output paths:

```sh
python3 -m unittest discover -s work -p 'test_*.py'
python3 work/street_edit_current.py mbndvdca-entg1v19_valid.iso outputs/street-edit-v26-replay/probe
work/ntg-street-edit-v22-audit mbndvdca-entg1v19_valid.iso outputs/street-edit-v26/headers.json outputs/street-edit-v26-replay/probe/report.json outputs/street-edit-v26-replay/native.json
work/ntg-street-catalog-v25-audit unused.iso outputs/street-catalog-v25/headers.json outputs/street-edit-v26-replay/probe/catalog-report.json outputs/street-edit-v26-replay/catalog-native.json
python3 work/verify_street_edit_current.py mbndvdca-entg1v19_valid.iso outputs/street-edit-v26-replay/probe/report.json outputs/street-edit-v26-replay/native.json outputs/street-edit-v26-replay/catalog-native.json outputs/street-edit-v26-replay/independent.json
python3 work/street_edit_current_controls.py source mbndvdca-entg1v19_valid.iso outputs/street-edit-v26-replay/probe outputs/street-edit-v26-replay/native.json outputs/street-edit-v26-replay/catalog-native.json outputs/street-edit-v26-replay/refusal
```

The producer/raw verifier recheck the original 525-input freeze, including pre-scoring test/control outputs. Replays reuse the declared headers and both original binaries; changed implementations need a separate follow-up. The native catalog command deliberately does not open `unused.iso` in synthetic mode.

## Next work

Declare a restricted street collation/search contract before new body scoring. Use source validation that actually exercises the admitted character/ordering subset, fixed competing controls and an independent reserved cohort; distinguish raw byte order, folded anchor-key agreement and vendor search behavior. Keep classification and unchanged-anchor context explicit and stop on a counterexample or missing informative coverage. Do not reopen the stopped locality punctuation, address-count or exact-cost sweeps; POIs remain parked. Container/integrity/device gates and production export refusal remain required independently of search results.
