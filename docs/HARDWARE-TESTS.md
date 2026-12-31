# Hardware tests: checklist and log

The real-unit tests from ROADMAP M1b/M1c, ready to run. Record every attempt
in the log table at the end. Read [BRICK-RISK.md](BRICK-RISK.md) first.

## Next car tests (open since Dec 14, still open Dec 23)

**In the car now: `test-czechia-osm-v9.iso`** (Dec 23, section
"`czechia-osm` v9" below), the whole of Europe with Czechia from OSM and
the POI fix. Long and short routes with a destination worked on the first
day. Still to do on it, over the next days: the POI checks in that
section. Items 1 to 5 below were written for the region-6 discs v7c, v7e
and v8; questions 3 and 4 can be answered on v9 too.

Run these first, in this order. Background in the log (Dec 14) and the v7
sections below.

1. **`test-czechia-osm-v7c.iso`: route line or map?** v7c is v7b with the
   route-line reference tables emptied, so the blue line is painted from
   the route's own points (1,328,130,048 bytes, SHA-256 `940a926d…`). It
   can go in right after v7b (same routing
   data). Background: on v7b the head unit reset itself (two beeps, black
   screen, reboot) as a short route from home to the town about 4 km away
   was shown, and once while the map was moved near that town at the 200 m
   or 500 m scale with no route; the nav box reloaded the disc a few times
   after a route to Kobyliské náměstí (Praha) was shown (log, Dec 14).
   1. The short route from home to the nearby town.
   2. The route to Kobyliské náměstí.
   3. With no route, move the map around the nearby town at the 200 m and
      500 m scales.

   No crash on 1 and 2: the route-line tables are the cause. A crash on 3:
   the map data itself.
2. **`test-czechia-osm-v7e.iso`: the first routes after a disc change**
   (section "`czechia-osm` v7e" below). Load v6 (one short route there if
   possible), insert v7e, then at once the short route from home. Expected:
   the "loading navigation data" screen and no reset.
3. **Open questions on the v7b head-unit resets** (answers help even
   without a new disc):
   - After the Brno route on v7b, was the short route to the nearby town
     tried again, and did it work?
   - Where was the map centred when it went black (which side of the
     nearby town), and was the scale bar at 200 m or at 500 m?
   - Does it happen again at the same place and scale on v7b? If so, note
     both: that pins it to one map tile and layer.
4. **GPS position** on another day, or with the original V19 disc at the
   same spot (Kobyliské náměstí, arriving from the north): is the car
   still drawn 5–10 m south? The map data and the unit's conversion of
   GPS coordinates were checked at the desk and are not the cause
   ([FORMAT.md](FORMAT.md)), so the same offset on V19 would show it is the
   unit's own.
5. **`test-czechia-osm-v8.iso`: a route north past Hradec Králové**
   (section "`czechia-osm` v8" below), once 1 and 2 are answered: the
   route should stay on the D11 through Hradec to the motorway's end.

## 0. Before inserting any disc

- [ ] Read the unit's installed navigation software version (service menu).
      The V19 disc carries `UI_VERSION=3067` (label `E10-40_3067_EU`, title
      `BR211H V3067 Q3…`). If the unit runs something else, inserting V19
      (original or copy) rewrites the unit's flash without asking, by the
      simulator runs of Dec 31 ([BRICK-RISK.md](BRICK-RISK.md), third pass).
      Let such a unit take the software from the original pressed disc, not
      from a burned one, and leave the ignition on until the map is up.
- [ ] Note the hardware revision if shown (the loader distinguishes
      6364C2/D0–D4/6305; it decides between `*.XBD` and `*.XB1D`).
- [ ] Make sure the vehicle voltage is stable (battery charger), in case an
      update does start.

## 1. Burned unmodified disc (M1b)

1. Check that the drive reads original pressed discs or a commercial DVD-ROM.
2. Burn the image (`mbndvdca-entg1v19_valid.iso`, or `python3 -m ntg1
   testdisc <iso> copy out.iso`, which is byte-identical) **as an image**.
   Use good DVD-R media, or DVD+R with book type set to DVD-ROM, at a speed
   the media supports.
3. Read the disc back on a PC and compare it with the ISO. Compare the first
   4,670,650,368 bytes: the last 2,048-byte sector is zero padding and may be
   missing on disc. On macOS:
   `dd if=/dev/rdiskN bs=2048 count=2280591 | shasum -a 256`; the expected
   value is that of `head -c 4670650368 <iso> | shasum -a 256`.
4. Insert it in the unit. Note the boot behaviour, any messages, and whether
   the map and destination entry work.

## 2. Modified discs (M1c), only after step 1 works

Generate each one from the repo root (each takes about 1 minute and is
written to a new file):

```sh
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso rename  outputs/test-rename.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso rename-lit outputs/test-rename-lit.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso rename-all outputs/test-rename-all.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso gdb-monaco outputs/test-gdb-monaco.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso gdb-monaco-osm outputs/test-gdb-monaco-osm.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso monaco-osm outputs/test-monaco-osm.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso relayout-monaco outputs/test-relayout-monaco-v2.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso monaco-osm-routing outputs/test-monaco-osm-routing-v9.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso luxembourg-osm-routing outputs/test-luxembourg-osm-routing-v4.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso luxembourg-osm outputs/test-luxembourg-osm-v5.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso czechia-osm outputs/test-czechia-osm-v5.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso added-tile outputs/test-added-tile.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso licence-file outputs/test-licence-file.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso luxembourg-split outputs/test-luxembourg-split-v4.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso bad-crc outputs/test-bad-crc.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso bad-md5 outputs/test-bad-md5.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso missing-tile    outputs/test-missing-tile.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso missing-country outputs/test-missing-country.iso
python3 -m ntg1 subset mbndvdca-entg1v19_valid.iso outputs/test-subset-west.iso 0,1,2,3,5,14 --keep-gdb --keep-lit
python3 -m ntg1 subset mbndvdca-entg1v19_valid.iso outputs/test-subset-west-v3.iso 0,1,2,3,5,14
python3 -m ntg1 subset mbndvdca-entg1v19_valid.iso outputs/test-subset-east.iso 6
python3 -m ntg1 osm-regions mbndvdca-entg1v19_valid.iso 3 outputs/test-region3-osm.iso
python3 -m ntg1 osm-countries mbndvdca-entg1v19_valid.iso LU outputs/test-benelux-lu-osm-v2.iso --regions 1,2,3
python3 -m ntg1 osm-countries mbndvdca-entg1v19_valid.iso CZ outputs/test-czechia-osm-v6.iso --regions 6
python3 -m ntg1 osm-regions mbndvdca-entg1v19_valid.iso 1,2,3 outputs/test-benelux-osm.iso
```

