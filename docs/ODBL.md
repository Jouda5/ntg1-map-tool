# OpenStreetMap licence (ODbL) on discs built from OSM

Discs built by `osm-countries`, `osm-regions` and the app's OpenStreetMap
choice contain data from OpenStreetMap, which is under the
[Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
This page says what the tool does about it (Dec 11) and what is left. It is
not legal advice.

## What the licence asks

From the licence and the OSMF
[attribution guidelines](https://osmfoundation.org/wiki/Attribution):

- **Attribution.** Whoever uses the data, or a work produced from it, should
  be made aware that it comes from OpenStreetMap and is under the ODbL:
  "© OpenStreetMap contributors" (or "Map data from OpenStreetMap") with a
  link to <https://www.openstreetmap.org/copyright>. Where the work shows no
  credits of its own, the guidelines accept the credit where credits usually
  are (documentation, packaging, an "About" screen). A database made from
  OSM data should carry the attribution and the licence, for example in a
  readme.
- **Share-alike and the offer (ODbL 4.4, 4.6)**, when a database made from
  OSM data, or a work produced from it, is used publicly (shared): the
  OSM-derived database is under the ODbL, and its recipients must be offered
  it, or the method that makes it from OSM data. This applies only once an
  image is shared.

## What the tool does

- **On the disc:** `OSM_LICENSE.TXT` in the root of every image built from
  OSM (`ntg1/odbl.py`, `DiscBuilder.add_root_file`). It holds the
  attribution, the two links, the countries rebuilt and what of them comes
  from OSM (routing, the map's roads and built-up areas, destination entry's
  streets and house numbers), the statement that everything else is the
  original disc's, and the Geofabrik extracts used with the date of their
  data (the replication timestamp in the extract's header,
  `osm_pbf.header`). It has no build date, so the same extracts still give
  the same image. `--no-licence-file` leaves it out (to compare an image
  with one built before Dec 11).
- **In the app:** the OSM panel and the result screen show the attribution;
  the result screen names the file on the disc; About carries the licence
  line.
- **On the command line:** the OSM build ends with the attribution line.

How the file is put on the disc: the root directories of both ISO trees
(primary and Joliet) get one record more, at its sorted place in their first
sector (the V19 roots use a few hundred of its 2,048 bytes), and its data
goes after every other file (`IsoTemplate.add_file`). The vendor manifest
(`.md5`) does not list it, and is not changed; our reader no longer asks the
manifest to cover `.txt` files (`core.UNLISTED_KINDS`).

**Risk for the unit:** low. The loader, which runs only when the flash holds
no valid application, scans the disc's root for `.db` archives and logs
"skipping non-db file %s" for any other
([BRICK-RISK.md](BRICK-RISK.md), boot path step 2), as it does for the
manifest of every disc. What the application does with root files is not
traced. The test disc `licence-file` (the unchanged V19 with the notice
only) settles it on the unit
([HARDWARE-TESTS.md](HARDWARE-TESTS.md)).

## Open

- Hardware test of `licence-file` (does the unit boot and behave as with the
  copy?).
- Nothing of ours shows on the unit's screen. A credit there (a map label, a
  text the unit shows from the disc) is possible only if such a place is
  found; the guidelines accept the notice beside the work meanwhile.
- **Sharing images:** the OSM-derived part could be offered by naming the
  extracts (in the notice) and the method (this tool), but the repository is
  private. Besides, every image holds the original disc's content (NAVTEQ
  data, software) of the user's own DVD, so images are for the owner's use
  in any case; the app says so.
