# tools/

## sh/

`sh_consumer_machine.py` is a small, fail-closed SuperH integer interpreter
(no devices or interrupts), written from the Renesas manual. Use it to run
one firmware routine on chosen inputs, e.g. to check how the firmware decodes
a field. Load the decoded image from `ntg1.firmware.decode_package(...)` at
`0x0C002000`. `rea_machine_acceleration.py` adds optional instruction
indexes. Tests: `cd tools/sh && python3 -m unittest test_sh_consumer_machine`.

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
