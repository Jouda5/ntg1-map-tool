# House numbers (`HAUSNUMMERN`) — decoded 2026-09-23

This document describes how the `HAUSNUMMERN` section of each XAC tile is decoded:
which street a record belongs to, how house numbers and ranges are packed, and how
each address is tied to a specific road link. The implementation is
`HouseNumberDecoder` in [`webapp/ntg/housenumbers.py`](../../webapp/ntg/housenumbers.py).
The map view shows the numbers when you hover or click a road.

September 28 integration: if a street record cannot be parsed, the reader now
invalidates its section-wide link-reference state until the next absolute
reference. This prevents later relative references from silently using a stale
address; a focused regression test covers that case. The [local repacker](MEMBER-REPACKER.md#house-number-coverage-v7) now reconstructs supported sides, references and indexes on Vatican/Monaco, with independent Swift and raw verification. Two Monaco `00 00` records stay opaque and invalidate the writer's running state until an absolute reset. Unresolved side bytes, header entry count and alignment remain preserved. New-map address generation and edits remain open.

December 28 integration: nibbles `5` to `9` and `C` to `F` are now read as the original
software reads them ([REA-HOUSE-NUMERIC-ENCODER.md](REA-HOUSE-NUMERIC-ENCODER.md) has the
forms). Sections 3 to 3.4 below, what 5.3 says of nibble `9` and the last questions of
section 6 keep the reading of September 23, which differs:

- `5`: the first byte has eight bits of the number, each further one seven. `02 2C` is 300,
  not 556, and a number over 32,767 takes three bytes.
- `6` and `7`: two endpoints of two bytes each.
- `8` and `9`: a start of ten bits and a signed count of steps. There is no leading byte of
  unknown meaning.
- `C` and `D`: a derived range has its own step, one for `C` and two for `D`, not the other
  side's: across from 25 it is 24, 26, across from 1-10 it can be 3, 5, 7, 9, 11.
- `E` and `F`: two endpoints in the form of `5`, each plus 65,536. They are not derived.

On V19 this changes 2,454,604 of 35,450,293 sides (6.9%). Every record is now consumed
byte-exactly, and all 36,095,061 links they name carry the record's own street name. Before,
11 records with a number over 32,767 were rejected and 13 split in the wrong place, with 63
links on other streets.

`HAUSNUMMERN` was the largest undecoded part of the map database — 187 MB, 4% of the
whole disc (see [COVERAGE.md](COVERAGE.md)). It does **not** reuse the name
compression of [NAME-COMPRESSION.md](NAME-COMPRESSION.md); it is a numeric format of
its own.

## 1. Summary

| Result | Value |
|---|---|
| `HAUSNUMMERN` sections read | 2,779 of 2,779 (every intact one on the disc) |
| Header/index self-consistency (index size = 3·count, last index entry = payload size) | 2,779 of 2,779 |
| Street records | 10,947,908 |
| Records consumed byte-exactly by the grammar | 10,918,115 (99.73%) |
| Address groups | 23,477,952 |
| Link references | 36,252,077 |
| House numbers after expanding ranges | 179,933,118 |
| Link references resolving to a decoded link that carries the record's own street name ID | Monaco 902/904 reader references (two unassigned zero records; see below), Nice 21,994/22,015, Cologne 9,355/9,355 |
| OSM house numbers on name-matched streets that are also on the disc (central Cologne) | 96.4% (4,189 of 4,344) |
| Distance from an OSM address point to the link the disc attaches that number to (Cologne) | median 13 m, 93% within 25 m |
| Low-nibble numbers falling left of the link, high-nibble right (Cologne / Belgrade) | 98.2% / 96.9% and 98.6% / 97.1% |
| Side forms decoded to numbers | 98.5% of side slots (§3.4) |

## 2. Section layout

Offsets are relative to the start of the section, i.e. the 20-byte
`HAUSNUMMERN`+length frame is included, as in the other section decoders.

| Offset | Field | Monaco `MO00_1` | Cologne `DE7K_1` |
|---|---|---|---|
| 20 | Version (u16) = 5 | 5 | 5 |
| 24 | Index entry count *N* (u32) | 287 | 2,109 |
| 28 | Index offset (u32) | 48 | 48 |
| 32 | Index size (u32) = 3·*N* | 861 | 6,327 |
| 36 | Address-entry count (u32) | 940 | 11,625 |
| 40 | Payload offset (u32) | 912 | 6,376 |
| 44 | Payload size (u32) | 3,691 | 48,692 |

The index is *N* 3-byte big-endian offsets into the payload. Entry *i* and *i*+1
bound record *i*, so there are *N*−1 records and the last entry equals the payload
size. Equal neighbours mean an empty record — a street with no house numbers — which
is the common case (about half the streets in Monaco).

**Record *i* belongs to street name ID *i*** of the same tile's `ZE-NAMEN` section.
There is no key or name in the section at all; the index position *is* the key. This
was confirmed by record count: every tile's *N*−1 equals its decoded `ZE-NAMEN` name
count exactly (Monaco 286/286, Nice 4,047/4,047, Cologne 2,108/2,108, …).

The address-entry count at +36 tracks the number of *side* entries (see §3) to within
about 1% but is not exactly equal to it; what the remainder counts is not established.

## 3. Record layout

A record is a flat sequence of **address groups**. A group is:

```
<flags byte> <left-side field bytes> <right-side field bytes> <link reference chain>
```

The flags byte is two nibbles: **the low nibble describes the left side of the link,
the high nibble the right side** — left and right of the link's own stored from→to
direction (§5.1). Each nibble is read as:

| Bits | Meaning |
|---|---|
| 0-1 | shape: `0` nothing on this side, `1` a single number, `2` a run of consecutive numbers (from, to), `3` a run of every second number (from, to) |
| 2 | each number is two bytes, big-endian, instead of one |
| 3 | one extra leading byte precedes the numbers |
| 2+3 both set | this side's range is *derived* from the other side's (§3.2); always exactly one byte |

so the byte count a nibble consumes is:

| Nibble | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | A | B | C–F |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bytes | 0 | 1 | 2 | 2 | 0 | 2 | 4 | 4 | 2 | 2 | 3 | 3 | 1 |

Nibble `3` (every second number) is strongly self-checking: across the tiles sampled,
its two endpoints had the **same parity in 100,095 of 100,095 cases**, while nibble `2`
mixes parities — exactly what "odd-only / even-only side" versus "consecutive
numbering" should look like.

Widths for nibbles `8` and `A` are empirical rather than derived: they are the only
values that let every record using them be consumed exactly. Both are rarer than
0.05% of side slots.

### 3.1 Worked example — Boulevard des Moulins, Monaco

Record for name ID 176 (`MOULINS, BOULEVARD DES`), first bytes:

```
01 01 4C 16 00   01 07 2F DC   01 11 2C 8A   10 02 33 7C   …
11 05 02 33 8B   11 09 02 2E EC   …   D1 19 79 2E 5F   D3 1B 1F 97 2F A2
```

- `01 01 | 4C 16 00` — flags `0x01`: low nibble 1 (single), high nibble 0 (nothing).
  House number 1 on the low side. `4C 16 00` is the link reference (§4).
- `01 07 | 2F DC` — number 7, link reference as a delta.
- `10 02 | 33 7C` — flags `0x10`: nothing on the low side, single number 2 on the high
  side. Odd numbers on one side, even on the other, as expected.
- `11 05 02 | 33 8B` — 5 on the low side and 2 on the high side, on the same link.
- `D1 19 79 | 2E 5F` — low nibble 1 (single, 25), high nibble `D` (derived, byte `0x79`).
- `D3 1B 1F 97 | 2F A2` — low nibble 3 (every second number, 27→31), high nibble `D`
  (derived, byte `0x97`).

### 3.2 Derived ranges (nibbles `C`–`F`)

A derived side stores one byte holding **two signed nibbles, each biased by 8**, which
shift the *other* side's range:

```
first = other.first + (byte >> 4) - 8
last  = other.last  + (byte & 15) - 8
```

`RUE DES ROSES` in Monaco is the clearest case. Its record is

```
D3 01 09 97 6C 78 00   D3 0B 11 79 30 68
```

The first group gives 1→9 odd on the low side and byte `0x97` on the high side:
9−8 = +1 and 7−8 = −1, so the high side runs 2→8 even. OpenStreetMap lists exactly
2, 4, 6 and 8 for Rue des Roses. The second group gives 11→17 odd and `0x79`
(−1, +1), so 10→18 even.

Because the offsets shift parity, the byte's nibbles are almost always odd — which is
why they looked like a strange flag field before the rule was found. Adding this rule
alone raised the Monaco match against OSM from 59.5% to 71.5%.

### 3.3 The wide range forms, `A` and `B`

Nibbles `A` and `B` store a **two-byte start followed by a signed count of steps,
biased by `0x80`**: `last = first + step × (byte − 0x80)`, with step 1 for `A` and 2
for `B`. Two things fix that reading:

- on streets that also carry nibble-`5` wide numbers, the two-byte start matches the
  street's own number scale in **7,900 of 8,031** fields, against 131 for reading the
  second byte alone;
- the raw delta is odd about half the time, so `first + delta` would flip parity on
  half of nibble `B`'s every-second-number ranges. Multiplying by the step keeps every
  one of them on a single parity.

Median |delta| is 13, i.e. a typical range of 13 numbers at step 2.

### 3.4 The unresolved forms

Nibble `9` is one leading byte then a **one-byte number**. The number is fixed by
magnitude — it lands inside the street's own number range in 93.7% of cases against
0.1% for any two-byte reading — but the leading byte is not explained. What it is
*not*, measured over Finnish, Belgian and Norwegian tiles (§5.3): a letter suffix, a
position within the enclosing number range (r = 0.005), or a street- or link-level
attribute. It is near-unique per address point.

Nibbles `6` and `7` (0.04% and 0.09%) are consumed at 4 bytes but not interpreted,
and nibble `8` (0.05%) is two bytes carrying no number at all.

Together the unresolved forms are about **1.5% of side slots**; nibbles `0`, `1`, `2`,
`3`, `5`, `A`, `B` and `C`/`D` cover the rest.

## 4. Link references

After the fields, a group carries a **chain** of references to the road links the
numbers sit on. Each chain element's length comes from bits 5-6 of its first byte, and
**bit 7 means another element follows**:

| First byte & `0x60` | Length | Meaning |
|---|---|---|
| `0x00` | 1 | delta, `(b & 0x1F) − 16` |
| `0x20` | 2 | delta, `((b0 & 0x1F) << 8 | b1) − 4096` |
| `0x40` / `0x60` | 3 | absolute: word index `(b0 & 0x3F) << 8 | b1`, `VEKTORBLOCK` block index `b2` |

An absolute reference resolves to file offset `VEKTORBLOCK[block].offset + 2 ·
wordIndex` — the same word-index convention the vector blocks use internally for node
backlinks. Deltas apply to the running word index and keep the current block.

The running value is **front-coded across the whole section, not per record**: a
record may open with a delta and continue from where the previous record left off.
Monaco also contains two `00 00` records that the reader accepts syntactically, but their meaning is unassigned: the ordinary delta interpretation does not land on road descriptors. The restricted writer preserves these records as opaque and clears state; later supported records must restart with an absolute reference.

The check that settles this reading: the link record a reference lands on carries the
record's *own* street name ID in its `ZE-NAMEN` associations. Cologne: 9,355 of 9,355
references, no exceptions. Monaco: 902 of 904. The September 28 writer audit corrects the earlier “two skipped links” explanation: records 6 and 256 are exactly `00 00`, contain no numbers, and their computed targets fall on a node backlink and inside an attribute payload. They are not validated road links. Their control/sentinel meaning is unresolved; all 902 remaining references pass exact descriptor and own-street checks independently in Python and Swift. Nice: 21,994 of 22,015, with 19 unresolved and 2 name mismatches, all from the
single record the grammar rejects there.

## 5. Verification against real maps

### 5.1 Which nibble is which side

Taking every address group that names exactly one link, and comparing the OSM
position of each decoded number against the link's stored from→to direction (sign of
the 2-D cross product):

