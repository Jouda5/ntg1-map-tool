# Street-name compression (`ZE-NAMEN`) — solved 2026-09-19

Current non-POI encoding status (October 4, 2026): the [v29 count rule](STREET-RECORD-COUNT.md), [v30 literal-only dictionary/section generation](STREET-DICTIONARY-GENERATION.md) and [v31 bounded member audit](STREET-EDIT-DICTIONARY.md) establish scoped generated storage; member export remains refused. The [v32/v33 full MMI inventory](STREET-MMI-INVENTORY.md) separates parent rows, search envelopes and other indexed metadata. The [v34 FBB audit](STREET-MMI-FBB.md) validates bounded node grammar/inverse and numeric leaf screens; the [v35 anchor audit](STREET-MMI-ANCHORS.md) resolves anchor/name ranges and necessary raw-prefix membership. The [v38 class/hierarchy follow-up](STREET-MMI-CLASS-ELIGIBILITY.md) resolves the retained v36/v37 failures and validates all 2,815 discovery/reserved leaf anchors, retaining class/depth ambiguity. All twelve cases are now exposed discovery material. Exact lookup/root/group/text rules, search generation and metadata meanings remain open; no new POI work is enabled.

September 26, 2026: [analysis 0.40](POI-LOCALITY-MEMBERSHIP.md) identifies a three-byte, name-indexed relationship table in `ZE-NAMEN-MMI`. Its explicit targets supply direct-parent membership for scoped local FBB trees; all 1,010 selected leaves pass. The ZE-NAMEN area byte is not a substitute for those links. Full MMI metadata, hierarchy and target-field width remain open; historical findings below retain their original scope.

This document describes how the compressed street-name table in each XAC tile's
`ZE-NAMEN` section is decoded, how the decoding was verified, and what remains
unknown. The implementation is `NameDecoder.decode_all()` in
[`webapp/ntg/names.py`](../../webapp/ntg/names.py).