| Disc | What to check |
|---|---|
| `rename` | Check every place the street name can appear: destination entry (Vatican → street list), map labels in the Vatican gardens, and route guidance to that street. Firmware analysis predicts destination entry and map labels still show the **old** name (they come from LIT and GDB) and only routing/guidance uses XAC. Record which of these show `… VIALE EXTENSION`. |
| `rename-lit` | The `rename` disc plus the same rename in the destination-entry database (LIT): both Vatican street lists (town and postcode area) say `CENTRO DEL BOSCO, VIALE EXTENSION`. Expected: destination entry offers the new name (type `CENTRO D…`), and choosing it routes to the street. If `rename` shows the old name in destination entry and `rename-lit` the new one, the LIT is confirmed as the destination-entry source and its writer as accepted. The map label (GDB) still shows the old name. |
| `rename-all` | `rename-lit` plus the map label in the display database (GDB): the label `VIALE CENTRO DEL BOSCO` in the Vatican Gardens reads `VIALE CENTRO DEL BOSCO EXTENSION` at the most detailed zoom. Expected: the map shows the new label; destination entry and guidance as with `rename-lit`. Together the three rename discs show which screen reads which database, and that edited GDB and LIT files are accepted. |
| `gdb-monaco` | Monaco's map roads at the most detailed zoom are generated from the disc's own road data. Expected: the map looks as with the original disc (same roads, labels, colours, one-way arrows if shown). Confirms that generated map tiles are accepted. |
| `gdb-monaco-osm` | The same from OpenStreetMap 2026 (needs `~/.cache/ntg1/osm/monaco-latest.osm.pbf`). Expected: newer roads and many more footpaths on the map at the closest zoom; zoomed out the map is unchanged; routing and destination entry are unchanged (they still use the 2017 data). |
| `relayout-monaco` | Monaco's routing tile laid out again: the same roads, but almost every road and junction at a new place in the file, and everything that points at them moved along (street names, house numbers, POIs, the long-distance level, the French neighbour tile's border points, global POIs, the tile table in `ED722.xah`). Nothing should look or behave differently. Check in Monaco: map and position as usual; destination entry of a street **with a house number** and guidance to it; a POI (restaurant, petrol station) and guidance to it; a route **from Nice into Monaco and back** (crosses the tile border); a route through Monaco on the main road. Anything wrong (no route, guidance to a wrong street, a crash) means a reference was missed. Use `test-relayout-monaco-v2.iso`: the first build (`test-relayout-monaco.iso`, Dec 2 morning) pointed the house numbers of the second `ALSACE, AVENUE D` and `SAINTE-DEVOTE, PLACE` at a wrong street. |
| `monaco-osm-routing` | `monaco-osm` plus Monaco's **routing** data from OSM 2026: roads, attributes and routing records, the long-distance level, street-name links, house numbers and POIs moved to the new roads, the French neighbour's border points. Run only after `relayout-monaco` behaves normally. Check: guidance along a road that is new in OSM (one that `monaco-osm` showed on the map but routed around); a one-way street; a route from Nice through Monaco to Italy; destination entry of a street with a house number; a POI. Street names that are new in OSM (55) are in the routing tile's name table now: check that one is shown as the current street and announced in guidance. House numbers: the disc's own, plus 88 that are only in OSM (for example a number on a street whose disc record had none). Check destination entry of an address whose house number is new in OSM and that guidance ends on the right side of the street. New street names are sorted into the tile's name list: **type the name of a street that is new in OSM** in destination entry and check that it is offered. Turn restrictions come from OSM (40 forbidden turns): check that guidance does not take a turn the signs forbid (a no-left-turn or only-straight-on junction on the main road). A POI: choose one **by town and name** (MONACO or MONTE-CARLO → a restaurant) and one from the POIs nearby; both should be found and guided to. Use `test-monaco-osm-routing-v9.iso` (Dec 3 night). v9 is v8 with the class rules of [ATTRIBUTES.md](ATTRIBUTES.md) ("The network of a class is one piece"): on v8 the roads of class 2 and above were in 19 pieces inside Monaco, 15 of them cut off from the rest, so the long-distance level lost parts of the main roads; on v9 they are in 3, none cut off (the original: 2). The images differ in Monaco's routing tile, its level-2 tile, the French neighbour's border points, the region's POI file and the tile table. Check especially a route **through** Monaco (Nice → Ventimiglia) and from the far side of Nice into Monaco: it should stay on the main road. v8 was v7 with one fault fixed: up to v7 the POI search trees of the rebuilt tile stood under wrong place names ([XAC-WRITER.md](XAC-WRITER.md), "New street names"), so a lookup of a POI by name and town in the routing tile found nothing there. Whether the unit does such a lookup is not established (the POI lists of destination entry come from the LIT). The two images differ only in the POI table of Monaco's tile. v7 was the first whose roads end exactly on the original border nodes (in every earlier version several crossings into France were joined by an artificial connector or not at all, so a route between Monaco and France could take a wrong crossing or fail). v6 and older also differ in block order and a header counter; don't use them. Anything odd: note where. |
| `added-tile` | **One tile more than the original has** (2,906): a tile without roads, code `ZZ00`, in Luxembourg's region and country, in the form the disc's own 25 empty tiles have ([TILES.md](TILES.md)). Road data, map and destination entry are the original's; only the tile table, the group and neighbour tables, five small containers and two new 300-byte members differ. It decides whether tiles can be split at all, so run it early (after the unmodified copy). Check: boot and map as usual; destination entry in Luxembourg (country → town → street) and guidance there; a route through Luxembourg (Arlon → Trier) and one far from it; a POI search in Luxembourg. Any message about the map data, a missing country or a hang in destination entry: note it. Expected: nothing differs from the original disc. |
| `luxembourg-split` | `luxembourg-osm-routing` at full shape detail, with **Luxembourg's main tile split in two** ([TILES.md](TILES.md)): the eastern half (Echternach, Vianden, Diekirch) is the new tile `ZZ00`, number 2905; Clervaux stays in `LU00`. Each half has its own street names, house numbers and POIs; a street with roads on both sides of the line is in both tables, and the two entries name each other. Run after `added-tile` and `luxembourg-osm-routing`: the first says whether a new tile is accepted, the second whether a country from OSM routes. Check: the map position and current street when the cursor is moved to the east of the country (the raster now gives those cells to the new tile); a route across the split line (Clervaux → Echternach, Clervaux → Vianden), and a long one through it (Bastogne → Trier); a route that starts and ends east of the line (Vianden → Echternach); **destination entry of a street east of the line** (in Echternach or Vianden), of one west of it (Clervaux), and of **a street that crosses the line**: is it offered once or twice, and does guidance reach the house number on either side? **POI search by town** east of the line (Echternach → restaurant or petrol station) and west of it; POIs near a place close to the line: each should appear once. Use `test-luxembourg-split-v4.iso` (Dec 5): the tiles decide the roads at their shared edges together (ROADMAP M6, "roads that cross between two rebuilt tiles"), which changes a few crossings between them (60 new border pairs, 59 before). `test-luxembourg-split-v2.iso` is the build before that; the first image (`test-luxembourg-split.iso`) had one shared name and POI table in both halves and the POI search-tree fault described under `monaco-osm-routing`. |
| `luxembourg-osm-routing` | The **routing data of a whole country** from OSM 2026: Luxembourg's three road tiles built together, with their long-distance levels, three new border crossings between them, and 6 more level-1 vector blocks than the original (`LU00` 31, `LU01` 5, `LU02` 23; the block numbers of every later tile move up). Map and destination entry are the original's, and driveways, field tracks and pedestrian streets are left out. Run after `monaco-osm-routing` and `subset-east`/`subset-west` (which test the renumbering alone). Check: a route inside Luxembourg city to a street with a house number; a route across the country (Arlon → Trier, Thionville → Bastogne), which uses the rebuilt long-distance levels from border to border; a route that only starts in Luxembourg (to Paris or Köln); a route from far away into Luxembourg (Strasbourg → Luxembourg); leaving the route on the motorway inside Luxembourg (recalculation); a long route nowhere near Luxembourg (renumbering). Watch for slow route calculation there: the long-distance levels hold about 1.5 times the original's links. A POI in Luxembourg city chosen by town and name. Use `test-luxembourg-osm-routing-v4.iso` (Dec 5): the three tiles decide the roads at their shared edges together (ROADMAP M6). `test-luxembourg-osm-routing-v2.iso` is the build before that (two new crossings, 8 more level-1 blocks); the first image had the POI search-tree fault described under `monaco-osm-routing`, and differs from v2 only in the POI tables of the three tiles. |
| `luxembourg-osm` | **A whole country from OSM 2026 in all three databases**, the nearest thing yet to the end product. Use `test-luxembourg-osm-v5.iso` (Dec 5: the tiles decide the roads at their shared edges together, ROADMAP M6; 205 new border pairs between the five tiles, 202 on v3). Run after `added-tile`, `luxembourg-osm-routing`, `luxembourg-split` and `monaco-osm`, which test its parts one at a time. **Routing**: Luxembourg's roads as in `luxembourg-osm-routing`, and with the **service roads** (no parking aisles, no driveways) **and paved farm tracks** that disc leaves out: 160,654 links, about 9,650 km (the original has 8,549 km). They need more room than the three tiles have, so **two tiles are split**: `LU00` along a north-south line (the east is the new tile `ZZ00`, number 2905) and `LU02`, the south with Luxembourg city and Esch, along an east-west line (the north is `ZZ01`, 2906). A service road or track that the original lacks is a slow restricted road ([ATTRIBUTES.md](ATTRIBUTES.md)): a route may start or end on it but should not pass through. The roads of every class and above form one connected network again, as on the original ([ATTRIBUTES.md](ATTRIBUTES.md), "The network of a class is one piece"): before that rule (images up to v2, `monaco-osm-routing` up to v8, `luxembourg-osm-routing`, `luxembourg-split` and the home discs built before Dec 3 night) a main road could drop out of the long-distance levels at a new roundabout or a rebuilt junction, so **a long route across such a disc may leave the main road for no reason or fail; on v3 it should not**. On v5 the five tiles take as many vector blocks as the original's three (97), so no other tile's block numbers move and only 41 members differ from the original; on v3 they took one fewer and every later tile's numbers moved down by one. Check: the routes listed under `luxembourg-osm-routing` and `luxembourg-split` (across the country, across both split lines: Clervaux → Echternach, Luxembourg city → Esch-sur-Alzette → Dudelange, Mersch → Luxembourg city); **a destination on a service road** (an industrial estate, a supermarket's access road) and one on a farm road: guidance should reach it over the last metres and not use such roads as a short cut elsewhere; a route between two villages that a paved track joins directly (which way does it go? the original takes such tracks, they are ordinary local roads on it; the new ones are restricted). **Map** ([GDB-LIT.md](GDB-LIT.md), "A country's roads"): the road lines of 157 map tiles on five zoom layers (up to about 1:3,750,000) are the new roads; everything else on the map (woods, water, railways, town names, POI symbols) is the original's. Check at every zoom step from the closest outwards, in Luxembourg city, in a village and on the motorway: roads are drawn without gaps and continue across the border into Belgium, France and Germany; a road changes its width or colour only where its class changes; street names appear at the two closest layers, road-number shields (`A1`, `N7`; `E` roads are not written) at all; the car's position sits on the drawn road while driving, also on a service road. Compare one place with the original disc: a housing estate built after 2017 is there. Scrolling and zooming over Luxembourg must not slow down or hang (the fullest map tile has 31,724 bytes and 1,300 elements, under the original's largest). **Destination entry** ([LIT.md](LIT.md), "A country in many blocks"): 1,901 streets added to the communes' street lists, 17,766 house numbers added to 3,914 existing street records, 24 blocks renumbered, 33 blocks elsewhere (POIs, country lists) repointed. Check: country LUXEMBOURG → a town → the street list scrolls from A to Z without a hang; **type a street that is new in OSM** and check that the speller offers its letters and finds it, that it is shown at the right place on the map and that guidance reaches it; a street of a small locality (the town's own list holds only its streets); an **old street with a house number that is new** and one with an old house number; a street in Luxembourg city (the longest list, with two levels of letter index); a town by postcode and a street by postcode (old streets only: new streets have no postcode entry); a POI by town and category (the POI lists were repointed). Older images: `test-luxembourg-osm-v3.iso` is the build before the shared edges were decided together (compare a route across a tile edge on both if v5 routes oddly there); `test-luxembourg-osm-v2.iso` is v3 without the class rule; the first, `test-luxembourg-osm.iso` (Dec 3 midday), has the routing members of `luxembourg-osm-routing` v2 unchanged, without service roads, tracks or split tiles, and draws those roads on the map only: the milder test of map and destination entry alone. |
| `czechia-osm` | **A large country from OSM 2026 in all three databases**: Czechia's 66 routing tiles, its map and its destination entry ([CZECHIA.md](CZECHIA.md)). For the car use v6 (next row, the fixes of the v5 car test); of the full-Europe images use `test-czechia-osm-v5.iso` (v4 built again with the edge rules of the Luxembourg rebuild; v4 is also fine to test, its main roads are the same). Older images: on v3 some roads between two Czech tiles end on both sides of the tile edge instead of crossing it (motorway D35 near Vysoké Mýto, D4 just south of Praha, a motorway junction near Olomouc, Wilsonova in Praha; ROADMAP M6), so routes detour there; v2 has that too, and a third of OSM's house numbers is missing from its destination entry (the blocks of the towns were full); **not** the first image (`test-czechia-osm.iso`), which has one wrong border slot between two Czech tiles. Run after `luxembourg-osm`, which tests the same parts on a small country. **Routing**: 2.53 M links (the original 2.32 M), with service roads and paved tracks as in `luxembourg-osm`; 1,448 vector blocks (211 more than the original, so the block numbers of every later tile move up by 211); 1,402 new border pairs between Czech tiles (v4: 1,376, v3: 1,166); the borders to Germany, Austria, Poland and Slovakia are the original's crossings. The edges between Czech tiles are where v4 and v5 differ from v3: drive or simulate a route along the D35 past Vysoké Mýto, the D4 out of Praha to the south, the motorway junction south-east of Olomouc (17.31° E, 49.56° N) and Wilsonova through Praha, and watch that guidance stays on the road there. House numbers are the **orientation numbers** (the part after the slash, as on the original; the home discs built before Dec 4 used the conscription number), and addresses of villages without street names are under the village's name. Check: routes across the country (Praha → Brno → Ostrava on the motorway, Plzeň → Hradec Králové on main roads), which use the rebuilt long-distance levels; routes across each border (Dresden → Praha, Linz → České Budějovice, Wrocław → Hradec Králové, Bratislava → Brno), and one far away from Czechia (renumbering); route calculation time on a long route (the long-distance levels are larger); a route to a house number in Praha and to a village address (village name as street, then the number). **Map**: 2,998 map tiles on five zoom layers have the new roads; at every zoom step in Praha, in a village and along a border the roads are drawn without gaps and join the neighbours' roads; scrolling over Praha must not slow down (the fullest tile has 29,925 bytes, under the original's largest). **Destination entry**: country CZECH REPUBLIC → a town → the street list scrolls from A to Z without a hang, also in Praha and Brno; names with Ä, Ö, Ü (`TRÄGERUV DVUR` in Hrdějovice, `BÖHMOVA` in Brno) sort after Z as on the original; a street new in OSM is offered by the speller and guidance reaches it; a new house number on an old street; a village address: the village as town and as street, then a number. All of OSM's house numbers that have a street record are in destination entry (2.58 M, the original has 0.51 M). To hold them, **18 full blocks handed 3,624 records to the blocks next to them** ([LIT.md](LIT.md), "A full block hands records to its neighbours"): the first disc on which records of the destination-entry database change their block. Street records of 79 communes moved, most of them in Zlín, Frýdek-Místek, Černošice, Aš, Pardubice, Těrlicko, Veselí nad Moravou, Přerov, Holešov and Nový Jičín. Check there with care: the town's street list scrolls through without a gap or a hang, a street chosen from it is shown at the right place on the map (a moved record's position is on its new block's grid, up to 35 m off), its house numbers are offered, and a crossing street can be chosen; compare one such town with v2 if anything looks wrong. |
| `czechia-osm` v6 | **The next disc for the car** (Dec 10): Czechia from OSM with the fixes for the faults of the v5 car test, on a disc of **region 6 only** (the other countries of the region as on the original, the rest of Europe left out). The checks, in order, are under "`czechia-osm` v6: checks for the next car test" below; the `czechia-osm` row above has the general checklist (routes into Germany or Austria end at the border on v6). |
| `benelux-osm` (M6, M6b) | **A whole region from OSM, the form of the first app version with OSM data** (Dec 10, [COUNTRIES.md](COUNTRIES.md), "Results (Dec 8–10)"): regions 1–3, Belgium, the Netherlands and Luxembourg all from OSM 2026 in routing, map and destination entry, nothing else of Europe; 87 tiles of which 36 are split once (123 tiles), 1.29 GB. Image `outputs/test-benelux-osm.iso` (SHA-256 `8b823800…0012e5e2`), built from master `269d855` with the car-test fixes; no dead border slot (0 of 92,705), and the split half `ZZ0N` without level 4 reads back like its parent `NL14`. Far from the tester's home, so without GPS: the unit boots and shows the map of the three countries; routes calculated across them (Antwerpen → Amsterdam, Brussel → Luxembourg, Liège → Maastricht), across a split line and across the borders between them, which are now crossings between tiles from OSM; a route to the edge of the region (into France or Germany) ends at the border; destination entry offers the three countries only, a street new in OSM is found in each, the street lists of Brussel and Amsterdam scroll without a hang (some lists of the original are out of order and stay so). Run after `czechia-osm` v6, which tests the same build around home. Built before the fix of Dec 11 that searches the halves of split tiles for levels 3 and 4 with their own region ([TILES.md](TILES.md), "More pieces"): its 72 halves were one group of their own, so on long routes across the region the long-distance levels may be thinner or odd near split lines; a rebuild after Dec 11 differs there. |
| `monaco-osm` | `gdb-monaco-osm` plus Monaco's streets in destination entry updated from OSM 2026 (63 streets added, positions, house numbers and crossings updated). Check: destination entry → Monaco → town MONACO or MONTE-CARLO → street list includes new names (for example `CANTON, TUNNEL`, `JEAN BOUIN, RUE`); choosing one shows it on the map and starts guidance (routing still uses the 2017 roads, so the unit snaps to the nearest old road). Also check that Monaco POIs (restaurants, petrol stations) are still found: their records were renumbered. |
| `bad-crc` | Does the unit complain, skip the Vatican tile, show no streets there, or crash? Remove the disc after the test. |
| `bad-md5` | Does it boot normally (manifest unchecked) or refuse/complain? |
| `licence-file` | The unchanged V19 plus **one text file in the disc's root**, `OSM_LICENSE.TXT`: the OpenStreetMap licence notice that every disc built from OSM carries since Dec 11 ([ODBL.md](ODBL.md)); the manifest does not list it. Expected: nothing differs from the unmodified copy (the loader skips root files that are not `.db` archives, as it does the manifest). Check: boot, map, a route, destination entry. Any message about the disc, or a disc that is not accepted: note it, and build OSM discs with `--no-licence-file` until it is understood. Burn it with the next OSM disc; a disc from OSM built after Dec 11 carries the file anyway. |
| `missing-tile` (M6b) | Detailed Vatican tile removed. Does the unit boot and show the map (the map comes from the GDB, so the Vatican streets should still be drawn)? Enter a Vatican street as destination (the LIT still lists it): is there an error message, a fallback to the sparse tile, a hang? Route from Rome into the Vatican: does guidance stop at the border? See [SUBSETS.md](SUBSETS.md). |
| `missing-country` (M6b) | All Vatican tiles removed. Same checks; also: does Vatican still appear in the country list, and what happens when it is chosen? Remove the disc after the test. |
| `subset-west` (M6b) | Only France (with Monaco, Andorra), Belgium, Netherlands, Luxembourg, Switzerland (with Liechtenstein) and Germany keep their routing data; every other region is removed, and the global block numbers are compacted. Run after `missing-country`. Check: boot and map; a long route inside the kept area (Paris → Munich, Amsterdam → Zurich), which uses the long-distance levels; a route **to the cut border** (Strasbourg → Vienna, Munich → Milan): does guidance stop at the border, route along it, or report no route? Destination entry of a town in a removed country (the LIT still lists them): message, hang or crash? The map of removed countries is still drawn (GDB unchanged). A POI search near Frankfurt (global POIs were renumbered). Remove the disc after the test. |
| `subset-west-v3` (M6b) | `subset-west` plus the map and destination entry cut: map tiles of left-out areas are empty at scales up to 1:150,000, and only the 9 kept countries (France, Monaco, Andorra, Belgium, Netherlands, Luxembourg, Switzerland, Liechtenstein, Germany) are in the country lists. Run after `subset-west`. Check: the map at close zoom over Austria or Italy is empty (background only) and fills in again when zoomed out (overview layers kept); along the border (Strasbourg, Basel, Aachen) both sides are still drawn; zooming and scrolling across the cut doesn't hang. Destination entry → country: the list has the 9 countries, in two or three menu languages (German, English, French); typing a country name (`DEU…`, `SCHW…`, `S…`) offers only kept ones. The unit's current country when it is driven in a left-out country: what does destination entry preselect? A POI search near the border. Remove the disc after the test. |
| `subset-east` (M6b) | Only region 6 (Czechia, Slovakia, Poland, Hungary, the Baltic states, the Balkans) is kept, with map and country lists cut as in `subset-west-v3`. For a tester based in that region: around home the unit must behave exactly as with the original disc; routes inside the region (motorways, other countries); a route to a border crossing towards Germany or Austria, then a destination beyond it (picked on the map); destination entry lists the 15 kept countries only. Remove the disc after the test. |
| `region3-osm` (M6, M6b) | **The form of the first disc with OSM data** (decided Dec 6): whole regions, every country in them from OSM 2026, the rest left out. Here region 3 alone: **only Luxembourg, from OSM** in routing, map and destination entry (`LU00` split, new tile `ZZ00`); nothing else of Europe. 1.12 GB, `outputs/test-region3-osm.iso`. Run after `subset-west-v3` (a subset of the original data) and `luxembourg-osm` (Luxembourg from OSM on the full disc). Check: the unit boots, shows the map in Luxembourg and an empty map around it at the closest zooms; **a long route across the country** (Clervaux → Esch-sur-Alzette, Wiltz → Remich), which needs the long-distance levels: they are chosen as on the full disc, from the old crossings into Belgium, France and Germany, which are dead ends on this disc; a route to a point beyond the border (picked on the map, if the unit allows it): it should end at the border or say no route; destination entry offers Luxembourg only, a street that is new in OSM is found, a house number on it. Remove the disc after the test. |
| `benelux-lu-osm` (M6, M6b) | **A region subset and a country from OSM on one disc** (Dec 6, [COUNTRIES.md](COUNTRIES.md)): only Belgium, the Netherlands and Luxembourg; Belgium and the Netherlands as on the original, **Luxembourg from OSM 2026** in routing, map and destination entry, its main tile `LU00` split (new tile `ZZ00`), the other two not. 1.26 GB. The countries are built on the subset's own block numbering, the way a disc with a large country from OSM will be built. Run after `subset-west-v3` (the subset alone) and `luxembourg-osm` (the country alone). Check: the unit boots and shows the map in Luxembourg, Belgium and the Netherlands; routes inside Luxembourg and across it (Arlon → Trier ends at the German border, which is not on the disc), Luxembourg city → Brussels and → Amsterdam (from OSM roads into original ones); outside the three countries the map is empty at the closest zooms; destination entry offers the three countries only, and a street that is new in OSM in Luxembourg is found. Remove the disc after the test. Use `test-benelux-lu-osm-v2.iso`: the first image (`test-benelux-lu-osm.iso`) dropped Luxembourg's crossings into France and Germany, and with them part of its long-distance levels. A disc that mixes OSM and 2017 countries is not what the app will make (decided Dec 6), so this test is optional; `region3-osm` comes first. |

