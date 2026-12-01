# Scoped MIX entity tuple generation and metadata — v82–v85

## Result

**V84 generates every tuple of all eight discovery and eight reserved rows from explicit raw text/class keys and complete supplied tile name catalogs.** The generator receives no source tuple IDs, membership or ordering. It scans every record in every supplied fine-member table, requires at most one matching record per tile, derives the zero-based IDs and masked tile words, and sorts by tile ID. This reproduces **56 tuple occurrences**.

This is a primitive over an explicit catalog, not complete MIX entity or relationship generation. Global catalog eligibility, external entity identity, scalar/flags/count meanings, FE execution, routing semantics and changed-map integration remain unresolved. **Phase 2 is incomplete.** The latest suite passes **846 tests**; **4,093 final v85 bindings** verify.

## V82: complete matched-record optional metadata

Following [v81 source identity](MIX-NAME-IDENTITY.md), the [v82 declaration](../../work/mix-name-metadata-selection-v82.json) freezes 4,063 bindings before capture. The same 56 tuple occurrences select 56 records in 56 fine members. Fresh native and Python source admission each verifies all nine expected vendor MD5 payloads; complete member hashes match the v81 readback.

Native, production Python and independent raw parsing compare every selected record's raw text, class code, word, prefix reuse, compressed bytes, start/end, source position, B5 bit, optional tag and trailer value/width/raw bytes. The independent raw parser consumes complete name streams, catalogs, anchors and road associations, including exact forward-reference checks. The production inverse must reproduce the original complete word/stream bytes.

| Selected record form | Records |
|---|---:|
| B5 clear; no tag or trailer | 39 |
| B5 set; tag present; no trailer | 13 |
| B5 set; no tag or trailer | 4 |

**All 56 trailers are absent.** Direct trailer-value storage cannot supply these rows' nonzero MIX scalars. No scalar transformation is tested or inferred. Ten selected tags equal record ID plus one; three HRADEC KRALOVE tags advance by seven or eight. That is source context, not proof of a tag namespace or entity type.

FR73 record 2 (`ABBARETZ`) has an empty compressed record: prefix reuse includes the previous terminator. It is a valid zero-byte record, with explicit word/text/start/end retained. It must not be treated as a missing record.

The [v82 final ledger](../../work/mix-name-metadata-v82-evidence.json) binds **4,068 artifacts**. No predictive model, new independent reservation or production behavior is added by this capture.

## V83: tag-neighbor context

After v82 is finalized, [v83](../../work/mix-name-tag-context-selection-v83.json) separately freezes 4,069 bindings. Capture each tagged source ID minus one through literal tag plus one, clipped to the table. These thirteen windows expand the metadata readback to **114 selected records** in the same 56 members. Fresh native/production/raw comparisons pass again; the [final ledger](../../work/mix-name-tag-context-v83-evidence.json) binds **4,074 artifacts**.

Examples:

| Member / record | Text | Class code | Tag |
|---|---|---:|---:|
| CZ0Q / 486 | HRADEC KRALOVE | 1288 | 493 |
| CZ0Q / 493 | HRADEC KROLOWEJ | 20744 | 688 |
| SI04 / 193 | SLOVENSKA BISTRICA | 1288 | 194 |
| SI04 / 194 | SLOVENSKA BISTRICA | 20488 | absent |

The windows contain same-text/different-class records and different-text variants. Some neighboring tags are backward references, unlike the thirteen initially selected tags. Language, alias, hierarchy and exclusive-end interpretations remain unproven. No tag predicate or MIX scalar model is scored here.

## V84: explicit tuple generation

The [selection](../../work/mix-entity-tuples-selection-v84.json) freezes **4,078 bindings** after the disclosed CZ/SI examples, before any tuple-generation score. The API inputs are canonical raw text bytes, an explicit u16 class code and complete ordered tile name catalogs. Its supported exact-class mode:

1. Validate unique u15 tile IDs, complete zero-based record IDs and class widths.
2. Find every exact text/class match in every supplied fine-member catalog.
3. Refuse more than one match in a tile, or no matching entity at all.
4. Emit `(tile ID | 0x8000, name record ID)` pairs in ascending tile order.

Expected source tuples are passed only to the audit comparison, never to the generator. Every source tuple member is not preselected as a generator input: **all 28 fine-member catalogs of the cohort** are scanned for every entity. These catalogs contain 127,718 discovery and 93,737 reserved street-table records. All source record IDs/text/class inputs already have v81 native/production/raw agreement and pinned hashes.

Two separate Python implementations generate tuples: the producer uses validated ordinal scans, while the independent verifier uses recorded IDs and a separate matching loop over the pinned native catalogs. This trial reuses existing source readback; it is not new native generation code, new ISO admission or untouched entity-identity validation.

| Model | Discovery matched /8 | Reserved matched /8 |
|---|---:|---:|
| Exact text + full class, zero-based IDs | 8 | 8 |
| Exact text + low class byte | 7 | 5 |
| Exact text only | 0 | 0 |
| Exact text + full class, one-based IDs | 0 | 0 |

Text-only lookup refuses all rows as ambiguous within a tile. Low-byte lookup is ambiguous on one discovery and three reserved rows. Full class input distinguishes these records; its external meaning remains unassigned.

