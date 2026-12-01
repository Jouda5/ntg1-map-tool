# Generated street dictionary — October 4, 2026

## Subsequent member dependency refresh (v31)

The [v31 whole-member audit](STREET-EDIT-DICTIONARY.md) completes the v30 dictionary/edit refresh with independently isolated dictionary replacement and known member dependencies. 575 tests and native/raw controls pass; unknown consumers and export gates remain unresolved. The historical results and then-next sections below remain unchanged; use the [live plan](IMPLEMENTATION-PLAN.md) for the non-POI MMI dependency task.

## Result

**V30 removes caller-supplied dictionary bytes from the standalone street serializer.** The current compressor emits literal runs and terminators with prefix reuse, so its generated name streams use no dictionary tokens. The serializer chooses an all-zero **2,500-byte / 250-slot** dictionary, validated by independent opcode-aware Python and native Swift audits and the complete storage recipe.

**22 generated sections / 33,523 names / 38 anchors / 583 catalog rows / 296 road links** pass: twenty synthetic sections and the complete reused Vatican baseline/fixed text edit. **556 Python tests pass**, including twenty new tests, plus native self-tests with eight refusals and fourteen schema/dictionary/opcode/report controls. Existing whole-table Monaco/FR5D refusals remain unchanged; no names or anchors are dropped.

This is alternative section storage. The proof concerns dictionary tokens in the **name text stream**; it does not establish that opaque metadata, other member consumers or device routines are independent of dictionary contents. Class meanings, text order, anchor inventory and graph context also remain supplied. **Member export stays refused.** Production writer/verifier, apps, source ISO and earlier frozen files are unchanged; production whole-member coverage remains **4,313 Vatican / 48,514 Monaco bytes**. No candidate member/ISO was saved.

## Declaration and public input

[The fixed contract](../../work/street-dictionary-contract-v30.json) predates current source scoring. The [937-input freeze](../../work/street-dictionary-freeze-v30.json) binds code/native/auditors/tests, declaration/headers, twenty synthetic outputs, native/raw agreement, tests/self-tests/refusals and previous evidence before reopening reused source tables. The same implementation then passes source checks without tuning.

All three source cohorts were already used in v28/v29. There is **no new vendor dictionary/compression or character-rule reservation claim**. The changed dictionary is a choice in an alternative literal-only encoding, not a decoded rule for constructing the vendor's source dictionaries.

[The public serializer](../../work/street_dictionary.py) now accepts exactly:

- `records`: ordered text bytes and explicit class/B5/tag/trailer/width metadata.
- `anchor_ordinals`: explicit selected record positions.
- `reserved_word`, `groups`, `vectors`: explicit remaining storage/graph context.

Dictionary bytes/slots/hash, stream-record word/count, caller keys, source headers/layout and catalog ordinals/rows are rejected. The serializer privately supplies 2,500 zero bytes to frozen v29, which derives the count and uses frozen v28/v25/v23 key/catalog/physical generation. Key character admission and its v27 informative-source limits remain unchanged.

The source adapter fully decodes original dictionaries/streams before removing the dictionary input. **Original source streams may use dictionary tokens**; they are not required to be literal-only. Only generated streams must satisfy the new proof. A focused test rebuilds a valid source token reference into token-free generated storage without changing decoded text.

## Opcode proof

[The raw walker](../../work/verify_street_dictionary.py) and [native walker](../../work/StreetDictionaryAudit.swift) independently follow each word's prefix length, including reuse of the previous terminator. For text operations they read literal escapes, literal-run lengths/bodies and terminators; an actual opcode `6..255` refuses as a dictionary-token reference. Unsupported opcodes, embedded terminators, bounds errors or trailing stream bytes refuse.

After each text record, both walkers skip exactly the optional two-byte tag and bounded base-128 trailer, then continue at the next record. They require complete stream consumption and report each record's begin/end, prefix length, opcode count, literal bytes and metadata widths.

Token-range bytes **inside literal-run bodies, escaped literals, tags or trailers are data**. The extra `opcode-byte-data` fixture includes `06 FF 03 01 00` in text, tags `65535`/`6`, and wide/high-bit trailers. It passes with zero token references. Native/raw negative tests put the same token-range values at actual opcode positions and correctly refuse. Prefix-only duplicate/empty records may consume no new stream bytes and remain fully accounted for.

The dictionary region is independently checked for 250 slots, 2,500 bytes, bounds and entirely zero contents. The full existing recipe audit then separately verifies compression, text/metadata, keys, pointers, counts, catalog, trailing fields/padding and exact association targets. Token absence alone is insufficient for admission.

Across all cases, the walks account for **2,834 literal bytes / 424 metadata bytes**, with **zero dictionary-token references**. Generated physical bytes outside the dictionary are unchanged from the v29 recipe; the raw verifier directly compares the 21 existing frozen generated fixtures. The additional synthetic fixture also passes a constructed v29 comparison and complete independent recipe checks.

## Source and ledger results

| Reused source | Original names / anchors | Result |
|---|---:|---|
| Vatican `VA01` | 48 / 3 | Complete generated baseline and fixed record-1 ` EXTENSION` edit pass |
| Monaco `MO00` | 286 / 18 | Whole-table refusal: anchor32, text byte17 is hyphen (`45`) |
| French `FR5D` | 312 / 20 | Whole-table refusal: anchor32, text byte21 is hyphen (`45`) |

Producer/native/raw source readers reopen the ISO and check all nine vendor manifest payloads. Raw checks independently recover complete source logical inputs and vector context, derive public inputs, verify the fixed baseline/edit inventory and confirm whole-table refusal reasons. Native checks independently decode source names, resolve source keys/reset targets, compare catalog/metadata/association identity and vector targets, then audit generated zero-dictionary storage.

