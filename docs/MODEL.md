# Road model (ROADMAP M5)

One representation for map content, independent of its source: the
original disc or OpenStreetMap. The writers will compile from it. Code:
`ntg1/model.py` (data classes), `ntg1/model_xac.py` (from XAC tiles),
`ntg1/model_osm.py` (from an OSM extract), `ntg1/model_compare.py`
(geometric comparison). CLI:

```sh
python3 -m ntg1 model ISO ~/.cache/ntg1/osm/luxembourg-latest.osm.pbf ED722_LU00_1.xac ED722_LU01_1.xac ED722_LU02_1.xac
```

## Content

- **Nodes**: native coordinates (`lon = x / 72000`, `lat = y × 0.000009`).
- **Links**: start and end node, shape points, and the attributes the disc
  stores (docs/ATTRIBUTES.md): functional class 1–5 or 6 = pedestrian,
  direction (both / forward / backward / closed), speed category, ramp,
  roundabout, tunnel, bridge, unpaved, controlled access, dual carriageway,
  restricted access; street names; house-number ranges per side
  (`HouseRange`: start at the link start, end, step 1 or 2). `source` keeps
  the origin; for XAC links the raw attribute payload (dictionary index,
  word, pair and list words, local tail), so a writer can reproduce the
  original.
- **Places** (towns, districts, postcodes) and **POIs** (name, NAVTEQ
  category, position, address and phone fields).
- `merge_chains()` joins links through degree-2 nodes with equal
  attributes: XAC stores road shape as nodes (in Monaco 1,425 of 2,105
  nodes have degree 2), OSM as way geometry.

## From XAC

Per detailed tile: every link with its decoded attributes and names,
house numbers from `HAUSNUMMERN`, POIs from `LOCAL POIS`. Functional class
= bits 2–0 of the attribute word (bit 2 → class 5, otherwise bits 1–0 + 1;
both direction bits → pedestrian). Not yet: joining tiles at their
boundary nodes, places from `ZF-NAMEN`/LIT.

## From OSM (first version)

- Roads: `highway` ways split at junctions (nodes shared by ways, and way
  ends). Class from the tag, calibrated on the disc: motorway 1, trunk 2,
  primary 3, secondary 4, tertiary and below 5, footways etc. pedestrian;
  ramps one class below their road. Direction from `oneway` (and implied for
  motorways and roundabouts); speed category from `maxspeed`, else a
  default per class; flags from `junction`, `tunnel`, `bridge`, `surface`,
  `access`.
- House numbers: address points (nodes and buildings with
  `addr:housenumber` and `addr:street`, or `addr:place` for a village
  without street names) go to the nearest link of the same street within
  80 m, on the side they lie, sorted along the link. A Czech or Slovak
  `1234/5` gives the orientation number 5 (docs/XAC-WRITER.md).
- Places: `place=*` nodes. POIs: a table of common OSM tags → the disc's
  POI categories (`POI_PETROL_GASOLINE_STATION`, …; 52 categories exist).

## Comparison: XAC (2017) against OSM (2026)

Both networks sampled every 10 m; a sample counts as present in the other
model when a link passes within 15 m. OSM roads count only within 150 m
of an XAC node (the extract is larger than the tile).

| | Monaco | Luxembourg |
|---|---:|---:|
| XAC road length | 63 km | 8,552 km |
| XAC length also in OSM | 99.1 % | 94.4 % |
| OSM classes 1–4 also on the disc | 74–96 % | 93–99 % |
| OSM local roads / paths also on the disc | 77 % / 74 % | 58 % / 50 % |
| Functional class equal (within one) | 68 % (95 %) | 83 % (98 %) |
| Direction of travel equal | 72 % | 93 % |
| House numbers | XAC 2,252, OSM 367 | XAC 272,544, OSM 155,352 assigned |

Reading: the 2017 disc and 2026 OSM agree on the main network and on
one-way rules; OSM has far more tracks, service roads and footpaths (a
generator has to choose which to include, by class and by what NAVTEQ
included); Monaco's lower direction agreement comes from pedestrian areas
(OSM footways vs disc links). OSM house numbers depend on the country's
address coverage (Luxembourg imports its national register; Monaco has
little).

## Next

- XAC: join tiles at boundary nodes; places and postcodes (LIT, `.ort`).
- OSM: turn restrictions (relations), address interpolation lines, place
  hierarchy and postcodes, which minor roads to include.
- The compilers from the model: LIT and GDB generation (writers for the
  formats exist), then XAC (road blocks with relationship records and
  costs, names, house numbers, search), whose relationship-record rules
  are still open.
