# Roundabouts from OSM (analysis, Dec 7, 2026)

Fault 1 of the first car test of `czechia-osm` v5
([HARDWARE-TESTS.md](HARDWARE-TESTS.md), "`czechia-osm` v5 in the car"): the
home village's only roundabout is new in OSM (the 2017 data has a plain
junction there). The map draws it as a small ring (about 15 m across at the
50 m scale), but the calculated route runs along the short side of the ring,
clockwise, against the direction of travel (Czechia drives on the right, so
roundabouts run counter-clockwise). Place names are in the git-ignored
`outputs/HOME-TESTS.md`.

This is a desk analysis of the code and the docs: no data of the built
image was read here (the source ISO, the OSM extract and the image are on
the build Mac). **No code is changed.** The findings below say which parts
are certain from the code and which need a look at the built image.

## How the original disc encodes a roundabout

From the measurements in [ATTRIBUTES.md](ATTRIBUTES.md) and
[XAC-ROUTING.md](XAC-ROUTING.md):

| Where | What a roundabout link carries |
|---|---|
| Attribute bits 4–3 (level 1) | one-way: bit 3 along the stored from → to, bit 4 against it. NAVTEQ stores the ring as ordinary one-way links; there is no "roundabout direction" separate from this |
| Bit 16 | clear (the link does not carry both directions) |
| Bit 30 and pair word 0 bit 8 | the **roundabout flag**: pair words on 94 % of matched roundabout links, bit 8 on 99 % of them (2 % on other links) |
| Routing records (level 1) | ring links are **internal links**: every legal way from a link entering the ring to a link leaving it gets a pair of short records (direction 1 at the entry, 2 at the exit), driving all the way round is a U-turn record, and ring links are never part of a chain (no wide records over them) |
| Levels 2–4 | bit 30 is cleared on higher-level links, so there the ring is only one-way runs with the direction of their detailed links |
| Map (GDB) | no roundabout bit is known; the map only draws the ring |

What the guidance does with the flag (the "roundabout, take the second
exit" announcement) is not traced in the firmware, but the flag and the
junction records are the only roundabout-specific data on the disc.

## What the builder does with an OSM roundabout

1. `osm_tile._graph_once`: the ring is a closed way; it is cut at every node
   it shares with another road, simplified (Douglas–Peucker, 3 m for
   country builds, `osm_country.SIMPLIFY_M`) and every remaining segment
   becomes a link **from → to in the way's node order**. A small ring
   becomes a polygon of a few straight links between the arms.
2. `model_osm.link_from_tags`: `junction=roundabout` (or `circular`) without
   an `oneway` tag counts as one-way along the way (`_oneway`), so the link
   is `forward`, and `roundabout=True`.
3. `osm_xac.new_tile_input` gives each link its attribute word in one of
   three ways:
   - **matched to a disc link** (`attribute_encode.match_segments`: two of
     three points within 10 m of the same disc link, parallel to it): the
     disc link's word (flipped when stored the other way) with OSM's explicit
     direction and speed applied (`attribute_encode.inherit`), and **the
     disc link's pair and list words unchanged**;
   - **not matched**: a new word from templates (`attribute_encode.encode`),
     with bit 30 and pair word 0 bit 8 from `link.roundabout`;
   - **not matched, on a way that has a matched piece elsewhere**: the word,
     pair words and list words of the nearest matched piece of the same way
     ("like").
   Then only the routing class changes (`even_classes`, `connect_classes`).
4. `local_records.short_records` makes the junction records from the
   internal links (pair word 0 bit 8 or 6, or attribute bits 8/9), respecting
   one-way bits and turn restrictions.
5. Levels 2–4 (`higher_levels.transit_links`, `merged_links`,
   `osm_xac.level2_tile`): runs of selected level-1 links between kept
   nodes; a run takes the attribute word, and so the direction, of its first
   link.

## Findings

**1. A new roundabout can lose its roundabout flag (certain, depends on the
shape).** When a piece of the ring lies on a 2017 road (within 10 m and
parallel to it), the piece is treated as that old road: it keeps the old
link's pair words, which have no roundabout bit, and through the "like"
rule that word, pair words included, goes to **every other piece of the same
ring way**. One match is enough to make the whole ring an ordinary road.
Only the direction is safe: `inherit` sets it from the `junction` tag.
Without the flag the ring is not internal, so it gets no junction records
and no U-turn record, it can be part of a chain, and guidance has nothing
that says "roundabout". It also takes the other bits of the old road (for
example bits 8/9 of a 2017 junction's internal links, bit 13, the
road-number list).

A synthetic check (`match_segments` on an old straight road and a ring
simplified at 3 m): a small ring of 4 to 6 straight links between its arms
matches nothing, whatever its offset from the old road; a ring of 12 m
radius whose centre is 4–16 m off the old road has 2 of its 8 links matched,
so it loses the flag entirely. Which case the home roundabout is needs the
built image.

**2. By the code, the ring's one-way direction is right.** Every way of
giving a ring link its word ends with the direction of the OSM way: `forward`
along the link's stored from → to (templates and `inherit` alike; the
"like" rule copies within one way, whose pieces are all stored in way
order). Nothing later rewrites bits 4–3. So the code alone does not explain
a route that drives the ring the wrong way. The candidates, roughly from
most to least likely, all to be checked on the built image:

