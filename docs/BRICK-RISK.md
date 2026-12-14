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
archives have none. The builder keeps all of these headers.

The `id`/`crc` pair printed by the debug formatter at `0c22b076` belongs to
the CD manager's disc table (header magic `CDMH`), which lives in "nobss"
RAM: memory kept across warm restarts (`cdm_nav_db_driver_nobss_init`
`0c22b8d0`, consistency check `0c22b3c6`, `cdm_nobss_garbage_collection`;
the boot code reports "nobss CRC berechnet / CRC im RAM"). The check
compares the table header and its pointer ranges, not anything on the disc,
so this CRC is cache bookkeeping. A separate **database-change watcher**
(`0c239514`) compares the database generation ID (`0c4596dc`) and a CRC over
*which XAC file slots are present* (`0c2394bc`, the member-CRC algorithm
applied to the slot indices of the file table `0c4596c8`) with the stored
values; on a change it sends message `'R'` (82) with the new CRC to every
registered client (`0c2346b4`) and stores the new values. Edited tile
*contents* don't change that CRC; adding or removing tiles does. Either way
the firmware treats it as an expected event (a different map disc), not an
error.

**Correction (Dec 14, car test of `czechia-osm` v7).** The CD manager's
disc table *does* decide whether a disc is new. Its records (printed by
`0c22b116` as `label '%s', ID %08lX, %ld files`; ID at +8, file count at
+12, label at +24) carry each archive's FLDB creation time as the ID. v7
had the same IDs and member counts as v6 in every archive (our builder
copied the original's times), so after v6 the unit showed no "loading
navigation data", kept v6's map for a second and then reported that it
can't read the DVD; a 20 s battery disconnect did not clear it. Every
changed archive now gets a new creation time (`fldb.directory_stamp`,
[FORMAT.md](FORMAT.md) section 2). The exact match rule of the table (ID
only, or ID and count) was not traced; the new times change the ID, which
covers both.

**(c) Persistent stores, and assertions.** The release build's
`assert_fail` (`0c02dd7c` → `0c02d580`) only writes
`assertion <<%s>> failed!` to the trace log and returns, so malformed map
data that trips an assertion doesn't stop the unit (later code may still
misbehave). Persistent stores found:
- IS-FFS in the navigation flash holds `sysconfig` (`get_sysconfig`,
  "config data written into ffs", with a size check, a validity check on
  read and a "cleared" path); it holds settings such as the database
  language (`SYSCFGDBLANG`), not map geometry.
- An I²C EEPROM behind power management (`CISPMI2CEEPROMWrite`).
- The diagnostic fault memory (DTCs, see (d)).

The navigation box keeps **no destination memory** of its own. It is a
separate device on the MOST bus; destinations arrive from the head unit as
location descriptions and are re-resolved against the current map each time
(`CISGdbLitLocDescTransform`, `CISLIMLocDesc::prepare`), with logged errors
when that fails ("couldn't resolve XAC Country ID", "Couldn't convert POI
from Most to Xac"). The `CIsGdbMrd*` objects (`MrdRoot`/`MrdWay`/`MrdTrip`
with 128-bit identifiers and change flags) are route/trip descriptions built
on GDB blobs and exchanged with the head unit (`Rc|Change`), not a flash
store. Together with the database-change watcher in (b), the firmware is
built to meet a different map disc than last time. The worst case with odd
map data is a failed lookup for a stored destination, reported as an error.

**(d) Book type: used only for diagnostics.** The stored type (`0c46c244`)
is written when the physical-format structure is read (`0c11d840`), reset
to 0 on media change (`0c11cace`) and to 0xFF when the structure is
unavailable (`0c11d896`). Its only reader is `0c11691a`, which copies it
into a **read-error DTC** record built by `0c1168bc` ("setting read error
DTC", "the logical blocks %u to %u couldn't be accessed", classification
harmful/harmless, typical yes/no, sense bytes), called from the read path
`0c114fcc` when a read fails. So the media type is recorded in fault memory
when reads fail and doesn't decide whether a disc is accepted. The drive
identifies as `FJ-TEN DVD-ROM DV-01` and falls back to single-sector reads
for difficult blocks. Practical note for M1b: a poor burn shows up as read
errors (and DTCs readable with diagnostic tools), not as a media-type
rejection. Burning advice in HARDWARE-TESTS is unchanged.

**Updated conclusions:** generated discs keep the software and GPS archives
byte-identical (rule unchanged). A flash write additionally needs a
head-unit command and a different basket, so a map-only disc can't trigger
one on its own. The navigation box's own persistent data is settings,
EEPROM and fault memory; no map geometry is persisted there, and stored
destinations live in the head unit and are re-resolved against each disc.
All four desk traces are closed; what remains is hardware behaviour
(HARDWARE-TESTS).
