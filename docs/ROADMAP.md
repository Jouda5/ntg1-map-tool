# Roadmap

The goal is a working, updated map DVD for Mercedes-Benz NTG1 COMAND, built
from current open data (OpenStreetMap). The [assessment](STATUS.md) explains
why the plan changed. In short: validate on the real unit early, accept output
that is "consistent and firmware-accepted" instead of "byte-identical to the
vendor compiler", and replace data tile by tile on top of the original disc.

Each milestone ends with something we can check: a test, a disc, or a result
in the car.

## Current goal (from Dec 1, 2026)

Work through the roadmap **without hardware**. Skip, and leave open, every
step that needs manual verification on a real NTG1 head unit (M1b, M1c and the
hardware-test items of M2/M4/M5). Prepare their test discs and checklists so
they are ready when the user runs them. The user is sourcing a reliable DVD
drive and preparing the real-unit tests in parallel.

Order of desk work:
1. **M1a** brick-risk analysis (firmware update path, persistent writes) and
   the M1b desk check of the trailing sector.
2. **M2** general disc builder (FLDB/ISO writer, round-trip, grow-a-member),
   plus the prepared M1c test discs. *Done Dec 1.*
3. **M6b** desk check: firmware behaviour with tiles missing. *Done Dec 1 ([SUBSETS.md](SUBSETS.md)); test discs ready.*
4. **M3** GDB/LIT reconnaissance. *Roles identified Dec 1; GDB decoded for reading and LIT container/directories decoded Dec 1. LIT block contents open.*
5. **M4/M5** edits and OSM tile replacement, up to "disc ready for hardware test".

---

## M0 — Groundwork

- [x] Commit all uncommitted work (`94bd719`).
- [x] Assessment, roadmap and format overview; obsolete process and status
      docs removed; technical notes moved to `docs/archive/`.
- [x] **Remove the Swift app** (`explorer/`, Swift probes, `outputs/*.app`).
      Python is the only implementation.
- [x] **One Python package `ntg1/`** (was `webapp/ntg`), stdlib only, plus a
      CLI (`python3 -m ntg1 info|ls|sections|extract|decode|verify|crc|firmware`).
      New modules: `fldb_crc` (member CRC) and `firmware` (software package
      split and decompression, hash-checked against the earlier decodes).
- [x] **Viewer** moved to `viewer/` and imports `ntg1`.
- [x] **Triage of `work/`.** Kept: the repacker/rename-ISO family
      → `legacy/repacker/`, the SH interpreter → `tools/sh/`, and the tests
      that exercise `ntg1` directly → `tests/`. Everything else (about 2,700
      versioned run/verify/freeze/audit scripts, evidence JSON, studies) was
      removed; it is in history at `94bd719`.
- [x] **Tests on cached fixtures.** `tests/support.py` extracts members from
      the ISO once into `tests/fixtures/` (git-ignored, because NAVTEQ data must
      not be committed). The suite runs in about 2 s.
- [x] **Cached ISO verification** (`~/.cache/ntg1/verified.json`, keyed by
      path, size and mtime).
- [ ] Split `ntg1` into sub-packages (`iso`, `fldb`, `xac/…`, `writers/…`)
      as modules get touched. There's no value in a big-bang move.
- [ ] Clean `outputs/` (git-ignored, several GB). Keep
      `restricted-rename-2026-10-27/` and `software-unpack-v117/`. The rest
      are old study reports; deletion needs the user's OK.
- [ ] Delete `.trash/` (the old `work/` and `webapp/` trees, already in git
      history). Deleting thousands of files over the share from the Linux VM
      is very slow; doing it in Finder is faster.

## M1 — Hardware truth (most important, do as early as possible)

An NTG1 unit is available, but **no burned copy of the unmodified disc has
loaded yet**, and it isn't clear whether the unit's DVD drive or the burning
setup is at fault. **Avoiding bricking the unit is a hard constraint.**

### M1a — Brick-risk analysis (desk work, before any modified disc)

The map data is read from the DVD; we have no evidence that it is copied to
flash. The realistic flash-write path is the **software update** carried on
the same disc: `E10-40_3067_EU.DB` (nav software) and `GPS*.DB`.
- [x] Use REA to locate the firmware's update and installation path
      ([BRICK-RISK.md](BRICK-RISK.md)): boot path, baskets, update hooks and
      media type mapped; second pass (Dec 1): the flash update needs a
      head-unit `acr_nav_updatestart` command and a different software
      basket; disc identity comes from the software archive's dbinfo; asserts
      only log; the disc-table CRC is RAM-cache bookkeeping and a separate
      watcher treats a changed tile set as a new database; destinations
      live in the head unit and are re-resolved; the book type only feeds
      read-error DTCs.
