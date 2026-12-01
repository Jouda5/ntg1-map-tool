# Local POIs (`LOCAL POIS`) — decoded 2026-09-19

This document describes how the `LOCAL POIS` section of each XAC tile is decoded:
POI names and address fields, categories, positions, and the road link each POI
is attached to. The implementation is `PoiDecoder` in
[`webapp/ntg/pois.py`](../../webapp/ntg/pois.py). The map view draws the POIs as
orange dots; hovering one shows its details and highlights its linked road.

September 23–24 corrections: [analysis 0.34](POI-ROAD-REFERENCES.md) resolves short local references as a block byte plus an offset byte. [Analysis 0.35](GLOBAL-POI-REFERENCES.md) resolves global widths and identifies the prefix as a global vector ID. Earlier framing checks consumed the right number of bytes but split short fields incorrectly. Both readers are corrected; zero pairs, extensions and cross-member viewer navigation remain open.

September 25: [analysis 0.36](POI-ZERO-REFERENCES.md) independently checks 27,515 records and establishes extra `06` iff zero main reference in that fixed scope, including six reserved cases. Both readers now retain the byte as `recordExtra`. None of the 175 zero records has an inline extension; device fallback and individual bit meanings remain unknown.

September 25 extension update: [analysis 0.37](POI-EXTENSION-REFERENCES.md) decodes the extension reference count and paired width nibbles. Both readers export `referenceExtension` with ordered references and raw bytes. All 46,729 fixed-cohort targets independently resolve; whole-disc structural decoding covers 629,466 references. Access/order semantics and new-POI road selection remain open.

The text layer reuses the street-name compression described in
[NAME-COMPRESSION.md](NAME-COMPRESSION.md): same 250-token dictionary format,
same `01`/`02`/`03` codes, same front coding.

September 26: [analysis 0.38](POI-CITY-REFERENCES.md) checks 2,526 global records, all with city-associated bytes `03 FF FF`; no numeric directory/name-table control establishes an association. Both readers preserve the optional u16 as `cityReferenceExtra`. Global `cityNameID` remains a legacy raw field with unverified meaning; local city-name IDs are unchanged. No sentinel interpretation is promoted.

September 26 FBB update: [analysis 0.39](POI-SEARCH-TREES.md) decodes the FBB envelope and a prefix-tree storage subset, reconstructing all 4,492 selected bytes. Leaves carry numeric search-anchor ordinals. Exact locality-ID equality fits discovery but fails 44 reserved leaves; locality membership and search stopping behavior remain unresolved. The new analysis decoder/inverse does not change production search.

September 26 locality update: [analysis 0.40](POI-LOCALITY-MEMBERSHIP.md) links local POI city IDs through the name-indexed MMI table. Membership through self or one parent resolves all 44 retained FBB failures and eight reserved equality failures, matching all 1,010 selected leaves. Complete hierarchy, root generation, trie construction and search stopping remain open; production search is unchanged.

September 27 ordering update: [analysis 0.41](POI-TRIE-GENERATION.md) establishes first-occurrence FBB sibling order and sibling-list-first depth-first layout across 938 lists / 1,878 nodes. Prefix selection and vendor width policy remain unresolved; conditional generation still receives stored branch prefixes. Production search is unchanged.

## 1. Summary

| Result | Value |
|---|---|
| `LOCAL POIS` sections decoded | 2,812 of 2,812 (every intact one on the disc) |
| POIs decoded | 3,040,978 in tiles + 15,383 global (§5.3) |
| Text streams consumed byte-exactly | all 2,812 |
| 16-POI record blocks that exactly fill their space | 191,397 of 191,397 |
| POIs with a 3-byte link reference resolving to a decoded road link (Monaco / Austria samples) | 100% |
| Distance from decoded POI position to its linked road | median 2 m, 90th percentile 3–5 m (Monaco, AU00, AU05) |

## 2. Section layout

Payload offsets (after the 20-byte section header). Fields marked "offset" are
stored +20, as everywhere else in this format. The header is fixed-size, so the
text stream always starts at payload offset 1160.

