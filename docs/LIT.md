# LIT: the destination-entry database

`ED722a.LIT` (797 MB, in `kN172EUx13La.DB_LIT`) holds everything the head
unit searches by name: countries, towns, postcodes, streets with crossings
and house numbers, and all POIs with their names, positions and phone data.
It is self-describing: a schema in the file header defines every record,
and the navigation software reads records by running that schema.

Reader: `ntg1/lit.py` (container, token tables) and `ntg1/lit_records.py`
(schema interpreter, records). CLI:

```sh
python3 -m ntg1 lit ISO                      # header, schema size, block directory
python3 -m ntg1 lit ISO schema               # the schema, disassembled
python3 -m ntg1 lit ISO block N [COUNT]      # one block: header, tokens, records
python3 -m ntg1 lit ISO countries            # countries and their names
python3 -m ntg1 lit ISO country MONACO MONACO    # a town's streets, positions, house numbers
```

Status (December 1, 2026): the container, the schema interpreter and all
record layouts are decoded. All 44,401 blocks of V19 decode to their last
byte, every block's entry count matches its header, and all 113.9 million
references land on an existing entry (a sample of V16, which has the same
schema, decodes the same way). The meaning of the main fields is
established from Monaco and the Vatican (below); the rest are listed as
open. A writer re-encodes blocks byte for byte and can rename streets
(see "Writer"); generating blocks for new data is the next step.

The container (file header, section table, block directories) is described
in [GDB-LIT.md](GDB-LIT.md).

## Block

Every block is decoded by the schema, starting with its header structure:

| Bytes | Field | Meaning |
|---|---|---|
| u16 | 70 | number of entries in the block (see "Entries") |
| u8 | 41 | coordinate **shift** (0…5) |
| u8 | — | coordinate **bits**: 8, 12, 16 or 24 |
| s32, s32 | 37, 38 | origin `x0`, `y0` in XAC native units |
| u8 + tokens | 71, 91, 93 | token table (per-block string dictionary) |

A stored coordinate `(x, y)` is `x0 + (x << shift)`, `y0 + (y << shift)`
in XAC native units (`lon = x / 72000`, `lat = y * 0.000009`). With 12
bits, the third byte carries the high nibbles (`x += (b & 15) << 8`,
`y += (b & 0xF0) << 4`), as in the GDB. Checked: Place du Casino, Monaco
decodes to 7.4275, 43.7396; Viale Centro del Bosco to the Vatican Gardens.

**Token table:** `u8 count`, then per token a head byte `(step << 4) |
length`. The code is the previous code + `step`; `step` 0 means an absolute
code byte follows; `length` 0 means a length byte follows. Then the body.
Tokens take the byte values the block doesn't use as characters; a byte in
text that is a token code expands to that token, recursively (up to 9 deep
in V19, never cyclic). Text is Latin-1.

After the header come the records, each starting with a type byte, up to
the end marker `0x80`.

## Schema (`TTD`)

The `TTD` section of the file header is a table of u16 words: record 0 is
`(0, 10, 0, 0, 10, 3900, …)` = 10 words per instruction, 3,900 words in
all (390 instructions; identical in V16 and V19). The firmware's
interpreter is at `0c44b7e4` (set-up `0c44b728`) in the `ISLIT 1.95`
library of the V19 application; `ntg1/lit_records.py` is a port of it.

Instruction words: `w0` = flags | opcode, `w1` destination, `w2` field id,
`w3` field sub-id, `w4`, `w5` operands, `w6:w7` condition mask, `w8:w9`
condition value.

Flags in `w0`:

| Bit | Meaning |
|---|---|
| 0x8000 | disabled |
| 0x4000 | header instruction: skipped when the structure is entered by GOTO (the dispatcher already read that byte) |
| 0x2000 | peek: read without consuming |
| 0x1000 | accumulate: add to the previous value (of the destination, or of the field for the consumer) |
| 0x0800 | conditional: run only if `(flags & mask) == value` |
| 0x0400 | negate the condition |

