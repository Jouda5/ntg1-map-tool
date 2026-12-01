# ZF-NAMEN locality and rule-text storage

September 29, 2026 — v10. **Supported structure and text decode/inverse established on three selected sections.** The [unchanged-member repacker](MEMBER-REPACKER.md) now integrates the inverse. No app UI, source image or edit permission changed. POI work remains parked.

## Selection and frozen trial

The [selection](../../work/locality-selection-v10.json) uses Vatican for discovery and Monaco as a reused regression. A header-only inventory of fully framed detailed `_1.xac` members reserved the smallest `ZF-NAMEN` section strictly larger than Vatican and no larger than Monaco, excluding those two and breaking ties by filename. This selected `ED722_DM0P_1.xac` (188 bytes). Only the first 24 section bytes were read during selection; the reserved body was held back until the [grammar freeze](../../work/locality-freeze-v10.json). The freeze pins the selection, inverse, dictionary and discovery report hashes. Historical reader studies may have visited this member: “reserved” means within this experiment, not historically unseen or representative of the disc.

The frozen rules pass the reserved section without adjustment. The replay wrapper reproduces the pinned discovery result and exact inverses for all three sections. The independent verifier checks the selected source addresses, header bytes and freeze; it does not independently rerun the entire selection ranking.

## Explicit global dictionary relationship

Local section byte **60** is a big-endian u32 dictionary identity, **`0x363da028`**, matching global `ED722.xah:ZF-TOKEN` byte **24**. Matching identity, complete decoding and byte-exact reconstruction support this dependency; the section names alone do not establish it.

The global framed section is 2,528 bytes at XAH byte 8,380 / ISO byte 2,118,582,460. Its version is 1, its u16 slot count at byte 22 is 250, and its 2,500 dictionary bytes begin at byte 28. Slots are ten bytes; codes 6–255 select slots 0–249. Expansion stops at the first NUL or includes terminal `02`; unused slot tails remain preserved. Framed SHA-256: `af07716a7b6869d50ebac6ca008ce5a6d476c832a5f882c5492286f7b5bb7676`.

The CLI verifies all nine source manifest payloads and pins the exact dictionary source/hash. The 32-bit identity alone does not authorize substituting arbitrary dictionary bytes. Dictionary contents and compression choices remain source inputs.

## Bounded version-3 layout

All offsets below are **section-relative bytes**, including the 20-byte frame. All multibyte fields are big-endian. Region starts are four-byte aligned and ordered; unknown gaps remain preserved.

| Section offset | Field / supported relationship |
|---|---|
| 20 | u16 version 3 |
| 22 | Two preserved bytes |
| 24, 28, 32 | Anchor count, byte offset, byte size; size = 12 × count |
| 36, 40, 44 | Word count, byte offset, byte size; size = 2 × count |
| 48 | Record count, equal to word count |
| 52, 56 | Compressed stream byte offset and byte size |
| 60 | Global dictionary identity |
| 64, 68, 72 | Opaque tail row count, byte offset, byte size; size = 4 × count |

The fixed header ends at byte 76; the tail ends at section end. Each anchor is eight **opaque key bytes** and a u32 **stream-relative byte offset**. Every checked anchor targets the start of a prefix-reset record. Anchor selection/key generation is not established.

Each record has a two-byte word. The upper byte is an **unassigned record class**, not an established area ID. The lower five bits give prefix reuse length; full duplicate reuse includes terminal `02`, allowing zero-byte records. Bits 5–7 are rejected in this bounded implementation rather than borrowing street optional-field rules. Compressed operations use dictionary tokens 6–255, literal escape `01`, byte run `03 length`, and explicit terminator `02`. Prefixes, token/literal choices, class values and record order remain source supplied. All word and stream bytes regenerate from parsed operations; the separate raw verifier independently rebuilds those bytes.

## Results and content limits

| Source | Section bytes | Records | Anchors | Words / stream bytes | Zero-byte records | Tail rows | Observed classes |
|---|---:|---:|---:|---:|---:|---:|---|
| Vatican `VA01` | 184 | 6 | 1 | 12 / 81 | 0 | 0 | 1, 13 |
| Monaco `MO00` | 516 | 35 | 3 | 70 / 326 | 5 | 1 | 1, 2, 4, 13, 32, 34 |
| Reserved `DM0P` | 188 | 6 | 1 | 12 / 85 | 0 | 0 | 1, 13, 56 |

Together: **47 records, five anchors and 586 word/stream bytes**. Vatican contains DST/TZ strings plus `KREISVERKEHR` and `PRIVATSTRASSE`. Monaco includes `CAP D'AIL`, `FONTVIEILLE`, `LA CONDAMINE`, `MONTE-CARLO`, `NICE`, road labels and schedule-like strings. Reserved DM0P adds `FAEHRE` and `KARLSKRONA-GDYNIA`. This is a mixed locality/rule-text table; neither all records nor all classes can be labeled as place names. No rule execution, class meaning, universal character set or whole-disc coverage is claimed. Latin-1 is the existing display convention.

