# tools/

## sh/

`sh_consumer_machine.py` is a small, fail-closed SuperH integer interpreter
(no devices or interrupts), written from the Renesas manual. Use it to run
one firmware routine on chosen inputs, e.g. to check how the firmware decodes
a field. Load the decoded image from `ntg1.firmware.decode_package(...)` at
`0x0C002000`. `rea_machine_acceleration.py` adds optional instruction
indexes. Tests: `cd tools/sh && python3 -m unittest test_sh_consumer_machine`.

For static work prefer REA → Rizin (see docs/ROADMAP.md, "Working rules").
