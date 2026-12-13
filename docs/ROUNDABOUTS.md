# Roundabouts from OSM (analysis, Dec 7, 2026)

Fault 1 of the first car test of `czechia-osm` v5
([HARDWARE-TESTS.md](HARDWARE-TESTS.md), "`czechia-osm` v5 in the car"): the
home village's only roundabout is new in OSM (the 2017 data has a plain
junction there). The map draws it as a small ring (about 15 m across at the
50 m scale), but the calculated route runs along the short side of the ring,
clockwise, against the direction of travel (Czechia drives on the right, so
roundabouts run counter-clockwise). Place names are in the git-ignored
`outputs/HOME-TESTS.md`.

A desk analysis of the code and the docs, then a read-only check of the
built image on the build Mac ("Check of the built image" below). **No code
is changed.**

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

## Check of the built image (Dec 7, evening)

Read-only, on the build Mac, of `test-czechia-osm-v5.iso` (scripts and dumps
in `~/scratch/rb` there; coordinates and link ids of the home area only
there and in `outputs/HOME-TESTS.md`).

**The ring at level 1.** Seven links, every one **one-way and
counter-clockwise** (bits 4–3 right), bit 16 and bits 8/9 clear on all.
Only **two of the seven carry the roundabout flag** (pair words `8100
0000`). The other five have no pair words: two pieces matched a 2017
two-way road (one of them also kept that road's five list words, bit 29)
and three took their word through the "like" rule. So OSM has the ring as
at least two ways, and on each way with a matched piece the flag is gone
(finding 1, confirmed). OSM's tagging is right: the matched pieces turned
from the old road's two-way to one-way counter-clockwise, which `inherit`
only does on a `junction`/`oneway` tag. (The Czech extract is no longer on
the build Mac, so the tags themselves were not listed.)

Junction records exist only over the two flagged links: entries at their
start, exits at their end, counter-clockwise; no U-turn record, no wide
record over the ring. A 2017 roundabout in the same tile has the flag on
every ring link (stored both ways round, bit 3 or bit 4 as the storage
direction needs), records only on the arms (entry, exit, U-turn).

**What the route did.** A shortest-path search on the built level-1 graph,
from the home side to the arm the route left by: with one-ways respected it
goes three quarters round the ring (five links, about 203 m); with
one-ways ignored it takes the short side clockwise over two **unflagged**
ring links (about 175 m). The second is the route in the photo. So the unit
drove against the one-way bits of two links that store them correctly.

Ruled out at this roundabout: OSM tagging, wrong direction bits at level 1,
the higher levels (no level-2/3/4 link covers the ring), a tile edge (no
border node within 70 m).

**What is left.** The unit did not apply bits 4–3 on two ordinary one-way
links that were built from OSM. In the original the whole ring is
internal, so the router only crosses it through junction records, which
allow only counter-clockwise paths; with the flag on every ring link our
disc would behave the same here. But no generated one-way street had been
driven in the car before, and bits 4–3 rest on statistics against OSM
([ATTRIBUTES.md](ATTRIBUTES.md); the firmware's own one-way test is not
traced). So either the firmware takes one-way from something we do not
write (the dictionary entry rather than an override word, the list words,
a record), or it treats these links differently from internal ones. That is
open and affects every one-way street from OSM, not only roundabouts.

**Also found.**
- One arm is cut off: the main road from the village centre ends 16 m short
  of its ring node (a dead end), so traffic from that side has to enter the
  ring at the next arm. Cause not known yet (needs the OSM extract).
- Finding 3 confirmed: in the home tile 11 level-2 links, 2 level-3 links
  and 3 level-4 links are two-way over runs that contain one-way pieces (the
  original, same tile: none). Two of them are on other new roundabouts, so
  long routes can drive those clockwise.

## Fix (Dec 7, branch `claude/project-thread-1bvkj4`)

Approved by Tomas after the check; proposals 1 to 3 below are done:

- `attribute_encode.may_inherit`: a piece of a `junction=roundabout` or
  `circular` way takes a disc link's word only when that link is a
  roundabout itself (pair word 0 bit 8), and a plain piece never takes a
  roundabout's. `osm_xac.new_tile_input` drops the other matches, so such a
  piece is encoded from the templates with the flag, and the "like" rule
  has no plain word to copy onto the ring. A new ring is internal on every
  link again: junction records from every entry to every exit, a U-turn
  record, no chain over it, as on the original.
- Higher-level links take the direction of their whole run, as the disc
  does (rule corrected the same day, below): `higher_levels.run_travel`
  gives the one-way sense of a run's one-way pieces (two-way pieces
  between them do not make it two-way), `osm_xac.level2_tile` writes it
  into bits 4–3, and `higher_levels.kept_nodes` keeps a node only where
  one-ways of opposite sense meet or a closed piece meets an open one.
- Tests: `test_attribute_encode` (the ring shape that lost the flag in the
  car), `test_higher_levels` (a one-way piece inside a two-way road: one
  one-way run; opposite one-ways and a closed piece: separate runs; rings
  with 2, 3 and 5 two-way arms: every higher-level link over the ring is
  one-way the right way round; Monaco's level 2: no node kept that the disc
  lacks, every link's direction as the disc's).
- `osm_xac.CACHE_VERSION` 5 (4 with the first node rule): the per-tile
  build caches of earlier builds are not reused.

