# Locality tail code dependency

October 3, 2026 — v13 failed trial and separately frozen v14 follow-up. **All 11 selected four-byte rows now reconstruct from canonical class-4 code text.** The ordinary unchanged-member repacker integrates the inverse. Row membership/order and the codes' external meaning remain source inputs; this does not enable edits or establish geographic/routing semantics.

## Frozen v13 failure retained

The [header selection](../../work/locality-tail-selection-v13.json) reused Monaco (one row) and Vatican (zero rows), and reserved the smallest positive-tail section excluding the five locality members already read: `ED722_DM01_1.xac`, 21 records / four rows / 400 section bytes. Selection used the pinned inventory of 2,896 valid fixed headers, without reading the new body. Monaco's single row is `20 f9 93 fe`; record 0 is `+F32P37886`, class 4.

Twenty initial record-index, byte/word-address, paired-word, count/range and class controls fail Monaco. A literal `+F<decimal>P<decimal>` explanation assigns byte 0 to F and the final big-endian u16 to P, preserving the middle byte. This candidate and six field alternatives were [frozen](../../work/locality-tail-freeze-v13.json) after discovery and before reserved body access. It matches Monaco **1/1**, but DM01 **0/4**. None of the 27 declared models covers DM01. Native and independent raw source checks confirm this failure across 62 records / five rows; the suite at this point passed 351 tests. The candidate was not integrated. [Compact evidence](../../work/locality-tail-v13-evidence.json) retains that outcome and the original report/code hashes.

DM01 exposes new spellings after the failed trial:

| Text | Raw row |
|---|---|
| `-909-06716` | `09 94 1a 3c` |
| `+909+06717` | `09 9b 1a 3d` |
| `-909N06716` | `09 92 1a 3c` |
| `+909P06716` | `09 99 1a 3c` |

These reveal that the second character is a hex nibble and both signs/separators contribute flags. The v13 rules/reports remain unchanged; this observation starts a distinct experiment.

## Separately reserved v14 follow-up

The [new selection](../../work/packed-locality-tail-selection-v14.json) reuses MO00, DM01 and zero-tail VA01. It excludes those and DM0P, EE00 and CZ11; requires at least four tail rows; then chooses the smallest section by bytes, breaking ties by filename. This reserves **`ED722_FRDL_1.xac`**, 23 records / six rows / 408 bytes. Its section ISO address is **3,240,771,780**. Selection precedes fresh body access; candidate, controls, tests, native/raw implementations and the reused report are [frozen](../../work/packed-locality-tail-freeze-v14.json) before opening FRDL's body.

“Reserved” is within the experiment. Earlier whole-disc readers may have visited these members. This is a bounded source trial, not a random sample or whole-disc coverage claim. The independent verifier recomputes reservation ranking from the pinned header inventory and rechecks selected source headers/addresses; it does not rescan the entire inventory independently.

### Supported text-to-row layout

The canonical code has exactly ten ASCII bytes:

```text
[+-][0-9A-F][two decimal digits][+-NP][five decimal digits]
```

Only records with **source class byte 4** are eligible. The final decimal number must fit a u16. The class's wider meaning is unassigned. Noncanonical spellings, missing matches or multiple matches refuse structured tail integration.

| Tail byte | Regenerated field |
|---|---|
| 0 | First two-digit decimal number (0–99) |
| 1, bits 7–4 | Hexadecimal second character (0–15) |
| 1, bit 3 | Leading sign: `+` = 1, `-` = 0 |
| 1, bits 2–0 | Separator: `N` = 2, `P` = 1, `+` = 3, `-` = 4 |
| 2–3 | Last five-digit decimal number, big-endian u16 (0–65,535) |

Example: `+F32P37886` reconstructs `20 f9 93 fe` without copying the middle byte. This establishes a storage relationship to the source text. It does not identify what either numeric component, the hex tag or the separators mean outside this representation. Full textual width, range and additional tag values have synthetic coverage; source evidence contains tags 9/F and first numbers 9/32.

### Results and controls

| Cohort | Source | Text records | Tail rows | Unique exact inverses |
|---|---|---:|---:|---:|
| Reused | MO00 | 35 | 1 | 1 |
| Newly reused after v13 | DM01 | 21 | 4 | 4 |
| Zero-tail regression | VA01 | 6 | 0 | 0 |
| Reserved before v14 freeze | FRDL | 23 | 6 | 6 |
| **Total** | | **85** | **11** | **11** |

FRDL exercises both leading signs and all four separators. Its code spellings are `+F32-16530`, `+F32-16531`, `-F32+16531`, `-F32+16532`, `+F32N16531`, `-F32P16531`. Each row maps uniquely to its source record. Seven controls reverse the sign bit, zero the tag, swap N/P, swap +/-, reverse u16 byte order, or add one to either numeric field. None covers all six reserved rows; even the off-by-one second-number control matches two neighboring rows, so isolated hits are retained rather than treated as a competing full rule. No rule changed after reserved access.

All 11 rows happen to follow the eligible records' source order, with no unused canonical class-4 code in these cases. **Membership, row order and tail count generation are not promoted by this experiment.** The inverse selects each target using its original row and keeps that ordering as an explicit source input. Independent selection/count/order validation is the next task.

## Integration and verification

