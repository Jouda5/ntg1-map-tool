# Analysis 0.30 — POI field bitmap and name-prefix storage

September 18, 2026. **The revised byte-stream candidate enumerates every declared POI record in Monaco, Vatican and a reserved Austrian table: 686 records, 3,810 logical fields and 13,494 compressed bytes.** All 45 anchor addresses resolve. Forty-four anchor keys match the frozen punctuation rule; one Austrian key remains unresolved. Character encoding, external entity IDs and general POI semantics are not complete.

This is the next bounded task from [0.29](NAME-STREAMS.md), not a fresh cost search. The original source and v29 algorithms/reports remain unchanged.

## Reservation and provenance

[name-selection-v30.json](../../work/name-selection-v30.json) declares the alternatives before discovery: new metadata could add fields, or change record/text modes. Monaco is discovery after v29's rejection; Vatican is regression.

[NameReservationExport.swift](../../work/NameReservationExport.swift) rechecks all nine vendor-manifest payloads, inventories headers of 2,812 LOCAL POIS sections, then chooses the smallest level-1 table with at least 100 records outside Monaco/Vatican, breaking ties by member name. This chooses **ED722_AU0N_1.xac**, 100 records / 2,141 compressed bytes. Only declared counts/sizes select the reservation. The raw fixture is saved without inspecting its compressed contents before the grammar freeze.

The [reservation manifest](../../outputs/name-reservation-v30/manifest.json), [header inventory](../../outputs/name-reservation-v30/inventory.json), and [raw fixture](../../outputs/name-reservation-v30/reserved.json) retain the source addresses and hashes. Reserved section SHA-256: `e4b1805f1f4e314787c0ed1b5c7643f11ed433ac5033224ae6ba776fee56a98f`. Structural/geometry use in earlier audits is possible; the reservation concerns this session's compressed-content use, not globally untouched data.

The [freeze](../../work/poi-metadata-freeze-v30.json) binds the algorithm, framing dependency, exporter, selection, discovery/regression reports and reserved fixture. The reserved trial ran once without changing that algorithm afterward.

## New storage rules

Each two-byte metadata pair has distinct roles:

| Byte/bit | Supported storage interpretation | Semantic limit |
|---|---|---|
| First byte, `01` | One terminated field | Postcode candidate |
| First byte, `02` | One terminated field | Locality candidate; this bit is always present in these tables |
| First byte, `04` | One terminated field | Street candidate |
| First byte, `08` | One terminated field | House-number candidate |
| First byte, `10` | One terminated field | Telephone candidate |
| First byte, `20` | Unobserved; rejected | No rule established |
| First byte, `40` | One terminated field | Brand/affiliation-like text |
| First byte, `80` | One terminated field | Opaque text; do not label it as a category or permission |
| Second byte | Number of bytes copied from the previous **terminated name** | Byte count, not a Unicode character count |

The name precedes optional fields, which occur in ascending bit order. Thus `5F 00` has the name followed by six fields. Monaco record zero gives `ADA AV. HENRI DUNANT`, `98000`, `MONTE-CARLO`, `AV. HENRI DUNANT`, `1`, a phone-shaped string, then `ADA`. This supports the additional-field explanation for `08` and `40`; they do not switch the text codec in this scope. Cases lacking postcode or street provide independent field-presence controls, although names assigned to those fields remain semantic candidates.

The second byte solves the previously truncated names: Monaco record one stores prefix count 1 and suffix `VIS AV. D'OSTENDE`, giving `AVIS AV. D'OSTENDE` from the previous name's initial `A`. Record two copies nine bytes (`AVIS AV. `) before its new suffix.

**The terminator participates in prefix reuse.** If the count is `previous name byte length + 1`, the entire terminated name is reused and there are no compressed name bytes for this record. Monaco record 167 stores prefix 12 after the eleven-byte `DES MOULINS`; its stream begins immediately with the postcode. The first prefix trial failed here because it incorrectly read that postcode as a name. The corrected rule explains 22 whole-name reuse cases and restores every later record and anchor boundary.

V29's token/literal grammar remains: codes `06..FF` expand their first-NUL dictionary fragment, `01` copies a literal byte, `03` followed by a byte length copies a literal run, and `02` terminates a field. The new parser preserves bytes above ASCII without guessing a character set. For example, `RESIDENCE A QIET<DC>DINE` is the actual escaped byte display; it is not silently corrected to a modern spelling.

## Anchors and exact results

All three tables place one anchor at each ordinal `0,16,32,...`, and each corresponding metadata prefix is zero. These independently stored offsets agree with every predicted restart boundary.

For the source-observed ASCII key subset, delete period, comma and apostrophe, replace hyphen with space, then take up to eight bytes. This explains Monaco's `ADA AV H`, `LITALIA ` and `SAINT NI` keys without changing the stored text. It is a scoped search-key rule, not a general collation algorithm.

| Cohort | Records | Logical fields | Compressed bytes consumed | Anchor offsets | Matching keys | Whole-name reuse |
|---|---:|---:|---:|---:|---:|---:|
| Monaco discovery | 579 | 3,194 | 11,279 / 11,279 | 37 / 37 | 37 / 37 | 22 |
| Vatican regression | 7 | 30 | 74 / 74 | 1 / 1 | 1 / 1 | 0 |
| AU0N reserved | 100 | 586 | 2,141 / 2,141 | 7 / 7 | 6 / 7 | 0 |
| Total | 686 | 3,810 | 13,494 / 13,494 | 45 / 45 | 44 / 45 | 22 |