| Offset | Field | Belgrade `CS0Y_1` | Monaco `MO00_1` |
|---|---|---|---|
| 0 | Version (u16) = 9 | 9 | 9 |
| 4 | POI count *N* | 7 | 579 |
| 8 / 12 | Text stream offset / size | 1160 / 54 | 1160 / 11279 |
| 16 / 20 | POI word table offset / size (= 2·N) | 1216 / 14 | 12440 / 1158 |
| 24 / 28 / 32 | Search anchor count / offset / size (12 bytes each, as in ZE-NAMEN) | 1 / 1232 / 12 | 37 / 13600 / 444 |
| 36 / 40 | `FBB` prefix-tree region, offset / size; storage subset decoded in 0.39, locality/search behavior incomplete | 1244 / 148 | 14044 / 3168 |
| 44 / 46 / 50 | Dictionary count (u16, 250) / offset / size (2500) | 250 / 1392 / 2500 | 250 / 17212 / 2500 |
| 54 | u16, always 8 so far; unknown | 8 | 8 |
| 56 / 60 | Record area offset / size | 3892 / 94 | 19712 / 7144 |
| 64 | Record block count = ⌈N/16⌉ | 1 | 37 |
| 68 / 72 | Block offset table offset / size (3 bytes per block) | 3988 / 3 | 26856 / 111 |
| 76 | **4 reference points**, 10 bytes each: x (**signed** i32), y (signed i32), u16 | see §5 | |
| 116 | `02 00 01 02 00 00 00 94 00 00 04 08` (same in every tile checked); unknown | | |
| 128 | **Category index**: 258 × u32 | see §4 | |

## 3. Text: names and address fields

Each POI has a 16-bit word in the word table (big-endian):

```
 15                          8   7                     0
+-----------------------------+-----------------------+
|   field flags (8 bits)      |   reuse (8 bits)      |
+-----------------------------+-----------------------+
```

In the text stream, POIs follow each other in ID order:

1. **Name**: front-coded against the previous POI name. Take `reuse` characters of
   the previous name (its terminating `0x02` counts), then read codes until the
   name ends with `0x02`. This is exactly the ZE-NAMEN rule, except that reuse is
   8 bits instead of 5. `reuse == len(prev)` means an exact duplicate name.
2. **Fields**: one string for each set flag bit, in bit order. Each is read like a
   name but **not** front-coded (its reuse is always 0):

| Bit | Field | Count on the disc | Example |
|---|---|---|---|
| 0x01 | postcode | 2,989,892 | `11070`, `98000` |
| 0x02 | city (always present) | 3,040,978 | `NOVI BEOGRAD`, `MONTE-CARLO` |
| 0x04 | street | 2,870,542 | `PLACE DU CASINO` |
| 0x08 | house number | 1,775,848 | `27` |
| 0x10 | phone | 2,050,860 | `+(377)-98062121` |
| 0x20 | never set | 0 | |
| 0x40 | brand | 518,806 | `NIS PETROL`, `OMV`, `AVIS` |
| 0x80 | extra attribute, per category (see §4.1) | 707,320 | `$2=1`, `$2=0`, `9`, `47`, `53` |

Text codes are the same as in ZE-NAMEN: tokens 6–255, `01 XX` Latin-1 literal,
`02` end of string, `03 LL` + LL raw bytes. For example, Belgrade's
`BENZINSKA STANICA, CUKARICA` contains the raw run `03 09 " STANICA,"`.

**Belgrade (all 7 POIs):**

| ID | Word | Name | Fields |
|---|---|---|---|
| 0 | `C300` | NIS PETROL NOVI BEOGRAD | 11070 · NOVI BEOGRAD · NIS PETROL · $2=1 |
| 1 | `C30B` | reuse 11 → NIS PETROL ZVEZDARA | 11126 · ZVEZDARA · NIS PETROL · $2=1 |
| 2 | `4314` | reuse 20 → duplicate | 11126 · ZVEZDARA · NIS PETROL |
| 3 | `C300` | OMV CUKARICA | 11251 · CUKARICA · OMV · $2=1 |
| 4 | `0300` | BENZINSKA STANICA, CUKARICA | 11251 · CUKARICA |
| 5 | `0313` | reuse 19 → BENZINSKA STANICA, NOVI BEOGRAD | 11070 · NOVI BEOGRAD |
| 6 | `0300` | ODMORISTE | 11126 · ZVEZDARA |

