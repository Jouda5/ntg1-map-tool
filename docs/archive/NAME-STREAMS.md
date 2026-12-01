# Analysis 0.29 — a bounded compressed-name attempt

September 18, 2026. **A narrow candidate enumerates the seven Vatican POI records exactly; the reserved Monaco trial rejects unsupported metadata immediately.** This advances text decoding, but does not establish a general name decoder or pass the viewer-label integration gate.

The [approach review](APPROACH-REVIEW.md) supplied the research direction. This session performed a new experiment rather than another geometry/cost search. The source ISO was opened read-only; the production `Disc` admission path checked all nine vendor-manifest payload files before export. No source or production viewer code was changed.

## Selection and evidence

The [selection](../../work/name-selection-v29.json) declares the observation, hypothesis, negative controls, reservation and stopping rule. Header inventory selected Vatican POIs as the smallest table: 7 records / 74 compressed bytes, versus Vatican streets 48 / 186, Monaco streets 286 / 2,015 and Monaco POIs 579 / 11,279.

Both Vatican tables became discovery data. Monaco dictionaries/anchors and both tiles' geometry had historical use; prior naive text experiments have no complete per-table ledger. Therefore **Monaco is a compressed-content reservation for this session, not a claim of never-before-inspected data**. The Monaco POI trial was run once after the [grammar/hash freeze](../../work/name-grammar-freeze-v29.json). Its failure is retained. Monaco street compressed contents were not examined to select or amend the grammar.

[NameFixtureExport.swift](../../work/NameFixtureExport.swift) exports complete raw name sections, section/member SHA-256 hashes, source offsets and production street-ID associations. The [manifest](../../outputs/name-fixtures-v29/manifest.json) records admission and declared sizes. There are four fixture JSON files under `outputs/name-fixtures-v29/`. The probe additionally exposes all 250 raw dictionary slots, anchor bytes/offsets and two-byte-per-record metadata. Vatican street associations contain 143 links in 45 groups referencing 38 of the 48 declared IDs; this is coverage, not a text-ID resolution result.

Vatican POIs occupy ISO bytes `[149845336,149849308)`, member section offset 7,512. Their section SHA-256 is `d8498b61b7ca03d13b35b36fc0ada2b63dc8e4c5266c67ce4aeffe5772cfd52c`.

## What the candidate actually explains

The [research decoder](../../work/name_stream_probe.py) supports this ASCII subset:

- Bytes `06..FF` select the corresponding ten-byte dictionary slot; expand only through its first NUL. Bytes after that NUL are retained as raw evidence, not appended to the text.
- `02` ends a field, including when it is the last byte in a dictionary fragment.
- `03`, followed by an unsigned byte length, copies that many literal bytes. Vatican's final POI has `03 03 45 52 45` at compressed offsets `[61,66)`, yielding `ERE`. Treating these letters as token codes creates the earlier apparent corruption in `CORTILE DEL BELVEDERE`.
- `01` followed by one literal byte is a candidate from Vatican street inspection. It is absent from the seven-record POI discovery stream, so this fixture does not independently establish it for POIs.
- A separate region, addressed by LOCAL POIS payload offsets 16/20, contains two metadata bytes per declared record. The observed pairs are `07 00` and `17 00`. One mandatory name plus optional fields selected by first-byte bits 0, 1, 2 and 4 consumes the stream exactly. The second byte must be zero in the supported candidate.

The four-field records contain name, postcode-like text, locality and street; `17 00` adds phone-like text after the street. Bits 0–2 always co-occur in this discovery table, so their individual meanings and independent optionality remain hypotheses. Bit 4 covaries with the two additional phone-shaped fields. The reader rejects other bits, controls and character sets instead of guessing.

| Ordinal (not verified entity ID) | Compressed range | Stored primary text |
|---|---|---|
| 0 | [0,10) | FERROVIARIA VATICANO |
| 1 | [10,18) | POSTE SCV |
| 2 | [18,27) | BASILICA DI SAN PIETRO |
| 3 | [27,35) | PIAZZA SAN PIETRO |
| 4 | [35,46) | GIARDINI VATICANI |
| 5 | [46,59) | SERRE GIARDINI VATICANI |
| 6 | [59,74) | CORTILE DEL BELVEDERE |

The [discovery report](../../outputs/name-discovery-v29.json) records all 30 fields, token/literal events and exact boundaries: 74 compressed bytes expand to 487 bytes including field terminators. All seven declared records are consumed, with no remainder. The sole anchor `FERROVIA`, offset zero, matches ordinal zero. This does not determine how an external POI entity references that ordinal.

## Independent checks and limits

