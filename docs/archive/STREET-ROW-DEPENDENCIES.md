# Street trailing-row dependency study — October 4, 2026

## Result

**V24 reaches a bounded stop for the declared generation rules.** None of ten fixed name-metadata/dictionary models predicts the trailing rows in Vatican, Monaco, Belgrade or the header-reserved `MK02` table. Even their row memberships disagree; choosing a different order would not repair these exact feature rules. No new row generator or member edit is admitted.

**452 Python tests pass**, including thirteen new model/refusal tests. Independent raw Python and native Swift agree on four source tables / **591 names / 74 rows**, all predictions/unavailable contexts, source bytes and area values. Each source reader reverified all nine vendor manifest payloads. The native synthetic controls establish a positive tag/first-occurrence example, distinguish sorted order, and reject nonzero row padding.

A separate descriptive source relationship was found: **the name-word high byte, currently called `area`, uses exactly `0..row_count-1` in all four tables**. This supplies the observation for the next bounded ordinal/catalog audit. V24 does not establish that these values are row indexes, what the row bytes mean, or how to select/order a catalog for a new table.

The [v23 physical serializer](STREET-TRAILING-REGION.md), production member writer/verifier, both apps, source ISO and all prior evidence remain unchanged. Export continues to refuse unresolved row semantics, search, opaque references and container/integrity/device dependencies. No generated section, changed member or ISO was written in this study; saved `.ze.bin` files are exact source-section snapshots.

## Subsequent catalog generation (v25)

[STREET-CLASS-CATALOG.md](STREET-CLASS-CATALOG.md) records the scoped ordinal/catalog inverse and generator from explicit per-record codes: 466 tests and raw/native checks pass, including the 35-row header reserve. Class-code meanings remain open. The next task in the [live plan](IMPLEMENTATION-PLAN.md) refreshes the street-edit dependency contract; this document retains its historical trial and then-current next task.

## Declaration and reservation

The [selection declaration](../../work/street-row-selection-v24.json) predates implementation and the new header scan. Three discovery tables are reused from v23; they are not untouched validation sources.

[The selector](../../work/street_row_select.py) inspects member framing and exactly 100 street-header bytes for `_1.xac` members. Its declared pool requires one version-2 street table, 1–500 names, 1–256 rows, and exact count/locator/aligned-extent relationships. The header inventory has **219 qualifying tables**. The reserve excludes the three discovery members and row counts 16/31, then chooses the smallest `(name_count, section_size, filename)`.

This deterministically selects **`ED722_MK02_1.xac`: 14 names / 11 rows / 3,032 street bytes**, at member offset 5,924 and ISO member location 1,331,847,168. Its row extent is 24 bytes, including two padding bytes. The header was pinned before new name/row interpretation. Manifest validation hashes entire vendor files; that admission step does not interpret their record bodies. The reserve is new within this dependency trial; no whole-member historical novelty is claimed.

Independent raw verification repeats the entire header inventory and ranking, rather than trusting the selector's chosen row. Discovery and reserved stages both bind original locations, headers, section digests, saved source bytes and implementation hashes.

## Fixed models and controls

Five feature rules each use two order policies: deduplicate in **first-occurrence order**, or deduplicate and sort **ascending**. This makes exactly ten declared models.

| Feature | Exact rule | Availability limit |
|---|---|---|
| Present tags | Every non-null full u16 tag in name order | Tags are structurally u16 |
| Present trailers | Every non-null trailer integer | Unavailable if any exceeds 65,535 |
| Area/trailer pair | `(area << 8) | trailer` where a trailer is present | Unavailable if any trailer exceeds 255 |
| Area/flags | Name word with prefix removed: area plus B5/TAG/TRL presence bits | Preserves all three flags |
| Dictionary word | First big-endian u16 of each raw ten-byte dictionary slot, excluding zero | Uses raw dictionary bytes, not decoded token text |

Order is checked against the entire original list; membership is checked separately. Missing values are not mapped to zero. Large trailers are not truncated or masked into the chosen width. Duplicate footer values, if present, are not silently deduplicated in the comparison target.

Declared order/endian/drop/duplicate controls have informative positive synthetic fixtures. No source model survives discovery, so these controls cannot turn a source failure into a supported generator; the unrelated declared feature models provide additional source negative comparisons. No post-discovery masks, arithmetic fits, dictionary transformations or new order policies were added.

## Outcomes

| Source | Names | Rows | Available predictions | Exact ordered matches | Membership matches | Distinct name-word high bytes |
|---|---:|---:|---:|---:|---:|---|
| Vatican `VA01` | 48 | 16 | 8 | 0 | 0 | 0–15 |
| Monaco `MO00` | 286 | 16 | 8 | 0 | 0 | 0–15 |
| Belgrade `CS0Y` | 243 | 31 | 6 | 0 | 0 | 0–30 |
| Reserved `MK02` | 14 | 11 | 8 | 0 | 0 | 0–10 |