Monaco shows the full field set, e.g. `CASINO DE MONTE CARLO` · 98000 · MONTE-CARLO
· PLACE DU CASINO · +(377)-98062121.

## 4. Categories

POIs are stored **grouped by category**, and the category index at header
offset 128 gives each group's range: `index[c]` = the ID of the first POI with
category `c`, so category `c` covers IDs `index[c]` … `index[c+1] − 1`.
The category byte is also repeated at the start of every record block (§5.1).

### 4.1 Category names (from `ED722a.LIT`)

The labels are stored in the language file `ED722a.LIT` (ISO offset 149,856,256;
the English table starts about 325 KB into the member, with the German one at
about 317 KB). Each entry is `u16 ID, u16 length, label`, e.g.
`00 05 00 0D 00 00 "CAR RENTAL"`, `00 49 … "M-WAY SERVICES"`, `00 5D … "EMBASSY"`.
The IDs match the category bytes in `LOCAL POIS` exactly. Every category used on
the disc has a label, and the POI names in each category confirm them (e.g. 5:
AVIS, HERTZ, SIXT; 22: banks; 56: SHELL, ESSO, BP; 69: all brand `MERCEDES-BENZ`).
`PoiDecoder` exposes the label as `categoryName`.

| ID | Label | POIs on disc |
|---|---|---|
| 1 | MOTORWAY ACCESS | 7,683 |
| 2 | M-WAY JUNCTION | 987 |
| 5 | CAR RENTAL | 22,367 |
| 7 | STATION | 27,693 |
| 9 | LIBRARY | 22,304 |
| 10 | POST OFFICE | 72,343 |
| 11 | BUS STATION | 4,313 |
| 12 | CASINO | 1,623 |
| 13 | HIST. MONUMENT | 38,411 |
| 15 | SHOPPING CENTRE | 13,252 |
| 16 | ICE SKATING | 1,041 |
| 17 | FERRY/AUTORAIL | 2,108 |
| 18 | AIRPORT | 1,615 |
| 21 | PARK/RECREATION | 50,048 |
| 22 | ATM CASH | 223,365 |
| 24 | LAW COURT | 4,841 |
| 25 | COMPANY BRANCH | 29,729 |
| 27 | GOLF COURSE | 6,862 |
| 29 | HOTEL/MOTEL | 224,308 |
| 30 | CINEMA | 9,227 |
| 31 | HOSPITAL | 402,665 |
| 32 | GROCERY STORE | 166,540 |
| 33 | EXHIBITION CENTRE | 2,190 |
| 34 | MUSEUM | 22,752 |
| 37 | AERODROME | 1,753 |
| 38 | PARK & RIDE | 6,410 |
| 39 | M.-S. CAR PARK | 21,234 |
| 40 | CAR PARK | 148,077 |
| 41 | LOCAL TRAIN | 15,594 |
| 44 | REST AREA | 9,740 |
| 45 | POLICE STATION | 25,360 |
| 46 | RESTAURANT | 726,892 |
| 47 | SCHOOL | 242,926 |
| 50 | SKI RESORT | 1,469 |
| 51 | WINERY | 11,114 |
| 52 | BOWLING CENTRE | 2,577 |
| 53 | ACTIVE SPORTS | 68,518 |
| 54 | STADIUM/ARENA | 4,644 |
| 55 | CITY HALL | 38,183 |
| 56 | PETROL STATION | 123,670 |
| 57 | THEATRE | 9,980 |
| 58 | TOURIST INFO | 11,377 |
| 59 | TOURIST SITE | 27,774 |
| 60 | UNIV./COLLEGE | 11,004 |
| 62 | AMUSEMENT PARK | 1,187 |
| 63 | MARINA | 3,163 |
| 68 | NIGHTLIFE | 153,975 |
| 69 | MERCEDES-BENZ DEALER | 2,953 |
| 72 | BORDER XING | 2,419 |
| 73 | M-WAY SERVICES | 3,330 |
| 74 | PARKING FACIL. | 0 |
| 93 | EMBASSY | 7,388 |