It replaces the "unsolved" status in
[`webapp/analysis/NAME_COMPRESSION_INVESTIGATION_2026-09-12.md`](../../webapp/analysis/NAME_COMPRESSION_INVESTIGATION_2026-09-12.md)
and the note in [FORMAT-NOTES.md](FORMAT-NOTES.md) ("The complete
prefix/backtracking and control grammar remains unresolved"). §8 lists which
earlier conclusions turned out to be wrong.

## 1. Summary

- Names are stored **sorted** and **front-coded**: each name copies a prefix of
  the previous name and appends a suffix.
- The suffix is encoded with a 250-entry fragment dictionary (tokens 6–255) plus
  three escape codes.
- **The prefix length is not in the byte stream.** It is in a separate table of
  one 16-bit word per name (header offset +20). That word also says whether a
  tag and/or a trailer follows the name in the stream.
- The name terminator `0x02` counts as a character of the name when computing
  prefixes. Duplicate names therefore take zero bytes in the stream.

| Result | Value |
|---|---|
| `ZE-NAMEN` sections decoded | 2,843 of 2,843 (every intact one on the disc) |
| Names decoded | 10,958,419 |
| Streams consumed byte-exactly | all 2,843 |
| Search anchors that land on a name start | 686,194 of 686,194 |
| Compressed stream bytes → decoded characters | 48,915,541 → 181,823,423 (3.7×, stream only) |

## 2. Section layout

All offsets are relative to the section payload (after the 20-byte section
header). Header fields are big-endian u32. Fields marked "offset" are stored
+20 and the reader subtracts 20, as for every other section in this format.

| Payload offset | Field | Belgrade `ED722_CS0Y_1.xac` |
|---|---|---|
| 0 | Version (u16) = 2 | 2 |
| 4 | Search anchor count | 16 |
| 8 / 12 | Anchor table offset / size (12 bytes each) | 100 / 192 |
| 16 | Declared name count *N* | 243 |
| **20 / 24** | **Name word table offset / size (= 2·N)** | **292 / 486** |
| 28 / 32 / 36 | Dictionary count (250) / offset / size (2500) | 250 / 780 / 2500 |
| 40 | Equals *N* in all 2,843 sections; role unknown | 243 |
| 44 / 48 | Encoded name stream offset / size | 3280 / 1351 |
| 52 / 56 / 60 / 64 | Link→name association table (groups, links, offset, size) | 240 / 1639 / 4632 / 3812 |

The regions follow each other in this order: anchors → word table → dictionary →
encoded stream → associations. The association table (`NameDecoder.associations`)
maps road links to name IDs. Name ID *i* is the *i*-th name produced by the walk
below.

October 3 dependency follow-up: [v22](STREET-EDIT-DEPENDENCIES.md) identifies payload +68/+72/+76 (framed +88/+92/+96) as a trailing-region count/byte-locator/extent triple in Vatican/Monaco/Belgrade. The region follows associations; aligned two-byte storage explains 32/32/64-byte extents for counts 16/16/31. Row meanings remain unresolved. Copying the locator through recompression is invalid even when the text reader succeeds; [V23 physical generation](STREET-TRAILING-REGION.md) now derives count/locator/extent and row storage/padding from explicit u16 values. Row meanings/selection/order still need independent evidence.

## 3. The dictionary

250 entries of 10 bytes. Stream byte *c* in 6–255 selects entry *c* − 6.

- A token's text is its bytes up to the first `0x00` (padding), **or** up to and
  including the first `0x02`.
- A token that contains `0x02` both supplies text and **ends the name**. For
  example `", ULICA\x02"`, `"VAR\x02"`, `"ZDOVAC\x02"`. This is why names so often
  have no separate terminator byte.
- Bytes after the first `0x00` in an entry are leftovers from an overwritten
  buffer (e.g. token `0x2D` = `AC\0IN`). They are never used.

The dictionary is local to each tile and sorted by first letter. It works like a
byte-pair/fragment dictionary built over the tile's own names. This matches the
fragment mechanism in Bosch patent EP0395906A2.

## 4. The name word table

One big-endian u16 per name, in name-ID order:

```
 15            8   7     6     5    4        0
+---------------+-----+-----+-----+-----------+
| catalog index | TRL | TAG | B5  |   reuse   |
+---------------+-----+-----+-----+-----------+
```

| Bits | Meaning | Status |
|---|---|---|
| 0–4 | **reuse**: number of characters copied from the previous name (0–31) | verified |
| 5 | unknown flag (see §7) | unknown |
| 6 | **TAG**: a 2-byte tag follows the name's text in the stream | verified structurally |
| 7 | **TRL**: a variable-length trailer follows (after any tag) | verified structurally |
| 8–15 | zero-based trailing-catalog ordinal in the v25 canonical source subset; legacy reader key `area` | storage inverse verified in five tables; row-code meanings unknown |

October 4 [v25 catalog follow-up](STREET-CLASS-CATALOG.md): five source tables / 631 names support unique, fully used catalogs in first-use order. Explicit per-record u16 codes now generate the catalog and this high byte without source ordinals/order. Catalog-relative word units and row ordinals are numerically equivalent; the two code bytes' meanings and text-to-class mapping remain unproven. The production readers retain the legacy `area` JSON/API key; it is not a proven municipality identifier. V24's ten rejected direct tag/trailer/flag/dictionary rules remain frozen.

Observed flag combinations (bits 7-6-5) across the disc:

| TRL TAG B5 | Names | Typical content |
|---|---|---|
| 1 0 0 | 10,473,146 | ordinary street names |
| 0 0 0 | 418,845 | place names without a tag, e.g. `BELI POTOK`, `GRAD BEOGRAD`, country names |
| 0 1 1 | 37,460 | place/area names with a tag |
| 0 1 0 | 14,484 | place/area names with a tag |
| 0 0 1 | 14,484 | e.g. Belgrade's `BEOGRAD-<municipality>` entries |

TRL never appears together with TAG or B5.

## 5. The encoded stream

### 5.1 Byte codes inside a name's text

| Byte(s) | Meaning |
|---|---|
| `01 XX` | One literal character `XX`, **Latin-1**. Used for letters with no token (e.g. `B` in Belgrade) and for accented letters (`Ö`, `Ü`, `Ä`) |
| `02` | End of name (appended to the name as a character, see §5.3) |
| `03 LL` + LL bytes | LL raw bytes copied as-is (digits and punctuation) |
| `06`–`FF` | Dictionary token *c* − 6; ends the name if the token contains `0x02` |
| `00`, `04`, `05` | Never appear inside name text (the decoder treats them as an error) |

`00` appears in the stream only as the first byte of a tag, and `04`/`05` only
inside tags and trailers. Their meaning depends on position, not on value, which
is why earlier attempts to read them as "control codes" failed.

### 5.2 After the text: tag and trailer

Controlled only by the name's word (§4), in this order:

1. If **TAG**: two bytes, a big-endian u16 tag (e.g. `00 27`, `05 11`; largest seen `0x30C2`).
2. If **TRL**: a varint. Bytes with the high bit set continue it and the first
   byte below `0x80` ends it. The value is assembled little-endian, 7 bits per
   byte (as in `decode_all`). Examples: `01`, `03`, `81 04`, `81 82 03`.

Tags and trailers carry no name text. The trailer bytes `0x80–0x83` are what
earlier notes misread as the tokens `LI`/`LU`/`LE`/`LA` (dictionary codes
`0x80–0x83` in Belgrade).

### 5.3 Front coding and the terminator rule

The walk keeps the previous name **including its terminating `0x02`**:

```
name = prev[:reuse]
if name does not end with 0x02:
    read text codes (§5.1) until the name ends with 0x02
```

So:

- `reuse` may be at most `len(prev)`, where `len` includes the `0x02`.
- If `reuse == len(prev)`, the copied prefix already ends with `0x02`. The name is
  an **exact duplicate** and has **no text bytes** (it may still have a tag or
  trailer). Duplicates are the same street name in another area or municipality:
  2,923,279 names on the disc (27%) are encoded this way.
- `reuse = 0` names are fully spelled. All search anchors point at such names.

### 5.4 Complete algorithm

```
p = 0; prev = b""
for i in range(N):
    w = word[i]; reuse = w & 0x1F
    name = prev[:reuse]                      # reuse <= len(prev) always holds
    start = p
    while not name.endswith(b"\x02"):
        c = E[p]
        if   c == 1: name += E[p+1];            p += 2
        elif c == 2: name += b"\x02";           p += 1
        elif c == 3: name += E[p+2:p+2+E[p+1]]; p += 2 + E[p+1]
        elif c >= 6: name += token[c-6];        p += 1
        else: error
    if w & 0x40: tag = E[p:p+2];                p += 2
    if w & 0x80: read varint trailer
    emit(i, name[:-1].decode("latin-1"), start)
    prev = name
assert p == len(E)                            # holds for every section on the disc
```

## 6. Worked examples (Belgrade, `ED722_CS0Y_1.xac`)

Stream offsets are relative to the encoded stream.

**Names 0–3: prefix reuse, a duplicate and trailers**

| ID | Word | Stream bytes | Decoding | Name |
|---|---|---|---|---|
| 0 | `0080` | `30 3E 17 3A 62 50 A2 7D 1D 2B DB 19` · `01` | reuse 0; `A`+`DA`+` `+`C`+`I`+`GA`+`N`+`LIJA`+`-KAMP P`+`AR`+`TIZAN`+`, ULICA⏎`; trailer 1 | ADA CIGANLIJA-KAMP PARTIZAN, ULICA |
| 1 | `008D` | `19` · `01` | reuse 13 (`ADA CIGANLIJA`) + `, ULICA⏎`; trailer 1 | ADA CIGANLIJA, ULICA |
| 2 | `0095` | `01` | reuse 21 = all of name 1 incl. ⏎ → duplicate, no text; trailer 1 | ADA CIGANLIJA, ULICA |
| 3 | `0082` | `89 C5 83 17 51 4A B5 C5 D7 02` · `01` | reuse 2 (`AD`) + `MI RA LA ␠ G E P RA TA, ULICA` + `02`; trailer 1 | ADMIRALA GEPRATA, ULICA |

(⏎ = the `0x02` inside a token.)

**Names 31–46: the municipality block.** The previous notes thought this was a
separate list with its own reuse chain. It is ordinary front coding over names
of the form `BEOGRAD-<municipality>`. The flags are `0 0 1` (no tag, no trailer,
bit 5), so there is not a single control byte in 142–175:

| ID | Word | reuse | Text in stream | Name |
|---|---|---|---|---|
| 32 | `0F20` | 0 | `01 42`(B) `4A AF 4E 1F C1 2F` | BEOGRAD-CUKARICA |
| 33 | `1231` | 17 | — (duplicate) | BEOGRAD-CUKARICA |
| 34 | `0F28` | 8 | `92 4D` | BEOGRAD-NOVI BEOGRAD |
| 38 | `0F28` | 8 | `D4 ED 45 2D 02` | BEOGRAD-SAVSKI VENAC |
| 39 | `0F29` | 9 | `DE C3 11 3D` (`TA RI  GRA D⏎`) | BEOGRAD-STARI GRAD |
| 42 | `0F29` | 9 | `BD` (`RACAR⏎`) | BEOGRAD-VRACAR |
| 45 | `0F29` | 9 | `E9` (`VEZDARA⏎`) | BEOGRAD-ZVEZDARA |
| 46 | `0087` | 7 | `D2 2C AE 59 5B` · trailer `00` | BEOGRADSKA OBILAZNICA |

The duplicates (reuse 17, 14) have area `0x12`, while the originals have `0x0F`.

**Name 16: literal and tag.** Word `0560` (TAG, B5, reuse 0). Bytes `01 42 4A 84 4D`
= `B` + `E` + `L` + `GRAD⏎`, then tag `00 11`. This is the search anchor `BELGRAD`
at offset 102. The same place also appears as `BELGRADE` and `BELGRADO` (reuse 7,
text `E⏎` / `O` `02`), i.e. exonyms stored as ordinary sorted names.

**Name 193/194: a tag that looks like text.** `STARI GRAD` (word `0F41`, TAG) is
followed by tag `00 27`. `0x27` is also the token `ASICA, T`, which is why
`STEFANA PRVOVENCANOG` (next name, reuse 2 → `ST` + `EFANA…`) earlier decoded as
`…ASICA, TEFANA…`.

**Raw runs (`03`):**

| ID | Bytes | Name |
|---|---|---|
| 48 | `01 42 84 AF 78 17` `03 02 32 31` `02` · trailer `02` | BLOK 21 |
| 123 | `17` `03 03 32 2E 20` `C4 3F 19` | LAZAREVACKI DRUM 2. RED, ULICA |
| 241 | `03 06 31 34 20 4F 4B 54` `AE 2B 19` | 14 OKTOBAR, ULICA |

Names that start with digits sort after `Z` (last two Belgrade names: `14 OKTOBAR`,
`27. MARTA`).

**Latin-1 literals (Monaco `ED722_MO00_1.xac`):** name 143 is `LÜJERNETA, RUE DE LA`.
Austrian tiles yield e.g. `ÖDENBURGER STRASSE`, `BLÜMLÄCKER`. The first Monaco
names show the same front coding in French: `ALBERT 1ER, BOULEVARD` →
`ALBERT 1ER, QUAI` (reuse 12), `ANNONCIADE, AVENUE DE L` → `…, CHEMIN DE L`
(reuse 12).

## 7. Search anchors

Each anchor is 12 bytes: an 8-byte search key plus a u32 stream offset. The offset
always points at the first text byte of a `reuse = 0` name, so an anchor can be
decoded on its own. The key is a **folded** form of the name, so it is not
always a literal prefix. Observed folds:

- umlauts expanded: `Ö`→`OE`, `Ü`→`UE`, `Ä`→`AE` (`WÖRTHER` → key `WOERTHER`)
- `-` → space (`E-WERK STRASSE` → `E WERK S`)
- digits → `0xE0 + digit` (`BLOK 21` → key `BLOK \xE2\xE1`), which also explains
  why numeric names sort last

186,619 of 686,194 anchor keys are not literal prefixes of their decoded names. A
sample of the failures showed only these folds. A full folding function has not
been written.

The [v27 restricted street inverse](STREET-SEARCH-KEYS.md) now generates eight-byte anchor keys for its uppercase ASCII/space/comma subset, deleting commas before truncation/padding. All 30 admitted source keys match, including informative reserved commas. Other characters and complete vendor collation/search behavior remain outside that candidate; production key generation is not integrated.

## 8. What the 2026-09-12 notes got wrong

| Earlier belief | Actual |
|---|---|
| Control bytes 0–5 encode the reuse count (many formulas tried) | Reuse is in the word table; the stream has no reuse bytes |
| Header +20/+24 table is "inconclusive", values too large | It is the word table: area byte + flags + 5-bit reuse. It looked wrong because name IDs were misaligned |
| `0x01` literal only for printable ASCII | Any byte, Latin-1 |
| `0x02` in a token is a "hard stop"; runs of control bytes are one boundary | `0x02` is the terminator and part of the name; other "control bytes" are tags and trailers |
| `LU`/`LE`/`LI` are frequent short fragments | They are trailer varint bytes `0x80–0x83` |
| Municipalities are a sub-list with their own reuse chain | Names are `BEOGRAD-<municipality>`; normal front coding |
| "Corrupted echoes" (e.g. `…E NATALIJE` before `KRALJICE NATALIJE`) | Real duplicate/near-duplicate names (IDs 111 and 112 are both `KRALJICE NATALIJE, ULICA`) |
| 12-name index drift before `JURIJA RAKITINA` | Duplicates occupy name IDs but no stream bytes; with them counted, it is ID 96 |
| Second fragments in dictionary entries may be used | Leftover buffer bytes; never used |

## 9. How it was verified

1. **Ground truth from OSM (Belgrade).** Named roads were fetched from Overpass
   for the tile's bounding box (`way["highway"]["name"](44.708,20.325,44.880,20.545)`,
   18,552 ways). Link geometry was converted with `lon = x/72000`,
   `lat = y·0.000009`. Each link was sampled at 25/50/75% and voted for OSM street
   names within 25 m. This gave a real name for most name IDs, **independent of any
   decoding**. That is what exposed both the ID misalignment and the word table.