`rename` is byte-identical to the earlier
`outputs/restricted-rename-2026-10-27/…_vatican_rename.iso`. `rename-lit`
takes about 4 minutes (it rewrites the 797 MB LIT archive), `rename-all`
a few minutes more (also the 1.4 GB GDB archive). `monaco-osm` builds the
LIT reference index first (about 5 minutes, cached in `~/.cache/ntg1/`).
`luxembourg-osm` takes about an hour (40 minutes for the routing tiles).
Images built before Dec 3 evening differ from what the commands build now
in the road classes of pieces the disc lacks: a service road or track is a
slow restricted road now, and the class networks are joined
([ATTRIBUTES.md](ATTRIBUTES.md)). The images named above stay valid tests
of what they were built for; for long routes over a tile from OSM prefer a
rebuilt one.

### Home-location tests

The tester lives in region 6 on a street that is newer than the 2017 data: it
is missing from routing (XAC), map (GDB) and destination entry (LIT) on the
original disc (checked on the ISO). That makes home a fixed test spot: the
original disc's behaviour on an unknown street is the baseline, `subset-east`
keeps home, `subset-west` and `subset-west-v3` remove it, and a later disc
adds the street from OpenStreetMap. The per-disc steps with place names are
in `outputs/HOME-TESTS.md`, which is git-ignored on purpose (the repository
is meant to go public).

