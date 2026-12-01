# Brick risk and boot path (ROADMAP M1a), desk analysis

December 1, 2026. Static analysis of the decompressed V19 navigation
software (`python3 -m ntg1 firmware`), using strings, literal-pool
cross-references (`tools/sh/xref.py`) and Rizin via REA. Addresses are in the
`0x0c002000`-based images. Nothing here has been checked on a unit. Items
marked **inferred** come from strings and code shape, not from traced
execution.

## Software components on the disc

`E10-40_3067_EU.DB` (FLDB archive) holds four packages. Each decoded image
starts with an `E5VK0` header and an `UpdateInfo` key/value block at
`0x0c002304`:

| Package | Role (`OPROOT`) | `UI_MACHINETYPE` | `AREAPRIORITY` |
|---|---|---|---|
| `B00306710.XBD` / `.XB1D` | `NaviBoxRoot`, the navigation application ("HIGH application") | `0xD` / `0x1D` | `0x3130` ("10") |
| `B00306790.XBD` / `.XB1D` | `xbololoader_main`, the XBOLO loader ("LOW") | `0xD` / `0x1D` | `0x3930` ("90") |

All four share `VENDOR=BR211HIGH`, `BOARD=D2`, `UI_VERSION=3067`,
`UI_DATE=150906` and `NO_UPDATE=NO_UPDATE`. `.XBD` and `.XB1D` are the same
software built for two hardware machine types.

Other software-like content on the disc: two GPS-module firmware archives
(`GPS222.DB`, `GPS7_A412.DB`) and, inside the application, an updater for
Philips APM "IGUANA-1" DVD drives (`0c11e5b0` "attempting firmware update…").

## Boot path (inferred from the loader's strings)

The XBOLO loader (`B00306790`), resident in flash, does this at start:
1. Detects the hardware revision (`6364C2`, `6364D0–D4`, `6305ABCD`) and from
   it the application file pattern (`*.XBD` or `*.XB1D`).
2. Scans the disc root for `.db` files ("skipping non-db file %s"), maps
   each FLDB archive as a directory `/navdisc/xbdb%d`, searches them for
   application files, reads each one's `AREAPRIORITY`, and picks the highest
   ("found highest priority (%d) xbolo in file %s").