2. **Agreement.** 146 of 193 linked name IDs match a top-3 nearby OSM name. The
   remaining 47 were reviewed. They are renamings since this 2018-2019 map
   (`AVNOJ-A, BULEVAR` → Zorana Đinđića, `JNA, BULEVAR` → Oslobođenja,
   `SRPSKIH VLADARA` → Kralja Milana), bridges over other streets
   (`BRANKOV MOST`, `GAZELA, MOST`), place names on links (`BELGRAD`, `BLOK 21`), and
   spelling variants. No mismatch was a decoding error.
3. **Local confirmation.** Someone who knows Belgrade confirmed that the less obvious
   decoded names are real streets: `14 OKTOBAR`, `PETICEVA`, `USEK KIJEVO`,
   `STRAZEVICA`, `MILOSEV KLADENAC`, `KLANICKI KEJ`, `DRAGOSLAVA SREJOVICA`,
   `LAZAREVACKI DRUM 2. RED`. They also confirmed the renamings above.
4. **Structural check on the whole disc.** `decode_all` requires, for every section:
   reuse ≤ previous length, only valid bytes inside name text, the stream consumed
   exactly to its declared size, and every search anchor on a `reuse = 0` name start.
   All 2,843 intact `ZE-NAMEN` sections pass. A wrong rule for tags, trailers or
   duplicates would lose byte alignment and fail these checks almost immediately.