Each structure has a 32-bit `flags` register and five counters. The
destination `w1` says where an integer goes besides (or instead of) being
reported as a field: 1 loop count, 2 string length, 3 coordinate bits, 4–7
`flags` (shifted left by 0, 8, 16, 24 bits, masked to the value's width), 8
repeat count, 9 byte-string length. An instruction with field id 0 reports
nothing.

| Opcode | Name | Reads |
|---|---|---|
| 0x10 | BEGIN | start of a structure; `w2` = type id (reported as field 82) |
| 0x11 | END | next repeat item, else return (`w4` = 0) or jump to instruction `w4 / 10` |
| 0x20 | svar | s8; `0x84`, `0x83`, `0x82` announce a 2-, 3-, 4-byte signed value |
| 0x21–0x24 | s8…s32 | fixed signed |
| 0x25 | uvar | u8; `0xFC`, `0xFD`, `0xFE` announce a 2-, 3-, 4-byte value |
| 0x26–0x29 | u8…u32 | fixed unsigned |
| 0x40 | coord | 2, 3, 4 or 6 bytes for 8/12/16/24 coordinate bits |
| 0x41 | ref | reference to an entry (below) |
| 0x42 | string | `string length` bytes |
| 0x43, 0x44 | bytes, text | `byte-string length` bytes |
| 0x60–0x62 | arg | the argument passed by CALL |
| 0x63, 0x64 | index | current repeat / loop index |
| 0x65 | next_id | the entry after this record's items: (own block, own entry + 1 + repeat count), or the first entry of the next block if that is past the end |
| 0x80 | const | `w4:w5` |
| 0x81 | bits | `(flags >> w4) & ((1 << w5) - 1)` |
| 0xA0, 0xA1 | LOOP, ENDLOOP | repeat the enclosed instructions `loop count` times |
| 0xA2 | REPEAT | the rest of the structure repeats `repeat count` times; each pass is one **item** |
| 0xC0 | GOTO | continue at instruction `w4 / 10` |
| 0xC1, 0xC2 | CALL | nested structure at `w4 / 10`; argument `w5`, or for 0xC2 the bit field `flags >> (w5 >> 8)` of width `w5 & 255` |
| 0xC3 | TRAP | error: no record type matched |

**Dispatcher** (instructions 18–43): reads the type byte into `flags` and
jumps: bit 7 clear → type 7; `0x80` end; `0x90`…`0x99` → types 1, 32, 24,
4, 33, 34, 35, 52, 2, 37; by the top five bits `0xA0` → 3, `0xA8` → 36,
`0xB0` → 6, `0xB8` → 16, `0xC8` → 18, `0xD0` → 48, `0xD8` → 50, `0xE0` →
49, `0xE8` → 5, `0xF0` → 51. The low bits of the type byte stay in `flags`
and steer the record's optional fields.

**References** (`ref`): a pair (block, entry), delta-coded against the
previous reference of the block (one running register, starting at 0, 0):

| First byte | Meaning |
|---|---|
| `0xFF` | none |
| `0x00`…`0x7F` | same block, entry + byte |
| `0x8n`, `0x9n` | block + n |
| `0xAn`, `0xBn` | block − n |
| `0xCn`, `0xDn` + u8 | block + signed 12-bit value |
| `0xEC`, `0xFC` | the block being read |
| `0xED`, `0xFD` + s8 | the block being read + s8 |
| `0xEE`, `0xFE` | skip three bytes, block unchanged |
| `0xEn`, `0xFn` + u16 (other n) | absolute block `n << 16 | u16` |

For all but the first two rows the entry follows: bit 4 of the first byte
set → u16 absolute entry, clear → s8 added to the previous entry.

**Entries.** Every record is one entry and every repeat item of a record
is one more: a record at entry *e* with *n* items covers *e*…*e* + *n*, and
item *i* is entry *e* + 1 + *i*. The header's entry count is the total
without the end marker. References point at records or at single items
(for example at one name of a name page).

## Record types

Sub-ids are written `field.sub`. Fields without a name are open.

| Type | Byte | What | Fields |
|---|---|---|---|
| 1 | `90` | **Root** (block 0, entry 0) | 518, 46 build stamps; 39, 40 constants 6,480,000 and 10,000,000; 74 → POI category directory; 54.16 → POI name index by category; 84 → raw tables; items = languages: 73 index, 55 three-byte code, 517 language id, 60.2 → country-name list in that language |
| 2 | `98` | **Country** | 513 country number; 55 ISO codes (`MC`, `MCO`); 54.4 → town names; 54.3 → postcodes; 54.16 → POI index; 34 position; 62/61 box; items: 73 POI category → 60 |
| 3 | `A0`–`A7` | **Town / place** | 102 → its name; 54.7 → street names; 54.3 → postcodes; 54.6; 54.16 → POI index; 34 position; 62/61 box; 533 a u32 id; 520–522 refs; items: 73 POI category → 60 list for that category |
| 4 | `93` | **Postcode area** | 102 → its name; 54.4 → towns; 54.7 → streets; 54.16; 54.6; 62/61 box |
| 7 | `00`–`7F` | **Street** | 34 position; 85 (0…3); 62/61 box when 85 = 3; 52.10 house numbers (type 4098); items: 86 → name entry of a **crossing street**, optional 124 position, 125 |
| 16, 5, 18 | `B8`, `E8`, `C8` | Street within a postcode area and similar | 54.x refs, 52.10 house numbers |
| 6 | `B0` | Group of street records | 69 count; 87 refs, or the 69 records that follow (they may start the next block) |
| 48 | `D0`–`D7` | **Name page** | 56 flag; 102 → owner; 36 annotation mode; items: 53 prefix length, 59 name, 60 → target; optional 35 (type 4097) and 525 (type 4099) |
| 50 | `D8`–`DF` | **Letter index** of a long name list | 102 → owner; 101 number of names; 45 → first name; items: 83 letter → 60 first name with that letter |
| 51 | `F0`–`F7` | **Key index** | items: 73 key (accumulated) → 60 |
| 49 | `E0`–`E7` | Target set | 86 refs; items: 60 |
| 32 | `91` | **POI category directory** (first block after the last country) | items: 73 category id, 60 → spatial tree, 62/61 box, 137 symbol name (`POI_AIRPORT`) |
| 33, 34, 35, 52 | `94`…`97` | POI spatial tree: header (65 count), node (two boxes 97/96 and 100/99 with refs 95, 98), leaf header (66 count), leaf with entries (34, 79, 60) | |
| 36 | `A8`–`AF` | **POI** | 102 → its name; 34 position; 79 category; 77 text (name and address line); 533 id; 534; 75 bytes; 44 further positions; 128–131 |
| 24, 37 | `92`, `99` | Raw tables | 33 id, 32 string; 132 bytes |
| 128 | `80` | End of block | |
| 4097, 4098, 4099 | — | Sub-structures: name annotation; house numbers; name-item extras (523, 524, position) | |

**Name lists.** A name page (type 48) stores names front-coded on the raw
token bytes: field 53 is the number of bytes kept from the previous name,
field 59 the rest. Field 60 points at what the name stands for (a country,
town, street, POI…); several names may share a target (`MONTE CARLO`,
`MONTE-CARLO`, `MONTECARLO`). A short list is one page. A long list has a
letter index (type 50) and fills consecutive pages of up to 50 names.

**How a search walks the data** (checked on Monaco and the Vatican):
root → language → country names → country (type 2) → `54.4` town names →
town (type 3) → `54.7` street names → street (type 7) → crossing streets
and house numbers. The town's items lead by POI category to that town's
POI names; `54.16` leads to a key index (type 51) over categories.

**House numbers** (type 4098, firmware reader `0c44a3a4`): a list of
ranges in ascending order. Packed form, field 515: the low two bits are
the kind, the rest a number *n*. Kind 0 is the single number *n*.
Otherwise the next item holds a count *d* and the range is *n*…*n* + *d*:
kind 1 doubles both ends (even numbers), kind 2 doubles and adds one (odd
numbers), kind 3 is a plain range. Rue Grimaldi, Monaco decodes to
`1 2 3 5 5–7 8 9–15 10 12–18 … 49`. The explicit form (flag `0x40`) has
fields 49 first, 48 last, 50 kind, 138 text, 34 position, 113.

## Counts (V19)

38 countries, 409,120 towns and places, 260,671 postcode areas,
10,116,404 street records (7,120,590 with house numbers), 213,834 type-16
records, 4,195,914 POIs in 52 categories, 4,681,051 name pages with
34,092,344 names, 296,205 letter indexes, 4,633,315 key indexes,
2,261,089 target sets, 832,999 groups. Types 5, 18 and 37 are defined in
the schema but not used.

Blocks by coordinate format: 8 bits 266 blocks, 12 bits 14,810, 16 bits
15,048, 24 bits 14,277; shift 0 12,372 blocks, shift 1 11,732, shift 2
4,337, shift 3 3,714, shift 4 3,894, shift 5 8,352.

## What this means for a generated map

- The LIT carries its own copy of street and place names with positions.
  A street has no XAC link id here: the unit gets a name, a position and a
  house number from the LIT and must find the road in the XAC tiles by
  itself. The positions are points on the road network, rounded to the
  block's grid: of Monaco's 263 street records, 261 lie within 40 m of a
  node of `ED722_MO00_1.xac` (median 12 m; the grid step there is 32
  units, about 35 m). Field 533 (towns, POIs) may be an id shared with
  XAC; not checked.
- A rename in XAC alone (the M1c `rename` disc) can't appear in destination
  entry: `CENTRO DEL BOSCO, VIALE` is stored here, unchanged.
- POIs for search live here (names, categories, positions, phone text),
  apart from the XAC `LOCAL POIS` and the GDB labels.
- A writer has to produce: per-block token tables, name pages with front
  coding and letter indexes, delta-coded references, and the entry
  numbering. All of it follows from the schema, which can be copied from
  the original disc.

## Writer

`ntg1/lit_writer.py` runs the decoder's interpreter with a byte *writer*
in place of the reader, so the schema drives encoding exactly as it drives
decoding. A record supplies two things: its fields, and its **controls**,
the values read without a field id (type byte, flag bytes, counts,
lengths), which the decoder keeps in `Record.controls`. Fields the schema
computes instead of reading (constants, flag bits, `next_id`) are checked
against the record, so a record whose controls contradict its fields is
refused.

Choices the schema leaves open, measured on V19 and reproduced:
- Variable-length numbers use the shortest form.
- References: same block with entry + 0…127 → one byte; same block
  otherwise → "block − 0"; another block → previous ± 15, previous ±
  2,047, the block being written, that block ± 127, absolute, in this
  order. The entry follows as a signed byte when the difference is within
  ±126 (not ±127), else as an absolute u16. The first reference of a
  block, and any reference after a null one, uses only the absolute forms.
- Token table heads use the 4-bit step and length when they fit.
- Name pages share as many leading raw bytes with the previous name as
  possible, up to 7 (true for all 86,844 names checked).

Checked: every V19 block and every V16 block re-encodes byte-identically
(44,401 and 39,940 blocks); `build_lit` rebuilds the whole 797 MB V19 file with the
same SHA-256 from its blocks.

Editing: `set_page_names` rewrites a name page (recomputing prefixes and
controls; pages with annotations are not supported yet), `rename` renames
a name everywhere in a block, `encode_text` encodes text with the block's
tokens, `replace_blocks` rebuilds the file with some blocks replaced
(blocks keep their numbers, so references stay valid). The `rename-lit`
test disc uses this to rename `CENTRO DEL BOSCO, VIALE` in both Vatican
street lists (the town's and the postcode area's).

Not done: generating blocks for new data. That needs per-type builders
that compute controls from content (as `set_page_names` does for name
pages), a token-table builder (pick frequent substrings, assign unused
byte values), and a block packer (records into blocks under 64 KB, with
entry numbering and references across blocks).

## Building records and country blocks

`ntg1/lit_build.py`: `controls_for(record)` computes a record's control
bytes (type byte, flag bytes, counts, lengths) from its fields, following
the schema: one flag bit per optional field present, counts from items,
lengths from byte strings. Type-byte bits that no field reflects are taken
from the record's existing type byte (or a default for new records).
Checked: 280,794 records of every 97th block match the decoder's controls
exactly; not covered are the POI spatial-tree types (34, 35, 52) and the
root (1).

`ntg1/lit_country.py` rebuilds a country block with new street lists:
- `extract_streets` reads every town's streets as content: names (raw),
  position, house numbers (structure 4098), crossing streets.
- `rebuild_streets` regenerates each town's street list (letter index when
  needed, name pages of up to 50 names broken at first letters, front
  coding) and its street records; every other record (country, towns,
  postcode areas, places, POI name pages and POI target sets) is kept, and
  all references inside the block are renumbered. The town's "last name"
  references (fields 43.7 / 42.7) point at the last name of the new list.
  A letter-index entry points at a page when its letter starts the page,
  else at the name (as the original does).