Two home-area discs from OpenStreetMap, both built on the unmodified
original (Dec 2):
- **map only:** the four closest-zoom GDB tiles around the home village
  regenerated from OSM (`gdb_generate.regenerate_area`, labels without
  accents);
- **map and destination entry:** the same, plus the street added to its
  town's LIT street list (`lit_street.add_street`) with its crossing.
Routing still uses the 2017 roads on both, so guidance should end on the
nearest known road.
- **map, destination entry and routing:** the same, plus the home routing
  tile (17 blocks) built from OSM with its level-2 tile and its level-3 and
  level-4 units (`osm_xac.build` without service roads, tracks and
  pedestrian streets). This is the first disc with a generated tile that
  long-distance routes cross, so check routes that start at home, end at
  home and only pass through the area (motorway). Use the build of Dec 3:
  the earlier ones left half of the tile's border crossings without a
  road, the motorway's among them. Both this disc and the next were built
  again on Dec 3 night with the class rules
  ([ATTRIBUTES.md](ATTRIBUTES.md), "The network of a class is one piece"):
  before, a piece of the motorway and parts of the main roads were cut
  off from the rest of their class inside the tile, so a long route
  through it could leave the motorway; use the newest build.
- **the same with a tile that grew:** the home routing tile with service
  roads (driveways, car parks; no field tracks) takes 22 blocks for the
  original's 17 (21 before the class rules; a service road the original
  lacks is now a slow restricted road, [ATTRIBUTES.md](ATTRIBUTES.md)), so the block numbers of every later tile of the disc
  move up (`subset.builder(replaced=…, extra=…)`). Test it after the disc
  above and after `subset-east`, which tests the renumbering alone. Check
  the same routes, a destination on a driveway or in a car park, and one
  long route far from home (every tile behind the home tile was
  renumbered).

## Log

| Date | Disc | Media / burner / speed | Read-back hash OK | Unit SW / HW | Result |
|---|---|---|---|---|---|
| 2026-12-04 | Unmodified V19 (`mbndvdca-entg1v19_valid.iso`) | new reliable burner (details not recorded) | not recorded | not recorded | **Works.** Burned copy loads and behaves normally (M1b passed). |
| 2026-12-04 | `added-tile` | same burner | not recorded | not recorded | **Works.** Boots with no issue; Luxembourg viewed on the map at the closest zoom with no issue. **Not tested:** destination entry in Luxembourg, routes (tester is far from Luxembourg), POI search. The unit accepts 2,906 tiles and a tile code outside every country, at least for boot and map display. |
| 2026-12-04 | `rename-all` | same burner | not recorded | not recorded | **Works.** Destination entry (street search) and the map label both show the new name with `EXTENSION` appended. So the unit loads edited LIT and GDB files, destination entry reads the LIT and the map label reads the GDB. **Not reported:** guidance to the renamed street and which name it announces (XAC). |
| 2026-12-07 | `czechia-osm` v5 (`test-czechia-osm-v5.iso`) | not recorded | not recorded | not recorded | **Loads; partly works.** The first disc with generated roads, routing and destination entry tested on the unit, driven around the tester's home. The disc boots, the map shows streets that are new in OSM, and a short route (home village → a town about 4 km away) is calculated and guided. **Six faults** (below): a new roundabout is not treated as one, longer routes fail or draw no route line, the car's position and a destination on the new home street snap to roads of the 2017 data, and the new street has no built-up area behind it. |
| 2026-12-13 | `czechia-osm` v6 (`test-czechia-osm-v6.iso`) | not recorded | not recorded | not recorded | **Loads; routes after crashes.** Parked at home, no drive (map browsing and route calculation only). The first route calculations **crashed the unit about six times** (it reloaded the DVD as if newly inserted); after that it calculated every route tried: short (about 4 km), medium (two Praha districts, 10–12 km, one of them the route v5 refused) and long (Brno). Faults 2 and 6 of v5 are gone (routes found, route line drawn); built-up fill now behind the new street. New or remaining: the roundabout's route line looks wrong, the built-up outline is off, a short route makes a loop near its end, the route line has gaps at some zoom steps, and the Brno route avoids the D1 between Praha and Želiv. Details below. |
| 2026-12-14 | `czechia-osm` v7 (`test-czechia-osm-v7.iso`) | not recorded | burn verified | not recorded | **Not read.** Inserted after v6: no "loading navigation data" screen, the map of the old home area (v6's) for about a second, then "can't read DVD"; the same after reinserting and after disconnecting the battery for 20 s. v6 reinserted loads normally. Cause: v7's archives carried the same IDs (FLDB creation times) and member counts as v6, so the unit kept v6's table of members and read v7 at v6's offsets. Fixed in the builder; `test-czechia-osm-v7b.iso` is v7 with new IDs (below). |
| 2026-12-14 | `czechia-osm` v7b (`test-czechia-osm-v7b.iso`) | not recorded | not recorded | not recorded | **Loads; first short routes reset the whole head unit, then works.** Inserted after v6: the "loading navigation data" screen, then the new home area (the archive-ID fix works). The first short route from home (destination picked on the map): guidance screen zoomed far out, "route is being calculated", then "can't read DVD", two beeps and a reboot of the whole head unit, then the disc reloaded; three times. After a long route (Brno) every route worked, and every v6 fault checked was gone. Cause: the unit kept v6's loaded map tiles because both discs carry the same database stamp (below). `test-czechia-osm-v7e.iso` is v7b with a new stamp. |
| 2026-12-14 | `czechia-osm` v7b, drive | not recorded | not recorded | not recorded | **Drive to Praha and back; resets with routes and once while moving the map.** Route from home to Kobyliské náměstí (a complicated junction): the nav box reloaded the disc a few times after the route had been calculated and shown (soft reset). Once the **whole head unit** reset (high beep, black for a while) while the map was being moved near the town about 4 km from home at the 200 m or 500 m scale, with no route. Driving back with the map only (50 m and 100 m scales, no route): smooth, no fault. The car is drawn about 5–10 m south of its true place (at Kobyliské náměstí, arriving from the north, it was shown south of the junction while under its traffic light); looked right when stopped elsewhere. Next: "Next car tests" at the top. |
| 2026-12-20 | `czechia-osm` v7b, drive | not recorded | not recorded | not recorded | **Drive with destination guidance to a town about 7 km from home: works.** Route calculated and guided to the end, no reset reported. One fault: guidance turned from the main street into a short one-way living street (`highway=living_street`) against its sign. **Cause: the map data, not the build.** OSM has the street with no `oneway` tag (unchanged since 2009) and V19 stores it two-way as well, so v7b's link is two-way (bits 4–3 clear, word `010110c4`, as V19's). In the simulator both discs route into it from that end the same way, and no link of the four routes checked is driven against its one-way bits, so the router honours the bits. Fix: `oneway=yes` on the way in OSM, then a rebuild. |
| 2026-12-23 | `czechia-osm` v9 (`test-czechia-osm-v9.iso`) | not recorded | not recorded | not recorded | **Loads and routes.** The first route after inserting the disc was a long one: OK. Then short drives with a destination set: no issue so far. The POI checks (section "`czechia-osm` v9") are not reported yet; more driving over the next days. |

### `czechia-osm` v5 in the car (Dec 7)

Tested at and around the tester's home (region 6), parked, with a few short
drives. The home street is new in OSM (see "Home-location tests"); place
names are in the git-ignored `outputs/HOME-TESTS.md`. The three photos the
tester took are **upside down (south up)**, because of how the car was
parked; they are kept out of the repository because they show the home area.

**Works:**
- The disc loads with no message, as the earlier discs did.
- The map shows the streets that are new in OSM around home, which the
  original disc lacks (GDB layer 0 at the 50 m scale).
- A short route, from the home village to a town about 4 km away, is
  calculated and guided.

**Faults** (analysed Dec 7; faults 1, 2/6, 4 and 5 fixed on master the same evening, on discs from v6; fault 3 has no fix):

1. **A new roundabout is not treated as a roundabout.** The home village's
   only roundabout is new in OSM (the original has a plain junction there).
   The map draws it as a small ring, but the calculated route runs through
   it along the short side of the ring, against the direction of travel.
   Either the roundabout flag and one-way direction of its links
   ([ATTRIBUTES.md](ATTRIBUTES.md): pair word 0 bit 8, direction) are not
   set from the OSM `junction=roundabout` way, or the route search ignores
   them. Photo: route line across the ring at the junction of the main road
   (the street name in the status bar is in the private notes). Analysis:
   [ROUNDABOUTS.md](ROUNDABOUTS.md)
   (checked on the image: the ring's links are all one-way the right way
   round, but five of seven lost the roundabout flag, and the route drove
   two of those against their one-way bits; one arm is also cut off).
2. **Longer routes fail.** A route from home to a district on the edge of
   Praha (about 12 km) could not be calculated: the unit showed an error
   like "cannot navigate to this location" (not photographed). Several
   destinations were tried, all picked on the map, on streets new in OSM and
   on old ones. The short route of the same area works, so the fault is
   likely in what a longer route uses: the rebuilt levels 2–4, the crossings
   between Czech tiles, or the classes of the roads at the start.
3. **The car's position is drawn on an old road.** Parked on the new home
   street, the position marker sat on a nearby road that the 2017 data
   already has, noticeably farther off than GPS error would explain; the
   real position was on the new street next to it. The unit's map matching
   apparently does not take the new street (it is drawn on the map, so the
   GDB has it; whether the routing tile has it with a usable class and
   direction is to be checked).
