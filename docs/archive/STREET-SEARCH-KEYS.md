# Restricted street search keys — October 4, 2026

## Result

**V27 establishes a scoped street anchor-key storage inverse for uppercase ASCII letters, spaces and commas.** Keep letters/spaces, delete commas, then take eight output bytes and NUL-pad shorter keys. The fixed candidate matches **30 / 30 admitted keys** in three source tables, including **12 / 12** in the header-reserved French `FR5D` table. That reserve supplies seven informative commas, so this is not another punctuation trial whose reserved anchors lack the tested symbol.

Independent raw Python and native Swift agree on the source text, anchor reset targets, predictions/traces, unsupported cases and every reported ordering/coverage/control result. **498 Python tests pass**, including sixteen new tests; native synthetic controls and seven end-to-end report/native tamper refusals pass. Both requested status/plan documents were checked against v26 evidence; the completed foundation repacker task is now checked and superseded result headings are dated as previous milestones.

This is **restricted key storage generation**, plus necessary ordering consistency and a bounded rename constraint. It is not complete vendor collation/search behavior or edit permission. The source corpus contains 646 records; **416 admitted records / 30 admitted anchors** are in this character subset, while **230 records / 11 anchors** are explicitly excluded. All **340 adjacent pairs whose two full texts are admitted** have consistent candidate order; comparisons never bridge an excluded record.

Production writer/verifier, both apps, source ISO and previous frozen code/evidence remain unchanged. No member or new section was serialized by this study; source street-section copies and audit reports were saved. **Edited-member export remains refused.** Next: integrate only this scoped key inverse into a separately declared standalone street serializer, replacing supplied anchor key bytes with explicit ordinals/text. See the [live plan](IMPLEMENTATION-PLAN.md).

## Declaration and informative reservation

[The v27 declaration](../../work/street-search-selection-v27.json) predates new body interpretation. It fixes the character subset and candidate, four key controls, reverse-order control, exact source/coverage criteria and stop rule. Vatican and Monaco are reused discovery sources; the already stopped locality punctuation and POI studies remain historical context and are not reopened.

Reservation uses the hash-pinned v24 inventory of **219 qualifying street headers**. Exclude all five v25 body cohorts, require a French `FR` prefix, 64–500 names and at least four declared anchors, and rank `(-names, street_size, member)`. There is one qualifying candidate: **`ED722_FR5D_1.xac`, 312 names / 20 anchors**. Neither selection nor ranking screens body characters. This is an experiment-local reservation for the fixed rule, not a claim of globally untouched whole-member data.

Discovery succeeds with 18 admitted keys and 256 ordered pairs, with informative letters, spaces and commas. After all tests, native self-tests, discovery native/raw agreement and seven report controls passed, the [616-input freeze](../../work/street-search-freeze-v27.json) pins implementations/auditors/tests, native binary, selection/headers, discovery/control outputs and previous evidence. Reserved text is first opened afterward; the same rule and source selector pass without code or scope changes.

The producer, native auditor and raw verifier each reopen the ISO and verify all **nine vendor manifest payloads**. Raw verification independently repeats the header inventory and reservation ranking. There is no new POI body interpretation, character expansion, locality punctuation adjustment or checksum/precision sweep.

## Public candidate and controls

[The standalone candidate](../../work/street_search.py) accepts nonempty `bytes` containing only `A..Z`, space and comma. It checks the **entire text**, including suffix bytes after the eight-byte key boundary. Unsupported lower case, digits, hyphens, apostrophes, periods and non-ASCII bytes refuse. Empty text and comma-only text with no output refuse.

1. Retain each uppercase letter and space byte.
2. Delete comma bytes; retain adjacent spaces as given.
3. For keys, truncate the resulting weights to eight bytes, then NUL-pad.
4. Record per-input-byte output offsets, emitted bytes and whether that byte lies before the key output boundary.

`OLIVI, VIA DEGLI` → `OLIVI VI`; reserved `GARE, CHEMIN DE LA` → `GARE CHE`. Deletion precedes truncation. Text/anchor ordinals are supplied; this study generates neither record order nor anchor inventory/positions/classification/dictionary.