ID 74 (`PARKING FACIL.`) is defined but never used. IDs missing from the table
(3, 4, 6, 8, …) are not defined in this file either. Notes on content:
- 22 `ATM CASH` holds mostly bank branches.
- 31 `HOSPITAL` holds all medical POIs, including doctors, dentists and care homes.
- 25 `COMPANY BRANCH` includes lawyers and offices.
- 73 `M-WAY SERVICES` covers Belgrade's generic `BENZINSKA STANICA` and `ODMORISTE` entries.

### 4.2 Subcategories (the `extra` field)

Next to the category table, `ED722a.LIT` has more lists in the same entry format
and in about 12 languages: restaurant cuisines, shop types, sports facilities,
nightlife and business types, hotel stars, price levels, accepted cards, and a
list of POI **attribute names** (e.g. `614` cuisine, `25` 24-hour opening,
`26` fuel type, `648` rest-area type). On this disc only four categories carry a
value, in the POI's `extra` text field (bit 0x80). The field is a comma-separated
list (e.g. `9,$R=1`):

| Category | `extra` value | Meaning | Status |
|---|---|---|---|
| 46 RESTAURANT | bare number, e.g. `9` | cuisine ID (table below) | **confirmed**; 600,535 restaurants, every value named |
| 44 REST AREA | `64=2` … `64=5` | rest-area type | **inferred** from names; no value table found |
| 27 GOLF COURSE (and golf-club restaurants) | `$R=1` | a golf-related flag | unknown |
| 56 PETROL STATION | `$2=0` / `$2=1` | a boolean flag, not "motorway station"; possibly 24 h opening or a fuel flag | unknown |

`PoiDecoder` returns the decoded part as `subcategory`
(`{id, name, kind, inferred}`); the raw `extra` string is kept in `fields`.

**Restaurant cuisines** (English table in `ED722a.LIT` at about 327 KB, IDs 1–102).
The mapping was checked against restaurant names for each value, e.g.:

| ID | Cuisine | Restaurants | Typical names |
|---|---|---|---|
| 9 | ITALIAN CUISINE | 79,109 | trattoria, pizzeria, osteria |
| 47 | SPANISH CUISINE | 77,544 | restaurante, mesón |
| 53 | INTERNATIONAL CUISINE | 70,582 | restaurant, café, hotel |
| 5 | FRENCH CUISINE | 56,675 | auberge, chez |
| 12 | OTHER TYPES OF CUISINE | 40,546 | Pizza Hut, Domino's |
| 6 | GERMAN CUISINE | 38,868 | Gasthaus, Gasthof |
| 27 | FAST FOOD | 26,281 | McDonald's, Burger King, KFC |
| 23 | BRITISH CUISINE | 24,500 | fish & chips, Harvester |
| 3 | CHINESE CUISINE | 23,645 | China, wok |
| 10 | JAPANESE CUISINE | 6,140 | sushi, Wagamama |
| 50 | TURKISH CUISINE | 5,017 | kebab, döner |
| 13 | SEAFOOD | 6,361 | Nordsee |
| 41 | SANDWICHES | 7,306 | Subway, Pret A Manger |

The full ID list is `CUISINE_NAMES` in `webapp/ntg/pois.py`; all 58 IDs occur
on the disc.

**Rest-area types** (`64=N`). These labels are inferred from POI names, not read
from the disc:

| Value | Rest areas | Typical names | Inferred type |
|---|---|---|---|
| 2 | 3,090 | PARKPLATZ …, P52 | PARKING ONLY |
| 3 | 6,250 | RASTPLATZ …, P3 | REST AREA |
| 4 | 381 | RASTSTATION, LKW-HOF, M-RAST | SERVICE AREA |
| 5 | 19 | MIRADOR, AIRE DE REPOS | SCENIC VIEWPOINT |

## 5. Records: position, city and road link

### 5.1 Blocks

The record area holds blocks of 16 POIs (the last one may be shorter). The block
offset table (header 68) gives each block's start as a 3-byte big-endian offset
into the record area. A block is:

```
[category byte] × n       (n = POIs in this block, ≤ 16)
[record] × n              (variable length)
```

### 5.2 Record layout

```
flags  linkflags  dx  dy  z  [extra]  city  [cityExtra]  link  [extension]
```

