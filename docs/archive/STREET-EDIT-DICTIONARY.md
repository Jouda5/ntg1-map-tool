# Street edit and dictionary dependencies — October 4, 2026

## Subsequent MMI inventory

The [v32/v33 inventory](STREET-MMI-INVENTORY.md) completes the then-next metadata inventory below, retaining an absent-table failure and independently validating its separately declared correction. Unknown search bodies/metadata meanings still block export. The [live plan](IMPLEMENTATION-PLAN.md) now follows non-POI FBB node grammar/name references.

## Result

**V31 refreshes the bounded in-memory member edit with the current v30 street encoder.** The reused Vatican record-1 rename passes independent raw Python and native Swift checks, including derived keys/counts/catalog/layout, the generated dictionary, 143 road links, two house references, 48 MMI parent rows, downstream section movement and FLDB allocation context. Dictionary replacement is checked separately from text recompression and the rename.

**575 Python tests pass**, including nineteen current-contract tests. Two synthetic sections and six structural refusals agree in raw/Swift audits. Eleven source-report tamper controls refuse after report hash rebinding. Complete candidates exist only in memory; only street sections and audit artifacts are saved. The production writer/verifier, apps, read-only source ISO and earlier frozen files are unchanged. Production member coverage remains **4,313 Vatican / 48,514 Monaco bytes**. **Member/ISO export still refuses.**

The next useful dependency task is a bounded **non-POI `ZE-NAMEN-MMI` metadata/name dependency inventory**. Parent IDs alone do not account for that section's other fields or establish that renaming text leaves its metadata valid. The [live plan](IMPLEMENTATION-PLAN.md) gives the declaration, reservation and stopping gates. POIs and stopped branches remain parked.

## Declaration and freeze

[The declaration](../../work/street-edit-selection-v31.json) pins the reused v22 three-member headers, the v22 opaque partition, v30 evidence and v29 source-dictionary controls. The chosen edit remains the first non-anchor printable ASCII name plus ` EXTENSION`, without changing order, other text, class/B5/tag/trailer metadata, anchor inventory, graph or association context. Public input has the five v30 fields; caller dictionary, keys and stream-record count are not inputs.

The [915-input freeze](../../work/street-edit-freeze-v31.json) follows synthetic/native controls and all tests and precedes current source scoring. These source bytes have been studied previously; there is no fresh semantic reserve or untouched-source claim. Implementation and scope were unchanged after scoring.

The declaration retains unused nested v26 descriptions naming the old section auditor and preserved dictionary/stream word. [A documentation-only erratum](../../work/street-edit-declaration-errata-v31.json) identifies them explicitly: the top-level scope/fixed/native fields and frozen code use v30, generate the count/zero dictionary and isolate source-dictionary replacement. The frozen declaration was not rewritten after scoring; the erratum changes no code, hypothesis, source selection or result.

A retained pre-freeze harness failure in `outputs/street-edit-v31/synthetic-attempt1` omitted the native report's required size and dictionary proof fields and caused a native forced-cast failure. Both fields were added before the successful synthetic trial and freeze. This was report construction, not a source-format finding.

Producer, frozen v22 native member audit and raw verifier independently reopen the ISO and each verify all nine vendor manifest payloads. Vatican receives the full original/baseline/edit audit; Monaco and Belgrade repeat source footer/directory controls. They are not new full-member rename trials. The separate frozen v30 native audit processes the generated standalone sections in file-only synthetic mode.

## Separate dictionary dependency

The source dictionary has **2,500 bytes**, including **1,880 nonzero bytes**. Original names are fully decoded with that dictionary before constructing reduced public input. Generated sections replace it with 250 empty ten-byte slots.

For each baseline/edit, producer and independent raw verifier compare the new section with its pinned v29 source-dictionary section: **identical length and every byte outside the 2,500-byte dictionary region identical**. This isolates dictionary replacement from the +584-byte literal recompression and +12-byte aligned rename. Both generated streams have zero dictionary-token opcodes and consume their complete text/metadata stream; native/raw decoded records, metadata, anchor texts/pointers, catalog and road targets agree.

| Case | Literal text bytes consumed | Metadata bytes consumed | Token references |
|---|---:|---:|---:|
| Baseline | 588 | 61 | 0 |
| Edited | 598 | 61 | 0 |

These counts are opcode-walk accounting, not decompressed text totals or the entire stream size. Prefix reuse and framing account for the remainder. Literal/metadata bytes in the token numeric range are data, as established by v30; actual token opcodes refuse.

### Known consumers and limits

| Consumer in current code | Evidence and effect |
|---|---|
| Sequential street text decoding (`NameDecoder.decode_all` / Swift `decodeAll`) | Full source and candidate record/metadata readback agrees between raw and native implementations. Generated streams need no dictionary tokens. |
| Anchor text resolution / street table inspection | Independent complete section audit validates anchor text/reset positions and generated key/pointer storage. Current readers resolve street anchors from decoded records or the same compressed grammar. |
| Token rows in Python/Swift Names inspection | Both readers explicitly display dictionary slots. Those diagnostic rows become empty by design; their displayed contents are **not** preserved. This is source-code inspection, not an app UI rerun. |
| Road/house label lookup by name ID | Full member native/raw checks retain actual descriptor/name associations and own-street house references; IDs remain fixed. |
| Locality/global token tables and existing POI sections | Separate section data remains byte-identical. No new POI grammar or consumer-independence claim is made. |
| Unassigned member metadata and device code | Unknown dictionary/text dependencies remain unresolved. Known reader agreement cannot establish their independence. |