- `patch_references` renumbers references from other blocks;
  `incoming_index` (all blocks, parallel, about 5 minutes, cached in
  `~/.cache/ntg1/`) says which blocks point into which. For Monaco:
  blocks 0 and 1 (country lists, to the country record), the POI blocks
  23444–23450, 30502, 30850, 31310, 32781 (POI records point back to their
  names) and 36372 (the global POI index, to town names).
- `streets_from_model` merges a road model's streets into the towns: same
  display name (or a close spelling within 500 m) → update position,
  crossings, union of house numbers; otherwise add to the town of the
  nearest street (within 150 m of the country's streets; bare street types
  and car-park entrances skipped); disc streets the model lacks stay.
  Display names are matched to the disc's inverted form
  (`invert_name("Boulevard du Larvotto")` = `LARVOTTO, BOULEVARD DU`).

Checked on Monaco: rebuilt from its own content, every street comes back
with the same names, position, house numbers and crossings; all 1,355
other internal references and all 754 references from outside land on the
same records and names. The Vatican rebuilds to the same size. With OSM
2026: 134 streets matched, 63 added, 129 kept; 754 outside references
still correct. Test disc `monaco-osm`. Limits: single-block countries
(larger countries use street lists that start with a target set and
streets split over several records, not handled yet); POIs are not
regenerated.