| Tile | Low nibble | High nibble |
|---|---|---|
| Cologne `DE7K_1` | 1,796 left / 33 right (**98.2% left**) | 60 left / 1,878 right (**96.9% right**) |
| Belgrade `CS0Y_1` | 205 left / 3 right (**98.6% left**) | 8 left / 266 right (**97.1% right**) |

Two cities, two alphabets, same answer, so the low nibble is the left side and the
high nibble the right. The residual few percent are what you would expect from
corner buildings and addresses mapped onto the far side of a junction.

Parity does *not* settle this and was the reason the question stayed open: across 30
tiles the low nibble carries an odd first number 51.4% of the time and the high
nibble 50.3% — i.e. which side gets the odd numbers varies by street, so "odd side"
is not what the nibbles encode.

### 5.2 Against OpenStreetMap

`ED722_DE7K_1.xac` covers Cologne. Comparing the decoded numbers with OSM
`addr:housenumber`/`addr:street` data for a 0.016° × 0.025° box over the city centre,
matching street names on their significant words:

| Measure | Value |
|---|---|
| Streets matched by name | 265 |
| OSM house numbers on those streets | 4,344 |
| Also present on the disc | 4,189 (**96.4%**) |
| Distance from the OSM address point to the link the disc ties that number to | median 13 m, p75 17 m, p90 22 m, p95 27 m |
| Within 25 m / 50 m | 93.2% / 98.9% |

