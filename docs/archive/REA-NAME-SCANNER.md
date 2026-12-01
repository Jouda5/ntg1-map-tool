# Actual ZE record text and default search scanner

October 21, 2026. The firmware's **public name reader now produces text from serialized ZE bytes**, through its real sixteen-record cache-block producer, prefix/dictionary decoder and string-copy code. It reproduces every retained physical name in the twelve exposed v38 members: **2,590 names / 5,180 paired executions**, with zero failures. The complete ZE scanner also executes its real iterator, reader, default collation comparator and class/parent predicate. Source scoring of that composed scanner has its own separately frozen declaration.

This is consumer behavior under declared initialized runtime boundaries. It does not generate renamed search trees, select FBB roots/groups, emulate every locale/engine setting or admit a changed member/image. The [REA plan](REA-RESEARCH-PLAN.md) retains those remaining gates.

## Serialized text production

| Entry | Actual operation |
|---|---|
| **2,131,410…2,131,598** | Existing ZE header/context slice reads actual pointers/counts, version and catalog from the framed section |
| **2,481,720 → 2,481,944** | Public reader requests a 224-byte output and obtains the selected cached record |
| **2,483,164 → 2,482,776 → 2,480,128** | Real cache acquisition/extraction and serialized sixteen-record block production |
| **2,479,350** | Actual dictionary/literal/run expansion with shared-prefix copying |
| **2,486,456** | Original catalog-row fields used while producing the cached records |
| **652,316 / 652,476** | Original strlen and bounded string copy, including padding and final NUL |

The [reader implementation](../../work/rea_name_record_reader.py) uses the original header slice to associate context+20 with the source anchor table, +28 with the two-byte word table, +36 with the 250 ten-byte dictionary entries, +44 with the compressed stream, +48 with the header's count at framed+60, and +80 with the catalog. Context materialization later copies those source-derived fields. Source sections and all source buffers remain unchanged.

The block producer uses a twelve-byte anchor row for each group of sixteen physical name IDs, reads its stream offset at row+8, and reconstructs the block in order. The first record starts without prefix reuse; subsequent records use the word's low5 prefix count. Tokens 6…255 select dictionary entries; escape1, terminator2 and run3 execute their real source paths. Tag and variable trailer skipping retain the source namespace rules. Text production is separate from the later bit-0x20 class/parent normalization; the synthetic flag control does not replace the decoded text.

The admitted public result is a C string in 224 bytes: at most 223 text bytes and a final NUL, with native string-copy padding. Embedded NUL ends the copied string; overlong text is truncated. A referenced empty dictionary entry and reserved controls refuse through the actual diagnostic path. Merely having unused empty dictionary slots is permitted. These are bounded consumer observations, not a complete malformed-input acceptance policy.

Only the stable owner, fresh cache-buffer allocation, lock/epoch effects, context materialization and runtime option **2,149,112** fixed to zero are modeled. **No expected name, token expansion, text byte or comparison result is hooked.** Original instructions populate cache contents. The initial cache-miss prototype exited before production; a short-output proposal also copied the availability fixture. Both were rejected, as retained in the [boundary observation](../../outputs/rea-name-scanner-2026-10-21/cache-boundary-observation.json). The implemented chain executes the actual cache/block producer instead.

The [source declaration](../../outputs/rea-name-scanner-2026-10-21/reader-source-declaration.json) scores every physical ID, without selecting by outcome. Exact extracted ZE section hashes are checked against the prior replay and frozen v38 evidence. Independent previously decoded text supplies only the final comparison, after first-NUL handling, truncation and padding; it never enters original execution. The [complete source report](../../outputs/rea-name-scanner-2026-10-21/reader-source-report.json) retains all names, outputs, source locations and calls. All 902 source-executed instruction offsets have byte-checked REA evidence.

Twelve [reader tests](../../work/rea_name_record_reader_tests.py) pass, covering changed literals/tokens, prefix reuse, random request order across three anchor blocks, tags/trailers, high bytes, truncation, empty text, invalid IDs, reserved controls and actual header-derived pointers. They execute 73 entries without diagnostics, including the expected end-of-list failure; diagnostics are separate refusal controls. The initial test assumptions about empty referenced tokens and the end-of-list ID were corrected before the source trial and retained in the failure log.

## Default comparator and ordered scanner

The [comparator](../../work/rea_name_collation.py) executes **2,434,904 → 2,434,984 → 2,436,784**, the actual default engine initialization and virtual dispatch at **3,845,576**, and core **3,835,040**. The selected collation bytes come from the firmware's twenty-byte rows at **3,837,216**; the initialized default engine uses row+8. Case conversion, ignored bytes and two-byte expansions execute original instructions. The independent model expresses this as a sequence of primary weights, followed by a raw prefix tie comparison.

| Return | Bounded default behavior |
|---:|---|
| −2 / +2 | Query's normalized sequence orders before/after the candidate, including exhausted-candidate cases |
| −1 / +1 | The query's normalized sequence is a candidate prefix, but their raw byte prefixes differ |
| 0 | Raw query bytes match the candidate prefix; an empty query also matches |

For example `A` matches `ABC`, while `a` versus `A` remains +1 and `A` versus `a` remains −1. `Ä` expands to `AE` for primary ordering but retains its distinct raw-byte tie. Case-insensitive primary comparison alone is not a complete search result. The upstream caller's query preparation remains a separate dependency.

