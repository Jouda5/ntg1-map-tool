# House-number entry count: bounded source study

September 29, 2026. **Outcome: no count rule established; stop this hypothesis branch.** The study rejects simple explanations of `HAUSNUMMERN` header +36 on header-selected source examples. The [address-edit contract](ADDRESS-EDIT-CONTRACT.md) stays blocked and the ordinary repacker remains unchanged-only.

## Selection before record interpretation

[house_count_select.py](../../work/house_count_select.py) admitted the verified ISO through nine vendor MD5 payloads, scanned section/header information for detailed `_1.xac` members, and inventoried **2,779 valid version-5 house headers**. No address record payload was read by the selector.

Eight header-entry bands were declared: 0, 1, 2, 3–8, 9–32, 33–128, 129–512 and 513–2,048. Within each band, members were ordered by house-section byte size and filename. The first two were discovery; the third was reserved. Vatican and Monaco were excluded from that ranking and added as reused regressions. There were no eligible zero-entry sections, leaving **14 discovery, seven reserved and two regression members**. Section sizes range from 120 to 4,604 bytes; together they contain 21,888 bytes and 2,087 indexed street records.

The [frozen selection](../../work/house-count-selection-v9.json) records every header, source location, ordering rule, hypothesis and control before record access. “Reserved” means held back within this experiment; earlier whole-disc reader work may have encountered these members. This is not a claim of historically untouched data or a representative random sample.

| Entry band | Discovery | Reserved |
|---|---|---|
| 0 | None eligible | None |
| 1 | DE8H, DE8I | GR1Z |
| 2 | IR0L, BA0K | AB06 |
| 3–8 | FI3B, AU1Q | CS0S |
| 9–32 | HR0N, DE5T | CS12 |
| 33–128 | MK08, CS0V | GR0T |
| 129–512 | LV06, LT07 | GR2O |
| 513–2,048 | HU11, EE0B | SP4N |

Member abbreviations mean `ED722_<code>_1.xac`. VA01 and MO00 are the additional regressions.

## Finite hypotheses and results

[The probe](../../work/house_count_probe.py) evaluated the seven frozen v8 definitions and nine additional structural/uniqueness definitions. All 23 sections parse completely under the existing grammar: **zero rejected records, 2,487 groups**. Rejected records would have prevented scoring that member; they are never silently omitted from a count prediction.

| Candidate meaning of header +36 | Matches: discovery + regression (16) | Matches: reserved (7) |
|---|---:|---:|
| Address groups | 5 | 2 |
| Nonempty side descriptors | 12 | 6 |
| Reference occurrences | 0 | 3 |
| Side/reference pairs | 1 | 2 |
| Expanded side numbers per group | 5 | 1 |
| Distinct numbers per street and side | 5 | 1 |
| Distinct numbers per street | 5 | 1 |
| Sides whose low two shape bits are nonzero | 10 | 5 |
| Shape slots: shape 0 → 0, 1 → 1, 2/3 → 2 | 5 | 1 |
| Explicit scalar endpoints (derived sides excluded) | 5 | 2 |
| Serialized side bytes | 4 | 1 |
| Distinct `(street, side, number, block, word)` tuples | 1 | 1 |
| Distinct `(street, block, word)` targets | 0 | 3 |
| Distinct `(street, side, block, word)` for nonempty sides | 1 | 2 |
| Nonempty sides plus excess references per group | 1 | 2 |
| Distinct `(street, side, nibble, raw side bytes)` | 10 | 4 |

No candidate survives discovery/regression or the reserved set. Numeric counts use supported reader number semantics; unknown sides do not invent numeric values. GR2O contains seven nibble-9 modifiers and Monaco contains two nibble-8 fields. Syntactically accepted zero records remain included in group/reference counts; these are count observations, not a claim that their computed references are valid road links.

## Small counterexamples and the stop decision

| Member | Header +36 | Nonempty sides | Unresolved side forms | Exact `00 00` records |
|---|---:|---:|---|---|
| FI3B (discovery) | 4 | 2 | None | Name ID 17 |
| LV06 (discovery) | 161 | 159 | None | None |
| EE0B (discovery) | 644 | 640 | None | None |
| MO00 (regression) | 940 | 911 | Two nibble-8 sides | Name IDs 6, 256 |
| SP4N (reserved) | 706 | 703 | None | None |

FI3B has only two nonempty indexed records:

