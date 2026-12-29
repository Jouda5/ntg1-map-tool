"""OSM names in the Latin letters the disc spells with.

The disc's street names are upper-case ASCII (accents dropped: "NAMESTI MIRU"). The
folding everywhere was Unicode NFKD with the non-ASCII rest dropped, which loses a
name in another script entirely and the Latin letters that do not decompose. In
region 6 that left most of Serbia's and all of North Macedonia's streets without a
name: OSM writes them in Cyrillic (Dec 12, Balkans build). ``to_latin`` first
transliterates Cyrillic (Serbian and Macedonian as their Latin alphabets write it,
the other letters as Bulgarian and Russian are usually romanized) and spells out the
Latin letters that have no decomposition (Đ, ß, Ł, Ø, Æ…); ``fold`` then drops the
accents.

V19 spells the Balkan countries in upper-case ASCII with digraphs (Dec 12, every
ZE-NAMEN of CS, BA, HR, MK, AB): Serbia, Bosnia, Croatia Đ as DJ, Dž as DZ, Č Ć C,
Š S, Ž Z (DJURE DJAKOVICA, DZORDZA VASINGTONA); North Macedonia as its Latin
alphabet romanizes, Ж ZH, Ч CH, Ш SH, Џ DZH, Ќ KJ, Ѓ GJ (ALEKSANDAR TURUNDZHEV,
PCHINJSKI, VLAHOVIKJ). Which one a Cyrillic name takes is the country's
(``style_for``: the tile's or the destination-entry country's code). Germany keeps
Ä Ö Ü and writes ß as SS, Denmark keeps Æ Ø Å, Poland drops every accent and Ł is L.

Greek (Dec 22) is spelled as V19's 41,000 Greek street names are, the ELOT 743
standard: ΑΥ ΕΥ as AV EV, before a voiceless letter or at the end AF EF
(ANAPAFSEOS), ΟΥ OU, Υ Y, Η I, Χ CH, ΓΓ NG, ΜΠ B at the start of a word and MP inside
(BOUMPOULINAS), ΝΤ NT. Of the words in OSM's Greek street names 86 % are then a word
of the disc's. V19 also writes them in an order of its own, which ``greek_name`` follows:
a person's surname first (VENIZELOU ELEFTHERIOU) and no ODOS (street) before a name.
"""
from __future__ import annotations

import contextlib
import re
import unicodedata

_CYRILLIC = {
    # Serbian (Gaj's alphabet) and Macedonian
    "А": "A", "Б": "B", "В": "V", "Г": "G", "Д": "D", "Ђ": "Đ", "Е": "E", "Ж": "Ž", "З": "Z",
    "И": "I", "Ј": "J", "К": "K", "Л": "L", "Љ": "Lj", "М": "M", "Н": "N", "Њ": "Nj", "О": "O",
    "П": "P", "Р": "R", "С": "S", "Т": "T", "Ћ": "Ć", "У": "U", "Ф": "F", "Х": "H", "Ц": "C",
    "Ч": "Č", "Џ": "Dž", "Ш": "Š", "Ѓ": "Gj", "Ѕ": "Dz", "Ќ": "Kj",
    # Bulgarian, Russian, Ukrainian, Belarusian
    "Й": "J", "Щ": "Sht", "Ъ": "A", "Ь": "", "Ю": "Ju", "Я": "Ja", "Ы": "Y", "Э": "E", "Ё": "E",
    "Є": "Je", "І": "I", "Ї": "Ji", "Ґ": "G", "Ў": "U",
}
_CYRILLIC.update({k.lower(): v.lower() for k, v in list(_CYRILLIC.items())})

# Latin letters that NFKD does not take apart
_LETTERS = {
    "Đ": "Dj", "đ": "dj", "Ð": "D", "ð": "d", "ß": "ss", "ẞ": "SS", "Ł": "L", "ł": "l",
    "Ø": "O", "ø": "o", "Æ": "AE", "æ": "ae", "Œ": "OE", "œ": "oe", "Þ": "TH", "þ": "th",
    "ı": "i", "Ħ": "H", "ħ": "h", "Ŧ": "T", "ŧ": "t", "Ŋ": "NG", "ŋ": "ng", "ĸ": "k",
}