[verify_name_stream.py](../../work/verify_name_stream.py) imports none of the candidate code. It re-reads the raw section from the ISO, checks hashes, expands the entire stream before grouping fields, and reproduces all text and record boundaries. Its [report](../../outputs/name-verification-v29.json) also rejects naive token expansion as a negative control. This is an independent calculation, not independent proof of every semantic assignment.

Visible-text checks are partial. Official sources independently use [Basilica di San Pietro and Piazza San Pietro](https://virtual.basilicasanpietro.va/it/explore-the-basilica), and [Giardini Vaticani](https://www.museivaticani.va/content/museivaticani/it/patrimonio-naturale-archeologico/giardini/presentazione-giardini/giardini.html). The [cached OSM cross-check](../../outputs/name-text-crosschecks-v29.json) finds an exact normalized `STRADONE DEI GIARDINI` street name. These support selected visible strings, not every POI's historical identity, address, telephone, or entity association. No web source supplied bytes or rules to the decoder.

Twelve [focused tests](../../work/test_name_stream_probe.py) pass, covering literal/token separation, terminators, truncation, unknown controls, unknown flags, wrong field counts, anchor boundaries/text, source hashes and region bounds. The complete Python suite also passes all **108 tests**. The Swift exporter compiles and its verified-source export succeeds; the production Swift synthetic suite was not rerun because production code was unchanged. Source regression tests require the exported fixture; synthetic tests remain usable without the ISO. No self-round-trip is counted as text evidence.

## Reserved failure and unresolved ranges

The unchanged candidate encounters `5F 00` on Monaco POI record zero and stops before consuming text. Relative to Vatican's supported mask `17`, first-byte bits `08` and `40` are newly present. Their meaning is unknown; additional text fields, non-text attributes, or mode switches remain competing interpretations. A popcount extension is **not** a decoded rule.

The responsible metadata bytes are section-relative `[12460,12462)`, ISO `[1332145536,1332145538)`. The [reserved report](../../outputs/name-reserved-v29.json) retains all unresolved compressed bytes `[0,11279)`, starting at section offset 1,180 / ISO offset 1,332,134,256. Its failure's `stream_offset` and corresponding section/ISO address describe the decoder cursor, **not the location of the metadata that caused rejection**. Do not confuse the two address spaces.

Vatican streets also remain unresolved: the [boundary report](../../outputs/name-street-boundary-v29.json) retains the entire `[0,186)` compressed region and all anchors/dictionary slots. The first field can be read as `BELVEDERE, VIA`, but bytes `80 01` immediately following it, later zero controls, and omitted initial letters cannot yet be assigned one complete text/prefix/record grammar. A 16-record anchor stride, dictionary-only expansion, or a guessed prefix recurrence has not been established. No street labels were promoted.

## Decision and next bounded attempt

Phase 4A fixture/reservation work is complete. Phase 4B has a seven-record candidate, while general control handling, POI entity-ID resolution, complete independent text checks and Phase 4C remain open. The reserved-table gate failed; do not integrate these fields as verified viewer labels. Cost work stays parked.

Next: use the newly located **Monaco POI metadata region** as discovery data. Before further decoding, reserve another small table selected from declared counts and record prior text use. Compare records differing in bits `08` and `40`, retain exact record/metadata boundaries and negative controls from `07 00`/`17 00`, and distinguish extra-field counts from mode switches using source-linked boundaries. Freeze a revised rule before the new reservation is opened. Stop with an explicit unresolved span if those observations cannot distinguish the hypotheses. A restricted no-change repacker remains the following independent engineering task.

## Reproduction

From the repository root, compile the exporter with:

```sh
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Names.swift work/NameFixtureExport.swift -o work/ntg-name-fixtures
work/ntg-name-fixtures mbndvdca-entg1v19_valid.iso outputs/name-fixtures-v29
python3 work/name_stream_probe.py outputs/name-fixtures-v29/ED722_VA01_1.xac.pois.json outputs/name-discovery-v29.json
python3 work/name_stream_probe.py outputs/name-fixtures-v29/ED722_MO00_1.xac.pois.json outputs/name-reserved-v29.json
python3 work/name_stream_probe.py outputs/name-fixtures-v29/ED722_VA01_1.xac.streets.json outputs/name-street-boundary-v29.json
python3 work/verify_name_stream.py
python3 -m unittest discover -s work -p 'test_name_stream_probe.py'
```

Evidence commands refuse to overwrite existing outputs. Use new output identities for reruns; the frozen verifier intentionally addresses the original evidence. The committed selection/freeze files record the discovery/reservation ordering of this run; replaying commands does not create a new untouched validation cohort.