Declared controls are identity comma, comma-to-space, repeated-space collapse, truncate input before deleting comma, and reversed complete-weight order. Source reports show which controls are actually distinguished. Commas beyond eight emitted bytes do not add informative comma coverage.

## Source results

| Source | Records / admitted | Anchors / admitted / exact | Adjacent admitted pairs / ordered | Informative commas / spaces |
|---|---:|---:|---:|---:|
| Reused Vatican `VA01` | 48 / 46 | 3 / 3 / 3 | 43 / 43 | 1 / 1 |
| Reused Monaco `MO00` | 286 / 238 | 18 / 15 / 15 | 213 / 213 | 8 / 10 |
| Reserved French `FR5D` | 312 / 132 | 20 / 12 / 12 | 84 / 84 | 7 / 9 |
| **Total** | **646 / 416** | **41 / 30 / 30** | **340 / 340** | **16 / 20** |

In the reserve, informative admitted anchors include `ACCATES, CHEMIN DES`, `CROUES, CHEMIN DES`, `GARE, CHEMIN DE LA`, `MAIRIE, PLACE DE LA`, `MOULIN, CHEMIN DU`, `PESTE, RUE DE LA` and `TOURON, CHEMIN DU`. Other anchors and records are retained as explicit unsupported cases; their key mismatches are not silently included as successful candidate tests.

| Control | Vatican key mismatches | Monaco key mismatches | Reserved key mismatches |
|---|---:|---:|---:|
| Identity comma | 1 | 8 | 7 |
| Comma → space | 1 | 7 | 6 |
| Truncate input first | 1 | 8 | 7 |
| Collapse repeated spaces | 0 | 0 | 0 |

Reverse order fails **36 / 195 / 66** admitted adjacent comparisons; **43 total duplicate-weight ties** agree under both directions. Repeated-space collapse has no discriminating source key case. The candidate's no-collapse behavior is implemented and synthetically controlled, but that contextual rule is not independently established by informative source prefixes.

Discovery anchor prefixes informatively contain letters `ABCDEFGHILMNOPRSTUVXY`; reserve prefixes contain `ABCEFGHILMNOPRSTUVZ`. **J/K/Q/W are absent from informative prefixes in both cohorts**, and D/X/Y have discovery-only prefix coverage. The declared uppercase family is a candidate domain; these source observations do not independently prove every letter/context in every new text. Complete weights agreeing with source order do not uniquely identify the vendor comparator, especially beyond the stored eight-byte prefix.

The first rejected byte in the 180 excluded reserve records is either hyphen (169 records) or apostrophe (11). The two Vatican exclusions contain a period or apostrophe. Monaco exclusions include hyphens, digits, periods, apostrophe and Ü. These are first-rejection counts, not complete inventories of all occurrences. No rule for an excluded byte was tuned from these records.

## Bounded rename constraints

The exact [v26 Vatican record-1 edit](STREET-EDIT-CURRENT.md) retains explicit class codes, record order, source metadata, anchors and keys. Under the fixed candidate, original and appended text remain between immediate neighbors and bracketing anchors **0 / 16**. Both bracketing key bytes reconstruct exactly from their unchanged text; the normalized edited text is `CENTRO DEL BOSCO VIALE EXTENSION`.

[The executable candidate constraint](../../work/street_search.py) refuses anchor renames, unsupported bytes anywhere in relevant text, unmatched bracketing keys and ordering crossings. It reports candidate bounds passed while retaining **`vendor_search_proven=False` / `export_allowed=False`**. The independent raw implementation recomputes the same edit constraints. This narrows the earlier raw-byte-only diagnostic; it supplies no search engine/device readback or proof of text/class/opaque-metadata independence.

## Independent verification and tests

[The producer](../../work/street_search_probe.py) uses frozen source text/association parsing, evaluates the fixed candidate and saves exact source street bytes. [The raw verifier](../../work/verify_street_search.py) imports neither the candidate, producer nor Python name decoder. It rereads source sections/vector contexts, independently walks full name storage, validates logical input/anchor ownership and computes every key/trace/coverage/order/control/edit result.

