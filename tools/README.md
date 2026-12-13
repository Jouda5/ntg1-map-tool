# tools/

## sh/

`sh_consumer_machine.py` is a small, fail-closed SuperH integer interpreter
(no devices or interrupts), written from the Renesas manual. Use it to run
one firmware routine on chosen inputs, e.g. to check how the firmware decodes
a field. Load the decoded image from `ntg1.firmware.decode_package(...)` at
`0x0C002000`. `rea_machine_acceleration.py` adds optional instruction
indexes. Tests: `cd tools/sh && python3 -m unittest test_sh_consumer_machine`.

`sh3emu.c` is the fast one: the whole CPU in C with privileged state, interrupts, the
timer unit and serial output (about 200 million instructions a second, against half a
million in Python), meant to start the application image itself with the devices stubbed.
Build and run: `cc -O2 -o tools/sh/sh3emu tools/sh/sh3emu.c`, then
`tools/sh/sh3emu B00306710.XBD.decoded.bin --max 500000000`; it prints the serial output,
and at the stop the registers, the last branches and every device register the software
touched. Tests (need a C compiler, no firmware): `cd tools/sh && python3 -m unittest
test_sh3emu`; they compare it instruction by instruction with `sh_consumer_machine.py`.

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
