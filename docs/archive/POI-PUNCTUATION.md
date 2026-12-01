# Analysis 0.32 — POI search punctuation

September 23, 2026. **The scoped search candidate now reproduces all 2,554 anchors across 40,629 records.** Opening-parenthesis deletion resolves the retained `ELTEN (AS)` discrepancy. Ampersands and slashes produce spaces; adjacent spaces remain separate. These rules are implemented in a new analysis decoder/key primitive, not a complete search-index writer or a viewer change.

## Observation and reservation

Analysis [0.31](POI-TEXT-KEYS.md) retained `ELTEN (AS) → ELTEN AS`. Its closing parenthesis falls beyond the eight-byte output prefix, so it cannot distinguish closing-parenthesis identity from deletion. The new study compared deletion, spacing and context-dependent whitespace handling while preserving display text separately.

The [selection](../../work/name-selection-v32.json) was written before inspecting any new compressed contents. For each of DE and AU, sort level-1 POI tables with at least 2,000 names by `(declared_names, member)`, excluding v31 tables. Take the first eight, alternating discovery and reserved:

| Country | Discovery | Reserved |
|---|---|---|
| DE | DE5U, DE56, DE32, DE5A | DE2U, DE6U, DE1H, DE2B |
| AU | AU0Q, AU1P, AU00, AU0Z | AU13, AU08, AU01, AU0H |

Names abbreviate `ED722_<code>_1.xac`. All 17 v31 tables are regression here, including DE7Z. Reservation concerns compressed-content use in this experiment: the integration's whole-disc readers already processed these members, so they are not globally untouched data.

The existing [exporter](../../work/NameKeyFixtureExport.swift) reverified all nine source-manifest payloads and exported the 16 selected sections. The [manifest](../../outputs/name-key-fixtures-v32/manifest.json) records source identity, selection hash and section hashes. Reserved bytes were exported and hashed without decoding or inspecting their contents until after the [freeze](../../work/poi-punctuation-freeze-v32.json). No source image was modified.

## Decoded distinctions and their scope

The [candidate](../../work/poi_punctuation_probe.py) preserves v31 byte enumeration and search weights, adding:

| Input byte | Search output | Discovery / regression / reserved contributing occurrences |
|---|---|---|
| `28` (`(`) | empty | 5 / 1 / 0 |
| `26` (`&`) | `20` (space) | 2 / 0 / 4 |
| `2F` (`/`) | `20` (space) | 2 / 0 / 0 |

Each punctuation replacement happens before the existing eight-output-byte truncation and NUL padding. Existing spaces are preserved; there is no whitespace collapse. Display text and Unicode mappings are unchanged.

Discriminating examples, with the absolute ISO address of the eight-byte anchor key:

| Cohort / member / ordinal | Source name | Stored key, hex | ISO address |
|---|---|---|---:|
| Regression DE7Z / 0 | `ELTEN (AS)` | `45 4C 54 45 4E 20 41 53` | 2,642,258,204 |
| Discovery DE5U / 48 | `SIXT (HAMBURG NORDERSTEDT) GUTENBERGRING` | `53 49 58 54 20 48 41 4D` | 2,566,010,020 |
| Discovery DE5U / 1296 | `CUP & CINO` | `43 55 50 20 20 20 43 49` | 2,566,010,956 |
| Discovery AU0Z / 2688 | `RAMSAU/ZILLERTAL ARENA` | `52 41 4D 53 41 55 20 5A` | 2,190,216,132 |
| Reserved AU08 / 1392 | `B&C LOUNGE` | `42 20 43 20 4C 4F 55 4E` | 2,163,843,252 |
| Reserved DE2B / 2000 | `FIT & FUN` | `46 49 54 20 20 20 46 55` | 2,437,943,540 |

`CUP & CINO` rules out both ampersand deletion and whitespace collapse. The reserved `B&C LOUNGE` independently distinguishes spacing from deletion when the ampersand has no neighboring spaces. Source hyphen examples such as `GRUND- UND… → GRUND  U` also reject whitespace collapse.

Opening-parenthesis deletion has discovery/regression evidence only. All six informative examples have a preceding space; behavior in other contexts is untested. Slash spacing has two discovery observations and no reserved one. **Neither rule gains new source validation from the reserved cohort's overall pass.** Closing-parenthesis identity and deletion give identical predictions in every cohort; its treatment remains unidentified.

## Results and negative controls

| Cohort | Records | Logical fields | Compressed bytes | Scoped exact keys / anchors |
|---|---:|---:|---:|---:|
| Eight discovery tables | 18,627 | 110,647 | 466,943 | 1,167 / 1,167 |
| Seventeen regression tables | 2,458 | 13,702 | 51,704 | 162 / 162 |
| Eight reserved tables | 19,544 | 116,199 | 502,223 | 1,225 / 1,225 |
| Total | 40,629 | 240,548 | 1,020,870 | 2,554 / 2,554 |