A median of 13 m is what a correct decode should look like: OSM puts the address on
the building, the disc ties it to the road centreline.

Monaco (`ED722_MO00_1.xac`) scores lower — 250 of 347 OSM numbers, 72.0%, median 13 m
— for reasons that are about the data rather than the decode:

- OSM's Monaco address coverage is thin (347 numbers for the whole tile);
- several streets run past the tile edge into `FR9E`, so their upper numbers live in
  the neighbouring tile (`AVENUE DE MONTE-CARLO` has 9 numbers in OSM and 1 here);
- `CHEMIN DES RÉVOIRES` matches a same-named French street in La Turbie whose OSM
  numbers are metric (2168, 2195, …), not the Monaco street's 2–26.

### 5.3 What the side forms are used for

The rarer nibbles are not scattered noise; each is a regional answer to a different
addressing problem. Share of side slots, by country (120-tile sample):

| Country | nibble `5` wide single | nibble `9` | nibble `B` |
|---|---:|---:|---:|
| Finland | 1.1% | **11.3%** | **3.1%** |
| Sweden | **9.6%** | 0.3% | 0.6% |
| Norway | **5.2%** | 1.8% | 0.5% |
| Belgium | 0.8% | 1.9% | 0.1% |
| France | 2.3% | 0.7% | 0.8% |
| Germany | 0.3% | 0.3% | 0.0% |