4. **No built-up area behind the new street.** The dark background that
   marks a built-up area stops before the new street; the new houses stand
   on the plain background. Expected for now: map areas are still the
   original's (STATUS, "Where we are"), only the road lines come from OSM.
   Built-up areas from OSM (landuse, buildings) are a GDB writer task.
   Analysis and fix: [AREAS.md](AREAS.md). The fill is polygon type
   `0x13`; from Dec 7 a build adds OSM's residential land use to it on
   layers 0 and 1, keeping the original polygons. To check on v6: the
   home street and its new houses on the dark fill at the 50 m scale, and
   at the scales of layer 1 (about 1:30,000 to 1:150,000: 200 m to 1 km
   on the scale bar); the edge of the fill where new and old meet has no
   light seam; scrolling across tile edges shows no gaps or stripes in the
   fill; parks and water inside towns still drawn over it; the map draws
   as fast as before in a large town (Praha, Brno).
5. **A destination on the new home street ends on an old road.** Guidance
   to the home address put the destination flag at the right place, which
   was also where the car stood, but the route (300 m) led from the
   misplaced position marker (fault 3) to the nearest point of a road that
   the 2017 data has, not onto the new street. Faults 3
   and 5 look like one cause: the new street is not used for map matching or
   as a route end. Causes and checks: [SNAPPING.md](SNAPPING.md).
6. **A long route starts without a route line.** Guidance to Brno (about
   200 km) started, but no blue route line was drawn on the map. Seen with
   fault 2, the long-distance part of the route (levels 2–4) is the first
   suspect.

Analysis is split by cause: roundabouts (1); long routes (2 and 6,
[LONG-ROUTES.md](LONG-ROUTES.md));
position and destination snapping to old roads (3 and 5); built-up areas
(4). Not checked yet on this disc: destination entry by typing a new street
name in other towns, house numbers, routes across the country and across
borders, the tile edges listed under `czechia-osm`, and the moved
destination-entry records.

### `czechia-osm` v6: checks for the next car test