5. **Map.** Map hover shows the decoded names (1,460 Belgrade links labelled). The
   earlier user observation "hovered link is name ID 96, `JURIJA RAKITINA`" is
   reproduced.

## 10. Open questions

- **Bit 5** of the name word, and why the counts of "B5 only" and "TAG only" are
  equal (14,484 each).
- **Area byte** (bits 8–15): in Belgrade it numbers place entries sequentially
  (1…15 over the `BELGRAD`/`BELGRADE`/`BELGRADO` group) and repeats `0x0F`/`0x12` in
  the municipality block. It probably refers to places in `ZF-NAMEN` or the MMI
  tables, but this is not verified.
- **Tag values**: in Belgrade they count up across the stream (`0F, 10, 11, 14, 15,
  18, 19, 1E, 1F, 20 …`). Some overlap MMI `FBB1` root values, but the v32
  Vatican/Monaco root sets equal neither the tagged-name ordinals nor the tag-value
  sets. Their complete relationship and search behavior remain unresolved.
- **Trailer value**: usually 0–7 but often ≥128. Not a monotonic offset. Could be a
  house-number or segment reference; unknown.
- **Header payload +40 / framed +60**: the [v29 study](STREET-RECORD-COUNT.md)
  supports generating the total record count in its four source tables; the earlier
  broad reader observation above also records equality. Decoding remains bounded
  by the name-word count, not this word.