They also sit on visibly different roads. Median over five tiles (Helsinki, Brussels,
Cologne, Swedish and Norwegian rural):

| Side form | Median link length | Median numbers in the field | Metres per number |
|---|---:|---:|---:|
| `1` single | 68 m | 1 | 68 |
| `2` consecutive run | 72 m | 4 | 12 |
| `3` every second number | 95 m | 5 | 16 |
| `5` wide single | 96 m | 1 | 96 |
| `9` | 86 m | 1 | 86 |
| `B` wide range | 124 m | 1 | 124 |
| `C`/`D` derived | 109–117 m | 2–4 | 24–56 |

So the wide and modifier forms are the sparse-addressing end of the disc: long links
carrying one address each, which is what Nordic rural numbering looks like.

**Nibble `9` marks an exact point inside a block that is already listed.** Taking every
single-number field whose street side also carries a range, and asking whether the
number falls inside one of those ranges:

| Form | Falls inside an already-listed range |
|---|---:|
| `1` single | 9,396 of 70,006 — 13.4% |
| `5` wide single | 0 of 2,520 — 0.0% |
| `9` | **4,384 of 6,631 — 66.1%** |

The same shape shows up three other ways: a nibble-`9` number repeats on its own
street 3.7% of the time against 0.3% for nibble `1`; a nibble-`9` side has a derived
range opposite it 84.9% of the time against 4.8% for nibble `1`; and its leading byte
is near-unique per point (on the 641 links carrying more than one such field, no two
share a value). So the range says "this block is 1-13 odd" and the nibble-`9` entry
says "and number 9 specifically is on *this* link".