- [x] Rule: **generated discs always carry the software/GPS archives
      byte-identical to an original disc whose software version matches the
      unit**. They can't be omitted: the loader runs the navigation
      application from the disc. Our tool never modifies, creates or
      "upgrades" software packages.
- [ ] Read the unit's current software version (service menu) and compare it
      with `3067` on V19. Find out whether inserting V19 would trigger a
      software update at all. The V16 disc carries identical software, so
      whichever disc first loaded in that unit also tells us something.
- [x] Confirm from the firmware that malformed map data can only produce a
      runtime error or reboot (no persistent writes), or find where it can.
      Desk answer (Dec 1): asserts only log; the navigation box persists
      settings (`sysconfig` in IS-FFS), EEPROM data and DTCs, no map
      geometry; destinations live in the head unit. Hardware confirmation
      comes with the M1c tests.

### M1b — A burned unmodified disc that loads (diagnose the chain)

Each step isolates one link:
1. **Unit drive:** does an original pressed NTG1 DVD (if available) or a
   commercial DVD-ROM read in the unit? An NTG1 drive that won't read audio
   or MP3 discs either points to a worn laser.
2. **Burn is exact:** after burning, read the disc back on a PC and compare
   SHA-256 with the ISO (`ntg1 verify-disc` can do this later). Burn as an
   *image*, not as files. Check that the extra trailing 2,048-byte sector
   survives. (Desk check done: the sector is all zeros and V16 has none, so
   it doesn't matter.)
3. **Media:** community experience with Harman/Becker-era nav units favours
   good-quality **DVD-R** (Verbatim, Taiyo Yuden). If DVD+R is used, set the
   book type to DVD-ROM. Burn at a speed the media supports (often 4×), not
   necessarily the minimum.
4. **Variants:** V16 vs V19 (different map but identical software) on the same
   media and burner.

The checklist and log are in [HARDWARE-TESTS.md](HARDWARE-TESTS.md).

### M1c — Modified-disc tests (only after M1a and M1b pass)

| Test disc | Question it answers |
|---|---|
| 1. Vatican rename ISO (already built) | Does an edit with a correct CRC and MD5 load? Where does the new name show: **destination entry**, **map labels**, guidance? Firmware analysis predicts entry comes from LIT and the map from GDB, so the XAC-only rename may show up only in guidance. |
| 2. Same as 1 but with a deliberately wrong member CRC | Is the CRC checked? What happens: error, skipped tile, crash? |
| 3. Same as 1 but with a wrong manifest MD5 | Is the manifest checked on insert, or only by the update tool? |
| 4. A tile with a visible geometry change (move a node in Monaco) | Is the display drawn from XAC vectors or from GDB? |

You don't need to drive to Monaco or the Vatican: destination entry, map
scrolling and route calculation all work from anywhere.

The results decide what integrity data a writer has to produce and whether
GDB work is on the critical path.

## M2 — General disc builder

- [x] FLDB archive writer (`ntg1/fldb.py`): re-layout with sector
      alignment, directory, CRCs, header. Unchanged archives rebuild
      byte-identical; recomputed CRCs match all 256 stored ones in
      `kN172EUx13_2`.
- [x] ISO writer (`ntg1/iso.py`), template-based: keeps mkisofs metadata and
      patches extents and sizes in both trees plus the volume size.
      `ntg1/build.py` regenerates the vendor `.md5` manifest and refuses to
      modify the software and GPS archives.
- [x] Round-trip (`python3 -m ntg1 roundtrip`): every map archive is rebuilt
      from its members and the manifest is regenerated. The result is
      **identical to the source for both V19 and V16** (about 80 s each).
- [x] Grow-a-member test: `ED722_MO00_1.xac` grown by 5,000 bytes. 1,808
      members moved, all 2,840 CRCs in the archive are valid, all 9 manifest
      MD5s verify, and the tile still decodes. The builder also reproduces the
      legacy rename image byte for byte.
- [x] Test discs for M1c on demand (`python3 -m ntg1 testdisc`, see
      [HARDWARE-TESTS.md](HARDWARE-TESTS.md)).
- [ ] Hardware test (user): a disc where members moved inside their archive.
      Any `build` output with a grown member serves.
- [ ] Later: a from-scratch ISO writer, needed only if the file set changes
      (for example dropping archives for country subsets). Files must stay
      under 4 GiB.

## M3 — Display database reconnaissance (GDB / LIT)

[GDB-LIT.md](GDB-LIT.md): **GDB is the map-display database** (7 zoom
layers of clusters and tiles with polygons, polylines and labelled points,
now decoded for reading) and **LIT is the destination-entry location index**
(spell matching, house-number ranges, voice lists). Both are on the critical
path for an updated map.
- [x] GDB: header, layers, cluster index, tiles, elements, bit-packed
      points, strings and token dictionaries (`ntg1/gdb.py`, `ntg1 gdb` CLI).
      The Monaco cluster overlays the XAC geometry exactly in the viewer
      ("GDB display layer"). *Done Dec 1.* Open: attribute meanings, side
      records, the unparsed layer-header block, a writer.
- [x] LIT: header, section table, TTD table and block directories
      (`ntg1/lit.py`, `ntg1 lit` CLI): 44,401 blocks tile the file. *Done Dec 1.*
- [ ] LIT block contents: block kinds, token/symbol coding, record layouts;
      Monaco/Vatican town and street entries and their XAC references.
- [ ] Decide with the M1c results: rebuild GDB/LIT from OSM, patch them
      locally, or (if the display unexpectedly comes from XAC) leave them.

## M4 — Edits on existing roads

Built on the M2 builder and validated in the car:
- [ ] Renames at scale (any length; dictionary, search keys and MMI regenerated).
- [ ] Attribute edits: one-way flips, road class or speed changes on existing
      links, with approximate cost recomputation.
- [ ] Add or remove a link inside one tile, with consistent local relationship
      records and costs.

Approximate cost model: start from `docs/archive/LOCAL-COST-FORMULA.md`
(fits about 99.86 % of original paths). Plausible and consistent is the target,
not bit-exact.

## M5 — Tile replacement from OSM

- [ ] Source-neutral road model (nodes, links, class, access, one-way, turn
      restrictions, names, house numbers) plus an OSM PBF importer for a small
      licensed extract.
- [ ] Compile one detailed tile (`_1`) and its sparse tile (`_2`) from OSM for
      Monaco. Keep the tile ID, bounds and neighbour boundary nodes compatible
      with the untouched surrounding tiles.
- [ ] Regenerate the tile's search data (ZE-NAMEN, MMI, locality and house
      numbers) and the global entries that reference it (XAH groups, `.ort`,
      `.plz`).
