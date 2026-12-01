# Roadmap

The goal is a working, updated map DVD for Mercedes-Benz NTG1 COMAND, built
from current open data (OpenStreetMap). The [assessment](STATUS.md) explains
why the plan changed. In short: validate on the real unit early, accept output
that is "consistent and firmware-accepted" instead of "byte-identical to the
vendor compiler", and replace data tile by tile on top of the original disc.

Each milestone ends with something we can check: a test, a disc, or a result
in the car.

---

## M0 — Groundwork (now)

- [x] Commit all uncommitted work (`94bd719`).
- [x] Assessment, roadmap and format overview; obsolete process and status
      docs removed; technical notes moved to `docs/archive/`.
- [ ] **Remove the Swift app** (`explorer/`, Swift probes in `work/`,
      `outputs/*.app`). The Python reader already covers everything the native
      viewer does, plus house numbers and addresses. Check
      `docs/archive/READER-PARITY.md` before deleting.
- [ ] **Consolidate Python into one package.** Move `webapp/ntg/` → `ntg1/`
      at the repo root, with these sub-packages:
  - `ntg1/iso` — ISO9660/Joliet read and write
  - `ntg1/fldb` — archive, member CRC, manifest
  - `ntg1/sections` — section framing
  - `ntg1/xac/{vectors,attributes,names,locality,house,poi}` — readers and writers
  - `ntg1/cli.py` — `ntg1 info|extract|decode|verify|build`

  Pull the real library code out of `work/`: `member_repacker`,
  `fldb_member_crc`, `fixed_rename_image`, `house_repacker`,
  `locality_repacker`, `rename_crc_dependency`, and the parts of `rea_*` that
  are decoders rather than experiments. The Flask viewer becomes `viewer/` and
  imports `ntg1`.
- [ ] **Triage `work/`.** Keep what M0 extracts plus the tests that exercise
      it. Delete the rest (history is in git): versioned
      `run_`/`verify_`/`freeze_`/`audit_` copies, evidence JSON, native-scout
      emulation.
- [ ] **Test fixtures.** Extract a small set of members (VA01_1/_2, MO00_1/_2,
      a few `_2` tiles, the XAH, one `.ort`/`.plz`) into `tests/fixtures/`
      (about 2 MB, git-ignored or LFS) so pytest runs in seconds and never
      touches the 4.7 GB ISO on the network drive. Add one opt-in full-ISO
      smoke test.
- [ ] **Cache ISO verification** (size + mtime → MD5 results in a sidecar
      file). Today every open hashes 4.7 GB over the network.
- [ ] **Clean `outputs/`** (git-ignored, so deletions are permanent; get the
      user's OK). Keep the rename ISO, the decoded firmware and anything a
      kept test needs.
- [ ] Network-drive git tuning: `git config core.untrackedCache true`. Keep
      generated data out of the repo.

## M1 — Hardware truth (most important, do as early as possible)

This needs an NTG1 unit: the car, or a bench unit (COMAND APS NTG1 from
W211/S211, C219, R230 or W463 of that era, with a 12 V supply and the DVD
drive). Burn single-layer DVD±R at a slow speed.

| Test disc | Question it answers |
|---|---|
| 1. Unmodified V19 burned copy | Do burned copies work at all (no copy protection, disc ID or media check)? |
| 2. Vatican rename ISO (already built) | Does an edit with a correct CRC and MD5 load? Does the new name show in **destination entry** (search) and on the **map display**? If search shows it but the map label doesn't, labels come from GDB/LIT. |
| 3. Same as 2 but with a deliberately wrong member CRC | Is the CRC checked? What happens: error, skipped tile, crash? |
| 4. Same as 2 but with a wrong manifest MD5 | Is the manifest checked on insert, or only by the update tool? |
| 5. A tile with a visible geometry change (move a node in Monaco) | Is the display drawn from XAC vectors or from GDB? |

You don't need to drive to Monaco or the Vatican: destination entry, map
scrolling and route calculation all work from anywhere.

The results decide what integrity data a writer has to produce and whether
GDB work is on the critical path. Record them in `docs/HARDWARE-TESTS.md`.

## M2 — General disc builder

- [ ] Writer that rebuilds an FLDB archive from a member list. It must handle
      changed sizes, re-layout with sector alignment, the directory, CRC words
      and header fields.
- [ ] ISO9660 + Joliet writer for the flat 10-file layout, keeping the extra
      trailing sector. Regenerate the vendor `.md5` manifest.
- [ ] Round-trip test: parse the V19 ISO and rebuild it unchanged → identical
      bytes. Then a "grow one member by 10 KB" test → both viewers read it.
- [ ] Hardware test: a disc where a member moved inside its archive.

## M3 — Display database reconnaissance (GDB / LIT)

- [ ] Structure of `ED722_15_v32a.gdb`: the header offset table, tiling or
      levels, compression (high entropy). Find the firmware GDB parser with REA:
      look for references to `0xDEADBEEF` and strings near the GDB file name.
- [ ] Same for `ED722a.LIT` (`Lit` magic, section table at +0x20).
- [ ] Map GDB/LIT content to geography: decode one area (Monaco) and overlay
      it on the XAC geometry in the viewer.
- [ ] Decide, with the M1 results: rebuild GDB from OSM, patch it locally, or
      leave it (if display really comes from XAC).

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
- [ ] Capacity budget: the whole disc must stay ≤ 4.70 GB (single layer)
      unless dual-layer media is shown to work in the unit.
- [ ] ODbL attribution and share-alike obligations for distributed images.

## M7 — POIs (parked)

Readers exist. Generation is deferred until the road map works.

---

## Working rules

- The source ISOs are read-only. Write new images under `outputs/` and never
  overwrite an existing one.
- Heavy IO happens on the network drive. Read members by offset, never load
  whole ISOs into memory, and keep tests on small fixtures.
- One status doc ([STATUS.md](STATUS.md)), updated in place. Findings go into
  [FORMAT.md](FORMAT.md) or a focused topic doc, not into dated diaries.
- Use REA (Rizin backend for the raw SuperH firmware) for targeted questions.
  Example:
  `execute_rizin_command(path=…/B00306710.XBD.decoded.bin, asm_arch=sh,
  asm_bits=32, base_address=0x0c002000, command="e cfg.bigendian=true; b 256; pd 40 @ <addr>")`.
  Set the block size explicitly, because Rizin's 256-byte default truncates
  long listings.
