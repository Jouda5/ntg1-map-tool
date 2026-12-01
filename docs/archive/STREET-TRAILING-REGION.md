# Street trailing-region generation — October 3, 2026

## Result

**V23 corrects the stale locator identified in [v22](STREET-EDIT-DEPENDENCIES.md).** Standalone version-2 street sections now generate framed **+88 count, +92 byte locator and +96 aligned extent** from explicit ordered two-byte row values. Row bytes and zero padding are emitted without accepting source footer addresses, lengths, counts or padding.

**439 Python tests pass**, including thirteen new regression/refusal tests. Independent raw Python and native Swift agree on **20 sections / 33,487 names / 63 anchors / 3,882 road links**: seventeen synthetic cases and three reused source sections. Nine native structural corruption controls refuse. Each source reader independently verifies all nine vendor manifest payloads.

The production member writer/verifier, native and web apps, source ISO and previous evidence remain unchanged. Only standalone section files and audit evidence were saved. **Member export remains refused**: the row meanings, selection/order dependencies, other opaque metadata, search and container/integrity/device behavior are unresolved. The next task is the bounded row grammar/dependency study in the [live plan](IMPLEMENTATION-PLAN.md).

## Subsequent dependency result (v24)

[STREET-ROW-DEPENDENCIES.md](STREET-ROW-DEPENDENCIES.md) records the completed bounded study: ten direct metadata/dictionary models fail on four tables; 452 tests and independent raw/native checks pass. Its dense name-word high-byte/row-count observation leads to the separate ordinal/catalog audit in the [live plan](IMPLEMENTATION-PLAN.md). V23 physical code/evidence and its then-current next task below remain historical.

## Subsequent catalog generation (v25)

[STREET-CLASS-CATALOG.md](STREET-CLASS-CATALOG.md) records the scoped ordinal/catalog inverse and generator from explicit per-record codes: 466 tests and raw/native checks pass, including the 35-row header reserve. Class-code meanings remain open. The next task in the [live plan](IMPLEMENTATION-PLAN.md) refreshes the street-edit dependency contract; this document retains its historical trial and then-current next task.

## Contract and implementation

The [v23 contract](../../work/street-section-contract-v23.json) was declared before implementation. It reuses the frozen text/metadata/anchor/association recipe and introduces `trailing_rows`: an ordered list of integers in `0..65535`, preserving duplicates and zero values. The supported scope is **0–256 rows / at most 512 aligned bytes**. This is a deliberate bounded prototype scope, not a claimed vendor-format maximum.

The [serializer](../../work/street_section_encoder_v23.py) accepts all earlier logical inputs except `header_words` and `footer_bytes`. It calls the frozen body generator with internal placeholders and replaces all three trailing-region words:

| Field | Derived value |
|---|---|
| Framed +88 / payload +68 | Number of supplied rows |
| Framed +92 / payload +72 | End of the generated association region, measured from the section start |
| Framed +96 / payload +76 | `align4(2 * row_count)` |
| Row storage | Ordered big-endian u16 values |
| Trailing alignment | Zero bytes to the declared extent |
| Framed +16 | Complete section length minus its 20-byte frame |

For an empty row list, count/extent are zero and the locator equals the section end. Odd counts receive two padding bytes. Inputs carrying old footer/header fields or supplied locator/count/extent/padding are rejected. Malformed types, booleans, negative/out-of-range values and lists beyond the bounded scope are rejected. Source extraction refuses inconsistent field relationships or nonzero trailing padding.

This generates physical framing and encoding from supplied values. It does **not** determine which row values a new street table needs. The byte ledger labels row encoding and its derived fields/padding as generated storage; this is not semantic row generation or increased whole-member coverage.

## Synthetic checks and freeze

The seventeen cases retain the earlier empty/duplicate/prefix/run/metadata/association/marker-boundary/edit cases, and add tails of 1, 2, 31, 32, 255 and 256 rows. They cover zero/max/duplicate row values, odd/even padding and the bounded extent limit. The synthetic record-1 edit adds **10 stream bytes / 8 aligned section bytes**, shifts downstream anchor/association addresses and shifts the trailing locator by **8**. Its rows, extent and every other supplied dependency remain identical.

[Thirteen tests](../../work/test_street_sections_v23.py) check complete ledgers, logical readback, the historical copied-locator regression, wrong base/unit/endian, count/extent corruption, row mutation/order, nonzero padding, truncation/extra bytes, invalid inputs, native misreporting and unconditional export refusal, including a fake permission flag.

[The native refusal probe](../../work/street_section_refusal_probe_v23.py) recomputes each corrupted file's hash, so all nine controls reach structural validation: stale locator, payload base, word units, little endian, wrong count, wrong extent, nonzero padding, changed row and truncation. They return a refusal and write no native result.

The [409-input freeze](../../work/street-section-freeze-v23.json) follows these tests and synthetic native/raw audits and precedes source generation/scoring. The Swift source is transitively hash-bound through the frozen synthetic batch's `implementation_files`; the binary is directly hash-bound. The evidence records and rechecks that binding. A preflight synthetic batch, generated before final audit wiring, is retained as a readback-only artifact. All v18/v19/v20/v21/v22 trials and failures remain intact.