| Generated Vatican section | Size | Tail locator / extent | Generated bytes | Supplied bytes |
|---|---:|---:|---:|---:|
| Baseline | 3,948 | 3,916 / 32 | 3,940 | 8 |
| Fixed record-1 edit | 3,960 | 3,928 / 32 | 3,952 | 8 |

Compared with v29, **only the dictionary region changes**; text compression, metadata, catalog, keys, associations, tail and aligned section sizes remain the same. Relative to original source storage, baseline literal recompression still adds 584 bytes and the edit adds twelve aligned bytes.

After independent opcode/full-storage proof, the complete contiguous byte ledger promotes exactly **2,500 bytes per section**, totaling **55,000 dictionary bytes**. All cases cover **130,644 generated / 68 directly supplied bytes**. Vatican's remaining eight supplied bytes are its reserved word and three association-group unknown words.

This accounting describes constructed storage. Explicit logical metadata/classes/order/graph dependencies and every other member/container layer remain outside that raw-byte total. It must not be interpreted as almost-complete map encoding, semantic dictionary independence or device compatibility. The earlier v26 whole-member/house/MMI dependency audit is not repeated or extended by this section trial.

## Verification and refusals

[The producer](../../work/street_dictionary_probe.py) uses the frozen ordinary name parser to identify operations/metadata and compare the current recipe with v29 outside the dictionary. [The raw verifier](../../work/verify_street_dictionary.py) imports no v30 serializer/producer, implements its own opcode walk, validates the entire section via independent v29/v28 audits and promotes the ledger only after dictionary proof. It compares producer/native traces, exact previous section bytes outside the dictionary and full original source inputs.

[Native Swift](../../work/StreetDictionaryAudit.swift) is a new file extending the frozen v28 native full-storage auditor with privately generated dictionary/count inputs and an independent opcode walker. It calls neither a serializer nor Python readers. Native reports contain the complete recipe readback plus dictionary/operation proof, all checked against raw Python.

[Twenty tests](../../work/test_street_dictionary.py) cover generated dictionary shape, forbidden inputs, actual token references versus token-like literal/metadata data, prefix terminator reuse, truncated operations/tags/trailers, trailing/unknown/embedded controls, nonzero dictionaries, exact ledger promotion, v29 byte identity outside the region, source inverse and original source token use, unchanged key-domain refusals, forged native proof, empty/binary non-anchor text and unconditional export refusal.

[Fourteen controls](../../work/street_dictionary_controls.py) rebind candidate/report hashes and refuse supplied dictionary/slots/count/keys; nonzero dictionary; token opcode; overlong run; wrong slot count; forged token/literal counts, record coverage, dictionary digest or zero flag; and forged native opcode proof. Thirteen reach native CLI plus independent raw checks; the forged native report reaches the raw comparison. No failed control creates a native audit output. Export flags cannot override refusal.

## Evidence and reproduction

[Compact evidence](../../work/street-dictionary-v30-evidence.json) binds **147 implementation/audit/test hashes**, **75 new output hashes**, **633 unchanged prior output hashes** and **28 prior evidence files**. App UI and device tests were not repeated. Preserve frozen reports and use fresh paths from the repository root:

```sh
python3 -m unittest discover -s work -p 'test_*.py'
work/ntg-street-dictionary-v30-audit --selftest
python3 work/street_dictionary_probe.py mbndvdca-entg1v19_valid.iso outputs/street-dictionary-v30/headers.json synthetic outputs/street-dictionary-v30-replay/synthetic
work/ntg-street-dictionary-v30-audit mbndvdca-entg1v19_valid.iso outputs/street-dictionary-v30/headers.json outputs/street-dictionary-v30-replay/synthetic/report.json outputs/street-dictionary-v30-replay/synthetic/native.json
python3 work/verify_street_dictionary.py mbndvdca-entg1v19_valid.iso outputs/street-dictionary-v30/headers.json outputs/street-dictionary-v30-replay/synthetic/report.json outputs/street-dictionary-v30-replay/synthetic/native.json outputs/street-dictionary-v30-replay/synthetic/independent.json
python3 work/street_dictionary_controls.py mbndvdca-entg1v19_valid.iso outputs/street-dictionary-v30/headers.json outputs/street-dictionary-v30-replay/synthetic/report.json outputs/street-dictionary-v30-replay/synthetic/native.json outputs/street-dictionary-v30-replay/refusal
```

For source replay, use stage `source` and a fresh destination, then repeat native/raw checks. The original freeze is enforced before source scoring; replay outputs do not replace it. Native compilation uses Swift 5 mode, `-O`, module cache `work/swift-cache-parity`, the six reader files `Core.swift`, `Geometry.swift`, `Attributes.swift`, `Costs.swift`, `Names.swift`, `Directory.swift`, and `work/StreetDictionaryAudit.swift`. Future changes require a separately declared version/binary.

## Next work

Refresh the bounded **in-memory whole-member street-edit contract** using v30 and the reused Vatican record-1 edit. Treat dictionary replacement as its own dependency: check known consumers, original/baseline/edited street storage, graph/house/MMI references, section movements, preserved opaque spans and FLDB allocation context with independent raw/native controls. Unknown dictionary/metadata consumers must stay explicit blockers; field/readback agreement does not prove their independence. Retain search/classification/container/device gates and refuse candidate member/ISO export. POIs and stopped branches remain parked. Follow the [live plan](IMPLEMENTATION-PLAN.md).