The exact-class discovery gate passes before the [reserved freeze](../../work/mix-entity-tuples-reserved-freeze-v84.json) pins **4,082 bindings**. Unchanged reserved generation also passes; the [final v84 ledger](../../work/mix-entity-tuples-v84-evidence.json) binds **4,085 artifacts**. All source bodies, original tuple associations and entity metadata were already exposed. The reservation protects the generation rule; it supplies no fresh semantic-validation claim.

Five synthetic tests exercise changed tile/record IDs, ordering, full-class discrimination, duplicates/ambiguity, zero versus absence, bounds/schema and export refusal. **841 tests pass at v84.** New or relocated catalog IDs change generated tuples without retaining the old source tuple positions. No full MIX row bytes or integrated member are emitted.

## V85: MIX bit-7/B5 hypothesis fails

Two disclosed source observations motivate the [fixed v85 trial](../../work/mix-entity-flag-selection-v85.json): ABBARETZ prefix `0x021A` has B5 clear, while SLOVENSKA BISTRICA prefix `0x05AA` has B5 set. Freeze **4,089 bindings** before scoring nine models: all/any B5, inverse-all B5, all/any tags, all trailers, any zero prefix reuse, constant zero and constant one.

All nine fail the complete eight-row discovery set. All/any B5 and all/any tags each match six rows; the other controls match two to five. The two B5 counterexamples are:

| Row | Common text | Actual flag | B5-derived diagnostic flag |
|---|---|---:|---:|
| 10461 | SAN MARCELLO PISTOIESE | `0xAA` | `0x2A` |
| 10757 | ZOLA PREDOSA | `0x9A` | `0x1A` |

Selected source records in both rows have B5 clear and no tag/trailer, while MIX bit 7 is set. The independent scorer derives B5 from raw record words and agrees on every failure. **Reserved flag predictions remain unscored**, because discovery fails. The diagnostic `generate_flag` function is a rejected hypothesis; it must not be integrated or treated as supported flag generation.

Five additional synthetic tests cover bit mapping, zero versus absent tags, any/all distinction, mixed-input refusal, width/schema and export refusal. The complete suite passes **846 tests**. The [final v85 ledger](../../work/mix-entity-flag-v85-evidence.json) binds **4,093 artifacts**. A passing synthetic primitive does not override its source counterexamples.

## Artifacts and reproduction

- Metadata: [native source](../../work/MixNameMetadataV82.swift), [independent verifier](../../work/mix_name_metadata_v82.py), [v82 native](../../outputs/mix-name-metadata-v82/native.json), [v82 verification](../../outputs/mix-name-metadata-v82/verification.json), [v83 native](../../outputs/mix-name-tag-context-v83/native.json), [v83 verification](../../outputs/mix-name-tag-context-v83/verification.json).
- Tuples: [generator](../../work/mix_entity_tuples_v84.py), [independent scorer](../../work/verify_mix_entity_tuples_v84.py), [tests](../../work/test_mix_entity_tuples_v84.py), [discovery](../../outputs/mix-entity-tuples-v84/discovery.json), [reserved](../../outputs/mix-entity-tuples-v84/reserved.json).
- Failed flag trial: [models/diagnostic](../../work/mix_entity_flag_v85.py), [independent scorer](../../work/verify_mix_entity_flag_v85.py), [tests](../../work/test_mix_entity_flag_v85.py), [discovery failures](../../outputs/mix-entity-flag-v85/discovery.json), [full test log](../../outputs/mix-entity-flag-v85/python-tests.log).

Use fresh output paths for replay:

```sh
work/ntg-mix-metadata-v82-source mbndvdca-entg1v19_valid.iso work/mix-name-metadata-selection-v82.json NEW-NATIVE.json
PYTHONPATH=work:webapp python3 work/mix_name_metadata_v82.py mbndvdca-entg1v19_valid.iso work/mix-name-metadata-selection-v82.json NEW-NATIVE.json NEW-VERIFICATION.json
PYTHONPATH=work:webapp python3 work/verify_mix_entity_tuples_v84.py work/mix-entity-tuples-selection-v84.json discovery NEW-TUPLES.json
PYTHONPATH=work:webapp python3 work/verify_mix_entity_flag_v85.py work/mix-entity-flag-selection-v85.json discovery NEW-FLAGS.json
PYTHONPATH=work:webapp python3 -m unittest discover -s work -p 'test_*.py'
```

V83 uses the same frozen metadata binary/verifier with its separate selection. V84/v85 operate on pinned, previously verified source captures; their commands do not reopen the ISO. Source images, production apps and the ordinary member repacker are unchanged. POI bodies and protected class reserves remain uninterpreted.

## Next foundation question

Capture complete **same-text variant** inputs, including full optional metadata, for the retained MIX records and the two v85 failures. The existing normalized catalogs provide an independent text selector, so record selection need not use the desired flag. Compare complete native/production/raw variant inventories before any replacement flag/scalar hypothesis. Keep direct selected-record B5/tag/trailer models stopped; do not rescore them on reserves or start a fitted mask search. Global tile eligibility and external entity identity remain separate prerequisites for extending the tuple primitive.

The Phase 1 quantity gate, Phase 2 controls/applicability/ordering/multiplicity, travel semantics and controlled-new-graph validation are still mandatory. These primitives do not complete those exits.

## Subsequent checkpoint

[V86–v88](MIX-NAME-VARIANTS.md) completes the same-text variant task queued here and rejects both classification input families. The current [execution decision](IMPLEMENTATION-PLAN.md#current-focus) reviews Phase 1 source-association evidence before further MIX research. Earlier next-task text in this study is historical.