Logical fields count reused names; the compressed stream contains 3,788 explicitly terminated fields. This is eligible-record coverage, not a percentage of the DVD decoded.

The new [candidate](../../work/poi_metadata_probe.py) saves raw field bytes, escaped display, token events, field/record offsets, prefix counts, metadata source addresses and unresolved key statuses. Reports: [discovery](../../outputs/poi-metadata-discovery-v30.json), [regression](../../outputs/poi-metadata-regression-v30.json), [reservation](../../outputs/poi-metadata-reserved-v30.json).

## Reserved limit retained without tuning

AU0N ordinal 48 begins `P1 KATSCHBERGH<D6>HE`. Its anchor is `50 E1 20 4B 41 54 53 43`; the frozen candidate produces `50 31 20 4B 41 54 53 43`. The mismatch is at ASCII digit **1**, not at the later non-ASCII byte `D6`. Anchor source offset is section +3,560 / ISO **2,177,883,088**, and its record begins at compressed +993. A digit sort-weight mapping is a new hypothesis, not a rule added from the reservation.

Monaco has three non-ASCII fields and AU0N has 34. Their byte sequences and source ranges are retained in the [observations](../../outputs/poi-metadata-observations-v30.json). Successful byte enumeration does not establish how those bytes should be rendered. Bit `80` also remains opaque: values include digits and `$2=0`, so a simple numeric-category interpretation would lose information.

No general street grammar, external POI entity-ID mapping, coordinates or categories were added. Ordinals remain ordinals. The viewer was not changed, and Phase 4B/4C are not marked complete.

## Verification and negative controls

[verify_poi_metadata.py](../../work/verify_poi_metadata.py) imports neither the new candidate nor its framing module. It re-reads all three raw sections from the ISO, verifies frozen hashes, expands each whole stream into fields before record grouping, then independently applies the metadata/prefix rule. It reproduces all 686 records, 3,810 logical fields, 45 anchor boundaries and the same one unresolved key. The [verification report](../../outputs/poi-metadata-verification-v30.json) records source/report hashes and counts. This is independent arithmetic/parser verification, not device validation.

Retained diagnostic trials show why weaker candidates fail: ASCII-only expansion stops at Monaco ordinal 119; treating every record as a newly stored name stops at ordinal 167; plain name prefixes do not reproduce punctuation-normalized anchors. `name-metadata-discovery-v30-initial.json` records an initial Python runtime incompatibility (`int.bit_count` unavailable), **not** a format counterexample; it contributes no evidence.

Eleven [new focused tests](../../work/test_poi_metadata_probe.py) cover prefix and complete-name reuse, all supported field bits, unknown metadata and its source address, invalid prefixes, non-ASCII preservation, anchor text/boundaries/restarts, literal controls, truncation and trailing bytes. The full Python suite passes **119 tests**. The Swift exporter compiled and completed verified-source selection; production Swift was unchanged.

Independent visible-text support remains selective: Monaco's official tourism sources use [Musée du Vieux Monaco](https://cvb.visitmonaco.com/fr/lieu/monuments-musees-musees/332/musee-du-vieux-monaco) and [Jardin Japonais](https://www.visitmonaco.com/Documents-Site/MONACO%20ACCESSIBLE.pdf), corresponding to decoded ordinals 144 and 32 after case/accent/article comparison. This does not verify every historical business, address, telephone or entity association. These sources did not select the grammar.

## Handoff

This bounded session establishes a field-bitmap/prefix storage rule with a separate reserved byte-enumeration check. Its remaining key failure is explicit; the frozen parser must not be tuned against AU0N while calling it fresh validation.

**Next scheduled task: Phase 5A, the restricted no-change member repacker.** Reconstruct known structures of a verified small member, inventory and preserve opaque ranges, compare every byte, and reject mutations or moves with unknown dependencies. This can proceed while text semantics remain incomplete.

For a later names session, AU0N is now discovery/regression data. The concrete source question is the `31 → E1` search-key discrepancy and the independent character-set/POI-ID mapping; reserve another appropriate table before selecting a rule. Do not conflate search weights with rendered characters, or bit `80` with a numeric category.

## Reproduction

Run from the repository root; evidence commands refuse overwrites:

```sh
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Names.swift work/NameReservationExport.swift -o work/ntg-name-reservation
work/ntg-name-reservation mbndvdca-entg1v19_valid.iso outputs/name-reservation-v30
python3 work/poi_metadata_probe.py outputs/name-fixtures-v29/ED722_MO00_1.xac.pois.json outputs/poi-metadata-discovery-v30.json
python3 work/poi_metadata_probe.py outputs/name-fixtures-v29/ED722_VA01_1.xac.pois.json outputs/poi-metadata-regression-v30.json
python3 work/poi_metadata_probe.py outputs/name-reservation-v30/reserved.json outputs/poi-metadata-reserved-v30.json
python3 work/verify_poi_metadata.py
python3 -m unittest discover -s work -p 'test_*.py'
```

Use new output identities for reruns. The frozen verifier intentionally addresses the original evidence; replaying the commands does not create a fresh reservation.
