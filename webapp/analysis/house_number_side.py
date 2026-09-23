"""Which nibble of a HAUSNUMMERN group is the left side of the road?

The flag byte of an address group holds two side descriptors. This checks which
one is the left of the link's stored from->to direction, by taking the OSM
position of each decoded house number and testing the sign of the 2-D cross
product against that direction. Run per tile with a matching Overpass extract:

    python3 house_number_side.py <iso> ED722_DE7K_1.xac cologne.json de
    python3 house_number_side.py <iso> ED722_CS0Y_1.xac belgrade.json rs

The Overpass extract is the raw JSON of

    [out:json];(node["addr:housenumber"]["addr:street"](<bbox>);
                way ["addr:housenumber"]["addr:street"](<bbox>););out center tags;

Result on the two tiles above: the low nibble is left of the link 98.2% / 98.6%
of the time and the high nibble right of it 96.9% / 97.1% -- see
docs/HOUSE-NUMBERS.md section 5.1.
"""
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ntg.core import Disc
from ntg.geometry import GeometryDecoder
from ntg.housenumbers import HouseNumberDecoder
from ntg.names import NameDecoder

# Street names are folded to the disc's plain-ASCII, type-word-free form so that
# "Кнеза Милоша" and "KNEZA MILOSA, ULICA" compare equal.
CYRILLIC = {'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G', 'Д': 'D', 'Ђ': 'DJ', 'Е': 'E', 'Ж': 'Z',
            'З': 'Z', 'И': 'I', 'Ј': 'J', 'К': 'K', 'Л': 'L', 'Љ': 'LJ', 'М': 'M', 'Н': 'N',
            'Њ': 'NJ', 'О': 'O', 'П': 'P', 'Р': 'R', 'С': 'S', 'Т': 'T', 'Ћ': 'C', 'У': 'U',
            'Ф': 'F', 'Х': 'H', 'Ц': 'C', 'Ч': 'C', 'Џ': 'DZ', 'Ш': 'S'}
ACCENTS = {'Š': 'S', 'Č': 'C', 'Ć': 'C', 'Ž': 'Z', 'Đ': 'DJ', 'Ü': 'UE', 'Ö': 'OE',
           'Ä': 'AE', 'ß': 'SS'}
TYPE_WORDS = {"de": {'STRASSE', 'STR', 'WEG', 'PLATZ', 'GASSE', 'UFER', 'RING', 'ALLEE',
                     'AM', 'AN', 'DER', 'DIE', 'DAS', 'VON', 'ZUM', 'ZUR'},
              "rs": {'ULICA', 'BULEVAR', 'TRG', 'PUT', 'SETALISTE', 'BUL', 'UL'}}


def street_key(name, lang):
    text = "".join(CYRILLIC.get(c, ACCENTS.get(c, c)) for c in (name or "").upper())
    if lang == "de":
        text = re.sub(r"(STRASSE|STR\.|STR)\b", " STRASSE ", text)
    stop = TYPE_WORDS.get(lang, set())
    return tuple(sorted(t for t in re.findall(r"[A-Z0-9]+", text) if t not in stop))


def osm_positions(path, lang):
    """(street key, number) -> ED722 native x/y of the OSM address point."""
    out = {}
    for element in json.load(open(path))["elements"]:
        tags = element.get("tags", {})
        street, number = tags.get("addr:street"), tags.get("addr:housenumber")
        if not street or not number:
            continue
        digits = re.match(r"^\s*(\d+)", number)
        lat = element.get("lat") or (element.get("center") or {}).get("lat")
        lon = element.get("lon") or (element.get("center") or {}).get("lon")
        if not digits or lat is None:
            continue
        out.setdefault((street_key(street, lang), int(digits.group(1))),
                       (lon * 72000.0, lat / 0.000009))
    return out


def run(iso, tile, osm_path, lang):
    disc = Disc(iso, require_full_integrity=False)
    disc.knownMap = True
    item = next(m for m in disc.members if m.name == tile)
    inspection = disc.inspect(item)
    decoded = GeometryDecoder.decode(disc, item)
    points = decoded.points

    first_segment = {}
    for edge in decoded.edges:
        a, b = edge.from_, edge.to
        if a is None or b is None or a >= len(points) or b >= len(points):
            continue
        first_segment.setdefault(edge.recordOffset,
                                 ((points[a].x, points[a].y), (points[b].x, points[b].y)))

    names_section = next(s for s in inspection.sections if s.name == "ZE-NAMEN")
    names = NameDecoder.street_names_by_id(
        disc.read(item.offset + names_section.offset + 20, names_section.size - 20), names_section)
    houses = HouseNumberDecoder.decode_item(disc, item, inspection)
    positions = osm_positions(osm_path, lang)

    tally = Counter()
    for name_id, rows in houses["streets"].items():
        key = street_key((names.get(name_id) or {}).get("text"), lang)
        if not key:
            continue
        for row in rows:
            links = [r["recordOffset"] for r in row["links"] if r["recordOffset"] in first_segment]
            if len(links) != 1:
                continue                      # only groups naming one unambiguous link
            (ax, ay), (bx, by) = first_segment[links[0]]
            for label, numbers in (("low", row["leftNumbers"]), ("high", row["rightNumbers"])):
                for number in numbers:
                    p = positions.get((key, number))
                    if not p:
                        continue
                    cross = (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)
                    if cross:
                        tally[(label, "left" if cross > 0 else "right")] += 1

    for label in ("low", "high"):
        left, right = tally[(label, "left")], tally[(label, "right")]
        if left + right:
            print("%-5s nibble: left of link %5d, right of link %5d -> %.1f%% left"
                  % (label, left, right, 100.0 * left / (left + right)))


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "de")