- Name ID 16: `D3 8C 8A 77 40 47 00`. Two number-bearing sides, each spanning two numbers under the existing range interpretation.
- Name ID 17: `00 00`, still unassigned.

This suggested a narrow post-discovery diagnostic: count two logical sides for each exact zero record. [The discovery note](../../work/house-count-discovery-note-v9.json) records that calculation and its rejection **before reserved record access**. It explains FI3B's difference but fails LV06, EE0B and Monaco. It was not promoted into the original frozen candidate set, nor adjusted after the reserved results. No further coefficients or exception rules were fitted.

**The useful constraint is that the mismatch also occurs without rejected records, unresolved side forms or zero records.** LV06, EE0B and reserved SP4N disprove the explanation that the count discrepancy is merely caused by those known gaps. Complete grammatical consumption does not establish the header's generation rule. Possible compilation/filtering history or other metadata relationships remain hypotheses; no such meaning is assigned here.

Stop this branch until a discriminating source relationship, compiler/executable trace or device evidence becomes available. Another broad count sweep or a fitted correction would not complete the edit gate. This result does not prove that changing a number alters header +36; it leaves independence unproven.

## Independent verification and tests

[verify_house_count.py](../../work/verify_house_count.py) imports neither the probe nor its metric function. It rereads all 2,779 inventoried source headers, independently reproduces the selection ranking, traverses all 23 selected raw sections and recomputes all 16 metrics, side-form counts, zero-record IDs, small raw records and hypothesis scores. Both source passes verify nine manifest payloads. The raw traversal is separate from the production house reader.

[Eight new tests](../../work/test_house_count.py) cover side/expanded/reference distinctions, descending and derived ranges, unknown forms, exact tuple deduplication, high absolute-address bits, empty records, truncated chains/indexes and the negative control that changing the stored header count does not make the reader validate its meaning. All **317 Python tests pass** (309 previous plus eight). No production reader, writer, Swift code or app UI changed in this study; no additional UI/native build or device test was needed. Historical v7/v8 evidence remains unchanged.

This audit checks count relationships, not road-target validity in the newly selected members. Source-reference checks from the previous Vatican/Monaco milestones retain their own scope.

## Reproduction

```sh
python3 -m unittest discover -s work -p 'test_*.py' -q
python3 work/house_count_select.py mbndvdca-entg1v19_valid.iso outputs/house-count-v9-replay --selection outputs/house-count-v9-selection-replay.json
python3 work/house_count_probe.py mbndvdca-entg1v19_valid.iso outputs/house-count-v9-replay/discovery.json --stage discovery --selection outputs/house-count-v9-selection-replay.json
python3 work/house_count_probe.py mbndvdca-entg1v19_valid.iso outputs/house-count-v9-replay/reserved.json --stage reserved --selection outputs/house-count-v9-selection-replay.json
python3 work/verify_house_count.py mbndvdca-entg1v19_valid.iso outputs/house-count-v9-replay outputs/house-count-v9-replay/independent.json --selection outputs/house-count-v9-selection-replay.json
```

Use new output paths; none is overwritten. Replay evaluates already-published hypotheses and is not a new reserved trial. [Compact evidence](../../work/house-count-v9-evidence.json) pins selection, code/test and output hashes. The [discovery](../../outputs/house-count-v9/discovery.json), [reserved](../../outputs/house-count-v9/reserved.json) and [independent](../../outputs/house-count-v9/independent.json) reports retain every mismatch. Outputs are JSON only; no changed member or image is generated.

## Next independent encoder work

The follow-up [locality structure/text study](LOCALITY-NAMES.md) is complete: the explicit global dictionary relationship and supported fields reconstruct on three selected sections. The key trial subsequently found a reserved failure; the delimiter follow-up lacked informative reserved symbols; the [tail inverse](LOCALITY-TAIL.md) is now integrated; the [text-derived tail milestone](LOCALITY-TAIL-ORDER.md) is integrated; the [v16 anchor positional generator](LOCALITY-ANCHOR-POSITIONS.md) is now integrated; the [v17 standalone locality encoder](LOCALITY-SECTION-GENERATION.md) is complete; current work moves to standalone street generation; see the [plan](IMPLEMENTATION-PLAN.md). Address-count and edit admission remain parked separately, and POI work stays parked. Historical code is retained in `outputs/pre-locality-v10-sources/` after shared repacker code changed.