Built Dec 10 on the build Mac from master `269d855`, with all the fixes
above: Czechia from OSM by the general country step with region 6 kept
(`osm-countries … CZ … --regions 6`). Image
`outputs/test-czechia-osm-v6.iso` (1.55 GB, SHA-256
`2634e403…3c2b784270`). Read back on the build Mac: all 9 manifest MD5s
over 1,044 members. Destination entry got 14,949 new streets and 1.92 M
house numbers, as v3–v5 (798,616 on street records and 1,118,048 village
addresses; 2,579,465 numbers in Czechia's 250 blocks, v5 2,579,446).

Desk check of the fixes on the image (Dec 11, all passed):
- dead border slots: 0 of 159,339 at every level in the 473 tiles of
  region 6 (v5: 2,195);
- stale name trailers: 0 in all 469 tiles with names;
- the home roundabout: all 7 ring links one-way counter-clockwise with the
  roundabout flag (v5: 2 flagged), entry/exit records from every arm to
  every other and a U-turn record, no chain or higher-level link over the
  ring, as on the original; one arm still ends 16 m short of the ring
  ([ROUNDABOUTS.md](ROUNDABOUTS.md), open item 6);
- the home street in routing, its trailer naming exactly its links' blocks;
- built-up fill: the home point and 74 of 74 new houses within 200 m on
  layer 0, 66 of 74 on layer 1 (v5: 33 of 74 on both).

**Unlike v5**, which was the whole of Europe with Czechia from OSM, v6
holds **region 6 only**: Czechia from OSM; Slovakia, Poland, Hungary, the
Baltic states and the Balkans as on the original; the rest of Europe left
out. Routes into Germany or Austria end at the border (cross into
Slovakia or Poland instead), and the map outside region 6 is empty at the
closest zooms.

Around home, in this order (place names in `outputs/HOME-TESTS.md`):
1. **Fault 4, built-up area:** the new home street and its houses on the
   dark fill at the 50 m scale and at the layer-1 scales (200 m to 1 km on
   the scale bar); no light seam where new and old fill meet; no gaps or
   stripes across tile edges; parks and water still drawn over the fill;
   the map as fast as before in Praha or Brno.
2. **Fault 3, position:** park on the new street, wait a minute, photo of
   the marker; then drive slowly into the street from the through road
   and note whether the marker follows. Nothing was changed for this
   fault, so a marker on the 2017 road is expected and is still useful
   data ([SNAPPING.md](SNAPPING.md), "Results of the checks").
3. **Fault 5, address guidance:** destination by address on the new
   street, started a few km away: the route must end on the new street,
   not on the parallel 2017 one. A 2017 street as a control.
4. **Fault 1, roundabout:** a route through the new roundabout: it must
   go round counter-clockwise, and guidance should announce it as a
   roundabout ("take the second exit").
5. **Faults 2 and 6, long routes:** the route that failed (home → the
   edge of Praha, about 12 km), then routes of growing length (a village
   in the next tile, a town 8–10 km away, Praha centre, about 50 km),
   then home → Brno: is a route line drawn, are turns, distance and
   arrival time shown? Photograph any message with its exact wording
   ([LONG-ROUTES.md](LONG-ROUTES.md), "What to note in the next car
   test").
6. Then the rest of the `czechia-osm` row above: a new street typed in
   destination entry in another town, a new house number on an old
   street, a village address, the street lists of Praha and Brno, routes
   across the country and into Slovakia and Poland.

If v6 still fails a fault, two smaller discs from Dec 7 isolate it:
`test-czechia-osm-v5-deadslots.iso` (v5 with only the dead slots emptied:
long routes) and `test-home-osm-trailers.iso` (the original with only the
home tile from OSM and the trailer fix: address guidance and position).

### `czechia-osm` v6 in the car (Dec 13)

Parked at home, **no drive**: map browsing and route calculation only, so
guidance and the position while driving were not seen. Nine photos, again
**upside down (south up)**; with the place names they are in the project
files (`tests/czechia-v6-2026-12-13/`), not in the repository. Burn and
read-back details were not recorded.

**Better than v5:**
- **Long routes are calculated** (faults 2 and 6 of v5): home → two
  districts on the edge of Praha (10–12 km, one of them the route v5
  refused) and home → Brno (about 200 km) were calculated, each with a
  route line. The dead-slot fix ([LONG-ROUTES.md](LONG-ROUTES.md)) works
  on the unit.
- **Built-up fill behind the new street** (fault 4): the new street and its
  houses now stand on the dark fill ([AREAS.md](AREAS.md)), but see 3.

**Faults, most serious first** (no analysis yet):

1. **The unit crashed while calculating a route, about six times.** The
   disc loaded and the map showed normally. The first attempts at a short
   route (home → a town about 4 km away) crashed navigation: the unit
   reloaded the DVD as if it had just been inserted. After about six such
   crashes it behaved normally and calculated every route tried, with no
   further crash. Not seen on V19, the rename discs or v5 (v5 was the whole
   of Europe; v6 is region 6 only, the first disc of that form in the
   unit). Not recorded: any message, whether every crash came at the same
   step, and whether it starts again after the ignition is off for a while
   or the disc is ejected. Candidates to check: state the unit keeps
   between discs (last route, last destinations, the last position's
   tile and block) pointing into data that moved or is missing on a region
   subset; a read of something the subset left out; a route start on a
   new street near home ([BRICK-RISK.md](BRICK-RISK.md) lists what the
   nav box persists).

   **More from the tester (Dec 13).** The disc in the unit before v6 was
   v5. Each crash came a few seconds after the calculation started (the
   position with the arrow towards the destination was shown and "the
   route is being calculated" spoken). After the reload the unit still
   had the destination, calculated again by itself and crashed again,
   until the calculation was cancelled by hand. Other near destinations:
   the same, a few more times. Then a **longer** route was started: it
   was calculated, and from then on every route worked, the short ones
   that had crashed too. One ignition off and on later: still fine. The
   disc was not ejected and the car did not move.

   **Analysis (Dec 13, firmware and image; no defect found in the map
   data, cause not proven).**
   - *The data around the route is sound.* In the home tile and its seven
     neighbours, levels 1 and 2: every routing record names a real link
     end, no chain loops, the level-2 paths expand to their links, the
     slots emptied by the dead-slot fix have the original's form, every
     size is within V19's largest. Every link within 100 m of the start
     reaches the destination town and four other near towns with one-ways
     and forbidden turns respected (on v6, v5 and V19 alike). v6 is
     `subset-east` plus the rebuilt Czech tiles: every other tile of
     region 6 is equal up to block numbers, and the tables of `ED722.xah`
     that name tiles are the original's.
   - *Most likely: the region-only disc.* `L4 LOAD TABLE` tells the unit
     which regions' level-3/4 containers a route needs
     ([SUBSETS.md](SUBSETS.md), "`L4 LOAD TABLE`"). For a route inside
     Czechia it names regions 4, 6 and 14 (Austria, eastern Europe,
     Germany), and v6 has only region 6. For level 4 the firmware has a
     fallback for a missing region container: it loads `ED722_4.b` (every
     tile's level-4 unit in one file) and marks all regions loaded. V19
     and v5 hold every region, so v6 was the first disc on which this
     unit took that path, on every route calculation until one got
     through; the marks live in memory that survives a warm restart and
     are cleared when the database is opened. v6's `ED722_4.b` is valid
     (795 KB, its 487 region-6 units equal `ED722_6_4.b`). Why a longer
     route got through where short ones did not is not explained: the
     home, Praha and Brno tiles all use the same list. **Fixed in the
     builder (Dec 13):** a subset's lists name only the regions on the
     disc (Czechia–Czechia `[6]`), so the unit loads `ED722_6_4.b` as on
     any original disc and never takes the fallback.
   - *Less likely: data held over from v5.* The routing task keeps its
     loaded data in memory that survives warm restarts, validated by two
     magic numbers and a size, not by the disc; the disc's identity text
     comes from the software archive, which is the same on V19, v5 and
     v6. But the block numbers around home had already moved between V19
     and v5 (home tile level 1: 4801–4817, 4843–4860, on v6 1254–1271),
     and v5 did not crash after V19. v6 is also the first disc with
     another set of tiles than the one before, so the first on which the
     firmware's database-change message went out; what its receivers do
     was not traced.
     **Update Dec 14:** found in the simulator that the database manager
     keeps its loaded tiles across a disc change as long as the database
     stamp is the same, and every disc carried V19's stamp (v7e section
     below). This is now the most likely cause; why V19 → v5 did not
     crash is not known.
   - *Also possible: the map's route reference tables* (found by the
     route-line analysis, fault 5; measured on the image, not traced in
     the firmware). The unit looks a routing link up in those tables by a
     number it computes from the disc's tile table: plain block number
     and byte offset on a disc with fewer than 32,768 blocks, level-1
     block ordinal ÷ 2 and halved offset on V19. v6 has about 8,000
     blocks and V19's tables, so on v6, and on no disc before it, links
     hit foreign entries: element numbers in emptied map tiles or beyond
     a tile's content, polygons, point indexes beyond a line's end
     (about 146,000 such hits in the Czech routing tiles alone). The
     unit uses an entry when it turns a calculated route into the route
     line, right after the calculation, so an out-of-range read there
     could be the reset "while calculating". It does not explain either
     why the crashes stopped. Tables rewritten per disc are that
     analysis's fix.
   - *Ruled out as the "six, then fine" mechanism:* the start counters
     the tasks keep across warm restarts (they only count failed
     start-ups and clear memory after 11); assertions and the stack check
     (log only).

   **To tell the causes apart on the unit:** (a) eject v6, insert it
   again and calculate the short route at once: if it crashes again until
   a longer route has run, the fault repeats with every newly opened
   database, as the fallback would; (b) the same on a v6 image whose only
   change is the rewritten table: no crash from the first route confirms
   the cause; (c) if (b) still crashes, the route reference tables are
   next (a disc with them rewritten), and `subset-east` (original data,
   region 6 only, old tables) separates the rebuilt Czech data from the
   subset form.

   **The disc for (b):** `outputs/test-czechia-osm-v6-l4.iso` (Dec 13,
   1,550,684,160 bytes as v6, SHA-256 `78cb4b38…22a3f427`): v6 with only
   `L4 LOAD TABLE` rewritten. Read back against v6: of 1,044 members only
   `ED722.xah` differs, and in it only that section (6,293 bytes; 923
   lists changed, none names an absent region, Czechia–Czechia `[6]`);
   all 9 manifest MD5s and the 416 member CRCs of the changed archive are
   right. Insert it right after another disc and start a short route at
   once.
2. **Brno route avoids the D1** between Praha and Želiv. The only sensible
   route is the D1 all the way. The unit instead took the D4 south out of
   Praha, left it east towards Votice on minor roads (via Cholín) to the
   D3, followed the D3 south to near Tábor (Chýnov), crossed east on minor
   roads via Pacov to the D1 at Želiv, and took the D1 from there to Brno
   (photos `D1_detour`, `D1_detour_1` to `_3`). So the D1 is usable from
   Želiv on, but not between Praha and Želiv in the long-distance search.
   Candidates: a break or class change of the D1 in that stretch at level
   0 or in levels 2–4 (LONG-ROUTES.md, "Measured": class-0 motorway
   fragments where the class changes inside a tile, the follow-up listed
   in ROADMAP M6 "Car-test fixes"); a crossing between two Czech tiles on
   the D1 without a slot at a higher level; wrong speed or access on D1
   links (roadworks, `maxspeed`). Check the D1's links Praha → Želiv on
   every level of the image.
   *Cause found and fixed Dec 13–14*
   ([LONG-ROUTES.md](LONG-ROUTES.md), "The Brno route that avoids the
   D1"). The D1 itself is right on v6 at every level, with all its
   slots. What is wrong is around it: the links of class 0 cannot be
   driven as one network (60 pieces, 9 % of the length in the largest;
   the original: one piece), because slip roads and short pieces of the
   Praha ring have lower classes. At class 0 nothing on the Praha side
   reaches the D1, while the D1's piece does reach road 3 and the D3,
   which is where the unit joined it. New class rules over all tiles of a
   build restore the property; the same check found two new motorways
   coded as restricted roads (D11 north of Hradec Králové, D55 at
   Otrokovice). On the rebuilt image every desk search takes the D1.
   Needs v7 in the car: home → Brno over the D1 from Praha.
3. **The built-up outline is off.** The block of houses south of the new
   street is close to a right-angled area; the drawn fill has a slanted and
   stepped edge that does not follow it (`house_area`). Candidates: the
   outline of OSM's `landuse=residential` there, the raster and
   simplification of [AREAS.md](AREAS.md) ("Geometry: a raster per tile"),
   or the difference with the original fill (variant A).
   *Cause found and fixed Dec 13:* the new fill's outline was traced on
   the 16 m raster and simplified by a cell, so its edges were up to about
   30 m off OSM's land use, whose ring there does follow the block. The fill
   now takes OSM's outline itself ([AREAS.md](AREAS.md), "Outline from
   OSM"). Needs a rebuilt disc to check on the unit.
4. **A short route makes a loop near its end** (home → the town about 4 km
   away, photo of its end). The destination flag is on the road the
   route arrives on, but the route leaves that road just before the flag,
   runs up a side street along a wood and comes back down to the same road
   next to the flag. Candidates: a link of that road between the side
   street and the flag missing, with wrong one-way bits, or a restricted
   class (service road or track, [ATTRIBUTES.md](ATTRIBUTES.md)), so the
   router cannot drive it straight; or the destination snapped to a link
   reached only from the side street.
   *Cause found Dec 13: the drawing, not the route.* The route goes
   straight along the road: on the image the 74 m link of that road
   between the two junctions of the side street is two-way, class 3, with
   nothing against it, and a cost search takes it. But the side street
   leaves the road at one junction and comes back to it at the other, so
   its map line and the road's line both hold the link's two end points.
   At the 50 m scale the unit paints a link on the first line of the tile
   that has both points, and minor roads come first: it painted the side
   street ([GDB-LIT.md](GDB-LIT.md), "The route line and the reference
   tables"). The original gives such a link a table entry that names its
   line; v6 had none. In the home routing tile 97 links were painted on
   another line this way. *Fixed on master Dec 13* (the entries are
   written); needs v7 in the car.
5. **The route line has gaps at some zoom steps.** On the D8 north of
   Praha a piece of the route line is missing at the 500 m scale (the
   orange motorway shows through), while the same stretch is drawn whole
   at 200 m (`D8_gap`, `D8_close_nogap`). Likely candidate: the map's
   route reference tables (ROADMAP M3, open item of Dec 12), which name
   map elements by tile and element number and are stale on every rebuilt
   tile; v6 was built before that was found. A gap would then appear on
   the layers whose elements moved.
   *Cause found and fixed Dec 13.* The unit finds a link's entry in the
   reference tables by a number it counts from the disc's own tile table,
   and a disc with fewer blocks is numbered another way than the
   original. v6 carried the original's tables unchanged, so every link
   looked into the table of unrelated roads. Most links find nothing
   there and are painted from the route's points; a link whose place
   happens to be taken gets a road line elsewhere in Europe, and its own
   stretch stays bare. On the southbound D8 one such link, 307 m long,
   lies beside Panenské Břežany, hit on the layers of the 500 m scale
   and not on the layer of the 200 m scale. The photo's gap is 400 to
   500 m; the link before it (218 m) may go with it, which was not
   traced. Two more such links lie at Zdiby (38 m and 272 m). In the home
   routing tile 6.7 % of the links were hit on layer 1. Every subset disc
   had this, in every country on it; the tables are now written for each
   disc ([GDB-LIT.md](GDB-LIT.md), "The route line and the reference
   tables"). Many of the foreign entries on v6 also name elements that
   do not exist on its map, a candidate for the crashes (1). Needs v7 in
   the car: no gap at 500 m.
6. **The roundabout's route line still looks wrong** (photo;
   fault 1 of v5). The line comes in on one arm, is drawn round only part
   of the ring and leaves on the next arm, then continues along a parallel
   street. Guidance there (which way round, "take the n-th exit") was not
   tried. The desk check of the image found the ring flagged and one-way
   counter-clockwise; so this may be the route line's drawing (5) rather
   than the route, or the arm that ends 16 m short of the ring
   ([ROUNDABOUTS.md](ROUNDABOUTS.md), open item 6). A drive through it
   decides.
   *Analysed Dec 13* ([ROUNDABOUTS.md](ROUNDABOUTS.md), "v6 in the car").
   The photo shows the **whole** ring blue, and the line then runs along
   the next street and turns sharply back to the main street. The route
   itself is right: the ring is driven the right way round on the image,
   and the sharp turn is the road layout in OSM, which **Tomas confirmed
   on Dec 13** (the main street now bends onto the secondary road before
   the ring; its old straight end is a small car park). v6 fixed what v5
   got wrong there. The whole ring was painted because the map drew it as
   one closed line, which the unit's own matching at the 50 m scale cannot
   handle; the original has no closed road line. The "arm that ends short
   of the ring" is that old street end, a dead-end service road in OSM
   that the builder drew as a main road because it inherited the old
   road's class and name. *Both fixed on master Dec 13* (no road line
   passes a point twice; a service road does not inherit a through
   road's class). Needs v7 in the car: the ring blue along the route
   only. Guidance through the ring is still not driven.

Not checked on v6: guidance while driving, the car's position on the new
street (fault 3, not changed), address guidance to the new street (fault
5), destination entry, and the rest of the `czechia-osm` checklist.

### `czechia-osm` v7: the disc after the v6 test (Dec 14, not burned yet)

Built Dec 14 on the build Mac from branch `claude/project-thread-ad0515`
at `df6d5c8` (master `d3153c7` plus the class rules, on master since):
Czechia from OSM, region 6 kept, as v6. Image
`outputs/test-czechia-osm-v7.iso` (1,355,419,648 bytes, SHA-256
`b76b781b…1100542ea`), read back: all 9 manifest MD5s over 1,044 members.
It carries every fix made after the v6 test: the subset's
`L4 LOAD TABLE` (fault 1), the class networks (fault 2), the built-up
outline (fault 3), and the route reference tables and map lines (faults
4, 5, 6).

Desk checks of fault 2 on the image ([LONG-ROUTES.md](LONG-ROUTES.md),
"On the image"): 0 dead slots, no load-table list names an absent
region; the class-0 links are one network apart from stubs at border
crossings; home → Brno goes over the D1 from Praha in every search and
in the original software run in an emulator (235 km; v6 there: the car's
detour, 318 km); `gdb … refs` OK.

Desk checks of faults 4, 5 and 6 on the image (Dec 14;
[GDB-LIT.md](GDB-LIT.md), "The route line and the reference tables"). All
pass; v6 fails every one of them. They rest on a model of the unit's
matching read from the firmware, not on the unit itself.
- *Every table of the disc* (`python3 -m ntg1 gdb IMAGE refs SOURCE`):
  OK. 8,064 tables, the number the unit will count; 6,789 level-1 blocks
  with 11.67 million links. The 5,342 blocks of untouched tiles find what
  they found on the original. The 1,447 new blocks have 14,426 entries on
  layer 0 and none above. Of the new links without an entry, 2,478,472
  are matched to their own line by the unit's rule and none to another
  line or round a ring; 34,072 (1.4 %) cross a map tile edge and are not
  judged by the check.
- *Every entry a link finds names a real road line* with points that
  exist: 292,564 on layer 0 and 2,998,694 on layer 1. On v6, 104,471 and
  539,724 named an element of a blanked tile, an element that is no line
  or a point beyond the line's end; v7 has none.
- *Fault 5:* the 307 m link of the D8 beside Panenské Břežany and the two
  links at Zdiby that found foreign entries on layers 1 and 2 of v6 have
  no entry on any layer; on layer 0 the unit's rule gives each its own
  line.
- *Fault 4:* the road's link between the two junctions of the side street
  has a layer-0 entry that names the through road (a category 3 line),
  points 3 to 4, which are the link's two ends. The side street (category
  4, earlier in the tile) holds the same two points as its first and last
  and is what v6 painted.
- *Fault 6:* all seven links of the home ring are matched to their own
  piece. The ring is two open lines of 5 and 4 points (v6: one closed line
  of 8 points; one link matched round the rest of the ring). The old
  street end is a class 6 link without a name or road numbers, drawn as a
  category 6 line (v6: class 3 with the main street's name, category 3).
- *The home routing tile:* 32,199 links, 31,552 matched to their own line,
  462 over a tile edge, 184 with an entry, none to another line or round a
  ring (v6: 97 and 181). Entries per layer 184, 0, 0, 0, 0, 0, 0 (v6: 204,
  2,154, 911, 350, 350, 340, 281, all of them foreign).
- *The cost:* links of untouched tiles lost 14,783, 217,673, 123,227,
  64,845 and 111,391 entries on layers 0 to 4, those that named a blanked
  or rebuilt map tile. Such a link is painted from the route's points, as
  every Czech link is above layer 0.

In the car, for faults 4, 5 and 6 (parked is enough, as on Dec 13):
1. **Home → Praha, the D8 at the 500 m scale:** the route line runs
   through beside Panenské Břežany and at Zdiby, with no piece missing.
   Step through the other scales over the same stretch (50 m to 5 km) and
   along the rest of the route: no gap, and no piece of blue line on a
   road the route does not use.
2. **The home roundabout at 50 m and 100 m:** only the part of the ring
   the route drives is blue. The old street end is a thin minor road
   without the main street's name.
3. **Home → the town about 4 km away:** the route line stays on the road
   up to the flag; no loop over the side street.
4. **The first route calculations after the disc loads:** no restart
   (fault 1; the foreign table entries were a candidate for it).
5. If a gap shows anywhere: a photo with the scale, and the same place
   one scale closer and one wider. A gap where the route crosses a map
   tile edge at 50 m is the known open item (links over two tiles).

In the car, for fault 2: **home → Brno should be offered over the D1
from Praha.** Also worth a look: a route north past Hradec Králové. The
new D11 there crosses a tile edge at a new place, and the original
software leaves the motorway for the city roads over that edge (fixed
on v8, below).

### `czechia-osm` v7b: v7 that the unit sees as a new disc (Dec 14)

v7 in the car (Dec 14) was taken for v6 and not read (log above). The
unit knows a disc's archives by their creation time, and up to Dec 14
every disc we built carried the original's times; v6 and v7 also had the
same member counts, so nothing told them apart. `test-czechia-osm-v7b.iso`
is v7 with only that changed: the five map archives (routing 0, 1, 2, map
display, destination entry) have new creation times, the manifest has
their new MD5s, everything else is v7 byte for byte (166 bytes differ).
1,355,419,648 bytes, SHA-256 `fd2c40f5…0a141318`, all 9 manifest MD5s
read back. Every build from the builder since Dec 14 does the same.

In the car:
1. Insert v7b (after v6 or v7, either is fine). Expected: the "loading
   navigation data" screen with its bars, then the **new** home area (the
   built-up outline from OSM). No "loading" screen means the unit still
   takes it for an earlier disc: note it and eject.
2. Then the v7 checks above (faults 1, 2, 4, 5, 6).

Without burning anything, the cause can likely be confirmed with the
discs at hand: insert the original V19 disc (same IDs, but other member
counts, which so far always made the unit load a disc), then v7. If v7
then loads with the "loading" screen and works, the stale table was the
whole fault. If V19 itself shows no "loading" screen, eject it at once:
the match rule is then the ID alone.

**Result (Dec 14).** Loaded with the "loading" screen and showed the new
home area. The first short route from home reset the whole head unit
(two beeps, a boot as from the ignition key, then the disc reloaded),
three times; after a route to Brno every route worked and all v6 faults
checked were fixed. See the next section.

### `czechia-osm` v7e: a new database stamp (Dec 14)

**Why the first routes after a disc change crashed.** In the simulator
(original software, eject and insert added to the drive model) a disc
change does not make the routing side reread the map: the database
manager keeps the tiles it has loaded, and the header of the database,
in memory that survives a disc change and a restart (17 MB). After v6
was swapped for v7b the next short route came out with v6's link
numbers (the home tile starts one block earlier on v7b) and with no read
from the disc at all; the same happened for v5 → v6 and v6 → V19.
The firmware compares the 16-byte database stamp of `ED722.xah`
([FORMAT.md](FORMAT.md), "Database stamp") before it reuses such data,
and every disc we built carried V19's stamp. So in the car the first
routes after inserting v7b ran on v6's home tile against v7b's tables,
which is the likely source of the resets. A long route loads many tiles
and pushes the old ones out of memory, which fits "after Brno every
route works". That last step could not be shown in the simulator: after
a disc change the box waits for the head unit's answer to its update
request, which the simulator does not give. The v6 first-route crashes
(Dec 13, after v5) fit the same cause.

`test-czechia-osm-v7e.iso` is v7b with only the stamp changed, in
`ED722.xah` and in the GDB's copy (`20171202204257` → `20180101120000`),
manifest MD5s updated. 1,355,419,648 bytes, SHA-256
`b26af597…f6d61254`, all 9 manifest MD5s read back; the simulator boots
it and calculates the short home route. Every build from the builder
since this fix gets its own stamp.

In the car:
1. Insert v6 (or v7b) and let it load; one short route there if possible,
   so that tiles of the old disc are in memory.
2. Insert v7e. Expected: the "loading" screen, the new home area.
3. **At once a short route from home** (the one that reset the unit on
   v7b). Expected: calculated and guided, no reset.
4. If it still resets: eject, insert v7b, route to Brno first (the known
   way round), and report; the cause is then elsewhere.

Until v7e is confirmed: after inserting any new test disc, calculate a
long route first.

### `czechia-osm` v8: new roads cross tile edges at every level (Dec 14, not burned yet)

Built Dec 14 on the build Mac from branch `claude/project-thread-ad0515`
at `e611bc9` (master `5d8a2e1` plus the crossings, on master since; the
hashes are those after the history rewrite of Dec 14):
Czechia from OSM, region 6 kept. Image `outputs/test-czechia-osm-v8.iso`
(1,355,667,456 bytes, SHA-256 `c70064f1…5a0c5291`), read back: all 9
manifest MD5s over 1,044 members. It is v7 with two things added:

- the builder's new archive IDs and its own database stamp
  (`20180403221841`; the routing and map archives' IDs differ from v6,
  v7b and v7e, the two archives whose content is the same as on v7b keep
  v7b's IDs), so the unit takes it for a new disc as it does v7e;
- **a road that crosses a tile edge at a new place exists there at
  levels 2 to 4** ([LONG-ROUTES.md](LONG-ROUTES.md), "A road that crosses
  a tile edge at a new place"). On v7 a long route left a motorway opened
  since 2017 before such an edge.

Level 1 (the roads, their classes and directions) is v7's link for link,
and so are the map and destination entry. Desk checks: 0 dead slots; the
D11 from Praha has every tile edge at all four levels, the D1 has no
hole at any level; `gdb … refs` OK (8,074 route reference tables, 6,796
with content). The original software in the emulator, 12 requests:
home → Brno as on v7 (235 km over the D1); Praha → a town north of
Hradec Králové 139.6 km on the D11 (v7: 146.6 km through the city);
Praha → Trutnov on the D11 to its end; Brno → Ostrava all on the D1 over
Přerov (v7 and the original: over Olomouc); seven others v7's route.

In the car, after the "Next car tests" at the top (v8 needs no test of
its own for those: it carries v7e's fix and v7b's route-line tables):
1. It loads with the "loading navigation data" screen.
2. Home → Brno: still over the D1 from Praha.
3. **A route north past Hradec Králové** (Praha or home → Trutnov or
   Jaroměř): it should stay on the D11 through Hradec to the motorway's
   end, not leave it at the D35 junction for the city roads.
4. Brno → Ostrava (the route list is enough): over the D1 by Přerov.

### `czechia-osm` v9: the whole disc with the POI fix (Dec 23)

Built Dec 23 on the build Mac from master `f76d9d2` (PRs 11 to 20, with
#16, POI numbers and names as the software reads them, and #15, road
numbers without letters): Czechia from OSM **on the whole V19 disc**, the
rest of Europe original (`osm-countries … CZ`, no `--regions`), from the
Czech extract of Dec 7 like v5 to v8. Image
`outputs/test-czechia-osm-v9.iso` (4,671,350,784 bytes, fits a
single-layer DVD; SHA-256 `0fd36199…0aad58`), read back: all 9 manifest
MD5s, 5,955 members; 2 h 18 with 3 workers. It has its own database stamp.

**POIs.** The software reads a local POI's link block, link offset and
town name ID as signed numbers (#16). Counted at the desk over the 84,169
POIs of the Czech tiles:

| Disc | POI at a wrong town | POI at a wrong road link |
|---|---|---|
| V19 | 0 | 0 |
| v7b | 9,217 | 330 |
| v8 | 9,217 | 384 |
| v9 | 0 | 0 |

The wrong towns are mostly Brno (2,975) and České Budějovice (1,132); the
wrong links mostly Praha 2, 3 and 8, Brno and Kroměříž. Checks in the car:

- **POI by town and category** in Brno and České Budějovice (hotel,
  hospital, car park), for example Galerie Vaňkovka (shopping centre,
  Brno) and Hotel Atlas (Kostelní, České Budějovice): found under that
  town.
- **Guidance to a POI** that had a wrong link, for example Royal Kanon
  (Pražská třída, České Budějovice): it ends at the POI, not on a street
  nearby.
- **POI names** read whole, without garbled endings.
- Routes into Germany or Austria go on past the border (v6 to v8 held
  region 6 only).

### `test-balkans-osm`: checks (Dec 12, not burned yet)

Built Dec 12 on the build Mac from branch `claude/project-thread-9qwpyk`
at `63dc06b` (merged to master the same day): region 6 kept, Albania,
Bosnia, Serbia and Montenegro and North Macedonia from OSM, the rest of
region 6 (Czechia included) as on the original. Image
`outputs/test-balkans-osm.iso` (1.61 GB, SHA-256 `2668ee6d…94846873`),
read back: all 9 manifest MD5s over 1,098 members. What is new on it:
the four countries' destination-entry records are in **new LIT blocks
after the end of the file** (44401–44425), and the country table points
there ([LIT.md](LIT.md) "A country moves to new blocks"). Nothing on the
unit has read a block past 44,400 before, so this disc answers whether
the firmware accepts them. Also not burned yet: `test-licence-file.iso`
(the ODbL notice, row above); burn that one first if only one disc goes
in, it is the smaller risk.

The checks need no drive in the Balkans; the unit is parked anywhere:
1. The disc loads (as `czechia-osm`), the map draws around Belgrade,
   Sarajevo, Skopje and Tirana at the 50 m scale.
2. **Destination entry, country:** pick Serbia (one country with
   Montenegro on the disc, code CS; note the name the unit shows), then
   *Beograd*: the town list opens. Then a street NAVTEQ 2017 did not
   have (any street of a district built after 2017; the streets list
   should be far longer than before: 18,437 streets were added to the
   country) and an old one (*Knez Mihailova*): both found, with house
   numbers. The same for *North Macedonia*
   (Skopje, a street with ZH or CH in its name, spelled as typed: ZH
   for Ж), *Bosnia* (Sarajevo) and *Albania* (Tiranë, typed TIRANE).
3. **Another country as a control:** a Czech town and street, a
   Slovak one: unchanged and still found (their blocks did not move).
4. A route to the Belgrade street of step 2: calculated, ends on the
   street (from home it is long; the route line and arrival time are
   what matter).
5. Note any error, a frozen keyboard or a list that does not open, with
   a photo: a failure in step 2 alone means the unit does not take the
   new LIT blocks (docs/LIT.md "Not checked").

### `test-balkans-osm` v2: divided map tiles (Dec 13, not burned yet)

Built Dec 13 on the build Mac from branch `claude/project-thread-wcjeb8`
at `38c3c26`: the same disc as `test-balkans-osm` (same countries, same
destination entry: 18,437 streets added to Serbia and Montenegro) with
**full map tiles divided into smaller tiles**
([GDB-LIT.md](GDB-LIT.md) "Dividing a tile"). Image
`outputs/test-balkans-osm-v2.iso` (1,624,035,328 bytes, SHA-256
`0704f55f…4b0f3922`), read back: all 9 manifest MD5s over 1,098 members.
What is new on it: **52 map clusters list more tiles than on the
original** (36 on the closest layer, up to 69 tiles where V19 has 16),
written as the original writes its dense clusters. No disc of ours has
changed a cluster's tile list before. The first image's map had left
most new roads out (the Belgrade tile had no road line at all); on v2
every road is drawn. Pictures of the same view from both images:
`outputs/balkans-belgrade-before.png`, `outputs/balkans-belgrade-v2.png`.

Burn v2 instead of the first image: it also carries the new LIT blocks,
so steps 2 to 5 above apply unchanged. If v2 fails where the map is
concerned, the first image tells the two changes apart (it has the new
LIT blocks and the original's tile lists). Checks for the map, the unit
parked anywhere, the map moved by hand to each place:
1. **Belgrade at the closest scales** (50 m to 500 m): the streets of the
   whole city are drawn, with names. Scroll slowly across the city in
   both directions: no empty squares, no missing strip, no street drawn
   double or broken along a straight north-south or east-west line (the
   new tile borders run every 1 to 10 km).
2. **Built-up areas, parks and water across those borders:** the fill
   runs through without an outline along a straight line.
3. The same in **Sarajevo, Skopje, Tirana and Pristina** (the fullest
   tiles after Belgrade).
4. **Zoom out step by step** from the street scale to the country scale
   over Belgrade: every step draws; main roads stay continuous (layers 1
   to 4 have divided tiles too: 11, 3, 1 and 1 clusters).
5. **Speed:** scrolling and zooming over Belgrade is no slower than over
   Prague or Budapest on the same disc, and nothing hangs. A hang or a
   restart here means the unit does not take the clusters: note the
   place and scale, remove the disc.
6. **A control outside the four countries:** Budapest or Bratislava look
   as on the original.
7. With the route of step 4 above (to a Belgrade street): is the **route
   line drawn on the streets** at the closest scale? The map's route
   reference tables do not fit rebuilt tiles ([GDB-LIT.md](GDB-LIT.md)
   "Not decoded yet"); a missing or shifted line is that, not the
   divided tiles. Note it with a photo.

## Results so far (Dec 13, 2026; Dec 14–20 added Dec 22)

- **M1b passed:** a burned, unmodified V19 loads. The burner and media chain
  is good, so later failures point at the disc content, not the drive.
- **`added-tile` passed for boot and map.** It shows the unit tolerates a
  changed tile table, group and neighbour tables, and the extra members. The
  routing and destination-entry parts of that disc are still unchecked.
- **`rename-all` passed:** street search and the map label both show the
  renamed street. The unit accepts our edited LIT (797 MB) and GDB (1.4 GB)
  archives, with regenerated CRCs and MD5. Destination entry is fed by the
  LIT and the map label by the GDB, as the firmware analysis predicted.
- **`czechia-osm` v5 loads and partly works (Dec 7).** The unit accepts a
  whole country rebuilt from OSM in all three databases: it boots, draws the
  new roads, and calculates and guides a short local route. So generated
  XAC, GDB and LIT data load and are used. Six faults (above): a new
  roundabout is not treated as one, longer routes fail or draw no route
  line, the position and a destination on a new street snap to 2017 roads,
  and the map has no built-up area behind new streets.
- **`czechia-osm` v6 calculates long routes (Dec 13)**, parked, no
  drive. The dead-slot fix works on the unit: routes of 10–12 km and to
  Brno are found and drawn, and the new street has built-up fill. But the
  unit **crashed about six times** on the first route calculations before
  it settled, and v6 shows new faults: the Brno route avoids the D1
  between Praha and Želiv, a short route loops near its end, the route
  line has gaps at some zoom steps, the built-up outline is off, and the
  roundabout's route line looks wrong (above). `benelux-osm` (Dec 10)
  still waits for the car.
- **`czechia-osm` v7 was not read (Dec 14):** it carried V19's archive
  IDs and database stamp like v6, so the unit took it for the disc it had
  loaded. Since then every build gives a changed map its own identity, and
  **v7b** is read. On v7b the v6 faults checked are gone.
- **`czechia-osm` v7b guides routes on drives (Dec 14, Dec 20):** to
  Praha and back, and to a town about 7 km away, guided to the end. Open:
  the nav box reloaded the disc a few times after the Praha route, the
  whole head unit reset once while the map was moved near home at the
  200–500 m scale, the first short routes after the change from v6 reset
  it (the shared database stamp, fixed for v7e), the car is drawn 5–10 m
  south, and one turn into a one-way street that OSM has without its
  `oneway` tag (the data, not the build). v7c, v7e and v8 wait for the
  car ("Next car tests" at the top); no disc built since Dec 14 (other
  countries, the road numbers of Dec 22) has been in a car.
- Still unknown: the unit's software version and hardware revision (section
  0), whether the member CRC and manifest MD5 are checked, which name
  guidance announces (XAC), the cause of the v7b resets, and parts of
  the `czechia-osm` checklist.

## Suggested order from here

All of these can be checked from the tester's home; destination entry, the map and
route calculation do not need the real place.

First the **"Next car tests"** at the top of this file (v7c, v7e, the open
questions on the v7b resets, the GPS position); the list below is older.

0. **`czechia-osm` v6** around home (the checks above): first run Dec
   13, parked (see "`czechia-osm` v6 in the car"); still to do on it: a
   drive (guidance, the roundabout, the position on the new street,
   address guidance) and whether the crashes come back after a power
   cycle. Then `benelux-osm` for the region form, without GPS.
   `licence-file` before the first disc from OSM built after Dec 11 (v6
   and `benelux-osm` don't carry the notice; later ones do).
1. ~~**`rename-all`**~~ (done Dec 4, passed; guidance was not reported). Cheap, and
   answers the biggest open question: which screen reads XAC, LIT or GDB,
   and whether edited LIT and GDB files load. Details below.
2. **`bad-crc`**, then **`bad-md5`**: does the unit check integrity data at
   all? This decides how much care later writers need. Remove the disc after.
3. **`subset-east`**: the first disc around home. It keeps region 6, so
   around home the unit must behave as with the original; it tests the
   block renumbering alone.
4. Then, in this order: `gdb-monaco`, `monaco-osm`, `relayout-monaco`,
   `monaco-osm-routing`, and finally the whole-country discs
   (`luxembourg-osm`, `czechia-osm`). Czechia is the real goal and can be
   judged on the spot. (`czechia-osm` v5 was run first, Dec 7: it loads, but
   long routes and new streets near home have faults, see above; the
   smaller discs remain useful to isolate them.)

### Steps for `rename-all`

Generate: `python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso rename-all
outputs/test-rename-all.iso` (a few minutes more than `rename-lit`), burn as
an image, read back and compare as in section 1.

1. Boot; note any message. The map and a normal destination entry
   (any country) must work as on the original.
2. Destination entry: country VATICAN → town → street list, and by typing
   `CENTRO D…`. Record: old name `CENTRO DEL BOSCO, VIALE` or new
   `CENTRO DEL BOSCO, VIALE EXTENSION`? Expected: new (LIT is edited).
3. Pick the street as destination, start guidance. Does it route there, and
   which name does guidance show?
4. Map: scroll to the Vatican Gardens at the closest zoom. Expected: the
   label `VIALE CENTRO DEL BOSCO EXTENSION` (GDB is edited).
5. Record which of the three places show the new name. If destination entry
   and the map show it, the LIT and GDB writers are accepted by the unit.
   If the unit refuses to load, hangs or shows garbage, note exactly when;
   then fall back to `rename-lit` (LIT only) and `rename` (XAC only) to see
   which file is at fault.
6. Eject, power-cycle if anything looked odd, and log the result below.
