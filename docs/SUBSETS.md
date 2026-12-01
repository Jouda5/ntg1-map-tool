# Country subsets: firmware behaviour with data missing (ROADMAP M6b)

December 1, 2026. Desk check on the V19 application image
(`B00306710.XBD`, base `0x0c002000`), with `tools/sh/shdis.py` and
REA/Rizin. Question: can a disc leave out map data (tiles of unselected
countries), or must every global structure be rebuilt for the subset?
Nothing here has run on a head unit; the test discs below are for that.

## Findings

**1. A missing XAC member is a handled error, not a crash.**
- File driver: opening a member name that isn't in the archive returns −1,
  frees the member object and sets errno 2 (ENOENT); see
  [archive/REA-FLDB-MEMBER-IO.md](archive/REA-FLDB-MEMBER-IO.md). Member
  lookup is a runtime hash index plus a linear first-match scan over the
  directory, so removing a member leaves a valid archive (the builder
  rewrites the directory and layout).
- XAC loader (`0c20f2fa`, builds `%s_%.4s_%d.xac` / `%s_%.4s_%d%s.xac`):
  a failed open (`0c252594` returns 0) logs error 0x1889/0x188A through the
  trace function `0c1ea3e4` and returns −2.
- "load XAC-File" (`0c20f576`) chains the part loads; on any failure it logs
  0x188F, cleans up (`0c251548`) and returns −1.
- Its eight callers (`0c20f082`, `0c210106/110`, `0c2110a8`, `0c24d0ca/0ec`,
  `0c25c680`, `0c264aee`) test the result and propagate an error or skip to
  the next tile. The "fatal error: xac_file is NULL" message in
  `dbm_distribute.c` (`0c2543e0`) is a logged parameter check that returns
  −1.

**2. Assertions don't stop the unit.** `assert_fail` (`0c02dd7c` →
`0c02d580`) formats `assertion <<%s>> failed!` into the trace log and
returns. The GDB, LIT and XAC readers use many assertions; in this release
build they are diagnostics, and execution continues on the code path after
the check (which may still misbehave on bad data).

**3. GDB (map display) needs its full cluster grid, but empty tiles are
native.** Every cluster in every layer is completely covered by tiles (1,149
clusters sampled, no holes): the per-cluster search table maps each cell to
a tile index and asserts that the index is valid. The original disc already
uses empty 8-byte tiles (`0006 0008 0000 0000`: string table at 6 with no
strings, attribute table at 8, no elements) for empty areas. A subset disc
can therefore keep the layer and cluster structure and replace the tiles of
unselected areas with empty tiles. That also shrinks the 1.41 GB GDB
substantially. Writer support for this is straightforward now that the
format is known ([GDB-LIT.md](GDB-LIT.md)).

**4. LIT (destination entry) can be read, not yet cut.** The records are
decoded now ([LIT.md](LIT.md)). Each country's record sits at the start of
its own run of blocks (Albania 23, Andorra 24, Austria 26, … Monaco 12916,
Vatican 20265) and the POI part starts at block 20266. Cutting a country
out means dropping its name entries from the country lists in block 0 and
its blocks, and renumbering the block references in what remains (they are
block numbers, absolute or relative). That needs the LIT writer. Until
then a subset disc keeps the original LIT: destination entry still offers
places in removed countries, and choosing one would fail at the XAC load
(finding 1). Whether the unit shows a clean message there is a hardware
question.

**5. XAH global structures still reference removed tiles.** `XAC-STRUKTUR`,
`NACHBARN`, FE/L3 groups and the `.b`/`.v` hierarchy name tiles that would be
gone. Finding 1 suggests every such access ends in a logged load error
rather than a crash, but routing across a removed area, and the boot-time
database checks, can only be judged on the unit.

## Consequences for the plan

- A cheap first subset: remove XAC tiles of unselected countries, blank their
  GDB tiles, keep XAH/LIT unchanged. Acceptable only if test discs below
  show the unit tolerates it.
- If the unit misbehaves, the global structures (XAH directory and groups,
  `.ort`/`.plz`, `.b`/`.v`, LIT) must be rebuilt for the subset (ROADMAP
  M6b, second item).

## Hardware test discs (prepared)

```sh
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso missing-tile    outputs/test-missing-tile.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso missing-country outputs/test-missing-country.iso
```

- `missing-tile`: `ED722_VA01_1.xac` (detailed Vatican tile) removed;
  its sparse `_2` tile, the GDB and LIT stay.
- `missing-country`: all four `ED722_VA*` tiles removed.

Checklist entries are in [HARDWARE-TESTS.md](HARDWARE-TESTS.md).
