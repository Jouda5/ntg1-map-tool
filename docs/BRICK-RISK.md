# Brick risk and boot path (ROADMAP M1a), desk analysis

December 1, 2026. Static analysis of the decompressed V19 navigation
software (`python3 -m ntg1 firmware`), using strings, literal-pool
cross-references (`tools/sh/xref.py`) and Rizin via REA. Addresses are in the
`0x0c002000`-based images. Nothing here has been checked on a unit. Items
marked **inferred** come from strings and code shape, not from traced
execution.

> **Corrected on December 31, 2026.** The unit's own code was run in the
> simulator ([tools/README.md](../tools/README.md), `tools/sh/`), and two
> readings of the first two passes did not hold:
> - The navigation application **starts from the unit's flash**, not from the
>   disc. The loader reads the disc only when the flash holds no valid
>   application.
> - The running application **rewrites its flash copy from the disc by
>   itself**, a few seconds after start, when the software version on the disc
>   differs from its own or its own copy is damaged. No command from the head
>   unit is needed and nothing is asked.
>
> The wrong statements below are corrected in place and marked with the date.
> The evidence is in "Third pass". The simulator is not a unit: none of the
> flash behaviour has been checked on hardware.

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

## Boot path

*Corrected Dec 31, 2026. The first version of this section concluded from the
loader's strings that the application runs from the disc at every start. It
does not: see "Third pass" for the runs.*

