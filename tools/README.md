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
ATAPI drive that serves an ISO file. `sh3emu_most.c` is the MOST network transceiver
(OS8104) as far as the software's network layer needs it. Build and run:
`cc -O2 -o tools/sh/sh3emu tools/sh/sh3emu.c`, then

    tools/sh/sh3emu B00306710.XBD.decoded.bin --max 3000000000 --dvd DISC.iso \
        --flash a0000000=flash.bin --most-on --patch 0c128c70=afc7 \
        --patch 0c2296ba=e064 --patch 0c2296bc=7064 --patch 0c2296be=7064 \
        --patch 0c2296c0=000b --patch 0c2296c2=0009

It prints the serial output (the software's own trace, one line per console channel),
every command the software sends to the drive, every message it sends on the MOST
network, and at the stop the simulated time, the registers, the last branches and every
device register the software touched.
`--flash` puts a file into the flash before the start. For the first run that is the
application package as it is on the disc (`python3 -m ntg1 extract ISO B00306710.XBD
FILE`) at A0030000, with `--flash-out flash.bin`: the software then installs the second
package itself, and the kept `flash.bin` goes to A0000000 in later runs.
`--most-on` lights the MOST ring (a timing master is assumed); without it the software
shuts the box down after about 20 seconds, as a real one does when the car's network
sleeps. The `--patch` words are for the V19 software only: the first keeps the console
talking after its first 10 seconds, the other five answer the database manager's
question for the GPS receiver's software version with 300 ("no update wanted"), because
the receiver itself is not modelled.

State of 13 Dec 2026: the V19 image boots VxWorks and starts the whole navigation
application; its own driver finds the drive and the disc manager mounts the disc and
opens its files. The database manager compares the software packages on the disc with
the flash (on an empty flash it waits for a confirmation, with the application package
in place it installs the second package by itself, 551,868 bytes to A0350000), goes
through the resource, speech and GPS software stages, opens the map database
(`ED722.xah`), loads the ten `.tlt` tables and enters its main loop; the map task opens
the map file and loads its first blocks, and the software reports "fully operable"
(V19 after 24 simulated seconds, a region-subset OSM build after 14). The network layer
reaches "network on" and announces the box's functions to the network master. The
original V19 image and a region-subset OSM build go through the same stages, neither
with an error message. From there the software waits for the head unit, which is not
modelled: nothing answers on the MOST network, so no destination and no route request
arrives, and no difference between discs can show yet. Also missing: the GPS receiver
(no position), and the transceiver's interrupt line. The head unit's side (network
master, then the requests that set a destination and start a route) is the next thing
to model.

Tests (need a C compiler, no firmware): `cd tools/sh && python3 -m unittest test_sh3emu`;
they compare the CPU instruction by instruction with `sh_consumer_machine.py` and drive
the flash chip, the DVD drive (on a made-up disc image) and the MOST transceiver
register by register.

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