- [ ] Hardware test: search for an OSM-only street, route through it, and
      route across the boundary to an original tile.

## M6 — Regions, hierarchy, scale

- [ ] Generate the routing hierarchy (`_2`, `.b`/`.v` smart containers, XAH
      `XAC-STRUKTUR`, `MAJOR ROAD`, FE/L3 groups) from the detailed network.
- [ ] Country, then Europe. Performance: streaming builds, local scratch disk
      for temporaries, keep only final images on the network drive.
- [ ] ODbL attribution and share-alike obligations for distributed images.

## M6b — Country selection and disc budget

Updated maps will probably be larger than the original, and most users don't
need all of Europe. The final tool lets the user **pick countries or areas**
and builds a disc that fits.
- [ ] Per-country size estimates, and a selector that shows the remaining
      capacity (single layer 4,700,372,992 B; dual layer only if shown to work
      in the unit).
- [ ] Build subsets consistently: tile set, neighbour/boundary references
      (cut cleanly at the selection border), XAH directory/groups, global
      indexes (`.ort`, `.plz`, `.b`/`.v` levels) and the GDB display data, all
      restricted to the selection.
- [x] Early desk check: can the firmware cope with tiles **missing** from
      the disc? ([SUBSETS.md](SUBSETS.md), Dec 1): a missing XAC member is a
      logged load error that callers propagate, asserts only log, the GDB
      needs its full cluster grid but has native empty tiles, the LIT can't
      be cut yet. Test discs `missing-tile` / `missing-country` prepared.
- [ ] Hardware test (user): the two missing-tile discs
      ([HARDWARE-TESTS.md](HARDWARE-TESTS.md)).

## M7 — POIs (parked)

Readers exist. Generation is deferred until the road map works.

---

## Working rules

- The source ISOs are read-only. Write new images under `outputs/` and never
  overwrite an existing one.
- Heavy IO happens on the network drive. Read members by offset, never load
  whole ISOs into memory, and keep tests on small fixtures.
- Git on the share, when run from the Linux VM: freshly written files can
  read back stale or empty for a moment. The index got wiped once and a
  freshly written object showed as corrupt. Use a local index
  (`GIT_INDEX_FILE` outside the share) with plumbing (`write-tree`,
  `commit-tree`, `update-ref`), avoid `sed -i` (rename races) and avoid bulk
  `git rm`/`git commit` porcelain that can exceed the tool timeout. On the
  Mac itself, normal git is fine.
- One status doc ([STATUS.md](STATUS.md)), updated in place. Findings go into
  [FORMAT.md](FORMAT.md) or a focused topic doc, not into dated diaries.
- Use REA (Rizin backend for the raw SuperH firmware) for targeted questions.
  Example:
  `execute_rizin_command(path=…/B00306710.XBD.decoded.bin, asm_arch=sh,
  asm_bits=32, base_address=0x0c002000, command="e cfg.bigendian=true; b 256; pd 40 @ <addr>")`.
  Set the block size explicitly, because Rizin's 256-byte default truncates
  long listings.
