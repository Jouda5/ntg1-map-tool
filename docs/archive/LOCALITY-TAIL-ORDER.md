# Locality tail membership, counts and ordering

October 3, 2026 — v15. **Within the supported canonical, unique-code subset, tail rows now generate from decoded class-4 text records in their existing text-record order.** The generator receives no source tail bytes, row count or row-to-record lookup. Its output predicts all **31 rows across five sections**, including **20 header-reserved AU1R rows**. The unchanged-member repacker integrates this dependency; edits remain blocked.

## Observation and reservation

The [v14 inverse](LOCALITY-TAIL.md) established every field of a four-byte row, but selected each text target by comparing the original row against encoded candidates. All eleven v14 rows happened to follow their canonical class-4 records in text-record order, with no unused candidate. V15 tests that ordering and membership relationship separately.

The [selector](../../work/locality_tail_order_select.py) reuses MO00, DM01, VA01 and FRDL. It uses the pinned inventory of 2,896 fixed headers, excludes those plus DM0P, EE00 and CZ11, requires **at least four tail rows**, then chooses the smallest section by bytes and filename. This reserves **`ED722_AU1R_1.xac`**, **27 text records / 20 tail rows / 488 section bytes**, before its body is read. The [selection](../../work/locality-tail-order-selection-v15.json) declares the candidate, controls, acceptance and refusal scope.

The [freeze](../../work/locality-tail-order-freeze-v15.json) pins candidate/control code, eight tests, native/raw auditors, selection, inventory and the reused report before AU1R body access. No candidate or selection changed afterward. “Reserved” is within this experiment; historical exposure from whole-disc readers is not excluded. The independent verifier recomputes ranking from the pinned header inventory and rereads selected source headers/addresses, without independently rescanning the whole inventory.

## Supported generator and strict scope

[The generator](../../work/locality_tail_order.py) accepts only decoded records. It:

1. Requires contiguous record indexes in text-record order.
2. Selects each source record with class byte **4**, preserving that record order.
3. Requires every selected record to have the frozen v14 ten-byte code grammar and numeric range.
4. Refuses canonical code spellings in another class, because that membership distinction lacks source validation.
5. Refuses duplicate encoded class-4 codes, because vendor duplicate behavior is unassigned.
6. Encodes each selected text's established fields and flags using the frozen v14 inverse.
7. Derives tail row count from selected records and tail size as four times that count.

Only after generation does the trial/integration layer compare the complete generated buffer and count to the original tail. It does not use the original tail to choose targets, remove records or reorder output. Zero-tail sections must contain no selected class-4 code records; a source with codes but no rows now refuses this mode.

Source **text, class bytes and text-record order remain inputs**. This does not establish what class 4 means, generate the text table's ordering, assign geographic/routing meaning to the codes, or prove a general rule for malformed/duplicate/class-ambiguous input. Those cases deliberately refuse the bounded generator. The tail start remains a source layout field; moving text/regions is outside this integration.

## Finite controls and result

The selected model is `class4_source`. Twelve alternatives test:

- Membership: canonical spellings regardless of class; skipping invalid class-4 records; canonical records in class 13 only.
- Order: reverse text-record order, ASCII text ascending/descending, packed row bytes ascending/descending.
- Completeness/multiplicity: drop first, drop last, duplicate first, deduplicate equal codes.

| Cohort | Source | Text records | Tail rows | Complete generated match |
|---|---|---:|---:|---|
| Reused | MO00 | 35 | 1 | Yes |
| Reused after v13 | DM01 | 21 | 4 | Yes |
| Zero-tail regression | VA01 | 6 | 0 | Yes |
| Reused v14 reserve | FRDL | 23 | 6 | Yes |
| Reserved before v15 freeze | AU1R | 27 | 20 | Yes |
| **Total** | | **112** | **31** | **Every row/count/byte** |

AU1R's twenty canonical class-4 records are indexes **0–19**. None is unused, duplicated or out of range, and no canonical spelling occurs in another class. Each of the five order controls fails the complete reserved tail; the three drop/duplicate controls fail its count. The selected generation succeeds without consulting the tail to map record IDs.

**Membership and deduplication controls remain observationally equivalent in these source cases.** Canonical-any-class, skip-invalid-class4 and deduplicate also reproduce every tested tail, because there are no canonical other-class records, invalid class-4 records or duplicates. Their equality does not validate those policies. The acceptance gate explicitly permits these ambiguities while restricting integration to the canonical, class-unambiguous, unique-code subset. No universal membership semantics or duplicate handling is promoted. Synthetic tests demonstrate refusal and control differences; they are not vendor evidence.

## Independent verification

- [Native audit](../../work/LocalityTailOrderAudit.swift) decodes source text through Swift's name decoder, then constructs the selected row buffer directly from decoded records before comparing it with the source tail. It exports record IDs, count, size, row bytes and generated SHA-256. The old row-match view is retained solely for v14 compatibility; it does not select generated targets.
- [Independent raw verifier](../../work/verify_locality_tail_order.py) imports neither the v15 generator/probe nor its v14 candidate parser/Python name decoder. It reuses the independent v14 fixed-position code parser, separately selects/orders rows, reconstructs all thirteen predictions, and checks source locations/headers/snapshots, dictionary/manifest, full text digests, counts, entire bytes and native generation.
- [Eight study tests](../../work/test_locality_tail_order.py) cover text-only input, order alternatives, class/grammar/refusal scope, duplicate/missing/extra rows, zero-tail correctness, wrong extents, independent native/span tampering and header reservation.
- [Three integration tests](../../work/test_tail_order_integration.py) verify the actual member codec/ledger, continued same-size mutation refusal, required dictionary, count/size dependencies and rejection of incomplete/reordered tails that the older row-match mode accepted. **All 373 Python tests pass.**