All streams consume exactly their declared size, and every anchor lands on its sixteenth record with zero name-prefix reuse. Reports retain raw anchor/name bytes, addresses, original-position contribution traces, every negative-control prediction and a digest of every logical field and boundary.

| Candidate / negative control | Discovery exact | Regression exact | Reserved exact |
|---|---:|---:|---:|
| Frozen v31 | 1,158 | 161 | 1,221 |
| Only add opening-parenthesis deletion | 1,163 | 162 | 1,221 |
| Scoped v32 | 1,167 | 162 | 1,225 |
| Delete `(`, `&` and `/` | 1,163 | 162 | 1,221 |
| Replace all three by spaces | 1,162 | 161 | 1,225 |
| Scoped v32 plus collapse adjacent spaces | 1,164 | 162 | 1,220 |
| Scoped v32 plus delete `)` | 1,167 | 162 | 1,225 |

The equal last row is an unresolved ambiguity, not evidence for closing-parenthesis deletion. There was one reserved trial, with no subsequent rule tuning or cohort expansion.

Digit contributions now cover 0–9 across the combined source cohorts. Discovery contributes 0, 1, 2, 3, 4, 5, 7; reserved contributes 0, 1, 2, 3, 4, 6, 7, 8, 9. Digit 5 has no new reserved observation. The existing digit-weight candidate was unchanged; this does not establish sorting, other characters or a full collation table.

One display field remains explicitly unsupported: DE5A ordinal 1514, name bytes `4A454E53454E532042D846485553` (`JENSENS B<D8>FHUS`). Byte `D8` occurs at name position 9 and the record is not an anchor. No Unicode or search mapping is assigned from its appearance. This is separate from the successful key checks.

## Verification and durable evidence

- [Independent verifier](../../work/verify_poi_punctuation.py): imports no candidate parser or key generator; reuses the frozen independent whole-stream token expander. It rereads all 33 source sections, reconstructs records/fields, checks field digests and boundaries, and independently computes all seven key candidates, traces, coverage counts and unresolved display fields.
- [Verification report](../../outputs/poi-punctuation-verification-v32.json): passes all 40,629 records, 240,548 fields, 1,020,870 compressed bytes and 2,554 anchors.
- [Durable compact evidence](../../work/poi-punctuation-evidence-v32.json): source-addressed discriminating examples, unknown field, contribution counts and report hashes. Full reports: [discovery](../../outputs/poi-punctuation-discovery-v32.json), [regression](../../outputs/poi-punctuation-regression-v32.json), [reserved](../../outputs/poi-punctuation-reserved-v32.json).
- [Eight focused tests](../../work/test_poi_punctuation_probe.py): deletion versus spacing, preserved repeated spaces, display separation, closing-parenthesis ambiguity, expansion/truncation, original trace offsets, unsupported bytes and padding. All **138** Python work tests pass; independent frozen v29/v30/v31 verifiers still pass, retaining their historical discrepancies.

No production app code changed, so no new app build or hardware result is claimed. The existing v29–v31 source and evidence remain unchanged.

## Stop and next work

This bounded task ends with new source-supported rules and explicit coverage limits. Phase 4 remains incomplete. Before extending these rules, reserve new tables and seek informative prefixes for closing parentheses, opening parentheses in another context, and slashes. Do not treat the current 33 tables as fresh validation or choose rules from characters beyond the eight-byte output prefix. Independent spelling evidence for `D8`, remaining short/global POI road references and the restricted repacker are separate tasks.

The primitive can reproduce the observed search prefixes; it does not yet generate sort order, dictionaries, all search-index structures, new entity references or a replacement map.

## Reproduction

From the repository root, with the existing frozen fixtures:

```sh
python3 work/poi_punctuation_probe.py discovery outputs/poi-punctuation-discovery-v32-replay.json
python3 work/poi_punctuation_probe.py regression outputs/poi-punctuation-regression-v32-replay.json
python3 work/poi_punctuation_probe.py reserved outputs/poi-punctuation-reserved-v32-replay.json
python3 work/verify_poi_punctuation.py outputs/poi-punctuation-verification-v32-replay.json
python3 -m unittest discover -s work -p 'test_*.py'
```

The verifier checks the canonical frozen reports; replaying them is not fresh validation. All report writers refuse overwrite. To recreate missing selected fixtures, the existing export command is:

```sh
work/ntg-name-keys mbndvdca-entg1v19_valid.iso work/name-selection-v32.json outputs/name-key-fixtures-v32
```

Exporter build instructions are in [0.31](POI-TEXT-KEYS.md#reproduction). Freeze hashes bind the original fixture bytes, including source path identity; a different export location or source identity must not silently replace that evidence.
