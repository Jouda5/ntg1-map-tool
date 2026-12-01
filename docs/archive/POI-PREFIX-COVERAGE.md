# Analysis 0.33 — informative punctuation prefixes

September 23, 2026. **Three source anchors establish omission of a terminal closing parenthesis, including one reserved example.** The frozen v32 candidate plus closing-parenthesis deletion reproduces all **12,804 anchors across 204,436 records**. General deletion and terminal-only deletion remain indistinguishable in this sample. The bounded search for new slash and opening-parenthesis contexts ended without additional informative examples.

This follows [0.32](POI-PUNCTUATION.md). It adds analysis code and source evidence; it does not change the production viewers or establish a complete search-index writer.

## Selection and hypotheses

The [selection](../../work/name-selection-v33.json) was recorded before inspecting new compressed contents. Exclude all 33 v32 tables. For DE, AU, UK and FR independently, sort level-1 POI headers by descending declared record count, then member name. Take the first six, alternating discovery/reserved. Larger tables provide more anchors without selecting from their text.

| Prefix | Discovery | Reserved |
|---|---|---|
| DE | DE4L, DE4G, DE3W | DE3K, DE5X, DE7U |
| AU | AU05, AU09, AU06 | AU1A, AU0V, AU0R |
| UK | UK36, UK49, UK3I | UK4A, UK47, UK1X |
| FR | FRDX, FR2D, FR9A | FR8J, FR9C, FRA4 |

Names abbreviate `ED722_<code>_1.xac`. The 24 new tables contain 163,807 records. All 33 previous tables are regression. Reservation is specific to this experiment: whole-disc readers already processed these members, and AU05 also has prior reader-parity use.

The existing [exporter](../../work/NameKeyFixtureExport.swift) reverified all nine source-manifest payloads. Its [manifest](../../outputs/name-key-fixtures-v33/manifest.json) binds selection and section hashes. Reserved files were exported and hashed as opaque bytes, then decoded only after the [candidate freeze](../../work/poi-prefix-freeze-v33.json).

The fixed questions were closing-parenthesis identity/deletion/spacing, general versus preceding-space-dependent opening-parenthesis deletion, and slash spacing versus identity/deletion. Discovery added terminal-only closing-parenthesis deletion as an explicit rival before freezing. It prevents a terminal observation from being presented as proof of an interior rule.

## New source relationship

| Cohort / member / ordinal | Raw source name | Stored eight-byte key | ISO key address |
|---|---|---|---:|
| Discovery AU09 / 0 | `B7 (AS)` | `42 E7 20 41 53 00 00 00` | 2,165,162,964 |
| Discovery UK36 / 1824 | `AOL (UK)` | `41 4F 4C 20 55 4B 00 00` | 103,907,520 |
| Reserved AU0R / 704 | `OST (P&R)` | `4F 53 54 20 50 20 52 00` | 2,182,326,464 |

These keys expose the closing parenthesis before the output reaches eight bytes. Retaining `29` predicts an incorrect byte; replacing it with a retained `20` space also fails. Deletion predicts the source key and its NUL padding. The reserved example independently checks the result with the existing ampersand-to-space rule inside the parentheses.

**The observed rule is terminal-parenthesis omission.** A general deletion rule is a useful candidate, but all three observed parentheses are at the end of the name. Terminal-only deletion has exactly the same source predictions. Replacement by space followed by terminal-space removal is also not excluded by these three examples. No claim is made about an interior closing parenthesis, unmatched punctuation, or a complete context-independent mapping.

The [analysis primitive](../../work/poi_prefix_coverage.py) exposes the selected candidate as `predict(raw, 'closing_delete')`. Its default `v32` policy remains the unchanged baseline for comparison. Display text retains parentheses and all original bytes.

## Results and actual coverage

| Cohort | Records | Logical fields | Compressed bytes | Selected exact keys / anchors |
|---|---:|---:|---:|---:|
| Twelve discovery tables | 104,291 | 618,095 | 2,862,342 | 6,524 / 6,524 |
| Thirty-three regression tables | 40,629 | 240,548 | 1,020,870 | 2,554 / 2,554 |
| Twelve reserved tables | 59,516 | 351,422 | 1,640,107 | 3,726 / 3,726 |
| Total | 204,436 | 1,210,065 | 5,523,319 | 12,804 / 12,804 |

All declared streams are consumed exactly; every anchor aligns with its sixteenth record and zero prefix reuse. Each logical field, metadata word and record/field boundary is covered by the independently recomputed record digest.