[Native Swift](../../work/StreetSearchAudit.swift) independently reads source sections from the ISO, decodes all names with the native reader, resolves each anchor pointer to exactly one prefix-reset name, and independently implements the restricted candidate/controls. Raw, native and producer agree on every source text, ordinal, key byte, trace and outcome. A reserved gate failure would preserve a stop; no replacement reservation is implemented.

[Sixteen tests](../../work/test_street_search.py) cover comma deletion and space preservation, delete-before-truncate, complete weights/traces, strict whole-text unknown/suffix refusal, empty/invalid inputs, admitted versus unsupported ownership, missing informative coverage, wrong keys, inversions/ties, local rename bounds, native analysis tampering and unconditional export refusal. One initial bounds test used `AAA` above anchor `A A`, which correctly remained inside bounds; it was corrected to an actually crossing `A` fixture before source trials. Native synthetic controls independently test truncation, padding, repeated spaces, unknown suffixes and order/equality.

[Seven end-to-end controls](../../work/street_search_controls.py) mutate a predicted key, trace, pair order, informative count, vendor-comparator claim, native anchor ordinal or aggregate admission flag. Native report hashes are recomputed; each raw verification reaches its intended check, refuses and writes no result. Caller-supplied export flags cannot override [the unconditional guard](../../work/street_search.py).

## Evidence and reproduction

[Compact evidence](../../work/street-search-v27-evidence.json) records **127 implementation/audit/test hashes**, **41 new output hashes** and **418 unchanged prior output hashes**, plus all source/coverage/control results and the freeze. Previous production/member/UI results are hash-rechecked; no app UI or device test was repeated. Source MD5 verification remains mandatory.

Retain frozen files and use fresh output paths from the repository root:

```sh
python3 -m unittest discover -s work -p 'test_*.py'
work/ntg-street-search-v27-audit --selftest
python3 work/street_search_probe.py mbndvdca-entg1v19_valid.iso outputs/street-search-v27/headers.json discovery outputs/street-search-v27-replay/discovery
work/ntg-street-search-v27-audit mbndvdca-entg1v19_valid.iso outputs/street-search-v27/headers.json outputs/street-search-v27-replay/discovery/report.json outputs/street-search-v27-replay/discovery/native.json
python3 work/verify_street_search.py mbndvdca-entg1v19_valid.iso outputs/street-search-v27/headers.json outputs/street-search-v27-replay/discovery/report.json outputs/street-search-v27-replay/discovery/native.json outputs/street-search-v27-replay/discovery/independent.json
python3 work/street_search_controls.py mbndvdca-entg1v19_valid.iso outputs/street-search-v27/headers.json outputs/street-search-v27-replay/discovery/report.json outputs/street-search-v27-replay/discovery/native.json outputs/street-search-v27-replay/refusal
```

For reserved replay, use `reserved` and its own new destination, then repeat native/raw checks. The original 616-input freeze is checked before reserved source access; replays do not replace it. The native binary was compiled in Swift 5 mode with `Core.swift`, `Geometry.swift`, `Attributes.swift`, `Costs.swift`, `Names.swift`, `Directory.swift` and `work/StreetSearchAudit.swift`, using `work/swift-cache-parity`. Changed implementations require a separate declared follow-up and binary.

## Next work

Integrate only the restricted anchor-key storage inverse into a separately declared standalone street generator. Accept explicit anchor ordinals and derive their eight-byte keys from admitted anchor text instead of caller-supplied key bytes. Keep class codes, record order, dictionary and graph context explicit; refuse unsupported anchor text/schema/positions. Independently validate generated key bytes and the complete section recipe/readback with fixed native/raw controls and informative source cases. This remains separate from production member edits: full vendor collation/search behavior, classification/opaque-field independence, FLDB/ISO integrity and device compatibility stay unresolved. POIs, locality punctuation retries, address-count and exact-cost sweeps remain parked.
