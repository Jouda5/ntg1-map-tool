# House numbers (`HAUSNUMMERN`) — decoded 2026-09-23

This document describes how the `HAUSNUMMERN` section of each XAC tile is decoded:
which street a record belongs to, how house numbers and ranges are packed, and how
each address is tied to a specific road link. The implementation is
`HouseNumberDecoder` in [`webapp/ntg/housenumbers.py`](../webapp/ntg/housenumbers.py).
The map view shows the numbers when you hover or click a road.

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
| House numbers after expanding ranges | 162,846,632 |
| Link references resolving to a decoded link that carries the record's own street name ID | Monaco 902/904, Nice 21,994/22,015, Cologne 9,355/9,355 |
| OSM house numbers on name-matched streets that are also on the disc (central Cologne) | 96.4% (4,189 of 4,344) |
| Distance from an OSM address point to the link the disc attaches that number to (Cologne) | median 13 m, 93% within 25 m |
| Low-nibble numbers falling left of the link, high-nibble right (Cologne / Belgrade) | 98.2% / 96.9% and 98.6% / 97.1% |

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

### 3.3 Partially decoded forms

Nibbles `9`, `A` and `B` (bit 3 set) put one extra byte in front of the numbers. Its
meaning is **not established**. The decoder reads the first number after it and emits
that as a single number, ignoring the modifier and any trailing byte:

- the byte after the modifier lands inside the street's own number range in 93.7%
  (nibble `9`) and 93.1% (nibble `B`) of cases, versus 0.1% / 81.4% for any
  two-byte reading, which is what fixes it as the number;
- for nibble `B` the byte after it is *not* a same-parity partner (48.8%), so it is
  not a plain range end and no range is claimed.

Nibbles `6` and `7` (0.04% and 0.09%) are consumed at 4 bytes but not interpreted.
Together the unresolved forms are about **2.5% of side slots** (measured over 40
tiles, 312,794 slots); nibbles `0`, `1`, `2`, `3`, `5` and `C`/`D` cover 97.4%.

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
This is why a two-byte record such as Monaco's `00 00` is legal.

The check that settles this reading: the link record a reference lands on carries the
record's *own* street name ID in its `ZE-NAMEN` associations. Cologne: 9,355 of 9,355
references, no exceptions. Monaco: 902 of 904 (two point at links the geometry decoder
skips). Nice: 21,994 of 22,015, with 19 unresolved and 2 name mismatches, all from the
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

## 6. Open questions

- The meaning of the leading modifier byte on nibbles `8`, `9`, `A`, `B`, and how the
  trailing byte of `A`/`B` completes the range.
- Nibbles `6` and `7`: consumed, not interpreted.
- What the header's address-entry count at +36 counts exactly — it tracks the side
  count to within about 1%.
- House-number suffixes (`12a`, `12b`) have not been located; they may be what the
  modifier byte encodes.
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