The [scanner](../../work/rea_name_scanner.py) executes **3,330,784**, called after FBB traversal at **3,333,030**. It bounds the physical ID range through **2,496,858** and its real accessors, applies the established ZE predicate **3,330,288**, obtains actual record text and returns the first admitted raw-prefix match at/after the supplied anchor. Success is 1 with the encoded name ID; no result is 0 with sentinel `0x3ffff`. Root/group and anchor remain inputs. It preserves the source's periodic order checks and stops when normalized ordering has passed the query. A retained unsorted-input control shows this can skip a later matching name; universal unordered membership is not the contract.

The source mode here is the original **cold-initialized default engine**. Runtime locale/engine switching is not established. Inputs are NUL-free byte strings of at most 1,023 bytes, within the signed16 length domain. The source's exact uppercase literals retain `0xdf`, `0xf7` and `0xff`; an initial synthetic model error at `0xff` is preserved in the [correction](../../outputs/rea-name-scanner-2026-10-21/collation-model-correction.json). No source result was used to fit that correction.

Eighteen [collation/scanner tests](../../outputs/rea-name-scanner-2026-10-21/scanner-operation-audit.log) pass: all 65,025 nonzero single-byte pairs in the first image, 2,000 multibyte controls across both images, five result classes, weight-table mutation, cold/warm dispatch, duplicate ordering, class/ancestry and one-hop flags, bounds, fresh/memoized caches, periodic checks and order-sensitive failure. The audit retains 67,047 comparator and 72 scanner entry calls, including deliberate table mutations. All 1,879 instruction offsets from non-refusing executions have retained byte evidence; this is finite validation rather than an exhaustive proof of every byte-string/runtime state.

## FBB-to-scanner source trial

The [frozen declaration](../../outputs/rea-name-scanner-2026-10-21/scanner-source-declaration.json) retains exactly the earlier 7,025 FBB queries: leaf prefixes, suffix controls and proper prefixes on the same twelve exposed ZE/MMI cases. Both images execute actual FBB traversal, then pass its resulting anchor to the actual scanner with the stored root/group. The original source reader supplies text. Exact MMI parent rows feed the established ancestry contract. Runtime cache buffers can be reused only for identical request keys; their contents were produced by the original block producer. Fresh-versus-reused controls agree.

The [complete source report](../../outputs/rea-name-scanner-2026-10-21/scanner-source-report.json) agrees on **7,025/7,025 queries** in both images: **14,050 actual FBB entries and 14,050 actual scanner entries**, zero mismatches or refusals. All **2,815 leaf queries** also return the earlier whole-prefix first name ID, including EE04's discriminating name 420. The 2,815 suffix controls and 1,395 proper-prefix queries remain in the complete outcomes; misses are preserved as successful agreement on a no-result decision. This is reused discovery with fixed roots/groups/default runtime, not fresh geographic validation or a full device search claim.

## Existing fixed rename: actual text-reader acceptance

A separately [declared trial](../../outputs/rea-rename-text-2026-10-21/declaration.json) reuses the exact frozen v31 baseline and edited ZE section bytes. The unchanged edit is Vatican physical record 1, `CENTRO DEL BOSCO, VIALE` → `CENTRO DEL BOSCO, VIALE EXTENSION`. Both variants use the earlier generator's literal-only stream and 250 empty dictionary slots. No new text, class, ordering or source choice was selected for this trial.

The original header/cache/block/decoder/wrapper chain reproduces all **48 names in both variants**, in both images: **192 original entry runs**, zero failures. The [report](../../outputs/rea-rename-text-2026-10-21/report.json) pins the v31 section/report/evidence hashes and retains every output. This proves bounded text-reader acceptance of these existing alternative-compression bytes and the changed text. It does not yet prove search-field independence, member/image acceptance, UI/device behavior or a phase exit.

## Remaining edit dependencies

The [actual post-filter](REA-NAME-POSTFILTER.md) and [enclosing lookup at 3,332,266](REA-NAME-LOOKUP.md) now have synthetic operation audits. The latter executes real type preparation, physical FBB selection, scanner and post-filter, with actual MMI header origins. Whole-source and fixed-rename search trials are separately declared and remain subject to their complete reports. The new lookup study also establishes that runtime option2,149,112 reads mutable state initialized to1 in the software: earlier zero-hook results are explicit configuration0 evidence. The new trial selects0 through the original setter/getter; complete profile1 behavior remains open. Establish affected folding/sort, tag/trailer and other metadata dependencies for the restricted operation. General tree construction, relocation/allocation and R6 container acceptance remain open; text-reader acceptance alone does not admit export. No production writer, source ISO, POI body or unconsumed reserve is changed/opened by these studies. The conditional runtime mapping and initialized-context assumptions remain as in prior REA contracts.

```sh
PYTHONPATH=work python3 -m unittest work/rea_name_record_reader_tests.py work/rea_name_collation_tests.py work/rea_name_scanner_tests.py -v
PYTHONPATH=work python3 work/rea_name_record_reader_source.py /tmp/rea-ze-text-source.json
PYTHONPATH=work python3 work/rea_name_scanner_source.py /tmp/rea-ze-scanner-source.json
```

Use new output paths. The source scripts verify frozen operation bindings before replay and refuse overwriting reports.