Repacker integration adds **151 Vatican / 462 Monaco regenerated bytes**, including supported header fields and anchor pointers. Whole-member totals become **4,313 / 48,510 regenerated**, **7,227 / 33,034 preserved**, with every source byte reproduced. Eight-byte anchor keys, reserved header bytes, alignment and the opaque tail remain explicitly preserved. The global dictionary is exported as an unchanged dependency, not counted as regenerated member bytes. The reserved member validates its locality section only; its whole member is not an additional repacker fixture.

## Independent verification and controls

- [Locality inverse](../../work/locality_repacker.py) parses/rebuilds the supported fields; [trial wrapper](../../work/locality_trial.py) replays the frozen source checks.
- [Native audit](../../work/LocalityAudit.swift) independently parses the header/regions and uses native `NameDecoder` text decoding. It matches all 47 records and five anchors.
- [Raw audit](../../work/verify_locality.py) imports neither the inverse nor the Python name decoder. It independently checks operations, complete consumption, exact word/stream inverses, anchors, counts and native parity. In the member verifier it also checks the exhaustive structured/preserved span map and source-choice annotations.
- [Nine new tests](../../work/test_locality_repacker.py) cover dictionary identity/framing, incorrect address units and counts, overlaps, reset anchors, unsupported flags/codes, prefixes, literal/run storage, preserved padding/tails, mutation refusal and independent audit tampering. The full suite passes **326 tests**.
- Existing native payload, street, XAC and house audits pass again against v10. The full-member raw verifier confirms both exact members and complete span accounting. These are software/source checks; no changed-map or device test occurred.

[Compact evidence](../../work/locality-v10-evidence.json) pins code, tests and output hashes. Detailed [discovery](../../outputs/locality-v10/discovery.json), [reserved](../../outputs/locality-v10/reserved.json), [native](../../outputs/locality-v10/native.json) and [independent](../../outputs/locality-v10/independent.json) reports retain all records and targets. Old v7/v8/v9 reports/evidence remain unchanged; their 40 source/test/audit files were hash-checked and archived with a manifest under `outputs/pre-locality-v10-sources/` before changing shared code. Use that snapshot for historical code reproduction.

## Reproduction

Use new destinations; replaying the published selection is not a fresh reserved trial.

```sh
python3 work/locality_trial.py mbndvdca-entg1v19_valid.iso outputs/locality-v10-replay
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/LocalityAudit.swift -o work/ntg-locality-audit
work/ntg-locality-audit mbndvdca-entg1v19_valid.iso work/locality-selection-v10.json outputs/locality-v10-replay/native.json
python3 work/verify_locality.py mbndvdca-entg1v19_valid.iso outputs/locality-v10-replay outputs/locality-v10-replay/native.json outputs/locality-v10-replay/independent.json
python3 -m unittest discover -s work -p 'test_*.py'
```

The [member reproduction commands](MEMBER-REPACKER.md#validation-and-reproduction) include the additional `--locality-audit` input. Passing no locality dictionary to the low-level parser retains its earlier preservation path; the current verified-source CLI always supplies the global dictionary.

## Subsequent tail milestone

The [v13/v14 tail study](LOCALITY-TAIL.md) preserves a failed literal-F trial and validates the fuller code-field inverse on 11 rows / 85 records, including six reserved FRDL rows. The writer now regenerates all four bytes per supported row; Monaco reaches 48,514 regenerated / 33,030 preserved bytes and Vatican remains unchanged. All 362 tests and native/raw/span checks pass. The v10 layout/results above retain their historical scope and frozen sources.

## Next bounded work

The follow-up [anchor-key trial](LOCALITY-ANCHOR-KEYS.md) is complete as an explicit stop: 19/20 keys match, with one reserved schedule-punctuation failure. Keys remain preserved. The [separate delimiter trial](LOCALITY-PUNCTUATION.md) then matches all 52 keys but lacks informative reserved target symbols. The tail inverse above is now integrated; the [text-derived tail milestone](LOCALITY-TAIL-ORDER.md) is now integrated; the [v16 anchor positional generator](LOCALITY-ANCHOR-POSITIONS.md) is now integrated; the [v17 standalone locality encoder](LOCALITY-SECTION-GENERATION.md) is complete; next is standalone street generation, as recorded in the [plan](IMPLEMENTATION-PLAN.md). Unknown external/code-class meanings, keys and source text order remain explicit. Address-count/edit admission and POI research remain parked; ordinary repacking still rejects edits.
