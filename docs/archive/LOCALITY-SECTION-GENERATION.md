# Standalone locality section generation from text

October 3, 2026 — v17. **Outcome: locality sections can now be encoded from text and explicit metadata using a chosen compression/layout policy.** The serializer receives no source compression operations, prefixes, region addresses, count tables or anchor pointers. Independent Python and native Swift readback passes for **21 generated sections / 476 records / 42 anchors / 34 tail rows**: fourteen synthetic cases plus the seven reused v16 source-text cohorts. All **396 Python tests** pass. This is a working section encoder; production member repacking remains unchanged-only.

## Input contract and freeze

[The contract](../../work/locality-section-contract-v17.json) was declared before implementation. Its inputs are:

- Ordered text bytes and one unassigned class byte per record.
- The fixed, framed global `ZF-TOKEN` dictionary, including its identity.
- An explicit unsigned 16-bit reserved header word at section +22.
- One explicit eight-byte key for each selected record ordinal 0, 16, 32 and so on.

[The serializer](../../work/locality_section_encoder.py) accepts `LocalityText` records, not compressed record models. Its strict JSON transport schema contains only `records` with `text_bytes` and `record_class`, `reserved_word`, and `anchor_keys`. Extra fields such as operations, prefix lengths, counts or stream offsets refuse. Text hex must be canonical lowercase. Embedded text terminator byte `02`, invalid class/ranges/keys/dictionary framing, noncanonical class-4 codes, duplicate codes and canonical codes in another class refuse.

The fourteen synthetic cases, twelve tests, serializer/probe, native/raw auditors and synthetic results were checked and fixed in a [97-input freeze](../../work/locality-section-freeze-v17.json) before source-cohort scoring. No implementation or auditor changed after the freeze. The source cohort reuses all seven v16 sections; it is an alternative storage-generation check, not a fresh vendor-hypothesis reservation or a new collation trial.

## Chosen compression and layout

For each record, append the `02` text terminator. Outside every sixteenth record, choose the longest common byte prefix with the previous terminated text, capped at 31 bytes. At every sixteenth record, force a zero prefix. A complete short-name copy emits zero stream bytes. Otherwise, encode the remaining text suffix in nonempty literal-run chunks of at most 255 bytes, followed by one `02` end control.

This uses the established grammar. It deliberately selects no dictionary tokens, so it does not need a source token/literal choice or a dictionary optimizer. The fixed dictionary remains an explicit identity and reader dependency; no new dictionary construction is claimed. Long text, literal control bytes other than `02`, empty text and prefix sharing across different class bytes are supported in the declared subset.

The serializer then:

1. Generates class/prefix words and the compressed stream.
2. Generates every-sixteenth-record anchor count, twelve-byte row size and stream-relative byte pointers from encoded widths; inserts explicit keys.
3. Generates canonical unique class-4 tail rows in record order with the frozen v15 rule.
4. Places anchors at section byte 76 and words immediately after them.
5. Aligns the stream and tail starts to four bytes, adding generated zero padding.
6. Derives all region/count/length fields, the dictionary identity reference and the outer section payload length; inserts the explicit reserved word.

No source header/operation bytes or region layout enter this process. Empty tables produce a 76-byte framed section. Exact-multiple counts use the selected ceiling count without an extra terminal anchor. Those are the chosen generator's policies; source vendor empty/exact-multiple behavior and device acceptance remain unvalidated.

## Synthetic validation

[The fixture set](../../work/locality_section_fixtures.py) contains:

| Cases | What they check |
|---|---|
| Counts 0, 1, 15, 16, 17, 31, 32, 33, 50 | Empty and boundary counts, alignment and anchor cadence; duplicates immediately before anchors |
| Long runs | More than 255 text bytes, 31-byte prefix cap, class 0/255, raw `00 01 03 FF`, empty text |
| Canonical tails | Three complete code rows from text, with no source tail table |
| Edit baseline / expanded | One non-anchor text becomes longer; other text/classes and explicit keys stay equal |
| Reset duplicates | Thirty zero-byte copies, with forced nonempty resets at records 0, 16 and 32 |

Together these are **308 records / 27 anchors / three tail rows / 4,060 framed bytes**. The complete ledger records **3,816 generated / 244 supplied bytes**. “Supplied bytes” here counts only the literal reserved-word/key bytes; text, class/order and dictionary values remain explicit logical inputs even where their storage bytes are generated.

The synthetic edit changes only text at record 1 of 35. Its compressed stream grows by **nine bytes**, both later anchor pointers move by **nine**, and the aligned section grows from **344 to 352 bytes**. Counts, classes, anchor text and explicit keys stay equal. This is storage readback of a synthetic fixture, without a claim of search correctness or admission into a real member.

## Reused source-text result

The source runner opens `mbndvdca-entg1v19_valid.iso` read-only, verifies all nine vendor MD5 payloads, rereads the seven pinned source locations/headers and extracts only text/classes/order, keys and the reserved word. The generated sections are saved as separate `.generated.zf.bin` artifacts. Unchanged `.source.zf.bin` snapshots record provenance. No generated section is spliced into a real member.

| Source-text member | Records | Anchors | Tail rows | Original section bytes | Generated section bytes |
|---|---:|---:|---:|---:|---:|
| VA01 | 6 | 1 | 0 | 184 | 200 |
| MO00 | 35 | 3 | 1 | 516 | 628 |
| DM0P | 6 | 1 | 0 | 188 | 200 |
| DM01 | 21 | 2 | 4 | 400 | 488 |
| FRDL | 23 | 2 | 6 | 408 | 464 |
| AU1R | 27 | 2 | 20 | 488 | 552 |
| PO07 | 50 | 4 | 0 | 440 | 608 |
| **Total** | **168** | **15** | **31** | **2,624** | **3,140** |