**Letter suffixes are not stored anywhere on the disc.** `LOCAL POIS` keeps house
numbers as free text and could hold them: across 60 tiles, 43,863 POI house numbers
are plain digits and 20 contain any letter at all (`121D`, `44A`, `KM 64`). In
Helsinki, 14.9% of the OSM addresses matching a nibble-`1` decode and 9.8% of the
nibble-`3` ones carry a letter in OSM, and the disc stores the bare number in every
case. Nibble `9` is not the suffix field either: 0 of its 27 OSM-matched numbers were
suffixed, below the baseline rather than above it.

## 6. Open questions

Follow-up [header +36 count study](HOUSE-NUMBER-COUNT.md): 23 header-selected sections parse completely, but none of 16 finite count rules survives. LV06, EE0B and reserved SP4N have count mismatches without unresolved side forms, zero records or rejected records. This rules out those known grammar gaps as a complete explanation; no header-count meaning is assigned. The branch is stopped pending discriminating evidence.

September 29 [edit-contract audit](ADDRESS-EDIT-CONTRACT.md): seven frozen explanations of the +36 count all fail Monaco (header 940 versus 650 groups, 911 nonempty sides, 904 references, 1,256 side/reference pairs, 1,633 expanded numbers, 1,504 distinct street/side numbers or 1,450 distinct street numbers). This does not establish value dependence; it prevents treating any of these simple counts as the generation rule. A one-byte Vatican value probe remains unexported pending count/shared-metadata evidence.

- The two Monaco `00 00` records: their ordinary calculated targets are not road descriptors. They are preserved explicitly by the writer, with safe-state invalidation, rather than interpreted as address links or a proven empty-record sentinel. No broader rule has been inferred from these two reused examples.

- The leading byte of nibble `9`. Ruled out so far: letter suffix, position within the
  enclosing number range, and any street- or link-level attribute (§5.3). It is
  near-unique per address point, which leaves a geometric offset along the link as the
  most likely remaining candidate — untested, because the nibble-`9` streets that OSM
  also knows rarely share the individual numbers needed to locate the point.
- Nibbles `6` and `7`: consumed at 4 bytes, not interpreted. Nibble `8`: two bytes
  carrying no number.
- What the header's address-entry count at +36 counts exactly — it tracks the side
  count to within about 1%.
- House-number suffixes (`12a`, `12b`) are **not** stored: this is now answered
  (§5.3), and it is a property of the data rather than a gap in the decoder.
- The 0.27% of records this grammar rejects. They cluster in a few tiles (`FRBN`,
  `FR5G`), which suggests a variant form rather than scattered damage.

## 7. Using it

```python
from ntg.core import Disc
from ntg.housenumbers import HouseNumberDecoder

disc = Disc("/path/to/image.iso", require_full_integrity=False)
item = next(m for m in disc.members if m.name == "ED722_MO00_1.xac")
result = HouseNumberDecoder.decode_item(disc, item, disc.inspect(item))
for name_id, groups in result["streets"].items():
    for g in groups:
        print(name_id, g["leftNumbers"], g["rightNumbers"],
              [r["recordOffset"] for r in g["links"]])
```

`GeometryDecoder.decode` also fills `DecodedMap.houseNumbers`, keyed by link record
offset, which is what the map view uses: hover or click a road and the info line adds
`house numbers: left 1-31 odd, right 2-22 even`.
