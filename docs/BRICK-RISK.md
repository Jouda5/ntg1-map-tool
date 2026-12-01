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
   reachable from map code, (d) use of the stored book type.
