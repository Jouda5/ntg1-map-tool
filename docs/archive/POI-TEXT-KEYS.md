# Analysis 0.31 — displayed characters and POI search weights

Started September 18 and completed September 22, 2026. **The Austrian `P1` discrepancy is resolved by a separate digit search weight. Four observed non-ASCII display bytes now have independently supported character mappings.** The frozen candidate reproduces 161 of 162 keys across 2,458 records, including 59 of 60 keys in seven newly reserved tables. One parenthesis counterexample is retained; external POI identity mapping remains open.

This follows the user's request to continue unresolved decoding rather than the independently scheduled repacker. V29/v30 algorithms and evidence remain unchanged. No ISO or production viewer code was modified.

## Selection before discovery

The [selection](../../work/name-selection-v31.json) uses the existing POI header inventory. For each prefix AU, DE, FR, CZ, SP, PO and SW, sort level-1 tables with at least 100 records by declared count then filename, excluding the previously inspected AU0N. The first table is discovery and the second is reserved. No new compressed contents or dictionaries were inspected before selection.

| Prefix | Discovery | Records | Reserved | Records |
|---|---|---:|---|---:|
| AU | AU1R | 121 | AU0J | 143 |
| DE | DE1D | 177 | DE7Z | 194 |
| FR | FR0H | 106 | FRAH | 111 |
| CZ | CZ0K | 144 | CZ17 | 154 |
| SP | SP1Y | 100 | SP0H | 106 |
| PO | PO23 | 105 | PO0H | 107 |
| SW | SW0K | 102 | SW1R | 102 |

Names abbreviate `ED722_<code>_1.xac`. The [exporter](../../work/NameKeyFixtureExport.swift) reverified all nine manifest payloads and exported raw POI sections with member/section hashes and addresses. The [manifest](../../outputs/name-key-fixtures-v31/manifest.json) binds the fixtures. Prior structural/geometry audits may include these tiles; reservation concerns compressed-content use in this session, not globally untouched data.

The [freeze](../../work/poi-text-freeze-v31.json) binds the candidate, dependencies, fixtures, discovery/regression results and independent spelling evidence. Seven reserved tables were opened only afterward. The candidate was not amended from their failure.

## Two different transformations

The [new decoder layer](../../work/poi_text_probe.py) retains v30 byte enumeration and separates display from search-key generation:

| Stored byte | Display character | Search output |
|---|---|---|
| `C4` | Ä | `41 45` (`AE`) |
| `C5` | Å | `5B` (`[`, a search weight) |
| `D6` | Ö | `4F 45` (`OE`) |
| `DC` | Ü | `55 45` (`UE`) |
| `30..39` | ASCII digits 0–9 | Candidate weights `E0..E9` |

Thus the stored name `P1 KATSCHBERGH<D6>HE` displays as `P1 KATSCHBERGHÖHE`, while its search prefix contains `50 E1`, not `50 31`. Rendering `E1` as a character would confuse a search weight with source text.

The key algorithm deletes period, comma and apostrophe, replaces hyphen with space, applies the table above, **then** takes eight output bytes and NUL-pads short keys. Expansion must precede truncation: an `Ä` at the eighth output position contributes only the first byte of `AE` to the stored eight-byte key. Other printable ASCII bytes are retained by this candidate. Unknown contributing bytes fail explicitly; unsupported display bytes produce a null text value and a visible `<XX>` escape rather than a guessed character.

Source examples include `B<DC>CHEREI... → BUECHERE`, `<C4>LVDALENS... → AELVDALE`, `GR<D6>VELSJ... → GROEVELS`, and `HEDEG<C5>RDEN... → HEDEG[RD`. These distinguish digraph expansion and a special sorting weight from simply stripping accents.

### Independent display evidence