| | Candidate | How to tell |
|---|---|---|
| a | The OSM ring is tagged two-way (`oneway=no`, or no `junction` tag on a newly mapped ring), or mapped as pieces in the wrong order | the ring way's tags in the extract |
| b | The ring lies on a tile edge or a split line: the border code (`osm_xac._agree`, `osm_tile._border_splits`) expects a way to cross an edge once each way and the ring crosses it twice | the tile of each ring link; border nodes on the ring |
| c | A higher-level link (levels 2–4) that covers the ring is two-way, see finding 3 | direction bits of the level-2/3/4 links whose runs contain ring links |
| d | The route line is drawn from level-2 references that expand to other level-1 links than the route used (`osm_xac.encode_references`) | expand the level-2 paths over the ring |
| e | The router treats a ring without the flag, or our junction records, differently than we assume (records match the disc's in 99.5 %, so unlikely) | compare the ring's records with a 2017 roundabout of the same tile |

**3. Higher levels can merge a one-way and a two-way piece (certain, general,
probably not this roundabout).** `higher_levels.kept_nodes` keeps a node
where the selected network branches, ends, crosses a border or changes class,
but not where the **direction of travel changes**. A two-way street that
goes on as a one-way street of the same class becomes one level-2 link, and
`level2_tile` gives it the direction of its first piece: two-way over the
one-way part, or one-way over the two-way part. Levels 3 and 4 use the same
code. Simulated roundabouts with two-way arms (2, 3 and 5 arms) do not
trigger it, because every used arm has both ring directions at its node, but
one-way streets in towns do. The 27 of 235 level-2 nodes of Monaco that the
node rule does not explain ([XAC-ROUTING.md](XAC-ROUTING.md)) may partly be
such nodes.

**4. A two-arm ring becomes two links between the same two nodes.** With
3 m simplification a small ring with two arms is two straight links, one
each way, over the same line. Each is still one-way, but the route line is
then drawn straight through the middle of the ring, and anything that tells
links apart by their end nodes cannot. Not the case of the home roundabout
(it has more than two arms on the map).

## Proposed fix (to be approved before any code change)

1. **The roundabout flag from OSM always.** In `osm_xac.new_tile_input`, a
   piece of a `junction=roundabout`/`circular` way does not inherit from a
   disc link that is not a roundabout itself: it is encoded from templates
   (it is a new piece of road). The "like" rule never copies a word onto a
   ring piece from a piece of another kind. More generally, `inherit` should
   also take what OSM states explicitly into the pair words (roundabout,
   tunnel), as it already does for direction and speed.
2. **Keep a node where the direction of travel changes** (as walked along
   the run) in `higher_levels.kept_nodes`, and check in `level2_tile` that
   every link of a run has the run's direction. This changes the level-2
   nodes of every rebuilt tile, so the compare against the disc's own level
   2 (`python3 -m ntg1 level2`) has to be rerun.
3. **Tests** with a synthetic tile: an old plain junction and a new ring
   over it. Every ring link one-way along the way and flagged; junction
   records for every entry → exit and a U-turn; no chain over the ring; the
   level-2 runs through it one-way. And a one-way street continuing a
   two-way street at level 2.
4. **A desk check of a place in a built image**, so the car tests can be
   followed up without the car: the links near a position at levels 1–4
   with direction, roundabout flag, internal bits, class, junction records
   and the OSM tags of their ways, beside a 2017 roundabout of the same tile
   for comparison. Run first on `test-czechia-osm-v5.iso` at the home
   roundabout; that tells which of 2a–e is the cause before any fix is
   written.

Order: 4 first (it decides whether more than 1 and 2 is needed), then 1 to 3,
then a new image and the same route in the car, plus guidance into the
roundabout (is an exit announced?).
