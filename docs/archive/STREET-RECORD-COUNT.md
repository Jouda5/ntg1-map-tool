# Generated street record count — October 4, 2026

## Result

**V29 derives the street header word at framed +60 from the total decoded name-record count.** The fixed rule matches **four selected version-2 tables containing 844 records**, including **510 records in two tables reserved by headers before body scoring**. Independent Python and native Swift agree on complete text, record starts, prefix lengths, stream consumption, counts and competing models.

[The standalone serializer](../../work/street_record_count.py) removes `stream_record_word` from public inputs and privately supplies big-endian u32 `len(records)` to the frozen [v28 generator](STREET-KEY-GENERATION.md). All nineteen previous synthetic sections and the complete Vatican baseline/fixed edit remain byte-identical. Their full storage recipes pass the independent v28 audits plus the new count audit. **536 Python tests pass**, including twenty new tests; native self-tests and twelve refusal controls pass.

Exactly **four bytes per generated section** move from supplied to generated in the independent ledger. Vatican baseline is now **1,440 generated / 2,508 supplied bytes**; its fixed edit is **1,452 / 2,508**. Whole-member production coverage remains **4,313 Vatican / 48,514 Monaco bytes**. No production writer/verifier, app, source ISO or earlier frozen files changed. No candidate member/ISO was saved; export remains refused.

## Candidate, reservation and freeze

[The declaration](../../work/street-record-count-selection-v29.json) was written before new body interpretation. The reused header observation is equality of +36 and +60. The candidate predicts +60 from every decoded record, including duplicates, empty text and full-prefix reuse. **Stored +60 is never used to bound decoding.** Readers use the validated name-word table/+36 count and require exact consumption of text and optional metadata.

Competing rules count records minus/plus one, nonempty texts, distinct texts, distinct stream starts or prefix resets, and store the count with little-endian byte order. Name-word count is numerically equivalent under the admitted two-byte-per-record framing; these observations cannot distinguish semantic descriptions of that equivalent unit.

[The selector](../../work/street_record_count_select.py) uses the pinned v24 inventory of **219 qualifying street headers**. Exclude the six earlier street body cohorts, require at least two names, sort `(name_count, street_size, member)` and reserve the first and last distinct members. The **213-member pool** selects Croatia `HR0N` with fifteen names and Finland `FI2R` with 495. Selection does not inspect +60 agreement, characters, duplicates or prefix reuse. This is an experiment-local count reservation; earlier general reader/member use is not claimed absent.

Vatican/Monaco discovery, nineteen generated synthetic sections, the two reused generated Vatican sections, all tests/native self-tests and twelve controls pass first. The [855-input freeze](../../work/street-record-count-freeze-v29.json) then binds implementations/auditors/tests/native binaries, selection/headers, discovery/generation/control outputs and prior evidence. Both reserved bodies are opened afterward; the same rule passes without changes or reselection.

Producer/native/raw source readers each reopen the ISO and verify all nine vendor manifest payloads. The discovery raw verifier independently repeats the header inventory and reservation ranking. A genuine source mismatch would be retained with `candidate_passed=False`; no loop bound, fitting correction or alternate reserve hides it. The source adapter rejects mismatching +60.

## Source results and controls

| Cohort / table | Stored +60 / records | Distinct texts | Distinct stream starts | Prefix resets |
|---|---:|---:|---:|---:|
| Reused Vatican `VA01` | 48 / 48 | 41 | 47 | 13 |
| Reused Monaco `MO00` | 286 / 286 | 264 | 283 | 36 |
| Reserved Croatia `HR0N` | 15 / 15 | 14 | 15 | 7 |
| Reserved Finland `FI2R` | 495 / 495 | 394 | 481 | 46 |
| **Total** | **844 / 844** | | | |

Both reserved tables distinguish record count from distinct text, prefix resets, ±1 and wrong byte order. Finland also distinguishes stream-start count; Croatia does not. Discovery distinguishes stream-start count in both tables. **Every source text is nonempty**, so the nonempty-text alternative remains equivalent in all four source tables. Empty text/table behavior is exercised synthetically and is not a new source validation claim.

The reserved count study reads complete street tables regardless of anchor character domain; it changes no key rule. The separate generation replay preserves v28's whole-table key refusals for Monaco/FR5D, without dropping any anchors or projecting tables. Croatia/Finland are count-study fixtures, not newly admitted complete key-generation tables.

## Reduced public input and generated storage

The exact public fields are now `records`, `anchor_ordinals`, `dictionary_bytes`, `reserved_word`, `groups`, `vectors`. Explicit record text/class/optional metadata, record order, anchor inventory and graph context remain supplied. Caller-supplied stream counts/words, source headers/layout, anchor keys and trailing rows refuse. The source adapter checks +60 equality before applying the existing strict v28 key/catalog admission.

The serializer computes the count solely from the record array. Synthetic append/remove tests update +36, word-table size, +60 and downstream storage automatically. An empty table emits zero. Duplicate and full-prefix-reused names still each count as records even when they contribute no new text bytes. The u32 helper refuses booleans, floats, negatives and overflow.