## Reused source results

The same Vatican, Monaco and Belgrade source sections from v22 were declared before implementation. They are **reused storage cohorts**; this is not untouched semantic validation. Alternative literal-run compression changes their sizes, so their new locators must differ from the original fields.

| Member | Names / anchors / road links | Rows / extent | Source locator | Generated locator | Source size | Generated size |
|---|---|---|---:|---:|---:|---:|
| `VA01` | 48 / 3 / 143 | 16 / 32 | 3,332 | **3,916** | 3,364 | 3,948 |
| `MO00` | 286 / 18 / 2,090 | 16 / 32 | 10,360 | **13,688** | 10,392 | 13,720 |
| `CS0Y` | 243 / 16 / 1,639 | 31 / 64 | 8,444 | **10,856** | 8,508 | 10,920 |

All **577 source names / 37 anchors / 3,872 links**, keys, dictionaries, metadata, association entries and explicit row values read back exactly. The two-byte rows and alignment match the source tails. The pointers correctly address the generated tails; the earlier Vatican value of 3,332 is no longer copied into the 3,948-byte section.

The producer extracts logical inputs from the source ISO. The [raw verifier](../../work/verify_street_sections_v23.py) independently rereads the ISO, walks source names/metadata/anchors/associations/rows, and checks generated layout/compression, all input values and full byte ledgers. Its [raw vector walk](../../work/street_trailing_vector_audit_v23.py) adapts the frozen independent traversal and supplies exact forward-descriptor contexts for all eleven source blocks without a repacker ledger or geometry decoder.

The [Swift auditor](../../work/StreetSectionAuditV23.swift) independently checks generated names through the production native name decoder and a separately constructed compression/layout/association recipe. It rereads all three source sections from the ISO to validate source hashes and trailing fields/rows/padding, and independently decodes source vector contexts. Raw/native reports agree on generated digests, regions, record metadata, anchor pointers, road associations and all trailing fields/digests.

Source standalone ledgers total **20,752 generated / 7,836 supplied bytes**. Supplied bytes include dictionaries, anchor keys, reserved/stream-record words and group unknown words. These are standalone alternative layouts; exact production member reconstruction remains **4,313 Vatican / 48,514 Monaco regenerated bytes**.

## Evidence and reproduction

[Compact evidence](../../work/street-section-v23-evidence.json) records **103 code/audit/test hashes**, **67 new output hashes**, **224 unchanged prior output hashes**, the freeze/contract, all three source results and synthetic edit. Historical reports were hash-rechecked; old native/member/UI audits were not rerun. No whole-disc semantic scan or device test was performed.

From the repository root, with frozen original files retained, use fresh destinations:

```sh
python3 -m unittest discover -s work -p 'test_*.py'
python3 work/street_section_probe_v23.py outputs/street-v23-replay/synthetic --stage synthetic
work/ntg-street-section-v23-audit outputs/street-v23-replay/synthetic/batch.json outputs/street-v23-replay/synthetic/native.json
python3 work/verify_street_sections_v23.py outputs/street-v23-replay/synthetic/batch.json outputs/street-v23-replay/synthetic/native.json outputs/street-v23-replay/synthetic/independent.json
python3 work/street_section_refusal_probe_v23.py outputs/street-v23-replay/synthetic/batch.json work/ntg-street-section-v23-audit outputs/street-v23-replay/refusal
python3 work/street_section_probe_v23.py outputs/street-v23-replay/source --stage source --iso mbndvdca-entg1v19_valid.iso
work/ntg-street-section-v23-audit outputs/street-v23-replay/source/batch.json outputs/street-v23-replay/source/native.json mbndvdca-entg1v19_valid.iso
python3 work/verify_street_sections_v23.py outputs/street-v23-replay/source/batch.json outputs/street-v23-replay/source/native.json outputs/street-v23-replay/source/independent.json --iso mbndvdca-entg1v19_valid.iso
```

The frozen native binary was built with:

```sh
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity \
  explorer/Sources/Core.swift explorer/Sources/Geometry.swift \
  explorer/Sources/Attributes.swift explorer/Sources/Costs.swift \
  explorer/Sources/Names.swift explorer/Sources/Directory.swift \
  work/StreetSectionAuditV23.swift -o work/ntg-street-section-v23-audit
```

Preserve that binary and original outputs when replaying: source stages check their frozen hashes. Build a separate binary for further experiments; changed implementations require a separately declared follow-up.

## Remaining work

Identify the trailing rows' byte-pair grammar and their membership/order dependencies on existing name metadata, dictionary or search context. Declare a bounded candidate set, negative controls and a header-only source reservation before new body interpretation; independently verify a supported rule or document a stop. Valid changed-member admission still needs opaque header/internal references, changed-text search, FLDB/ISO integrity and device behavior. POIs, address-count/edit, locality key-punctuation and exact-cost sweeps stay parked.
