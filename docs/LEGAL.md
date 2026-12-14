# Legal notes

This page says what the project is, what it contains and what it does not,
and how to use it without sharing anything that is not yours to share. It is
not legal advice. If you are unsure whether something is allowed where you
live, ask a lawyer before you do it.

## What the project is

NTG1 Map Tool reads the map DVD of the Mercedes-Benz COMAND APS NTG1
navigation system and builds a new disc image from it, with chosen countries
rebuilt from OpenStreetMap. It was written by studying the disc's file
formats and the navigation software's behaviour, so that new map data can
be used with a navigation system the owner already has (interoperability).

The project is not affiliated with, endorsed by or supported by
Mercedes-Benz Group, Harman/Becker, HERE (formerly NAVTEQ) or the
OpenStreetMap Foundation. Their names are used only to say which products
the tool works with. All trademarks belong to their owners.

## What the repository contains

- Source code, tests and documentation written for this project, under the
  licence in [LICENSE](../LICENSE).
- Descriptions of file formats and of how the navigation software behaves,
  found by observation and reverse engineering. Small examples (a street or
  place name, a record's field values, a function address) are quoted where
  a format cannot be explained without them.

It does **not** contain, and must never contain:

- The original disc or any file taken from it: map data (NAVTEQ/HERE), the
  navigation software or firmware images, or byte dumps of them. Tests that
  need such data read it from your own disc at run time
  (`tests/fixtures/` is git-ignored).
- Disc images built by the tool.

## Your own disc only

The tool works only from an original NTG1 map DVD (V19, ED722) that you own.
Every image it builds still holds that disc's software and most of its map
data (all countries not rebuilt from OpenStreetMap, and the parts of rebuilt
countries the tool does not replace). That content is licensed by its makers
for use with the vehicle's navigation system and is protected by copyright
and, in the EU, by the database right.

So:

- **Use only a disc you own**, and build images only for use in your own car.
- **Never share built images** (uploads, torrents, burned discs for others,
  "ready-made" downloads). Sharing one would distribute the original disc's
  software and map data.
- **Never share the original disc or files extracted from it.**
- Keep the original. The tool never writes to the source image; burned discs
  are copies for the car.

Modifying the disc of your own navigation system may still conflict with the
terms the original disc was supplied under. You use the tool at your own
risk and are responsible for checking that your use is allowed.

## Reverse engineering

The formats were worked out to make the tool interoperate with the existing
navigation system. In the EU, Directive 2009/24/EC (Article 5(3), Article 6)
allows a lawful user of a program to observe and study it, and, under strict
conditions, to decompile it where that is needed for interoperability. The
repository publishes the results (format descriptions and our own code), not
the software itself.

## OpenStreetMap data

Map data from OpenStreetMap is © OpenStreetMap contributors and available
under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/)
(<https://www.openstreetmap.org/copyright>). Every image built from OSM data
carries `OSM_LICENSE.TXT` in its root with the attribution and the extracts
used; the app shows the attribution too ([ODBL.md](ODBL.md)). Images are
for the owner's own use, so the ODbL's share-alike terms, which apply when a
database made from OSM data is shared, do not come into play. Do not remove
the notice from a disc.

The viewer's background map loads tiles from `tile.openstreetmap.org`. That
service is for light use under the OSMF
[tile usage policy](https://operations.osmfoundation.org/policies/tiles/);
do not use the viewer to download tiles in bulk.

## No warranty

The tool is experimental. A disc it builds may not work, may make the
navigation system crash or restart, and may give wrong directions. Never
rely on it alone while driving; keep the original disc to go back to. See
[LICENSE](../LICENSE) for the full disclaimer.