All seven generated sections differ from the originals. Every input text/class, key and reserved word reads back identically, while prefixes, stream sizes, region layout and pointers follow the chosen recipe. The generated source-text ledger records **3,006 generated / 134 supplied bytes**. These are totals for new standalone layouts; they do not increase the unchanged repacker's coverage or demonstrate vendor compression optimality.

## Independent verification

[The raw verifier](../../work/verify_locality_sections.py) imports neither the encoder nor the Python name decoder. It uses the frozen independent locality walk, compares decoded records against the strict input schema, and independently computes prefixes and literal-run bytes from text. It checks complete consumption, the entire word/stream bytes, every count/minimal aligned extent, zero padding, canonical tail bytes, anchor ordinals/keys/pointers and a complete nonoverlapping provenance ledger. It independently rereads the source ISO and checks that source-derived inputs/snapshots match the selected source bodies.

[The Swift audit](../../work/LocalitySectionAudit.swift) reads standalone batch files offline, decodes them with native `NameDecoder`, independently computes the prefix/literal-run policy and canonical code fields, and checks all generated regions, counts, padding, anchor resets/pointers and full consumption. It receives no expected text or recipe operations for decoding; the raw verifier then compares native records/keys, extents and generated-byte hashes against its independently computed values. Source manifest admission belongs to the source runner and raw ISO verifier; the offline native audit does not claim to verify the ISO itself.

[Twelve tests](../../work/test_locality_sections.py) cover all fixtures, complete accounting, field/type/range/schema refusal, key/dictionary inputs, unsupported code text, word/header/pointer/padding/tail/native tampering, a storage-valid alternate compression that violates the declared recipe, changed-length text, and continued production mutation refusal. All **396 Python tests** pass.

## Production boundary and evidence

The production writer and its verifier are byte-for-byte unchanged from v16. The standalone serializer is not called by `member_repacker.py`; its unchanged-only digest gate still rejects edits. Vatican/Monaco's earlier exact member outputs remain intact at **4,313 / 48,514 regenerated bytes**, with **7,227 / 33,030 preserved**. Those v16 member/native checks were hash-rechecked, not rerun for an unchanged implementation. No app UI/smoke test, new graph, changed real member/container/ISO, POI work or device test occurred.

[Compact v17 evidence](../../work/locality-section-v17-evidence.json) retains **38 new output hashes**, **133 prior output hashes**, **75 code/audit/test hashes**, input/freeze identities, both cohorts, the synthetic edit, ledger totals and limits. It also rechecks the 96-file pre-v16 source snapshot and earlier archived versions. Previous frozen code, metadata, evidence and reports remain unchanged; no new source snapshot was needed because no shared code was edited.

## API and reproduction

```python
from locality_section_encoder import LocalityText, serialize_locality

# dictionary is the explicit framed 2,528-byte ZF-TOKEN dependency.
# key is an explicit eight-byte input; this call does not derive a search key.
section = serialize_locality(
    [LocalityText(b'EXAMPLE', 13)], dictionary, reserved_word=0,
    anchor_keys=[key],
)
```

The function returns bytes and writes no file. The frozen probe emits only declared standalone study cases into a new directory:

```sh
python3 work/locality_section_probe.py outputs/locality-section-v17-replay/synthetic --stage synthetic
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/LocalitySectionAudit.swift -o work/ntg-locality-section-v17-audit
work/ntg-locality-section-v17-audit outputs/locality-section-v17-replay/synthetic/batch.json outputs/locality-section-v17-replay/synthetic/native.json
python3 work/verify_locality_sections.py outputs/locality-section-v17-replay/synthetic/batch.json outputs/locality-section-v17-replay/synthetic/native.json outputs/locality-section-v17-replay/synthetic/independent.json
python3 work/locality_section_probe.py outputs/locality-section-v17-replay/source --stage source --iso mbndvdca-entg1v19_valid.iso
work/ntg-locality-section-v17-audit outputs/locality-section-v17-replay/source/batch.json outputs/locality-section-v17-replay/source/native.json
python3 work/verify_locality_sections.py outputs/locality-section-v17-replay/source/batch.json outputs/locality-section-v17-replay/source/native.json outputs/locality-section-v17-replay/source/independent.json --iso mbndvdca-entg1v19_valid.iso
python3 -m unittest discover -s work -p 'test_*.py'
```

The default dictionary file is the pinned v16 dependency. Original frozen inputs must remain available and exact. Every output command refuses an existing destination.

## Next bounded work

Build a **standalone street `ZE-NAMEN` section serializer** from ordered text and explicit dictionary/key/optional metadata/association inputs. Generate prefixes and compression rather than copying source operations; generate counts, aligned region layout, anchor pointers and association-region framing. Keep anchor record ordinals, keys, area/bit-5/tag/trailer choices, dictionary bytes, unresolved header/group words and validated road targets explicit. Source anchor selection and search semantics are separate dependencies.

Use synthetic empty/duplicate/boundary/optional-metadata/changed-length cases and reused Vatican/Monaco street fixtures. Freeze the input contract, implementation and auditors before source-text scoring; independently check raw/native text, optional fields, generated extents/pointers and every association against supplied forward descriptors. Do not enable production member edits or infer global relocation/integrity independence from a standalone result. Key punctuation, address count/edit, exact-cost sweeps and POIs remain parked.