Thirty predictions are available; ten are unavailable under the declared trailer-width limits. All thirty available predictions fail both membership and exact order. This rejects these exact rules; it does not rule out a transformed metadata relationship or other independently justified row generation.

The reserved original rows are:

```text
490b 4909 0300 0200 0400 0500 3100 4900 0100 4908 4901
```

They are stored as eleven big-endian u16 values plus zero alignment. The [discovery note](../../work/street-row-discovery-v24.json) records the zero-survivor result and the area-range observation before reserved body access. The latter is descriptive and was not added as an eleventh generation model. Its agreement in the reserve adds another observed example, not a proven semantic interpretation.

## Independent audits and freeze

[The producer](../../work/street_row_probe.py) reads logical inputs with the frozen v23 source extractor and applies [the fixed models](../../work/street_rows.py). The [raw verifier](../../work/verify_street_rows.py) imports neither the new producer nor Python name decoder: it independently walks source names/metadata/anchors/associations/rows using frozen raw readers, independently walks vector descriptors, reconstructs all logical inputs, and computes predictions separately.

[Native Swift](../../work/StreetRowAudit.swift) rereads the source ISO, uses the production native name decoder for tags/trailers, and reads area/flags and dictionary words directly. It independently validates physical row framing/padding and all ten models. Native, producer and raw results agree on every complete prediction, unavailable context and source digest; raw/native also agree on each name's area byte and each row value.

The [436-input freeze](../../work/street-row-freeze-v24.json) pins the selection, selector, implementation, raw/native auditors, binary, thirteen tests, complete discovery evidence and header inventory after **452 tests** and native controls, before reserved name/row body interpretation. Zero discovery survivors are retained; the reserved stage uses the unchanged ten models and the unchanged selected table. No tuning/reselection followed failure.

Tests cover positive tag membership/first-occurrence order, sorted-order discrimination, zero versus absent metadata, trailer width refusal, flag packing, raw dictionary endianness, membership/order distinction, negative controls, independent raw predictions, report tampering, deterministic header ranking/exclusions and export refusal including a fake permission flag. No production integration was made.

## Evidence and reproduction

[Compact evidence](../../work/street-row-v24-evidence.json) records **109 code/audit/test hashes**, **13 new output hashes**, **291 unchanged prior output hashes**, all four source results and the stop. Earlier native/member/UI audits were hash-rechecked, not rerun. No whole-disc semantic scan or device test was performed.

With the original frozen files retained, use fresh destinations from the repository root:

```sh
python3 -m unittest discover -s work -p 'test_*.py'
work/ntg-street-row-v24-audit --selftest
python3 work/street_row_select.py mbndvdca-entg1v19_valid.iso outputs/street-row-v24-replay/headers.json
python3 work/street_row_probe.py mbndvdca-entg1v19_valid.iso outputs/street-row-v24-replay/headers.json discovery outputs/street-row-v24-replay/discovery
work/ntg-street-row-v24-audit mbndvdca-entg1v19_valid.iso outputs/street-row-v24-replay/headers.json outputs/street-row-v24-replay/discovery/report.json outputs/street-row-v24-replay/discovery/native.json
python3 work/verify_street_rows.py mbndvdca-entg1v19_valid.iso outputs/street-row-v24-replay/headers.json outputs/street-row-v24-replay/discovery/report.json outputs/street-row-v24-replay/discovery/native.json outputs/street-row-v24-replay/discovery/independent.json
python3 work/street_row_probe.py mbndvdca-entg1v19_valid.iso outputs/street-row-v24-replay/headers.json reserved outputs/street-row-v24-replay/reserved
work/ntg-street-row-v24-audit mbndvdca-entg1v19_valid.iso outputs/street-row-v24-replay/headers.json outputs/street-row-v24-replay/reserved/report.json outputs/street-row-v24-replay/reserved/native.json
python3 work/verify_street_rows.py mbndvdca-entg1v19_valid.iso outputs/street-row-v24-replay/headers.json outputs/street-row-v24-replay/reserved/report.json outputs/street-row-v24-replay/reserved/native.json outputs/street-row-v24-replay/reserved/independent.json
```

The native binary was built using Swift 5 mode with `Core.swift`, `Geometry.swift`, `Attributes.swift`, `Costs.swift`, `Names.swift`, `Directory.swift`, and `work/StreetRowAudit.swift`, using `work/swift-cache-parity` as the module cache. Preserve the frozen binary/outputs when replaying; build a separate binary for new experiments. The reserved stage checks all original freeze hashes.

## Next work

Declare a separate bounded **name-word high-byte / trailing-row ordinal and catalog audit**. Test zero-based ordinal interpretation against one-based and byte/word-address alternatives, inspect catalog uniqueness and first-use order, and select a new header-only reserve before body interpretation. If supported, generate catalog/ordinals from explicit per-record class codes with independent raw/native checks, without accepting source ordinals or catalog order. Keep the row-code meanings, search and member/container/integrity/device gates explicit. A failed relation/order rule ends that branch; the ten rejected v24 models remain frozen. POIs, address-count/edit, locality key-punctuation and exact-cost sweeps stay parked.