The report explicitly keeps `unknown_consumers_proven_independent=false` and `export_allowed=false`. A hash-rebound false independence claim is rejected. This audit does not recover the vendor dictionary construction policy or prove that a device accepts alternative compression.

## Member and storage results

The name is `CENTRO DEL BOSCO, VIALE` → `CENTRO DEL BOSCO, VIALE EXTENSION`, ordinal **1**, in `ED722_VA01_1.xac`.

| Case | Member size | Street size | Stream size | Tail locator / extent | Generated / supplied section bytes |
|---|---:|---:|---:|---:|---:|
| Original | 11,540 | 3,364 | 186 | 3,332 / 32 | Source storage |
| v30 baseline | 12,124 | 3,948 | 772 | 3,916 / 32 | 3,940 / 8 |
| v30 edit | 12,136 | 3,960 | 782 | 3,928 / 32 | 3,952 / 8 |

Sizes and movements equal the v26/v29 results. The complete ledger now generates dictionary/count/key storage; the eight raw supplied bytes are the reserved word and association-group unknown words. Logical class codes/order/metadata and graph context remain explicit inputs. This ledger is not a measure of functional encoder completion.

The four downstream sections remain byte-identical while moving: MMI `6,848 → 7,432 → 7,444`, house `7,308 → 7,892 → 7,904`, POIs `7,512 → 8,096 → 8,108`, raster `11,484 → 12,068 → 12,080`. Vector sections precede names and do not move. All known XAC graph counts/partition fields, house references and MMI parent IDs remain fixed. Raw neighbor/anchor text bounds remain satisfied, without a vendor search claim.

The complete frozen nonstreet opaque partition remains **194 spans / 5,682 bytes**, with zero naturally aligned moved-address coincidences. Every span/hash and all relocation rows are independently checked. This limited scan does not exclude packed, unaligned, encoded or text-dependent fields. The MMI payload alone is 440 preserved bytes; checking its 48 masked parent IDs and table pointer does not explain the remaining metadata.

Source FLDB allocation slack is **748 bytes**; baseline leaves **164**, edit **152**. Both fit the numerical interval, but stored directory length remains the original length and its final word/update rule is unknown. No allocation, directory, parent archive, ISO extent or manifest was updated. Numerical fit does not admit a mutation.

## Verification and remaining gates

[The producer](../../work/street_edit_dictionary.py) uses frozen v30 storage and existing in-memory relocation helpers. [The independent raw verifier](../../work/verify_street_edit_dictionary.py) imports no current producer or serializer; it independently constructs public source input and dictionary-control observations, audits complete storage, reconstructs member framing/known dependencies and compares native reports. Frozen [v22 Swift](../../work/StreetEditAudit.swift) supplies whole-member readback; frozen [v30 Swift](../../work/StreetDictionaryAudit.swift) supplies opcode and complete section checks.

[The controls](../../work/street_edit_dictionary_controls.py) reject six section corruptions in raw/native checks: stale tail locator, changed catalog, changed ordinal, nonzero dictionary, token opcode and changed derived key. Eleven hash-rebound report/native controls reject missing opaque spans, false search/export/independence claims, altered container length, catalog/dictionary proofs, house/MMI/graph native facts and source dictionary identity. [Tests](../../work/test_street_edit_dictionary.py) also cover exact edit/context restrictions, supplied-field refusal, isolated dictionary bytes, malformed allocation and unconditional export refusal.

Remaining export gates are explicit: text/class meaning, complete vendor search, unknown dictionary/text/opaque metadata consumers, hidden references, FLDB/archive updates, ISO integrity and device compatibility. No UI or hardware test was repeated. [Evidence](../../work/street-edit-v31-evidence.json) records hashes, results and prior-file preservation.

The evidence binds **153 implementation/audit/test files, 98 new output files, 708 unchanged prior outputs and 29 prior evidence files**. Final verification checks 1,052 distinct current/preserved file hash bindings; historical evidence files are preserved as snapshots rather than reinterpreted as current implementation hashes. All frozen v31 inputs still match after scoring.

## Reproduction

Run from the repository root and use fresh destinations:

```sh
python3 -m unittest discover -s work -p 'test_*.py'
python3 work/street_edit_dictionary_controls.py synthetic outputs/street-edit-v31-replay/synthetic
python3 work/street_edit_dictionary.py mbndvdca-entg1v19_valid.iso outputs/street-edit-v31-replay/probe
work/ntg-street-edit-v22-audit mbndvdca-entg1v19_valid.iso outputs/street-edit-v31/headers.json outputs/street-edit-v31-replay/probe/report.json outputs/street-edit-v31-replay/probe/native.json
work/ntg-street-dictionary-v30-audit unused.iso outputs/street-dictionary-v30/headers.json outputs/street-edit-v31-replay/probe/dictionary-report.json outputs/street-edit-v31-replay/probe/dictionary-native.json
python3 work/verify_street_edit_dictionary.py mbndvdca-entg1v19_valid.iso outputs/street-edit-v31-replay/probe/report.json outputs/street-edit-v31-replay/probe/native.json outputs/street-edit-v31-replay/probe/dictionary-native.json outputs/street-edit-v31-replay/probe/independent.json
python3 work/street_edit_dictionary_controls.py source mbndvdca-entg1v19_valid.iso outputs/street-edit-v31-replay/probe outputs/street-edit-v31-replay/probe/native.json outputs/street-edit-v31-replay/probe/dictionary-native.json outputs/street-edit-v31-replay/refusals
```

The original freeze/header paths remain fixed; replay outputs do not overwrite evidence. Native binaries use their original frozen sources/build recipes. Any subsequent implementation change requires a new declared version.