- [Candidate/inverse](../../work/packed_locality_tail.py) parses code fields and creates one `structured locality tail code` part per row, regenerating all four bytes. The [member writer](../../work/member_repacker.py) enables this in its verified-source CLI. `parse_member(..., locality_tail=True)` opts into the new bounded relationship; earlier low-level callers retain their explicit preservation path.
- [Native audit](../../work/PackedLocalityTailAudit.swift) independently decodes source text with Swift's name decoder, parses fixed ASCII positions and reconstructs complete rows. It compares all 85 records and 11 rows.
- [Independent raw audit](../../work/verify_packed_locality_tail.py) imports neither candidate/probe/inverse nor the Python name decoder. It independently parses text positions/numbers/flags, reconstructs every model and checks source addresses/snapshots, manifest/dictionary, record digests, all targets/totals and native parity.
- The [member verifier](../../work/verify_member_repacker.py) requires `--tail-audit` for the new report schema. It separately audits the actual regenerated row spans and source-choice annotations, then projects them to preserved spans for the unchanged frozen v10 storage audit. This leaves historical source verifiers intact without dropping the new row checks.
- [Eight focused tests](../../work/test_packed_locality_tail.py) cover fixed grammar/ranges, flag/endianness alternatives, unknown/duplicate/wrong-class targets, zero rows, malformed extents, independent span accounting and native evidence tampering. [Three integration tests](../../work/test_packed_tail_integration.py) check whole-member equality, the public mutation gate for all five code fields and opaque bytes, real ledger accounting, and explicit refusal of unsupported rows. Together with v13's eight tests, **all 362 Python tests pass**.
- The four existing native payload/street/XAC/house audits pass again against v14. The independent whole-member verifier passes both complete outputs and all span/byte totals.

| Whole member | Total bytes | Regenerated | Explicitly preserved |
|---|---:|---:|---:|
| Vatican | 11,540 | 4,313 | 7,227 |
| Monaco | 81,544 | **48,514** | **33,030** |

Only Monaco's four previously opaque tail bytes move into regenerated coverage; Vatican has no tail rows. Both members remain byte-exact. The DM01/FRDL checks validate locality sections, not additional whole-member repacks. The unchanged-only digest gate still refuses every edit. Dictionaries, compression choices, keys/anchor selection, class meanings, other opaque metadata and external integrity remain open. App UIs and the source ISO were unchanged; POIs remain parked. No new UI, device or changed-map validation is claimed.

[Compact v14 evidence](../../work/packed-locality-tail-v14-evidence.json) pins code, tests, selection/freeze, source/native/raw reports, member outputs and prior evidence. Earlier output/evidence hashes were rechecked, and the 59 historical source/test/audit files in `outputs/pre-locality-tail-v13-sources/` preserve the pre-integration implementations for historical reproduction.

## Reproduction

Use a new destination. These commands replay the published frozen trial; they do not create a new independent reservation.

```sh
mkdir -p outputs/packed-locality-tail-v14-replay
cp outputs/packed-locality-tail-v14/headers.json outputs/packed-locality-tail-v14-replay/headers.json
python3 work/packed_locality_tail_probe.py mbndvdca-entg1v19_valid.iso outputs/packed-locality-tail-v14-replay/regression --stage regression
python3 work/packed_locality_tail_probe.py mbndvdca-entg1v19_valid.iso outputs/packed-locality-tail-v14-replay/reserved --stage reserved
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/PackedLocalityTailAudit.swift -o work/ntg-packed-locality-tail-v14-audit
work/ntg-packed-locality-tail-v14-audit mbndvdca-entg1v19_valid.iso work/packed-locality-tail-selection-v14.json outputs/packed-locality-tail-v14-replay/native.json
python3 work/verify_packed_locality_tail.py mbndvdca-entg1v19_valid.iso outputs/packed-locality-tail-v14-replay outputs/packed-locality-tail-v14-replay/native.json outputs/packed-locality-tail-v14-replay/independent.json
python3 -m unittest discover -s work -p 'test_*.py'
```

Current whole-member commands are in [MEMBER-REPACKER.md](MEMBER-REPACKER.md#validation-and-reproduction). V13's frozen failure is independently replayable using its selector/probe/native/raw tools and original selection/freeze; do not replace those files with v14 rules.

## Subsequent generation milestone and next task

The [v15 study](LOCALITY-TAIL-ORDER.md) is now complete: it generates rows and their count/size/order directly from decoded records in the canonical, unique-code subset. All 31 rows / 112 records match, including 20 newly reserved AU1R rows; native/raw generation and all 373 tests pass. Membership/deduplication alternatives remain equivalent; unsupported input refuses. The writer integrates this dependency without increasing v14 byte coverage. The v13/v14 files and results above remain frozen and historical.

The [v16 anchor positional generator](LOCALITY-ANCHOR-POSITIONS.md) is now integrated: all 168 records / 15 anchors, including four reserved PO07 anchors, agree independently; 384 tests and complete member checks pass. Key bytes remain preserved and source exact-multiple terminal behavior is unvalidated. The [v17 standalone locality encoder](LOCALITY-SECTION-GENERATION.md) now generates compression/layout from text and explicit metadata with independent raw/native readback and 396 tests passing. Production member edits remain blocked; next is standalone street generation. Keep keys, source text/classes/text order, external meanings, edit admission and POIs explicit; see the [live plan](IMPLEMENTATION-PLAN.md).