| Field | Size | Meaning |
|---|---|---|
| `flags` | 1 | bits 1:0 = width−1 of `dx`; bits 3:2 = width−1 of `dy`; bit 4 = `z` is 2 bytes; bits 6:5 = reference point 0–3; bit 7 = one extra byte after `z` |
| `linkflags` | 1 | bit 0 = `city` is 2 bytes (else 1); bit 4 selects a 2-byte offset (else 1); local block is always one byte, local bits 3:1 are zero in the checked source; global bits 3:2 = ID width minus one, bit 1 adds a u16 after city; bit 7 = extension follows |
| `dx`, `dy` | 1–4 each | **signed** big-endian offsets from the reference point |
| `z` | 1–2 | unknown (small values; see §7) |
| `extra` | 0–1 | unknown; present when `flags` bit 7 is set |
| `city` | 1–2 | Local: ZE-NAMEN **name ID** of the city/area (Belgrade: 141 = NOVI BEOGRAD, 240 = ZVEZDARA, 62 = CUKARICA; Monaco: 160 / 170 split MONACO / MONTE-CARLO exactly). Global: legacy raw `cityNameID`, meaning unverified |
| `cityExtra` | 0 or 2 | When `linkflags` bit 1 is set, raw big-endian u16 exported as `cityReferenceExtra`. All 0.38 selected global records store first value 3 plus extra 65535; no association/sentinel semantics established |
| `link` | local 2–3; global observed 2–5 | local block:u8 or global ID of width `1+bits3:2`, followed by offset:u8/u16be (bit 4 selects offset width); see §5.3 |
| extension | variable | u16 total size including header, u16 reference count, then one control byte per up to two references. Low nibble first: bits 1:0 = prefix width minus one, bit 2 = offset width minus one. See §5.5; order/access semantics are unproven |

Position:

```
x = ref[flags>>5 & 3].x + dx
y = ref[flags>>5 & 3].y + dy        (native ED722 units: lon = x/72000, lat = y·0.000009)
```

Linked road: `member-relative link record offset = VEKTORBLOCK[block].sectionOffset + offset`,
which matches `MapEdge.recordOffset`.

Reference points must be read as **signed** 32-bit values: tiles and files west of
Greenwich (UK, Ireland, Spain, Portugal) have negative x. An earlier version read them
unsigned, which put those POIs about 59,640° east; this is fixed.

Local reference widths (corrected by 0.34):

| `linkflags` excluding extension bit | Block width | Offset width |
|---|---|---|
| `0x00`, `0x01` | 1 byte | 1 byte |
| `0x10`, `0x11` | 1 byte | 2 bytes |

Global widths (corrected by 0.35) are `prefixWidth = 1 + bits3:2` and `offsetWidth = 1 + bit4`. Thus `86` gives 2+1 bytes, `96` gives 2+2, and `9A` gives 3+2. The prefix is the big-endian global vector ID stored at vector section +52; the offset is relative to that section start. Both readers retain `linkPrefix`/`linkPrefixBytes` and leave global `linkBlock` null to distinguish it from a local ordinal. Three-byte prefixes in the study have leading zeros; do not normalize their widths during unchanged reconstruction. The previous split consumed the same bytes but misread 22 nonzero short references in the selected study.

### 5.3 Global POIs (`ED722_<n>.poi`)

Country-level POIs live in 16 separate members, `ED722_0.poi` … `ED722_15.poi`, each
with one `GLOBAL POIS` section. The section uses **exactly the same format** as
`LOCAL POIS` (header, text, word table, categories, records); only wider values
occur (3–4 byte coordinate deltas, 1–3 byte link prefixes, the extra field after `city`).
The same `PoiDecoder` reads both with explicit global-reference mode, and all 968 global record blocks fill their space exactly. Equal stream consumption alone does not validate the reference field split, as the short-local correction demonstrates.

[Analysis 0.35](GLOBAL-POI-REFERENCES.md) independently checks 6,241 nonzero references across four country members, including 4,018 reserved records. Every target is a parsed forward descriptor in a detailed XAC block. The whole-disc catalogue also retains byte-identical higher-level copies; global IDs are not exclusive to higher-level containers. Four zero pairs remain unresolved. Global POIs still have no viewer `linkRecordOffset`: cross-member navigation requires both a member identity and an offset, and is not implemented by this field correction.