- ~~`LOCAL POIS`~~: solved. It uses the same text coding with an 8-bit reuse and
  per-POI address fields; see [POI-DECODING.md](POI-DECODING.md).
- **Anchor key folding**: not yet a complete, tested function.
- **Encoding**: the [current standalone serializer](STREET-DICTIONARY-GENERATION.md)
  chooses alternative literal-only compression with a generated empty dictionary,
  scoped keys/counts/catalog/layout and explicit logical metadata. Vendor canonical
  dictionary construction, complete search/tag/trailer/class semantics and valid
  changed-map export remain unresolved.

## 11. Reproducing

The Swift implementation is `NameDecoder.decodeAll` in `explorer/Sources/Names.swift`;
cross-reader reproduction is documented in [READER-PARITY.md](READER-PARITY.md).
Some opaque trailers exceed a 64-bit integer (for example AU05 name 785).
Swift retains those as `trailerBytes` with no numeric `trailer`; ordinary trailers
retain the existing integer representation. The bytes preserve all continuation
groups without imposing an unproven numeric limit on street-name decoding.
Local [analysis 0.31](POI-TEXT-KEYS.md) remains the scoped search-key/character
evidence; reader display does not complete collation or encoding.

- Code: `NameDecoder.decode_all(section_payload, section)` in `webapp/ntg/names.py`
  returns `nameID`, `text`, `byteStart`, `reuse`, `area`, `tag`, `trailer` per name.
  `NameDecoder.table()` feeds the Names tab (anchors, every name, the dictionary).
  `street_names_by_id()` feeds `MapEdge.streetNames`.
- Whole-disc check: iterate XAC members and call `decode_all` on every intact
  `ZE-NAMEN` payload. It raises `InvalidError` on any violation of §5.
