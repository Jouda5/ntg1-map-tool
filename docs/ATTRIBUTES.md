# Link attributes: what the bits mean

December 1, 2026. Measured by matching XAC links to OpenStreetMap, not
taken from vendor documentation. Code: `ntg1/link_attributes.py` (named
fields), `ntg1/osm_match.py` (matching), `ntg1/osm_pbf.py` (PBF reader).
Reproduce the tables with

```sh
python3 -m ntg1 osm-match ISO ~/.cache/ntg1/osm/luxembourg-latest.osm.pbf ED722_LU00_1.xac ED722_LU01_1.xac ED722_LU02_1.xac
```

## Data and method

- OSM extracts from Geofabrik, December 1, 2026: Monaco (0.7 MB) and
  Luxembourg (48 MB), kept in `~/.cache/ntg1/osm/` (not in the repo;
  © OpenStreetMap contributors, ODbL).
- XAC tiles `ED722_MO00_1`, `ED722_LU00_1`, `ED722_LU01_1`,
  `ED722_LU02_1` (V19, NAVTEQ Q2/2017): 100,777 links with attributes.
- A link matches an OSM highway way when at least two of three points
  along it (20, 50, 80 %) lie within 12 m of that way and the link is
  parallel to it (|cos| ≥ 0.85). **86,703 links matched.** Where both
  carry a name, 92 % agree (the rest are mostly spelling and language
  variants), so the matches are sound.
- A bit's meaning was judged by its rate on links with an OSM property
  against comparable links without it, within the same OSM road class.
  NAVTEQ 2017 and OSM 2026 differ in places, so no rule reaches 100 %.

## The attribute word

`AttributeDecoder` expands each link's 32-bit word from the 2,048-word
`ATTRIBUTE` dictionary in `ED722.xah` (bit 31 of a dictionary entry: the
high half is overridden by a payload word; bit 15: the low half).

| Bits | Meaning | Evidence |
|---|---|---|
| 3, 4 | **Direction of travel**: 00 two-way, bit 3 one-way from → to (stored direction), bit 4 one-way to → from, both set closed to vehicles | OSM two-way: 98.3 % have neither bit. OSM one-way: 80 % carry exactly the right bit, 1.5 % the opposite one, the rest none (NAVTEQ two-way). Both bits: footways, steps, pedestrian zones (Monaco: 187 links) |
| 7–5 | **Speed category** − 1 (NAVTEQ domain 1…8) | OSM maxspeed medians per value: 1 → 130, 2 → 130 (100–130), 3 → 90, 4 → 70, 5 → 50 (30–50), 6 → 30, 7 → 30 (20–30) km/h |
| 10 | **Ramp** (slip road) | `*_link` 88 %, other roads 1 % |
| 12 | clear = **controlled access** | motorways 4 % set, all other classes 97–100 % |
| 13 | **Multiply digitised** (separate carriageway) | motorways 95 %, one-way trunk/primary 29 %, two-way primary 0 % |
| 16 | road carries both directions (this link or a parallel carriageway) | two-way 98 %, motorways 95 %, single one-way streets 0–13 %, ramps 10–17 % |
| 17 | multi-lane | 3+ lanes 28 %, 1–2 lanes 1 % |
| 19 | high-speed road | maxspeed ≥ 110: 58 %, 90: 7 %. The router can ask for chains made only of such links ([XAC-ROUTING.md](XAC-ROUTING.md)) |
| 2–0 | **routing class** 0 (most important) … 7: the router ignores links above its current level | firmware `0x0c38442e`; chain records ([XAC-ROUTING.md](XAC-ROUTING.md)) |
| 9, 8 | link **inside a junction** (short connecting piece of a large crossing) | the paths of the junction records run over these links and roundabout links |
| 30 | two **pair words** follow (see below) | set on roundabouts 94 %, ramps 98 %, motorways 42 % |
| 29 | a **list** follows (see below) | set on motorway / primary / secondary 87–99 %, tertiary 11 %, local roads 1–3 % |
| 29, 25, 24 and 2, 1, 0 | **road class** (functional class), see the table | patterns below |
| 31, 28, 27, 26, 23–20, 18, 15, 14 | always 0 in the expanded word (31 and 15 are the override flags) | all 86,703 links |
| 11 | open (rarely set) | |

Road-class patterns (Luxembourg, bits 29 25 24 · 2 1 0, most frequent):

| OSM class | Patterns |
|---|---|
| motorway | `100·000` 56 %, `100·001` 37 % |
| trunk | `100·001` 48 %, `010·001` 13 % |
| primary | `100·010` 26 %, `100·001` 21 %, `110·010` 17 %, `110·011` 11 % |
| secondary | `110·011` 36 %, `101·011` 28 %, `100·011` 17 % |
| tertiary | `001·100` 52 %, `010·011` 11 %, `001·011` 11 % |
| unclassified, residential, living street, service, track | `001·100` 54–79 %, `001·110` 13–36 %, `001·111` 2–7 % |

The class is network importance (functional class), not the OSM label:
in Monaco the same OSM classes use different patterns (residential there
is 46 % bit 25). For local roads, bit 1 rises with restricted access
(private 51 %, driveways 39 %, residential 17 %). A generator should take
the class pattern from the road's importance in the network, not from the
OSM tag alone.

## Pair words (bit 30)

Two payload words after the link's attribute word. Bit 15 of each is the
payload's "more words follow" marker, not an attribute.