They contain 15,383 POIs of five categories: 7,678 MOTORWAY ACCESS, 3,278
M-WAY SERVICES, 2,404 BORDER XING, 1,039 AIRPORT, 984 M-WAY JUNCTION. Each file
covers one country or group of countries, e.g. `ED722_0` France (2,154),
`ED722_3` Luxembourg (73), `ED722_11` UK/Ireland (316), `ED722_12` Spain (301),
`ED722_13` Portugal (299), `ED722_14` Germany (3,702).

Positions check out against known places: `LUXEMBOURG, AEROPORT` decodes to
6.216° E, 49.635° N (Findel), `LONDON HEATHROW-TERMINAL 5` to −0.490° E, 51.472° N,
the Madrid-Barajas terminals to −3.57° E, 40.46–40.49° N, and the Canary Islands,
Madeira and Azores fall where they should.

Their link references (e.g. `00 9C A5 | 52 62` in Luxembourg, `67 B9 | 1A 88` in
France) can share a global vector-ID prefix across consecutive items. Analysis 0.35
locates these IDs in `ED722_LU00_1.xac` and `ED722_FRAE_1.xac`; they are not tile IDs
and do not imply an exclusively higher-level `.b` network. Offsets may be u8 or u16.
Global POIs are still shown by position only because cross-member viewer navigation
has not been integrated.

### 5.4 Worked examples

Monaco reference points: ref0 = (534582, 4859952), ref1 = (534322, 4859966),
ref2 = (534371, 4860055), ref3 = (534511, 4861086).

| POI | Record bytes | Decoding | Position | Linked road |
|---|---|---|---|---|
| CASINO DE MONTE CARLO | `01 11` `00DA` `D8` `00` `00AA` `02 05B2` | dx 2 B = +218, dy 1 B = −40, ref0, city 170, block 2 | (534800, 4859912) | (534789, 4859907)–(534801, 4859916) |
| AVIS AV. D'OSTENDE | `04 11` `1B` `FF1E` `01` `00AA` `00 2320` | dx +27, dy −226, ref0 | (534609, 4859726) | (534604, 4859720)–(534655, 4859748) |
| HERTZ BD. ALBERT 1ER | `24 11` `FD` `FE61` `02` `00A0` `00 37E6` | dx −3, dy −415, **ref1** | (534319, 4859551) | (534319, 4859491)–(534323, 4859570) |
| LA SALLE DES PALMIERS | `61 11` `038D` `92` `00` `00AA` `00 02B2` | dx +909, dy −110, **ref3** | (535420, 4860976) | (535409, 4860971)–(535429, 4860986) |

Wider offsets occur in large, sparse tiles. For example, Austria has `flags = 0x86`:
a 3-byte `dx` and a 2-byte `dy`.

### 5.5 Extension references (0.37 correction)

The count is the number of references, not the number of controls. Each control byte describes two references in low/high nibble order, except the final odd reference uses only the low nibble. For each active nibble, prefix width is `1+(nibble&3)` and offset width is `1+((nibble>>2)&1)`. A local prefix names a vector ordinal; a global prefix names a global vector ID. Offsets are vector-section-relative, as for main references. Thus `44` describes two 1+2 references, `55` two 2+2, `66` two 3+2, and mixed controls describe different widths within a pair.

Active bit 3 and nonzero unused high nibbles remain outside the supported subset. Readers preserve unknown layouts as opaque raw data without partial links. `referenceExtension` includes `rawHex`, declared `referenceCount`, `status`, ordered `references`, and an opaque `reason` where applicable. Each reference preserves its byte offset, prefix/offset widths and numeric fields; global `linkBlock` remains null. The existing main reference and `extensionBytes` are unchanged.

The source-verified eight-member study reconstructs all 215,641 bytes and resolves all 46,729 targets, including 1,968 reserved references. Whole-disc structural coverage parses all 37,678 extensions with no opaque layouts; this is broader implementation coverage, not additional exact-target validation. See [POI-EXTENSION-REFERENCES.md](POI-EXTENSION-REFERENCES.md) for source provenance, negative controls, API details and writer limits.

## 6. How it was verified

1. **Text**: every stream on the disc is consumed exactly. Field contents are
   self-evidently right (postcodes, phone numbers with the correct country
   prefixes, brands, streets).