_TABLE = {ord(k): v for k, v in {**_CYRILLIC, **_LETTERS}.items()}
# a transliterated letter that is itself one of the special Latin letters (Ђ -> Đ)
_TABLE.update({ord(k): v.translate({ord(a): b for a, b in _LETTERS.items()})
               for k, v in _CYRILLIC.items()})


# North Macedonia: the letters where its romanization differs from the Serbian one
_MACEDONIAN = {"Ж": "Zh", "Ч": "Ch", "Ш": "Sh", "Џ": "Dzh", "Ќ": "Kj", "Ѓ": "Gj", "Ѕ": "Dz", "Ц": "C"}
_MACEDONIAN.update({k.lower(): v.lower() for k, v in list(_MACEDONIAN.items())})
_TABLES = {"sr": _TABLE, "mk": {**_TABLE, **{ord(k): v for k, v in _MACEDONIAN.items()}}, "lt": _TABLE, "pl": _TABLE}
# country code -> style; every other country: "sr". "lt" and "pl" romanize like it and have
# rules of their own for street names (``lithuanian``, ``polish``)
STYLE_OF = {"MK": "mk", "LT": "lt", "PL": "pl"}
_STYLE = ["sr"]


def current_style() -> str:
    """The style of the country whose names are being read (``style_for``)."""
    return _STYLE[-1]


@contextlib.contextmanager
def style_for(country: str):
    """Cyrillic names inside the block are romanized as ``country`` (a two-letter disc
    code such as "MK", or a tile code such as "MK03") does it."""
    _STYLE.append(STYLE_OF.get((country or "")[:2].upper(), "sr"))
    try:
        yield
    finally:
        _STYLE.pop()


# -- Greek -----------------------------------------------------------------------------------

_GREEK = dict(zip("ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ", (
    "A", "V", "G", "D", "E", "Z", "I", "Th", "I", "K", "L", "M", "N", "X", "O", "P", "R", "S", "T", "Y", "F", "Ch",
    "Ps", "O")))
_VOICELESS = set("ΘΚΞΠΣΤΦΧΨ")
_PAIRS = {"ΟΥ": "Ou", "ΓΓ": "Ng", "ΓΞ": "Nx", "ΓΧ": "Nch"}
_DIAERESIS = "\u0308"
_GREEK_LETTER = re.compile("[\u0370-\u0373\u0376-\u037d\u0386\u0388-\u03ff\u1f00-\u1fff]")
_GREEK_MARKS = {ord(c): None for c in "\u0374\u0375\u0384\u0385\u1fbd\u1fbf\u1ffe"}     # numeral signs, lone accents

# words the disc puts after a comma (``street_names.disc_text``) and, on the map, first
GREEK_TYPES = ("ETHNIKI ODOS", "LEOFOROS", "PLATEIA", "PARODOS", "SIRANGA", "GEFYRA", "STOA", "PARKO")
# first names (genitive) and their short forms that V19 has after the surname, each at
# least three times as often as before it among the names OSM has the other way round
_FIRST_NAMES = frozenset("""
    ACHILLEA ADAMANTIOU AIKATERINIS AIMILIOU ALEKOU ALEXANDROU ALEXI AMVROSIOU ANAGNOSTI ANASTASIOU ANDREA ANGELI
    ANGELOU ANTONI ANTONIOU ARGYRI ARI ARISTOTELI ASTERIOU ATHANASIOU BAMPI CHARALAMPOU CHARILAOU CHARISIOU
    CHRISTOFOROU CHRISTOU DIMITRI DIMITRIOU DIMOU DIONYSIOU DOMNAS DOROTHEOU EFSTATHIOU EFTHYMIOU EIRINIS
    ELEFTHERIOU ELENIS EMMANOUIL EVANGELOU EVGENIOU FILIPPOU FOTI GEORGIAS GEORGIOU GERASIMOU GIANNI GIORGOU GRIGORI
    IAKOVOU ILIA IOANNI IOANNOU KONSTANTINOU KOSTA KOSTI LAMPROU LAZAROU LEONIDA LOUKA MANOLI MANOU MARIAS
    MARINOU MARKOU MENELAOU MICHAIL MICHALI MILTIADI MINA NAPOLEONTOS NIKIFOROU NIKOLAOU NIKOU ODYSSEA ORESTI
    PANAGIOTI PANTELI PAVLOU PERIKLEOUS PERIKLI PETROU RIGA SAVVA SOFIAS SOFOKLI SOKRATI SOTIRI SOTIRIOU SPYROU
    STAMATI STAMATIOU STAVROU STEFANOU STELIOU STERGIOU STRATI STRATOU STYLIANOU TAKI TASOU THANASI THANOU
    THEMISTOKLI THEODOROU THEOFILOU THOMA VASILI VIKTOROS ZISI
    ALEX. ANT. ATH. CHR. DIM. EMM. KON. NIK. PAN.""".split())
