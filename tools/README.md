# tools/

## sh/

`sh_consumer_machine.py` is a small, fail-closed SuperH integer interpreter
(no devices or interrupts), written from the Renesas manual. Use it to run
one firmware routine on chosen inputs, e.g. to check how the firmware decodes
a field. Load the decoded image from `ntg1.firmware.decode_package(...)` at
`0x0C002000`. `rea_machine_acceleration.py` adds optional instruction
indexes. Tests: `cd tools/sh && python3 -m unittest test_sh_consumer_machine`.

`sh3emu.c` is the fast one: the whole CPU in C with privileged state, interrupts, the
timer unit, the analog converter, DMA, the flash chip and serial output (about 200 million
instructions a second, against half a million in Python), meant to start the application
image itself. `sh3emu_ata.c` (included by it) is the DVD drive behind the box's FPGA: an
ATAPI drive that serves an ISO file. Build and run:
`cc -O2 -o tools/sh/sh3emu tools/sh/sh3emu.c`, then

    tools/sh/sh3emu B00306710.XBD.decoded.bin --max 900000000 --dvd DISC.iso \
        --flash a0030000=B00306710.XBD --flash-out flash.bin --patch 0c128c70=afc7

It prints the serial output (the software's own trace, one line per console channel),
every command the software sends to the drive, and at the stop the simulated time, the
registers, the last branches and every device register the software touched.
`--flash` puts a file into the flash before the start: the application package as it is
on the disc (`python3 -m ntg1 extract ISO B00306710.XBD FILE`) belongs at A0030000, and a
`flash.bin` kept by `--flash-out` at A0000000 for the next run. `--patch` (V19 only)
keeps the console talking after its first 10 seconds.

State of 13 Dec 2026: the V19 image boots VxWorks and starts the whole navigation
application; its own driver finds the drive and the disc manager mounts the disc and
opens its files, on the original V19 image and on a region-subset OSM build alike. The
database manager then compares the software packages on the disc with the flash: on an
empty flash it waits for a confirmation, with the application package in place it
installs the second package from the disc by itself (551,868 bytes to A0350000) and
goes on to the resource and speech files and the GPS software, where it waits for the
GPS receiver to tell its version. About 20 seconds after the start the software shuts
down in good order; the likely reason (not traced) is that there is no MOST network: the
transceiver is not modelled and reports no chip revision. The GPS receiver and the MOST
side with the head unit's requests are the next devices to model; nothing has read the
map database so far.

Tests (need a C compiler, no firmware): `cd tools/sh && python3 -m unittest test_sh3emu`;
they compare the CPU instruction by instruction with `sh_consumer_machine.py` and drive
the flash chip and the DVD drive register by register on a made-up disc image.

`shdis.py` is a reading aid: `dis ADDR:COUNT` prints disassembly with
literal-pool values, strings and call targets resolved, `funcs LO HI` lists
the functions in a range with their calls and strings (labels from
`names.json`). For anything authoritative prefer REA → Rizin (see
docs/ROADMAP.md, "Working rules").

## snap_check.py

Read only: what the routing tiles of an image hold around one position (the
cell's tile, nearby links with names, attribute word and connected part, the
same on the original, and the OSM highways there with their tags and free
ends). Written for the car-test faults in [docs/SNAPPING.md](../docs/SNAPPING.md).
`PYTHONPATH=. python3 tools/snap_check.py ISO LON LAT [--original ISO] [--osm PBF]`.
