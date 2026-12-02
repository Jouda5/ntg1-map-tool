# XAC routing records: what the local tails mean and how to generate them

December 2, 2026. This closes the open question "local relationship records
(bit 8, modes, multiplicity): generation rule unknown". Code:
`ntg1/local_records.py`, tests `tests/test_local_records.py`. Compare the
rules with any detailed tile:

```sh
python3 -m ntg1 local-records ISO ED722_MO00_1.xac ED722_LU00_1.xac
```

The storage format (record sizes, target addresses, end groups) was already
known ([LOCAL-LINK-REFERENCES](archive/LOCAL-LINK-REFERENCES.md),
[LOCAL-ENDPOINT-GROUPS](archive/LOCAL-ENDPOINT-GROUPS.md)). New here: what
the records are for, which ones a tile needs, and every field in them.

## The router works at a level

- The low three bits of a link's attribute word are its **routing class**:
  0 is the most important road, 7 the least. Classes 0–3 are functional
  classes 1–4; 4 and 5 are local roads; 6 and 7 are local roads with
  restricted access.
- The router has a current **level** and skips every link whose class is
  above it. Far from start and destination the level is low, so only main
  roads are searched. Firmware: the level is the word at `0x0c657918`;
  the neighbour loop compares `attribute & 7` with it at `0x0c38442e`.
- A link end that has records is marked in its payload header (mode bits);
  only then the router reads them (`0x0c39c958`, called from the expansion
  loop at `0x0c3843e2`). Without a usable record it expands the node as
  usual. The records are shortcuts and junction tables on top of the plain
  graph, not a second network.

## Wide records: chain shortcuts

A wide record (header `0x0700`, three extra words) says: *from this link
end, at level L, the road runs without a choice to that link*.

Take the network of links with class ≤ L. A **chain** is a run of links
through nodes that have exactly two such links. Along a chain:

- all links have the same class and the same direction of travel (two-way,
  or one-way in the same sense),
- attribute bits 9, 10, 11, 12 and 30 agree,
- no link is a roundabout, tunnel or other special link (pair word 0 bits
  8, 11, 2, 6),
- a link that ends at a tile-border node is left out.

A chain of **at least five links** gets one record at its first link
pointing to its last link, and one back. The links in between are skipped.
The same road usually gives different chains at different levels (side
roads of class 6 only split it when the level is 6 or 7), so one link end
can carry several records. Where two levels give the same chain, only the
higher level is stored. Records at one link end are stored by rising level.

The router picks the record with the smallest level that is ≥ its own level
(`0x0c39cad0`–`0x0c39cb22`), which is the longest chain it may use.

| Word | Content |
|---|---|
| 1, bits 2–0 | level L |
| 1, bits 4–3 | direction bits of the source link (attribute bits 4–3) |
| 1, bits 7–5 | speed category − 1 of the mean speed over the skipped links (length ÷ time, with a typical speed per category) |
| 1, bit 8 | every skipped link has attribute bit 19 |
| 1, bits 12–10 | attribute bits 12–10 of the source link |
| 2 | cost: for each skipped link length × cost per metre (`ETA-KOSTEN`, index from attribute bits 12–10, class, speed), plus a penalty per degree of bend ([LOCAL-COST-FORMULA](archive/LOCAL-COST-FORMULA.md)) |
| 3 | length of the skipped links in metres |

Words 2 and 3 use the base-4 number format (`mantissa << 2·exponent`).

**Bit 8** was the long-standing unknown. The firmware copies it to row flag
17 and tests it in one place (`0x0c39cb34`): when the option word at
`0x0c654ef4` is set and the level is 2 or lower, the router raises the
level to 3 and only takes chains with bit 8. So bit 8 marks chains that
stay on roads with attribute bit 19 (fast roads), for a route option that
wants those. Which menu option sets `0x0c654ef4` is not traced.

## Short records: ways through a junction

A short record (header class 2 or 6, no extra words) describes one way
through a **junction made of internal links**. Internal links are
roundabout links (pair word 0 bit 8), links with pair word 0 bit 6, and
links with attribute bit 8 or 9 (the short connecting pieces inside a
large crossing).