| Policy | Discovery exact | Regression exact | Reserved exact |
|---|---:|---:|---:|
| Unchanged v32 | 6,522 | 2,554 | 3,725 |
| v32 plus delete `)` | 6,524 | 2,554 | 3,726 |
| v32 plus `)` to space | 6,522 | 2,554 | 3,725 |
| v32 plus delete terminal `)` only | 6,524 | 2,554 | 3,726 |
| v32 with opening deletion only after source space | 6,522 | 2,554 | 3,725 |
| v32 with `(` to space | 6,518 | 2,548 | 3,719 |
| v32 with slash identity | 6,522 | 2,552 | 3,725 |
| v32 with slash deletion | 6,522 | 2,552 | 3,725 |

Each control varies the named rule against v32, not against the selected closing-deletion candidate. Thus its unchanged closing-parenthesis failures must not be attributed to a slash or opening-context change.

Contributing target occurrences under the selected candidate:

| Target | Discovery | Regression | Reserved |
|---|---:|---:|---:|
| Opening parenthesis after a source space | 6 | 6 | 7 |
| Opening parenthesis at start or after another byte | 0 | 0 | 0 |
| Closing parenthesis, all terminal | 2 | 0 | 1 |
| Slash | 0 | 2 | 0 |

Full anchor names contain more punctuation: discovery has 44 opening/44 closing parentheses and eight slashes; reserved has 43 opening/43 closing parentheses and 16 slashes. Most are beyond the informative output prefix. None of those suffix occurrences supplies a key-mapping test. All opening parentheses in these anchor names follow a source space, even beyond the prefix.

The new tables contain no unsupported display fields under the existing scoped character mapping. The one D8 display field from v32 remains in regression and remains unresolved. This experiment makes no new Unicode mapping or full code-page claim.

## Verification and evidence

- [Independent verifier](../../work/verify_poi_prefix_coverage.py): imports no candidate code. The frozen v32 verifier rereads all 57 ISO sections and reconstructs fields, boundaries and anchor names. A separate table-driven implementation checks all eight policies, original-byte positions, context classification, coverage counters, failures and cohort membership.
- [Verification report](../../outputs/poi-prefix-verification-v33.json): passes all totals above. A calculation pass does not establish an unobserved punctuation context.
- [Durable evidence](../../work/poi-prefix-evidence-v33.json): all 21 anchors with contributing target punctuation, their raw names, source keys, addresses, alternative predictions, cohort coverage and report hashes.
- Full reports: [discovery](../../outputs/poi-prefix-discovery-v33.json), [regression](../../outputs/poi-prefix-regression-v33.json), [reserved](../../outputs/poi-prefix-reserved-v33.json).
- [Eight tests](../../work/test_poi_prefix_coverage.py): terminal-source examples and rival, padding versus spaces, suffix exclusion, context in original bytes, expansion/truncation, slash controls and unsupported-byte coverage. All **146** work Python tests pass. Frozen v29–v33 file hashes remain intact.

The source image and earlier algorithms/reports remain unchanged. No production app rebuild or hardware validation is claimed.

## Bounded stop and next analysis

The reserved trial is complete; no rule was tuned afterward and no additional tables were selected. Terminal closing-parenthesis omission now has discovery and reserved evidence. General versus terminal-only deletion, non-space opening contexts and independent slash coverage remain open. Stop this prefix-expansion branch until a new independently identified informative source appears; the 57 tables are now reused data.

The next decoder task is a bounded source-association study of **short local POI road references**. Reserve a separate tile before choosing an interpretation. Compare records with two-byte references against fully resolved three-byte controls, retaining raw record offsets, flags and referenced structures. The known failures of block-zero and previous-POI-block interpretations must remain negative controls. Require a source-defined address relationship and exact link-descriptor matches; nearest-road geometry alone does not establish the encoded association. Global POI references and the restricted repacker remain independent tasks.

## Reproduction

From the repository root with the frozen fixtures and canonical reports present:

```sh
python3 work/poi_prefix_coverage.py discovery outputs/poi-prefix-discovery-v33-replay.json
python3 work/poi_prefix_coverage.py regression outputs/poi-prefix-regression-v33-replay.json
python3 work/poi_prefix_coverage.py reserved outputs/poi-prefix-reserved-v33-replay.json
python3 work/verify_poi_prefix_coverage.py outputs/poi-prefix-verification-v33-replay.json
python3 -m unittest discover -s work -p 'test_*.py'
```

All writers refuse overwrite. The verifier checks the canonical reports, not a new cohort. The initial pre-freeze discovery/regression reports are also retained under `outputs/poi-prefix-*-initial-v33.json`; they predate the terminal-only rival and are not the frozen candidate reports. To recreate missing selected fixtures, build the exporter as documented in [0.31](POI-TEXT-KEYS.md#reproduction), then run:

```sh
work/ntg-name-keys mbndvdca-entg1v19_valid.iso work/name-selection-v33.json outputs/name-key-fixtures-v33
```

The original freeze binds exact fixture bytes, including source path identity. A changed source identity must not silently replace the frozen evidence.