2. **Record lengths**: the length rules in §5.2 were found by requiring that the
   records of each block exactly fill the space up to the next block offset. Each
   rule was added only when a failing block showed a concrete counter-example
   (e.g. `85 01` records repeating the previous POI's coordinates; a record with a
   2-byte link reference). The final rules fit all 191,397 tile blocks and all 968
   global-POI blocks.
3. **Positions and links**: decoded positions were compared against the geometry of
   the road link each POI references. With 3-byte link references, 100% resolve to
   a decoded link, and the median distance to it is 2 m (Monaco, AU00, AU05).
   Belgrade's 7 POIs resolve too (median 5 m).
4. **Categories**: the category index boundaries coincide with content changes
   (car rentals → station → casinos → churches …).

## 7. Open questions

- **Zero reference pairs**: nonzero local two-byte references are resolved as block:u8 + offset:u8. The full-disc local structural inventory has 11,167 short records, including 7,874 zero pairs; global decoding has another 12 zero pairs. Analysis 0.36 validates `06` as a scoped marker on 175 zero records and finds no inline extensions. Alternate-locality entity controls do not establish a fallback pointer. Both readers keep zero-pair road targets null.
- **`z`** and the **extra byte's individual bits**: meanings unknown. The raw byte is exported as `recordExtra`, distinct from textual `fields.extra`. `z` is small and usually
  opposite in sign to dx/dy for 5-byte offsets, so it may be a side-of-road or
  along-link value.
- **The u16 after each reference point**, the u16 at header offset 54, and the
  12 constant bytes at offset 116.
- **The `extra` keyed flags** `$R=1` (golf) and `$2=0/1` (petrol), and how the keys
  (`$R`, `$2`, `64`) encode attribute IDs. Rest-area type names are inferred, not
  read from the disc (§4.2).
- **Global POI links**: main and extension descriptor addresses are resolved in the 0.35/0.37 scopes; reference ordering/access semantics, cross-member viewer navigation and global city-field semantics remain open. Analysis 0.38 preserves the 2-byte field after `city` (`linkflags` bit 1), but explicit source controls do not establish a name association.
- **Search anchors / `FBB` tables**: analysis 0.39 decodes envelope markers and prefix-tree nodes/relative pointers, with numeric anchor leaves. All 4,492 selected bytes reconstruct, but exact city-ID filtering fails 44 reserved leaves. Analysis 0.40 resolves those failures through explicit direct-parent membership and validates all 1,010 scoped leaves. Analysis 0.41 resolves sibling/list ordering; prefix selection and width policy remain open alongside root selection, broader ancestry and search stopping. See [POI-SEARCH-TREES.md](POI-SEARCH-TREES.md) and [POI-LOCALITY-MEMBERSHIP.md](POI-LOCALITY-MEMBERSHIP.md).

## 8. Using it

- `PoiDecoder.decode(payload)` reads local sections and returns, per POI: `poiID`, `name`, `fields`
  (`postcode`, `city`, `street`, `houseNumber`, `phone`, `brand`, `extra`),
  `category`, `categoryName`, `subcategory`, `x`, `y`, `reference`, `z`, `cityNameID`, `cityReferenceExtra`, `linkBlock`, `linkOffset`,
  `extensionBytes`, `referenceExtension`, `flags`, `linkFlags`, `recordExtra` (optional fields are null when absent). It raises `InvalidError` on invalid outer framing; unsupported inner extension layouts remain opaque.
- `PoiDecoder.decode_global(disc)` selects `decode(..., global_references=True)` and returns all global POIs, each with `source`
  (the `.poi` member name). Records also carry `linkPrefix` / `linkPrefixBytes`.
- `/api/global-pois` serves the global POIs (decoded once per opened ISO).
- `GeometryDecoder.decode` adds these as `pois` to the geometry JSON, with
  `linkRecordOffset` resolved to the member-relative link record offset (or `null`).
- Map view: the **Global POIs** toggle (on by default) draws pink diamonds for global
  POIs in view; hovering shows the same tooltip plus the source file.
- Map view: the **POIs** toggle (on by default) draws orange dots. Hover shows name,
  address, phone, brand, subcategory (cuisine, or inferred rest-area type),
  category and POI ID, and highlights the linked road in orange.
