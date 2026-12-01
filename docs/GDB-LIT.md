# GDB and LIT: first reconnaissance (ROADMAP M3)

December 1, 2026. Static work on the V19 application image
(`B00306710.XBD`, decoded with `python3 -m ntg1 firmware`); addresses are in
that image. These two files make up 47 % of the disc and had never been looked
at before.

## Roles (from firmware class and file names)

| File | Size | Firmware component | Role |
|---|---:|---|---|
| `ED722_15_v32a.gdb` (`kN172EUx13G32a.DB_GDB`) | 1.41 GB | `framework/Is/ISGdb/private/gdb_c.cpp`, `gdb_cluster_c.cpp`; `ISGdbController/CISMapPrefetchTask`, `CISMapPositionTask`, `CISMapRouteTask` | **Map display database** ("graphic DB"): what the map screen draws. Data is grouped in clusters and prefetched around the position and route. |
| `ED722a.LIT` (`kN172EUx13La.DB_LIT`) | 797 MB | `framework/Is/ISLIM/CISGdbLit*` (MainDirectory, Directory, LocDescTransform, HNRRange, TryBestMatch, CountrySet, SDSListHandler/FileHelper), `mmiOnLITSpellmMatch` | **Location index for destination entry**: town/street spell matching, house-number ranges, best match, country set, and the voice-entry (SDS) lists. Location descriptions resolve to XAC country IDs. |

**Consequences** (inferred; to be confirmed on hardware with the M1c rename
disc):
- The map screen is drawn from the GDB, not from the XAC vectors. Road
  changes in XAC alone would route but not appear on the map.
- Destination entry spells against the LIT. The Vatican rename edits only the
  XAC street name, so the new name probably won't appear when typing an
  address, though route guidance might announce or display it. Watch for both
  in the M1c test.
- An updated map therefore needs the XAC (routing and names), GDB (display)
  and LIT (address search) rebuilt consistently. GDB and LIT are now on the
  critical path.

## GDB header (from the parser near `0c3e7f2e`)

Big-endian, read through a stream object:

| Offset | Value (V19) | Meaning / check in firmware |
|---|---|---|
| 0x00 | `DEADBEEF` | magic (compared with literal at `0c3e8030`) |
| 0x04 | `00000020` | header length; must be 20…34 |
| 0x08 | `66` | format byte; must be `0x66` |
| 0x09 | `01` | flag; non-zero (and header length > 25) means a u32 follows |
| 0x0A | `5A3B85DD` | Unix time 2017-12-21 (database build), stored by the parser |
| 0x0E | `0000` | u16, returned to the caller |
| 0x10 | `0014` | u16, returned to the caller |
| 0x12… | `021f ffdb 0000 002d 0000 0035 67e0 …` | not consumed here; parsed elsewhere |

After the 32-byte header comes a table (`007a1200 07000000 …`). At about
+0xEF there is the build timestamp `20171202204257` and the dataset id
`ED722`. Entropy is 5–6 bits/byte in the first ~10 % of the file and 7.3–7.4
after that, which suggests an index area followed by compressed cluster data.

## LIT header (first look)

`Lit\x02 00 01 01 40`, then the Unix time `5A253CAF` (2017-12-04), a tag
`HBIS`, the same time again, `NT\0\0`, a section table at +0x20 (offset,
count, size triples: `0x140/1/0x20`, `0x160/2/8`, `0x170/1/0x10`), then the
dataset strings `Europa NavTeq Q2/2017 NTG1` and `Q2_17 NTG1 ECE` and a Harman
copyright. The firmware logs "TLIT Main Directory (total %d, loaded %d of
MAX_LIT_BLOCKS directories)" and "LIT block".

## Next steps

1. Trace the GDB open path from `gdb_c.cpp` and its callers: the table after
   the header, the cluster index, and how a cluster is located for a map
   rectangle.
2. Identify the cluster compression (look for an inflate/LZ routine called
   from `gdb_cluster_c.cpp`). Decoding one Monaco cluster and overlaying it on
   the XAC geometry in the viewer is the milestone.
3. LIT: decode the section table and main directory, then find Monaco/Vatican
   town and street entries and how they reference XAC.