| Generated Vatican section | Size | Tail locator / extent | Generated bytes | Supplied bytes |
|---|---:|---:|---:|---:|
| Baseline | 3,948 | 3,916 / 32 | 1,440 | 2,508 |
| Fixed record-1 edit | 3,960 | 3,928 / 32 | 1,452 | 2,508 |

Across **21 generated sections / 33,521 names**, the ledger covers **75,486 generated / 52,566 supplied bytes**, gaining 84 generated bytes from v28. Counts/layout/keys/catalog/text/metadata/associations remain byte-identical to the same v28 fixtures. Supplied byte spans still include the dictionary, reserved word and association-group unknown words. Semantic class/order/graph input dependence is separate from this byte accounting.

The [v26](STREET-EDIT-CURRENT.md) whole-member dependency/house/MMI audit remains its own frozen result. V29 checks whole sections and source count fields; it does not extend member edit/export or device admission.

## Independent verification

[The producer](../../work/street_record_count_probe.py) uses the frozen ordinary name parser and generates source count/control reports. Generated fixtures have public inputs with the stream word removed, plus a separate private storage report containing the computed word for the unchanged v28 audits. The public/private conversion must match exactly.

[The raw verifier](../../work/verify_street_record_count.py) imports no v29 candidate/producer. It independently computes every count/control from the frozen raw record walk, verifies complete source inputs and native predictions, and validates reduced public inputs. Generated keys/layout/metadata/catalog/links are checked through the frozen independent v28 audit. The supplied four-byte +60 ledger slot is promoted only after proving exact count agreement. The full frozen source verifier also rechecks generated Vatican provenance and unchanged key-domain refusals.

[Native Swift](../../work/StreetRecordCountAudit.swift) independently decodes entire streams, computes all count models and checks source bytes/headers or exact public/private generation lowering. The unchanged v28 native binary separately checks complete generated storage. Native count and storage reports are hash-bound; neither auditor calls a serializer or Python reader.

[Twenty tests](../../work/test_street_record_count.py) cover u32 admission, forbidden count/schema fields, empty/duplicate/full-prefix names, append/remove count changes, byte identity, exact ledger promotion, source inverse/wrong-count refusal, key-domain refusal, forged native predictions, selection independence, equivalent controls and unconditional export refusal. An initial test reused the same mutable record dictionary four times; it was corrected to four separate fixture records before discovery/freeze.

[Twelve controls](../../work/street_record_count_controls.py) rebind file/report hashes and refuse supplied stream/count/header fields, generated zero/−1/+1/little-endian counts, forged prediction/admission/offset/coverage, and a forged native count prediction. Eleven exercise native CLI and independent raw checks; the native-report tamper exercises the raw comparison. No failed control writes a native audit result. Caller export flags cannot override refusal.

## Evidence and reproduction

[Compact evidence](../../work/street-record-count-v29-evidence.json) binds **141 implementation/audit/test hashes**, **95 new output hashes**, **538 unchanged prior output hashes** and **27 prior evidence files**. Native app UI and hardware tests were not repeated. Preserve frozen reports and use fresh output paths.

From the repository root:

```sh
python3 -m unittest discover -s work -p 'test_*.py'
work/ntg-street-record-count-v29-audit --selftest
python3 work/street_record_count_probe.py mbndvdca-entg1v19_valid.iso outputs/street-record-count-v29/headers.json discovery outputs/street-record-count-v29-replay/discovery
work/ntg-street-record-count-v29-audit mbndvdca-entg1v19_valid.iso outputs/street-record-count-v29/headers.json outputs/street-record-count-v29-replay/discovery/report.json outputs/street-record-count-v29-replay/discovery/native.json
python3 work/verify_street_record_count.py mbndvdca-entg1v19_valid.iso outputs/street-record-count-v29/headers.json outputs/street-record-count-v29-replay/discovery/report.json outputs/street-record-count-v29-replay/discovery/native.json outputs/street-record-count-v29-replay/discovery/independent.json
```

Use stage `reserved` and a fresh destination for reserved replay; the original freeze is enforced before body access. For `generation-synthetic` or `generation-source`, create the producer output, run the new count native audit, run frozen `ntg-street-key-section-v28-audit` against its `storage-report.json` using v28 headers, then pass that native storage report through `--storage-native` to the new raw verifier. The verifier also creates `storage-independent.json` beside the requested output. Original output directories must not be reused.

The new native binary uses Swift 5 mode, `-O`, module cache `work/swift-cache-parity`, the six reader files `Core.swift`, `Geometry.swift`, `Attributes.swift`, `Costs.swift`, `Names.swift`, `Directory.swift`, and `work/StreetRecordCountAudit.swift`. Changed implementations need a separate declared version and binary.

## Next work

Separately declare dictionary generation for the existing **literal-only street compression recipe**. Derive an all-zero 2,500-byte dictionary only while independent opcode-aware raw/native audits prove that the generated stream contains no dictionary-token references; token-range bytes inside literal runs are data and must not be mistaken for opcodes. Remove the supplied dictionary input only after complete synthetic/source-text recipe, metadata/key/catalog/association and refusal checks pass. This is alternative section storage, not vendor canonical compression or device acceptance. Full search/classification/opaque metadata, FLDB/ISO and device gates stay open; POIs and stopped branches remain parked. Follow the [live plan](IMPLEMENTATION-PLAN.md).