| Bit | Meaning | Rate with / without the OSM property |
|---|---|---|
| word 0, bit 8 | **roundabout** | 99 % / 2 % |
| word 0, bit 11 | **tunnel** | 89 % / 1 % |
| word 0, bit 10 | bridge (weaker) | 45 % / 0 % |
| word 0, bit 1 | unpaved road (also private / service roads) | tracks and unpaved 98 % / 16 % |
| word 0, bit 2 | pedestrian-related | footways etc. 32 % / 0 % |
| word 1, bit 7 | ramp | 98 % / 25 % |

## List (bit 29)

One to three words, mostly a single value shared by many links of a
region (`0x1b5` on most matched Luxembourg roads, `0x100` on CR 358); on
motorways `c010 0149`; three-word forms `c0xx c0xx 00xx` in Monaco. Likely
references to area or route records; not decoded.

## What this gives the generator

For a new road from OSM: direction bits from `oneway` and the stored
direction (`link_attributes.osm_direction`), speed category from
`maxspeed` (`speed_category_for_kmh`) or the class default, ramp,
controlled access, multiply digitised, multi-lane from the obvious tags,
roundabout / tunnel / bridge / unpaved in the pair words, and a class
pattern. The word must be an entry of the `ATTRIBUTE` dictionary (or an
entry plus a half override); pick the existing entry with the wanted bits.

## Encoding OSM roads (Dec 2)

`ntg1/attribute_encode.py` builds the word and pair words for an OSM road:
direction, speed, ramp, controlled access, dual carriageway, "carries both
directions", multi-lane (`lanes` ≥ 3), high-speed (`maxspeed` ≥ 110),
roundabout, tunnel, bridge, unpaved and ramp pair bits from the road's
fields; the routing class, the speed category of roads without `maxspeed`
and all other bits from **templates learned from disc links matched to
OSM** (most common value per OSM road type, access and route number). Bit
29 (list of road numbers, which point at `ZF-NAMEN` records) is only set
when the caller supplies list words.

Bit 29 is the road-number list: set on 95 % of matched roads with an OSM
`ref` and almost never without one.

Measured on matched links, templates learned from other tiles:

| Field | Luxembourg `LU01` (learned from `LU00`, `LU02`) | Monaco (learned from Luxembourg) |
|---|---:|---:|
| routing class exact / within one | 77 % / 94 % | 62 % / 80 % |
| direction | 97 % | 79 % |
| speed category exact / within one | 78 % / 89 % | 58 % / 81 % |
| roundabout pair bit | 100 % | 98 % |
| the three fields of the cost-table index | 60 % | 31 % |

Learning from the same country matters (class and speed conventions
differ). The disc's class is network importance, so part of the gap is
not in the tags at all; the rest is NAVTEQ 2017 against OSM 2026.

For a road that is on the disc already, `inherit` keeps the disc's word and
changes only what OSM states explicitly (`oneway`, `maxspeed`);
`match_segments` finds the disc link under each OSM piece. In Monaco 1,138
of 2,274 OSM vehicle roads lie on disc links over their whole length and
469 in part; 667 are not on the disc (new roads, and service and private
roads NAVTEQ left out).

## Service roads and tracks (Dec 3)

The disc has many of the roads OSM tags as tracks and service roads. Its
links under them, Luxembourg (class, speed category; the most frequent):

| OSM way | Links | On the disc |
|---|---:|---|
| `track`, `tracktype=grade1` (paved) | 11,271 | class 4 at 71–90 km/h 55 %, class 6 at 71–90 km/h 11 %, class 4 at 11–30 km/h 8 % |
| `track`, `grade2` | 863 | class 4 at 71–90 km/h 56 % |
| `service` (no kind) | 2,398 | class 4 at 31–50 km/h 26 %, class 4 at 71–90 km/h 19 %, class 6 about 25 % |
| `service=driveway` | 877 | class 4 at 31–50 km/h 35 %, at 71–90 km/h 23 % |
| `service=parking_aisle` | 645 | class 4 at 31–50 km/h 27 %, class 6 at up to 10 km/h 22 % |

So NAVTEQ has paved farm roads as ordinary rural local roads. A rebuilt
tile keeps them that way where the road is on the disc (`inherit`). A
service road or track **the disc lacks** gets class 6 (local road with
restricted access) and speed category 7 (11–30 km/h) unless a `maxspeed` is
tagged (`attribute_encode.MINOR_CLASS`, `MINOR_SPEED`): with the class and
speed of the disc's own, every new farm track would be a short cut for the
router and for the long-distance levels (a tile with all tracks at class 4
put 1,378 small roads into level 2 where the original has 625). Paved
tracks are not marked unpaved.

`osm_tile.minor_roads` is the selection the Luxembourg disc adds to the
street network: service roads other than parking aisles and driveways, and
`tracktype=grade1` tracks. A selection can be a set of `highway` values or
any test of a way's tags (`osm_tile.wanted`).

## Open

- The list words (road-number records in `ZF-NAMEN`), bit 11, and the exact class semantics (what
  separates `100·010` from `110·011` on primaries).
- ~~Turn restrictions~~: in the node records, not in these words (Dec 2,
  [XAC-ROUTING.md](XAC-ROUTING.md#turn-restrictions-node-records)).
- Whether the router reads these bits as found here (a targeted firmware
  check of the one-way test would confirm bits 3/4).