The independent audit agrees on all 112 text records and all model predictions. [Compact evidence](../../work/locality-tail-order-v15-evidence.json) pins the source/freeze, current implementation, tests and reports, including explicit membership/deduplication limits. Detailed [reused](../../outputs/locality-tail-order-v15/regression/report.json), [reserved](../../outputs/locality-tail-order-v15/reserved/report.json), [native](../../outputs/locality-tail-order-v15/native.json), [raw](../../outputs/locality-tail-order-v15/independent.json) and [test](../../outputs/locality-tail-order-v15/tests.txt) reports retain the full data.

## Repacker integration

The verified-source CLI enables text-derived tails. `parse_member(..., locality_tail_order=True)` opts into this mode for low-level callers and requires the locality dictionary. Earlier `locality_tail=True` callers retain the frozen v14 row-match inverse; earlier callers with neither option keep the explicit preservation path. None of these modes permits mutations.

Each generated row has a `generated locality tail code` span. Header fields at section **+64** (count) and **+72** (size) now derive from generated text rows. The ledger annotates all three with the remaining source inputs: **text, class bytes and text-record order; external/code-class meanings remain unassigned**. The older v14 table view remains in the report; a separate `locality_tail_generations` table records all text-only predictions and dependency checks.

The member verifier checks actual generated spans, count/size annotations and native generation. It projects the new spans for the unchanged frozen v10 storage audit and separately validates the retained v14 report view. Dropped/reordered/extra rows and missing generation metadata reject the new mode. This does not weaken the public unchanged-only digest gate.

| Whole member | Total bytes | Regenerated | Explicitly preserved |
|---|---:|---:|---:|
| Vatican | 11,540 | 4,313 | 7,227 |
| Monaco | 81,544 | 48,514 | 33,030 |

Both complete members remain byte-exact. These byte totals equal v14: **the progress is removing tail target/order/count inputs, not increasing structured byte coverage**. AU1R validates its section only, not a third whole-member repack. The v15 whole-member verifier rechecks the existing v14 payload/street/XAC/house native reports against the same source digests and structures, alongside the fresh native generation report; the four old native audits were not rerun unnecessarily. The new [whole-member report](../../outputs/member-repacker-v15/report.json) and [verification log](../../outputs/member-repacker-v15/verification.txt) preserve that scope.

All prior report/evidence hashes remain unchanged. Before shared writer/verifier edits, **90** historical implementation/audit/test files were hash-checked and copied to `outputs/pre-locality-tail-order-v15-sources/`, with a manifest. Historical v14 evidence refers to those preserved source versions rather than the newly edited live writer. The source ISO and app UIs were unchanged; no UI smoke test, changed-map/container write, POI decoding or hardware validation occurred in this continuation.

## Reproduction

Use new destinations. Replaying this selection is not a new reserved trial.

```sh
mkdir -p outputs/locality-tail-order-v15-replay
cp outputs/locality-tail-order-v15/headers.json outputs/locality-tail-order-v15-replay/headers.json
python3 work/locality_tail_order_probe.py mbndvdca-entg1v19_valid.iso outputs/locality-tail-order-v15-replay/regression --stage regression
python3 work/locality_tail_order_probe.py mbndvdca-entg1v19_valid.iso outputs/locality-tail-order-v15-replay/reserved --stage reserved
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/LocalityTailOrderAudit.swift -o work/ntg-locality-tail-order-v15-audit
work/ntg-locality-tail-order-v15-audit mbndvdca-entg1v19_valid.iso work/locality-tail-order-selection-v15.json outputs/locality-tail-order-v15-replay/native.json
python3 work/verify_locality_tail_order.py mbndvdca-entg1v19_valid.iso outputs/locality-tail-order-v15-replay outputs/locality-tail-order-v15-replay/native.json outputs/locality-tail-order-v15-replay/independent.json
python3 -m unittest discover -s work -p 'test_*.py'
```

Current whole-member reproduction commands, including the native inputs, are in [MEMBER-REPACKER.md](MEMBER-REPACKER.md#validation-and-reproduction).

## Subsequent anchor milestone and next work

The [v16 positional generator](LOCALITY-ANCHOR-POSITIONS.md) is now integrated: anchor ordinals/count/size and stream byte pointers derive from encoded compressed records, with keys preserved. All 168 records / 15 anchors, including four header-reserved PO07 anchors, agree with independent raw/native generation. Every competing stride/phase/floor/unit/base/order control fails the reserve; terminal16 remains equivalent without source boundary counts. Whole members remain exact with unchanged byte totals; all 384 tests and the complete member verifier pass. V15 files and evidence above remain frozen.

The [v17 standalone locality encoder](LOCALITY-SECTION-GENERATION.md) is complete: text/explicit metadata generate compression/layout with independent raw/native readback and 396 tests passing. Production edits stay blocked; next is standalone street generation. The [plan](IMPLEMENTATION-PLAN.md) declares the scope. Keys, external meanings, address count/edit, exact costs and POIs remain separate and parked.