The flash holds two packages: the loader in the LOW basket (flash
`0xA0350000`) and the navigation application in the HIGH basket
(`0xA0030000`). The installer writes the application byte for byte as it is on
the disc (seen in the simulator; we have no copy of a real unit's flash). A
package is a 2,048-byte header (version
at offset `0x12`), 3,184 bytes of start-up code ("BOLO_II"), the packed
program and a 4-byte checksum over everything before it.

**Normal start: from flash.** The start-up code in front of the application
package unpacks the program from the flash into RAM, checks the unpacked
program's own checksum (its last four bytes) and starts it. The disc is not
read for this. The first-stage code that runs at power-on and picks the
package is not on the disc, so we do not have it; the start-up code contains
a search of the flash that picks a package by its package checksum, and in the
simulator that search stood in for the first stage.

**Only without a valid application in flash: the loader.** The XBOLO loader
(`B00306790`) then reports "The system is missing a valid HIGH application!"
and does this:
1. Detects the hardware revision (`6364C2`, `6364D0–D4`, `6305ABCD`) and from
   it the application file pattern (`*.XBD` or `*.XB1D`).
2. Scans the disc root for `.db` files ("skipping non-db file %s"), maps
   each FLDB archive as a directory `/navdisc/xbdb%d`, searches them for
   application files, reads each one's `AREAPRIORITY`, and picks the highest
   ("found highest priority (%d) xbolo in file %s").
3. Loads that application into RAM ("load of %d bytes to address 0x%08lX
   complete", at `0x0CD45000`), prints "START NEW IMAGE" and restarts the unit
   through the watchdog.

The application started that way from RAM then writes the disc's package into
the flash. This is what the start-reason log describes: `Startgrund: Start
nach Update - Image wurde im Ram gestartet`, and the fallback `Start auf
Flash - Image im Ram defekt` (start from flash because the RAM image is
defective).

So the software archive on the disc has two uses: the running application
compares it with its flash copy at every start with a disc in the drive, and
it is the loader's only source when the flash copy is not valid. That is why
it must be on every disc, and why it must be the original.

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

**The condition that makes the application flash a basket** was not traced
in the first pass. The second pass found the head unit's update request, and
the simulator runs of Dec 31 found the check the application makes by itself
at every start: the disc package's version against the flash copy's, and the
flash copy's checksum ("Third pass").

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
   disc for the unit's hardware. Any update decision is then the same as with
   the original disc: a unit that already holds version 3067 finds its own
   version and writes nothing. The archive can't be dropped: it is what the
   unit compares its flash with, and the loader's only source when the flash
   copy is not valid. *(Corrected Dec 31: the reason given before was that
   the application runs from the disc.)*
2. Bad *map* data reaches the application in RAM. The expected worst case is
   an error, a hang or a reboot that goes away when the disc is removed,
   because the loader and baskets in flash are untouched (the software check
   at start reads the software package, not the map). **Inferred, not
   proven:** we have not ruled out the application persisting something
   map-derived (last position, destination memory) in its own NV storage. A
   follow-up is to search for NV/EEPROM write paths reachable from
   map-database code.
3. Before inserting **any** V19 disc, original or copy: if the unit's
   installed software isn't 3067, the unit rewrites its flash from the disc
   without asking (in the simulator, for a lower and for a higher version;
   "Third pass"). Read the version from the service menu first, and let a
   unit on another version take the software from the original pressed disc,
   not from a burned copy. *(Corrected Dec 31: "may run" before.)*
4. Open traces, in priority order: (a) the flash-update trigger condition,
   (b) the sources of the CD label, title and database ID, (c) NV writes
   reachable from map code, (d) use of the stored book type. Second pass
   below.

## Second pass (December 1, 2026)

Static reading with `tools/sh/shdis.py` (literal pools and call targets
resolved) and REA/Rizin, same image.

**(a) The head unit can start a software update.** *(Corrected Dec 31: this
item said the update is started by the head unit and not by inserting a
disc. The head unit's request is one path. The application also checks and
writes by itself at start, see "Third pass".)* The only path to
`acdbm_update_application(full_version)`
(`dbmxbolo_new.c`, `0c23ffd0`) is request code 30 in the NavCore request
dispatcher (`0c264562`, jump table at `0c26466c`, case 24 → wrapper
`0c259998`). Request 30 carries a version string in the request buffer
(`0c6096a4`); the remote call that delivers it is
`acr_nav_updatestart_start` ("Nav_UpdateStart", handler near `0c18f578`),
one of the `acr_*` calls the COMAND head unit's HMI makes to the navigation
box. The function parses six hex digits of the version, then `0c2e8b24`
looks up the software basket of that version among the disc's archives
(`0c2e948c`) and compares it with the running basket before
`DbmXBasketInstallation.c` writes flash. On this path the update needs (1) an
explicit command from the head unit and (2) a different software basket on
the disc. Our discs carry the original `E10-40_3067_EU.DB` byte-identical, so
with a unit already on 3067 the comparison finds nothing new, on this path
and on the one at start. When the head unit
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

**Updated conclusions** (the flash sentences corrected Dec 31): generated
discs keep the software and GPS archives byte-identical (rule unchanged). A
flash write needs a software package on the disc whose version differs from
the flash copy's, or a damaged flash copy. It does **not** need a head-unit
command. A disc that carries the original archive, in a unit that holds
version 3067, triggers none: the versions are equal. The navigation box's own
persistent data is settings, EEPROM and fault memory; no map geometry is
persisted there, and stored destinations live in the head unit and are
re-resolved against each disc. The desk traces are closed, (a) only with the
third pass below; what remains is hardware behaviour (HARDWARE-TESTS).

## Third pass (December 31, 2026): the unit's own code in the simulator

These runs were made for a parked proof of concept
([POC-ROUTE-NUMBERS.md](POC-ROUTE-NUMBERS.md)), with the scripts in
`tools/sh/poc_route_numbers/`. What they showed about the flash holds for
every disc, so it is recorded here. This document is not part of that parked
work and stays in use.

The simulator ran the unit's code itself: the application, the start-up code
in front of each package, and the loader. Two things were stand-ins. The
first-stage code that runs at power-on is not on the disc, so a copy of the
start-up code did its search of the flash. And the simulator has no watchdog,
so the restart the loader asks for was done by hand, with memory and flash
kept.

**The check at every start.** About three seconds after start, with a disc in
the drive, the running application compares its flash copy with the software
package on the disc. Eleven cases were run with the unchanged V19 and V16
discs and a flash changed in the simulator's memory (`xbtest.py`):

| Flash copy of the navigation application | What the simulated unit did |
|---|---|
| Same as on the disc (V19 disc, V16 disc) | Nothing written |
| One byte of the packed body wrong, so the checksum fails | Wrote the disc's package to flash |
| Checksum bytes wrong | Wrote the disc's package to flash |
| Version byte or date byte wrong, so the checksum fails (two cases) | Wrote the disc's package to flash |
| Different content, same version 3067, checksum correct (two cases) | Nothing written |
| Version 3066, checksum correct | Wrote the disc's package to flash |
| Version 3068, checksum correct | Wrote the disc's package to flash |
| Application erased from flash, as after an interrupted write | Wrote the disc's package to flash |

The rule: the unit writes the disc's package into flash when its own copy
fails its checksum, or when its version is not the disc's. Higher or lower
makes no difference. No request from the head unit was involved; the
simulator has no head unit. At the first flash write (`0c1e3eee`, 3.8 s after
start) the return addresses on the stack lead through `0c2e8a7c` and
`0c23ff4e`. The second is in the routine at `0c23ff42`, which sits just
before `acdbm_update_application` and calls `0c2e8808`. Request 30 of the
second pass is not on that way (`xbtrace.py`).

**The disc's version is the file name.** The unit takes the disc's version
from the member's name (`B00306710.XBD` is 3067) and compares it with the
version in the header of its flash copy. A package with 3068 in its header
under the old name was not installed; renamed to `B00306810.XBD` it was.

**The old application is made invalid first.** The installer erases the first
64 KB of the application in flash, then reads the package from the disc,
checks the package checksum, and writes 2.3 MB. The whole write took about 15
seconds of simulated time. From the erase until the write is complete the
flash holds no valid application.

**Two checksums, and the installer checks one.** The package's last four
bytes are a checksum over the package. The unpacked program has a checksum of
its own in its last four bytes, which the start-up code checks at every
start. The installer checks only the first.

**What happened when the install went wrong** (changed packages existed for
these runs in the simulator only):

| Case | What the simulated unit did |
|---|---|
| The package on the disc fails its package checksum, or one byte of it is damaged | Old application already invalid, new one refused. At the restart the flash search skipped the application and started the loader, which took the application from the disc in the drive. With the original disc the flash came back byte for byte. |
| Power cut in the middle of the write | The same way back through the loader |
| Package checksum right, unpacked program's checksum wrong | Installed as valid. At the next start the start-up code reports "BOLO_II-CRCERROR: Invalid application crc attached" and the program never starts. The loader is never reached, because the flash search goes by the package checksum. No way back by disc was found. |

**What follows for the discs we build**

1. The rule of the first pass stands, and is now the central one: the
   software archive goes onto every disc byte for byte, member names
   included. `DiscBuilder` refuses to touch it (`ntg1/build.py`). A disc
   whose application package has another version in its name starts a flash
   write without any question, and a package that is wrong inside can leave a
   unit that no disc repairs.
2. With the original archive on the disc and version 3067 in the unit,
   nothing is written. V16 and V19 carry the same four packages, so this
   holds for a unit that last ran either of them.
3. A unit on any other software version would, by these runs, take 3067 from
   the first V16 or V19 disc it meets, original or built by us, without
   asking. Such a unit should meet the
   original pressed disc first, with the ignition left on until the map is
   up. A burned disc that reads badly is the wrong source for a flash write.
4. During a flash write the disc must stay in and the power on. If it goes
   wrong, the way back seen in the simulator needs a readable disc with the
   original software in the drive at the next start.

**Not established**

- Anything on hardware: the real first-stage code, the watchdog restart, the
  flash chip and its timing, read errors of the drive during the write, and
  what the head unit shows meanwhile.
- Whether the loader's own package (LOW) is compared and rewritten the same
  way. Every disc we have carries the same loader, and no case with another
  one was run.
- What the unit does when the versions are equal and the package on the disc
  cannot be read, and what it does with a disc that has no software archive.
- The GPS-module and DVD-drive updaters of the first pass were not run.
