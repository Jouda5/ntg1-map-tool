# Local POIs (`LOCAL POIS`) — decoded 2026-09-19

This document describes how the `LOCAL POIS` section of each XAC tile is decoded:
POI names and address fields, categories, positions, and the road link each POI
is attached to. The implementation is `PoiDecoder` in
[`webapp/ntg/pois.py`](../webapp/ntg/pois.py). The map view draws the POIs as
orange dots; hovering one shows its details and highlights its linked road.

The text layer reuses the street-name compression described in
[NAME-COMPRESSION.md](NAME-COMPRESSION.md): same 250-token dictionary format,
same `01`/`02`/`03` codes, same front coding.

## 1. Summary

| Result | Value |
|---|---|
| `LOCAL POIS` sections decoded | 2,812 of 2,812 (every intact one on the disc) |
| POIs decoded | 3,040,978 |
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
| 36 / 40 | Next-letter (`FBB`) tables for on-screen spelling, offset / size | 1244 / 148 | 14044 / 3168 |
| 44 / 46 / 50 | Dictionary count (u16, 250) / offset / size (2500) | 250 / 1392 / 2500 | 250 / 17212 / 2500 |
| 54 | u16, always 8 so far; unknown | 8 | 8 |
| 56 / 60 | Record area offset / size | 3892 / 94 | 19712 / 7144 |
| 64 | Record block count = ⌈N/16⌉ | 1 | 37 |
| 68 / 72 | Block offset table offset / size (3 bytes per block) | 3988 / 3 | 26856 / 111 |
| 76 | **4 reference points**, 10 bytes each: x (u32), y (u32), u16 | see §5 | |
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

Next to the category table, `ED722a.LIT` also has sub-type lists: shop types,
restaurant cuisines (`ITALIAN`, `CHINESE`, `GERMAN` …), card types and price
levels. The `extra` field of restaurants (numbers like `9`, `47`, `53`) and of
other categories (`$2=1`, `$R=1`, `64=3`) probably refers to these, but the
mapping is not decoded yet.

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
flags  linkflags  dx  dy  z  [extra]  city  link  [extension]
```

| Field | Size | Meaning |
|---|---|---|
| `flags` | 1 | bits 1:0 = width−1 of `dx`; bits 3:2 = width−1 of `dy`; bit 4 = `z` is 2 bytes; bits 6:5 = reference point 0–3; bit 7 = one extra byte after `z` |
| `linkflags` | 1 | bit 0 = `city` is 2 bytes (else 1); bit 4 = `link` has a block byte (3 bytes, else 2); bit 7 = extension follows |
| `dx`, `dy` | 1–4 each | **signed** big-endian offsets from the reference point |
| `z` | 1–2 | unknown (small values; see §7) |
| `extra` | 0–1 | unknown; present when `flags` bit 7 is set |
| `city` | 1–2 | ZE-NAMEN **name ID** of the city/area (Belgrade: 141 = NOVI BEOGRAD, 240 = ZVEZDARA, 62 = CUKARICA; Monaco: 160 / 170 split MONACO / MONTE-CARLO exactly) |
| `link` | 2–3 | road link: `block` (vector block number, if present) + u16 offset in that block, the same address form as the street-name associations |
| extension | variable | u16 total size (including itself), u16 count, then more link references (items `04` + one link or `44` + two links). Used for POIs attached to several road segments, e.g. motorway junctions |

Position:

```
x = ref[flags>>5 & 3].x + dx
y = ref[flags>>5 & 3].y + dy        (native ED722 units: lon = x/72000, lat = y·0.000009)
```

Linked road: `member-relative link record offset = VEKTORBLOCK[block].sectionOffset + offset`,
which matches `MapEdge.recordOffset`.

### 5.3 Worked examples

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

## 6. How it was verified

1. **Text**: every stream on the disc is consumed exactly. Field contents are
   self-evidently right (postcodes, phone numbers with the correct country
   prefixes, brands, streets).
2. **Record lengths**: the length rules in §5.2 were found by requiring that the
   records of each block exactly fill the space up to the next block offset. Each
   rule was added only when a failing block showed a concrete counter-example
   (e.g. `85 01` records repeating the previous POI's coordinates; a record with a
   2-byte link reference). The final rules fit all 191,397 blocks.
3. **Positions and links**: decoded positions were compared against the geometry of
   the road link each POI references. With 3-byte link references, 100% resolve to
   a decoded link, and the median distance to it is 2 m (Monaco, AU00, AU05).
   Belgrade's 7 POIs resolve too (median 5 m).
4. **Categories**: the category index boundaries coincide with content changes
   (car rentals → station → casinos → churches …).

## 7. Open questions

- **2-byte link references** (`linkflags` bit 4 clear, about 1% of POIs): they don't
  resolve to this tile's links as either "block 0" or "same block as the previous
  POI". They may point into another tile or structure. The POI position is still
  valid because it comes from the reference point.
- **`z`** and the **extra byte**: meanings unknown. `z` is small and usually
  opposite in sign to dx/dy for 5-byte offsets, so it may be a side-of-road or
  along-link value.
- **The u16 after each reference point**, the u16 at header offset 54, and the
  12 constant bytes at offset 116.
- **The `extra` text field (bit 0x80)**: probably IDs into the sub-type lists in
  `ED722a.LIT` (restaurant cuisines etc.) and `key=value` amenity flags
  (`$2=0/1` on petrol stations, `$R=1` on golf courses, `64=2..5` on rest areas).
- **Search anchors / `FBB` tables**: parsed only structurally (the anchors
  decode to POI names; `FBB` looks like the next-letter tables used by the speller).

## 8. Using it

- `PoiDecoder.decode(payload)` returns, per POI: `poiID`, `name`, `fields`
  (`postcode`, `city`, `street`, `houseNumber`, `phone`, `brand`, `extra`),
  `category`, `categoryName`, `x`, `y`, `reference`, `z`, `cityNameID`, `linkBlock`, `linkOffset`,
  `extensionBytes`, `flags`, `linkFlags`. It raises `InvalidError` on any structural
  mismatch.
- `GeometryDecoder.decode` adds these as `pois` to the geometry JSON, with
  `linkRecordOffset` resolved to the member-relative link record offset (or `null`).
- Map view: the **POIs** toggle (on by default) draws orange dots. Hover shows name,
  address, phone, brand, category and POI ID, and highlights the linked road in orange.