_INITIAL = re.compile(r"(?!AG\.)[A-Z]{1,2}\.")          # AG. is a saint


def has_greek(text: str) -> bool:
    """Whether a letter of ``text`` is Greek (the micro sign of "µ" is not)."""
    return _GREEK_LETTER.search(text) is not None


def _greek_letters(text: str) -> str:
    """Greek letters in Latin ones. The accent does not matter, also where OSM has it on
    the first letter of a pair (Πάυλου); a diaeresis does (ϋ is no pair)."""
    letters = []                                        # [letter in upper case, was it, its marks]
    for ch in unicodedata.normalize("NFD", text.translate(_GREEK_MARKS)):
        if unicodedata.combining(ch) and letters and letters[-1][0] in _GREEK:
            letters[-1][2] += ch
        else:
            up = ch.upper() if ch.upper() in _GREEK else ch
            letters.append([up, ch == up, ""])
    out, i, n = [], 0, len(letters)

    def greek(j):
        return letters[j][0] if 0 <= j < n and letters[j][0] in _GREEK else ""
    while i < n:
        a, upper, _ = letters[i]
        b = greek(i + 1) if greek(i) else ""
        size = 2
        if b == "Υ" and _DIAERESIS in letters[i + 1][2]:
            b = ""
        if a in "ΑΕΗ" and b == "Υ":
            after = greek(i + 2)
            t = _GREEK[a] + ("f" if not after or after in _VOICELESS else "v")
        elif a + b in _PAIRS and b:
            t = _PAIRS[a + b]
        elif a + b == "ΜΠ" and not greek(i - 1):
            t = "B"
        else:
            t, size = _GREEK.get(a, a), 1
        if a in _GREEK:
            follows = i + size if i + size < n else i + size - 1        # the next letter, or the pair's last
            if not upper:
                t = t.lower()
            elif len(t) > 1 and letters[follows][1] and greek(follows) and follows > i:
                t = t.upper()
        out.append(t)
        i += size
    return unicodedata.normalize("NFC", "".join(out))


def greek_name(text: str) -> str:
    """A Greek name in Latin letters and in V19's order (module notes); any other text as
    it is. On whole names only: pairs of letters and the order need them."""
    if not has_greek(text):
        return text
    words = _greek_letters(text).split()
    if len(words) > 1 and words[0].upper() == "ODOS" and len(words[1]) > 2 and not words[1][0].isdigit():
        words = words[1:]
    kind = words[:1] if len(words) == 3 and words[0].upper() in GREEK_TYPES else []
    rest = words[len(kind):]
    if len(rest) == 2 and len(rest[1]) > 2 and rest[1].isalpha() and (
            rest[0].upper() in _FIRST_NAMES or _INITIAL.fullmatch(rest[0].upper())):
        rest.reverse()
    return " ".join(kind + rest)


def to_latin(text: str, style: str = None) -> str:
    """``text`` with Cyrillic and Greek transliterated and the undecomposable Latin letters
    spelled out; accents stay (``fold`` drops them). A digraph from an upper-case letter is upper
    case where the next letter is too (ЉУБЕ -> LJUBE, Љубе -> Ljube)."""
    text = greek_name(text)
    table = _TABLES[style or _STYLE[-1]]
    out = []
    for i, ch in enumerate(text):
        t = table.get(ord(ch), ch)
        if len(t) > 1 and t[0].isupper() and i + 1 < len(text) and text[i + 1].isupper():
            t = t.upper()
        out.append(t)
    return "".join(out)


def fold(text: str, style: str = None) -> str:
    """``text`` in ASCII: ``to_latin``, then the accents dropped (whatever is left that
    is not ASCII, a letter of another script, is dropped too)."""
    return unicodedata.normalize("NFKD", to_latin(text, style)).encode("ascii", "ignore").decode()