### Adding one street (`ntg1/lit_street.py`)

`add_street(lit, block, town_entry, name, native_point, crossings)` adds a
single street to one town without regenerating the block, so it also works
in multi-block countries whose lists `rebuild_streets` does not handle. A
small town's street list is one name page (at most 50 names, no letter
index), followed by its street records in name order; each record's items
are its crossing streets (field 86 → a name on the same page). The function:
- inserts the name at its sorted place and recomputes the front coding;
- inserts a street record after the record of the name before it, copied
  from a street of the same town (house-number fields 52, 61, 62 dropped,
  position 34 set, 85 = 0);
- lists each crossing both ways (the new street on the crossing's record
  too);
- renumbers the block and patches the blocks that point into it
  (`incoming_index`). A Czech town: 12 other blocks, 1,142 references, all
  checked to land on the same records.
The postcode list of such a town points at the same page, so the street is
found by postcode too. Refused: towns whose list is not a single page in
the same block, full pages, and blocks that would pass 64 KB. Test:
`tests/test_osm_area.py` (a street added to a Vatican town).

## Open

- Meaning of the unnamed fields (table above), by comparing with XAC and
  OSM: 533, 54.6, 54.21, 43.x/42.x, 520–522, 85, 56, 36, 134, 535, 64, 84.
- Records 5, 16, 18 and the postcode side; the raw tables (type 24).
- How the unit turns a LIT street into an XAC position
  (`CISGdbLitLocDescTransform`), and whether house numbers are matched
  against XAC `HAUSNUMMERN`.
- The voice-entry (SDS) lists.
- Generating blocks for new data: streets of single-block countries done
  (see "Building records and country blocks"); multi-block countries,
  POIs and postcode areas open.
