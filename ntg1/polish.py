"""Polish street names: as OpenStreetMap writes them and as the disc does.

V19 writes the type of a street behind a comma, also the plain ``ULICA`` that OpenStreetMap and
the address register leave out: ``ADAMA MICKIEWICZA, ULICA``, ``JANA PAWLA II, ALEJA``, ``WOLNOSCI,
PLAC``, ``SLONECZNE, OSIEDLE`` (29,275 of the 55,867 street names of its destination entry; the tiles
have the same texts). The first name stands in front, titles are abbreviated (``GEN. JOZEFA
BEMA``, ``KS. JERZEGO POPIELUSZKI``, ``SW. JANA``; OpenStreetMap has ``Generała Józefa Bema``), no
letter has an accent (but 11 names with Ä, Ö or Ü), hyphens stay. A village without street names has
a street called like the village, without a type; the addresses of a village go to no other
(``lit_update``).

``model_osm.normalize_name`` tells ``Polna`` from ``POLNA, ULICA`` and not ``1 Maja`` from ``3 Maja``.
So a street that the disc has was entered a second time. Here every word counts but the type
``ULICA`` and the titles of a person.

Used where the names are Poland's (``latin.style_for``: a tile ``PL..``, or the country of
destination entry); every other country keeps its own rule.
"""
from __future__ import annotations

import functools
import re

from .latin import fold

# the type in front of OpenStreetMap's name -> the disc's behind the comma. V19 has the other words for a
# road (DROGA, TRAKT, WALY, ZAULEK, WYBRZEZE, PASAZ) mostly in front, with ULICA behind
TYPES = {"UL": "ULICA", "ULICA": "ULICA", "AL": "ALEJA", "ALEJA": "ALEJA", "ALEJE": "ALEJE", "PL": "PLAC", "PLAC": "PLAC",
         "OS": "OSIEDLE", "OSIEDLE": "OSIEDLE",
         **{w: w for w in "RONDO SKWER MOST MOSTY RYNEK SZOSA BULWAR BULWARY TRASA OBWODNICA GROBLA WEZEL WIADUKT "
                          "ESTAKADA TUNEL PROMENADA".split()}}
# behind the comma on the disc, in front in a new name
_BEHIND = frozenset(TYPES.values()) | frozenset("DROGA TRAKT PASAZ ZAULEK WYBRZEZE ROLA".split())
# written without a type (V19: NABRZEZE 34 names to 4, KLADKA 7 to 0, AUTOSTRADA 2 to 1, FORT 3 to 2)
BARE = frozenset("AUTOSTRADA NABRZEZE KLADKA FORT".split())
TITLES = {"GENERALA": "GEN.", "KSIEDZA": "KS.", "SWIETEGO": "SW.", "SWIETEJ": "SW.", "SWIETYCH": "SW.", "KARDYNALA": "KARD.",
          "MARSZALKA": "MARSZ.", "IMIENIA": "IM.", "MAJORA": "MJR.", "DOKTORA": "DR.", "PROFESORA": "PROF.",
          "PULKOWNIKA": "PLK.", "HETMANA": "HETM.", "BISKUPA": "BP.", "KAPITANA": "KPT.", "PORUCZNIKA": "POR.",
          "BLOGOSLAWIONEGO": "BL.", "BLOGOSLAWIONEJ": "BL.", "ROTMISTRZA": "RTM.", "ARCYBISKUPA": "ABP.",
          "PODPULKOWNIKA": "PPLK.", "PRALATA": "PRAL.", "PODPORUCZNIKA": "PPOR.", "KOMANDORA": "KMDR.", "ADMIRALA": "ADM.",
          "KONTRADMIRALA": "KADM.", "SIERZANTA": "SIERZ.", "INZYNIERA": "INZ.", "KAPRALA": "KPR.", "PLUTONOWEGO": "PLUT.",
          "GENERAL": "GEN.", "DOKTOR": "DR.", "PROFESOR": "PROF.",             # in front of a woman's name
          "HARCMISTRZA": "HM.", "PODHARCMISTRZA": "PHM.", "KANONIKA": "KAN.", "INFULATA": "INF."}