**The node rule, checked against the disc** (Dec 7). The first version of
the fix kept a node wherever the direction of travel changed, two-way to
one-way included. Against the disc's own level 2 that keeps 7 nodes in
Monaco and 2 in LU01 that the disc does not have (`python3 -m ntg1 level2`:
Monaco 216 nodes from the disc's selection, 209 of them on the disc). The
disc merges a two-way and a one-way piece into one level-2 link (Monaco 7
of 289 links, LU01 2 of 248) and makes that link **one-way** in the sense
of its one-way piece; it never merges opposite one-ways, and a closed link
is a run of its own. With the corrected rule every node kept from the
disc's selection is a disc node again (208 and 181, as before the fix), and
the direction of every disc level-2 link is its run's `run_travel` (289 of
289, 248 of 248, `directions_agree`).

Still open: proposal 5 (does the unit apply bits 4–3 on our one-way
links?); 6 (the cut-off arm) was answered on Dec 13, below. The fix makes the home ring internal, so
the route there no longer depends on 5.

## v6 in the car (Dec 13): the whole ring painted, and the arm

Fault 6 of the v6 car test ([HARDWARE-TESTS.md](HARDWARE-TESTS.md)): at
the 50 m scale the route line comes in on one arm, the whole ring is
blue, the line leaves on the next arm, runs about 60 m along that street,
turns sharply back along a short connecting piece and goes on along the
parallel main street. Three separate things, measured on the v6 image.

**The route is right.** The ring at level 1 is seven links, all one-way
counter-clockwise, with the 28 junction records
`local_records.short_records` gives and no forbidden turn; no
level-2, 3 or 4 link within 300 m. A route search on the image (four cost
models, with and without the records) takes the ring the right way: five
of seven ring links to the east exit, three to the south-east one, never
all seven. The sharp turn back is the road layout in OSM: the village's
main street no longer runs straight into the ring but bends onto the
secondary road 44 m before it. **Tomas confirmed on Dec 13 that OSM is
right there.** So v6 fixed what v5 got wrong (v5 routed over the old end
of the street), and only the painting was wrong.

**The whole ring painted: a closed map line.** At the 50 m scale the unit
matches each link of the route to the map's road lines by itself
([GDB-LIT.md](GDB-LIT.md), "The route line and the reference tables"): it
takes the first line of the tile that has both of the link's end points
among its points and paints the piece between them. The map builder drew
the ring as one closed line of eight points, the first and the last the
same (`gdb_country.chains`, its loop for rings without an end). For the
ring link that ends on the closing point the unit finds that point at
number 0 and the link's start at number 6, and paints points 0 to 6: the
rest of the ring. The route to the east exit runs over that link, so the
ring came out blue all round. The original has no closed road line and
none that passes a point twice (0 of 31,350 road lines of that area on
layer 0); v6 had 217 closed ones there and 181 links matched this way.
A ring on the original is two open lines that end at two of its arms.

*Fix (Dec 13):* `gdb_country.open_lines`: no road line of the map passes
a point twice. A loop is cut in two at points where other roads join, a
ring that is a loop from end to end starts at such a point. In the home
routing tile's area layer 0 goes from 7,646 lines to 7,919 with the same
total length. Where two pieces of a ring, or a road and a side street,
still share two points, the link between them gets a table entry that
names its own line, as on the original (`gdb_refs.shared_pairs`). Test:
`tests/test_map_open_lines.py`.

**The arm that ends short of the ring (open item 6) is a dead end in
OSM.** The piece that looked cut off is the old straight end of the main
street. In OSM it is a way tagged only `highway=service`, 36 m long, two
nodes, its far end in no other way: the access to a small car park. The
builder cuts nothing. Its fault was in the attributes: the stub lies on
the 2017 through road, so it took that link's word, with routing class 3,
its road-number list and the street's name
(`osm_xac.new_tile_input`), and the map drew it as a main road that
stops in front of the ring. In the Czech build 8,260 of 827,206 service
and track links carried the word of a through road (class 0 to 3) this
way, 706 of them dead-end stubs.

*Fix (Dec 13):* `attribute_encode.may_inherit` takes the disc link's
word: a `highway=service` or `track` piece does not inherit from a disc
link of routing class 0 to 3; it is encoded from the templates as what
OSM says it is. A through road that OSM tags as a service road loses its
old class that way, which is what OSM says, too. `osm_xac.CACHE_VERSION`
6. Test: `tests/test_minor_road_inherit.py`.

Only the car can confirm: the ring painted along the route only, and
the stub drawn as a minor road. Guidance through the ring (which exit is
announced) is still not driven.

## Proposals (Dec 7, before the fix)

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

5. **The firmware's one-way test** (REA on the SuperH image, near the
   class test at `0x0c38442e`): which word and bits it reads, and whether an
   override word, the list words or a record changes it. Until that is
   known, a car test of a generated one-way street that is not a roundabout
   (a route that would be shorter against it) tells whether one-ways from
   OSM work at all.
6. **The cut-off arm**: why the main road stops 16 m short of the ring
   (needs the Czech extract on the build Mac again, about 900 MB).
   *Answered Dec 13: a dead-end service road in OSM that inherited the
   old main road's class; see "v6 in the car" above.*

Order after the check: 1 and 2 (they fix the roundabout and the long
routes over new roundabouts whatever 5 finds), 3 with them, 5 and the car
test of a one-way street in parallel, 6 once the extract is back. Then a
new image and the same route in the car, plus guidance into the
roundabout (is an exit announced?).