3. Loads that application into RAM ("load of %d bytes to address 0x%08lX
   complete") and starts it. Without one it reports "The system is missing a
   valid HIGH application!".

So **the navigation application runs from the disc** (into RAM) and the disc
must contain the software archive. The application's start-reason log
supports this: `Startgrund: Start nach Update - Image wurde im Ram gestartet`,
and the fallback `Start auf Flash - Image im Ram defekt` (start from flash
because the RAM image is defective).

## Where flash gets written

- **ACIOS15 "baskets"**: flash holds LOW (loader) and HIGH (application)
  baskets with version headers ("ac_search_and_erase_high/low_version_header",
  "LowBasket/HighBasket bei 0x… gefunden, wird gelöscht"). There is a ROM boot
  fallback ("FLASH DEFECT: Override, starting from ROM").
- The application has update hooks: `CISCtrlNavDC::HandleXBOLOUpdateRequestFromNavi`
  (`0c0401e0`), `Nav_UpdateStart` (`0c18f424`), `update_navcd` (`0c22dd7f`),
  a flash writer "TOOLS: Schreibe %ld Byte in Flash" (loaded at `0c1e3eee`),
  and version reporting of XBasket, ACIOS, RBOLO, ROMLIB and XBOLO
  (`0c201712…`).
- GPS-module firmware update (`sys_gps_update`, FlexGPS update mode) and the
  DVD-drive firmware updater (above).

**Not yet traced:** the exact condition that makes the application flash a
basket. The likely candidate is comparing the disc package's version and
priority with the flash basket. The functions above are the entry points for
that trace.

## Disc identity checks (inferred)

The application logs `Nav-SW-Label`, `CD-Label: extern '%s', intern '%s'`,
`CD-Title: navcd '%s', current cd '%s'` and `Datenbank: '%s' (Version %.16s,
ID %.16s)` (`0c20180d…0c20186e`). It compares an expected navigation-CD
label/title and a database version/ID with the inserted disc. A generated
disc must carry the same identifiers as the original unless we learn how they
are checked. Tracing where these values come from is a follow-up, because it
matters for the M2 builder.

## DVD media type

The SCSI layer reads the DVD physical-format structure and logs "book type
information: inserted media is of type 0x%02X (%s)", with names DVD-ROM,
DVD-R, DVD+R, DVD+RW and DVD-RAM (switch at `0c11dac4`). The book type
(byte 4 >> 4) is stored in a global (`0c46c244`). That global is copied into
a drive-request structure (`0c11691a`), reset on media change (`0c11cace`)
and set to a default when the structure is unavailable (`0c11d896`). No
rejection of non-DVD-ROM media was found at this layer. How the request field
is used was not traced. **Recommendation for M1b:** burn with book type
DVD-ROM where the burner allows it (DVD+R), or use good DVD-R media.

The trailing 2,048-byte sector of the V19 image is all zeros, and the V16
image has none (its size equals the declared volume). It is irrelevant to the
unit and probably an artefact of how the image was dumped. A builder may omit
it.

## Conclusions for the project

1. **Rule (unchanged, now justified):** generated discs carry
   `E10-40_3067_EU.DB` and the GPS archives **byte-identical** to the original
   disc for the unit's hardware. The unit then runs exactly the original
   software, and any update decision is the same as with the original disc.
   The application *must* be on the disc, so the archive can't be dropped.
2. Bad *map* data reaches the application in RAM. The expected worst case is
   an error, a hang or a reboot that goes away when the disc is removed,
   because the loader and baskets in flash are untouched. **Inferred, not
   proven:** we have not ruled out the application persisting something
   map-derived (last position, destination memory) in its own NV storage. A
   follow-up is to search for NV/EEPROM write paths reachable from
   map-database code.
3. Before inserting **any** V19 disc, original or copy: if the unit's
   installed software isn't 3067, the original update logic may run. Read the
   version from the service menu first.
4. Open traces, in priority order: (a) the flash-update trigger condition,
   (b) the sources of the CD label, title and database ID, (c) NV writes
   reachable from map code, (d) use of the stored book type. Second pass
   below.

## Second pass (December 1, 2026)

Static reading with `tools/sh/shdis.py` (literal pools and call targets
resolved) and REA/Rizin, same image.

**(a) The software update is started by the head unit, not by inserting a
disc.** The only path to `acdbm_update_application(full_version)`
(`dbmxbolo_new.c`, `0c23ffd0`) is request code 30 in the NavCore request
dispatcher (`0c264562`, jump table at `0c26466c`, case 24 → wrapper
`0c259998`). Request 30 carries a version string in the request buffer
(`0c6096a4`); the remote call that delivers it is
`acr_nav_updatestart_start` ("Nav_UpdateStart", handler near `0c18f578`),
one of the `acr_*` calls the COMAND head unit's HMI makes to the navigation
box. The function parses six hex digits of the version, then `0c2e8b24`
looks up the software basket of that version among the disc's archives
(`0c2e948c`) and compares it with the running basket before
`DbmXBasketInstallation.c` writes flash. So the update needs (1) an explicit
command from the head unit and (2) a different software basket on the disc.
Our discs carry the original `E10-40_3067_EU.DB` byte-identical, so with a
unit already on 3067 the comparison finds nothing new. When the head unit
issues the command (for example after asking the user) is decided in the
head unit's own firmware, which we don't have. Nothing in the application
references the `NO_UPDATE=NO_UPDATE` key by name; the loader reads only
`AREAPRIORITY`.

**(b) Disc identity comes from the software archive's dbinfo.** The
navigation reads disc identity through `cdm_dbinfo_iterator`
(`0c2ec5aa`), which walks the `!dbinfo0001` text in FLDB archive headers;
`0c240512` fetches `cdtitle`, `0c2405d6` `db_part_number`. On V19 only
`E10-40_3067_EU.DB` has the identity keys (`model dc211high`,
`cdtype navcd`, `cdlabel E10-40_3067_EU`, `cdtitle BR211H V3067 Q3 EU 16`,
`VerDescNavSW`/`VerDescMapDB`); the three XAC archives carry
`skip_db update`, `PPD XACDB=ED722.db`, `DB=n/3`; GDB, LIT, GPS and voice
archives have none. The builder keeps all of these headers. Still open: a
disc-info record with an `id` and a `crc` printed by the debug formatter at
`0c22b076`; what the CRC covers wasn't traced. If it covered archive
contents, a modified map archive would change it (relevant to acceptance,
not to flash safety). The M1c rename disc answers this in practice.

**(c) Persistent stores, and assertions.** The release build's
`assert_fail` (`0c02dd7c` → `0c02d580`) only writes
`assertion <<%s>> failed!` to the trace log and returns, so malformed map
data that trips an assertion doesn't stop the unit (later code may still
misbehave). Persistent stores found: the IS-FFS flash file system in the
navigation flash (`SYS: config data written into ffs`), an I²C EEPROM
behind power management (`CISPMI2CEEPROMWrite`), and the GDB-based route
and trip records (`CIsGdbMrd*`: `MrdRoot`/`MrdWay`/`MrdTrip` with 128-bit
identifiers and change flags), which hold saved destinations and trips that
refer to map data. These are data stores, separate from the boot baskets:
in the worst case a stale or odd record would have to be cleared (destination
memory reset), not the unit reflashed. Not yet traced: whether loading a
saved record whose map element is gone is handled cleanly (the "Change"
field suggests the firmware expects map changes).

**(d) Book type:** still open. The stored type (`0c46c244`) goes into a SCSI
request at +0x24 (`0c11691a`), and that field is read at many generic sites
in the drive layer; no media-type rejection was found. The drive identifies
as `FJ-TEN DVD-ROM DV-01`, and the layer has a "single sector reads" fallback
for difficult blocks. Burning advice in HARDWARE-TESTS is unchanged.

**Updated conclusions:** generated discs keep the software and GPS archives
byte-identical (rule unchanged). A flash write additionally needs a
head-unit command and a different basket, so a map-only disc can't trigger
one on its own. The remaining risk from modified map data is to
destination memory and trip records, which the user can clear.