# a person's title, which one of the two writes and the other does not (a saint's makes another name)
_SAINT = {"SWIETEGO", "SWIETEJ", "SWIETYCH", "SW", "SS"}
_UNSAID = ({t.rstrip(".") for t in TITLES.values()} | set(TITLES) | {"KSIECIA"}) - _SAINT
# left out only beside a first name and a surname: "Prymasa Tysiąclecia" and "Ojca Pio" are whole names
_RANK = {"PRYMASA", "PRYM", "PREZYDENTA", "PREZ", "OJCA", "O"}
_MORE = {"ALEJE": "ALEJA", "BULWARY": "BULWAR", "MOSTY": "MOST"}
_SAME = {"PRYMASA": "PRYM", "PREZYDENTA": "PREZ", "OJCA": "O", "BOH": "BOHATEROW"}
# "2 Pułku Lotniczego" is II PULKU LOTNICZEGO; I, V and X alone can be an initial
_ROMAN = {"II": "2", "III": "3", "IV": "4", "VI": "6", "VII": "7", "VIII": "8", "IX": "9", "XI": "11", "XII": "12"}
_QUOTES = re.compile("[\"'`\u2018\u2019\u201a\u201b\u201c\u201d\u201e\u00ab\u00bb\u00b4]")
_YEAR = re.compile(r"\b(\d{4})\s*R(?:OKU|\.|\b)")


def _parts(name: str) -> tuple:
    """(the words of the name in capitals, its type or ""): the type is the first word (``Plac
    Wolności``, ``al. Róż``), or the disc's behind the comma."""
    text = _YEAR.sub(r"\1 R.", fold(_QUOTES.sub("", name)).upper())
    front, comma, kind = text.rpartition(",")
    if comma and kind.strip() in _BEHIND:
        return front.replace(",", " ").split(), kind.strip()
    words = text.split()
    first = words[0].rstrip(".") if words else ""
    if first in TYPES and (len(words) > 1 or first == "ULICA"):
        return words[1:], TYPES[first]
    return words, ""


@functools.lru_cache(1 << 17)
def street_key(name: str) -> str:
    """What ``model_osm.normalize_name`` gives for a Polish name: its words and its type, without
    ``ULICA``, the title in front of a person's name and the ``R.`` behind a year."""
    words, kind = _parts(name)
    words = [w for part in words for w in re.findall(r"[A-Z0-9]+", part)]
    words = [w for k, w in enumerate(words) if w != "R" or not k or not re.fullmatch(r"\d{4}", words[k - 1])]
    words = [w for k, w in enumerate(words) if k == len(words) - 1 or w not in _UNSAID]
    person = [w for w in words if w not in _RANK]
    words = (person if len(person) > 1 and not any(w.isdigit() for w in person) else words) + [_MORE.get(kind, kind)] * (kind != "ULICA")
    return " ".join(sorted("SW" if w in _SAINT else _ROMAN.get(w) or _SAME.get(w, w) for w in words if w))


@functools.lru_cache(1 << 17)
def disc_text(name: str) -> str:
    """``name`` as V19 would write it (``street_names.disc_text``): ``Generała Józefa Bema`` is ``GEN.
    JOZEFA BEMA, ULICA``. A name with its type behind a comma is the disc's own already."""
    words, kind = _parts(name)
    if len(words) > 2 and words[0] == "KSIEDZA" and words[1] in ("BISKUPA", "ARCYBISKUPA", "KARDYNALA"):
        words = words[1:]
    words = [TITLES.get(w, w) if k < len(words) - 1 else w for k, w in enumerate(words)]
    kind = kind or ("" if not words or words[0] in BARE else "ULICA")
    text = "".join(c if c.isalnum() or c in " .-/()&" else " " for c in " ".join(words))
    text = " ".join(w for w in text.split() if w.strip("-."))
    return "%s, %s" % (text, kind) if text and kind else text or kind