The four Unicode identifications have independent spelling support: [Älvdalens municipal library](https://www.alvdalen.se/uppleva-och-gora/bibliotek.html), [Fulufjällsgården](https://www.visitdalarna.se/boende/anlaggning/stf-fulufjallsgarden), [STF Grövelsjön Fjällstation](https://www.svenskaturistforeningen.se/boende/stf-grovelsjon-fjallstation/) and the library association's [Pfarrbücherei Riezlern listing](https://bvv.bvoe.at/bibliotheken-und-spielotheken-vorarlberg). The [evidence file](../../work/poi-display-evidence-v31.json) links those spellings to the source byte cases.

This supports the four observed byte-to-character pairs, not every historical spelling or entity. These values are compatible with several familiar encodings; **a complete code page has not been identified**. No external spelling was used to rewrite the source, including unusual Monaco names.

## Results and actual rule coverage

| Cohort | Records | Logical fields | Compressed bytes consumed | Exact keys / anchors |
|---|---:|---:|---:|---:|
| Seven new discovery tables | 855 | 4,817 | 18,343 / 18,343 | 57 / 57 |
| Seven reserved tables | 917 | 5,075 | 19,867 / 19,867 | 59 / 60 |
| Vatican, Monaco, AU0N regression | 686 | 3,810 | 13,494 / 13,494 | 45 / 45 |
| Total | 2,458 | 13,702 | 51,704 / 51,704 | 161 / 162 |

Every record/field boundary and all 162 anchor offsets agree. Every text byte observed in these tables is covered by ASCII plus the four display mappings; no field has an unresolved display byte in this scope. This does not independently validate the real-world meaning of every field, or establish the complete DVD character set.

Reports retain all rendered text alongside raw bytes, source offsets and per-byte key traces: [discovery](../../outputs/poi-text-discovery-v31.json), [reservation](../../outputs/poi-text-reserved-v31.json), [regression](../../outputs/poi-text-regression-v31.json).

Discovery keys directly exercise digit inputs **1, 2, 4, 5**, and all four letter weights. Reserved keys exercise digit **1**, `C4` and `D6`; they do **not** independently test `C5`, `DC`, or every digit. The formula for all ten digits is a frozen candidate with this limited source coverage. Synthetic tests covering 0–9 do not turn the unobserved digits into source-validated rules.

## Retained reserved failure

DE7Z ordinal zero stores `ELTEN (AS)`. Its key is `ELTEN AS`; the frozen candidate predicts `ELTEN (A`. The anchor is section +5,924 / ISO **2,642,258,204**, and the record occupies compressed bytes `[0,8)`.

Deleting an opening parenthesis is a new explanation of this counterexample, not a validated rule for all punctuation or parentheses. The closing parenthesis lies beyond this eight-byte key's informative prefix, so this observation does not identify its treatment. The original failure stays in the report and in a negative-control test. DE7Z is now discovery/regression data for any follow-up.

## Bounded global-table check

After freezing and testing the candidate, a separate source-association check exported `ZF-TOKEN` and `ZF-LTMAP` from `ED722.xah`, using [NameSourceTables.swift](../../work/NameSourceTables.swift). Their names suggested a possible table-driven explanation; names alone are not evidence of one.

The [raw export](../../outputs/name-global-tables-v31.json) and [observations](../../outputs/name-global-table-observations-v31.json) retain exact source bytes. `ZF-LTMAP` is 528 bytes, with a header value 248 and 248 two-byte words after section offset 32. It does not fit the simple hypothesis of a directly indexed 256-entry character map, and its word at index `31` does not give `E1`. Indirect or unrelated meanings remain unassigned. `ZF-TOKEN` is dictionary-shaped, but no source-defined collation algorithm was established. Neither table changed the frozen key rule.

## Verification

[verify_poi_text.py](../../work/verify_poi_text.py) imports no candidate parser. It re-reads all 17 sections from the ISO, checks fixture/freeze hashes, expands whole compressed streams, independently groups metadata-selected fields and terminated-name prefixes, then reproduces every raw field, display value, key and source anchor offset. The [verification report](../../outputs/poi-text-verification-v31.json) confirms **2,458 records, 13,702 logical fields, 51,704 bytes and the same one key failure**. A verifier pass means the evidence reproduces, not that the failure disappeared.

Eleven [new tests](../../work/test_poi_text_probe.py) cover digit display versus weights, the original Austrian failure, all four letter pairs, expansion before truncation, padding, punctuation, unknown bytes, unknown bytes beyond the key prefix, malformed controls and the retained parenthesis counterexample. The complete Python suite passes **130 tests**. V29/v30 frozen verifiers still pass. Both new Swift exporters compile and complete verified-source exports; production Swift was unchanged.

## Handoff and remaining work

The original `P1` key issue and the four observed non-ASCII display byte assignments are resolved within the stated scope. Character bytes outside that set, general punctuation, bit-7 semantics, street-name controls and external POI IDs remain unresolved. Ordinals are still not established entity IDs, so no map labels were integrated.

Continue the user-directed unresolved-names track with a bounded punctuation/key study: preserve DE7Z as discovery, reserve a new table before choosing a rule, and find source keys that distinguish deletion, spacing and context-dependent handling. Do not infer closing-parenthesis behavior from this truncated example. External POI-ID mapping is a separate source-association task, not something established by correct names. The restricted no-change member repacker remains available independently; costs remain parked.

## Reproduction

Run from the repository root. All evidence outputs refuse overwrite:

```sh
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Names.swift work/NameKeyFixtureExport.swift -o work/ntg-name-keys
work/ntg-name-keys mbndvdca-entg1v19_valid.iso work/name-selection-v31.json outputs/name-key-fixtures-v31
python3 work/poi_text_probe.py discovery outputs/poi-text-discovery-v31.json
python3 work/poi_text_probe.py regression outputs/poi-text-regression-v31.json
python3 work/poi_text_probe.py reserved outputs/poi-text-reserved-v31.json
python3 work/verify_poi_text.py
python3 -m unittest discover -s work -p 'test_*.py'
```

Use new output identities for reruns. Frozen manifests document this run's ordering; replaying them does not create a new untouched cohort.