For every link that can be driven into the junction and every link that
can be driven out of it, the shortest legal path over internal links gives
a pair of records: one at the entering link (direction 1) and one at the
leaving link (direction 2, used by the backward search). If the same
internal links can be driven both ways, there is one record with direction
0 at each link instead. Driving all the way round a roundabout back to the
own link is stored as a U-turn record.

| Header bits | Content |
|---|---|
| 3–0 | code for path length ÷ straight distance between the two link ends: index into 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 40, 48, 56, 64 (twice the ratio; firmware table `0x0c21415c`, read at `0x0c21419c`; the straight distance counts as at least 5 m) |
| 4 | 1 (0 in a handful of records) |
| 5 | end of the source link: 0 from, 1 to |
| 7–6 | direction: 0 both, 1 source → target, 2 target → source, 3 none |
| 9–8 | 2 (record kind) |
| 11–10 | direction once more; both fields must allow the drive (table at `0x0c39c4c4`). They differ in under 2 % of the records, e.g. 3 here for a forbidden turn |
| 12 | U-turn |
| 13, 14 | target in another vector block; another record follows |

"Class 6" and "class 2" of the older notes are the same record kind with
direction 1 and 2 in bits 11–10.

## How well the rules reproduce the disc

`compare` generates the records of a tile from its links alone and matches
them with the stored ones.

Thirty tiles spread over the whole disc (every 97th detailed tile, none
of them used to find the rules):

| | On the disc | Generated too | Generated, not on the disc |
|---|---:|---:|---:|
| Wide records | 123,990 | 121,906 (98.3 %) | 7,014 |
| Short records with matching direction fields | 71,606 | 71,271 (99.5 %) | 4,495 |
| U-turn records | 7,123 | 6,023 (84.6 %) | 17 |

Of the matched wide records, the level is equal in all, the whole first
word in 99.6 %, the length within 5 % in all and the cost within 5 % in
99.7 %. Of the matched short records, the length code is equal in 96.9 %
(the rest are one step off: the tile stores no shape points, so path
lengths are approximate). 1,182 short records (1.6 %) have two different
direction fields.

The misses and extras are small groups that the rules do not cover yet:
some chains the disc does not store (about 5 % of the generated ones),
junction paths the disc leaves out (about 6 %, probably turn restrictions,
which are stored in the node records and not read here), U-turn records at
junctions that are not roundabouts, and the direction fields that differ.

For a new map this is enough: every generated record is true for the
generated graph (a chain really has no branch at its level, a junction path
really exists), and the router treats records as shortcuts.

## What a compiler has to do

1. Give every link its class (low three attribute bits), direction, speed
   category and the internal/roundabout flags.
2. Run `wide_records` and `short_records` on the tile's graph.
3. For each link end, order the records ("to" end first, then "from" end;
   wide records by level), fill in target addresses once the links are laid
   out in their vector blocks, and write the words with `encode_tail`. The
   payload mode says which ends have records. All stored tails of Monaco
   re-encode to the same words.

Open: the list words of the attribute (bit 29), node records for turn
restrictions, and the higher levels (`_2` tiles, `.b`/`.v`).

## First look at the `_2` tiles

Not a result yet, only where the next step starts (Monaco and Luxembourg
`LU01`):

- Every node of a `_2` tile is a node of the `_1` tile (same coordinates).
  All tile-border nodes are kept, and mostly nodes where three or more
  roads of class ≤ 4 meet.
- 88 % of the `_2` links are a chain of `_1` links of the link's own class
  between two kept nodes (1 to 10 and more links long). So a `_2` link is
  a merged chain, and `LAYER 1 VERWEISE` names the links it stands for.
- The `_2` tile is a selection, not a class cut: in `LU01` it covers all
  links of classes 1 and 2, 68 % of class 3, 5 % of class 4 and none of
  classes 6 and 7. Which roads are selected is the open rule (roads used
  by through traffic would fit).
- Most `_2` links carry two extra payload words (the quantities of the
  merged chain); some have local tails of their own.
