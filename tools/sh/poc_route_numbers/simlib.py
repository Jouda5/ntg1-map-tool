# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""simlib.py: the simulator library with two more calls (flash read-back and the flash write counters).
The C source is copied from tools/sh to a temp folder and extended there; tools/sh stays unchanged."""
import ctypes, glob, os, shutil, sys, tempfile
import _paths
SH = _paths.SH
import navbox
EXTRA = r"""
int sh3_flash_read(Machine *m, uint32_t offset, uint8_t *out, uint32_t length)
{ if ((uint64_t)offset + length > FLASH_SIZE) return -1; memcpy(out, m->flash + offset, length); return 0; }
uint32_t sh3_flash_programs(Machine *m) { return m->flash_programs; }
uint32_t sh3_flash_erases(Machine *m) { return m->flash_erases; }
"""
def lib():
    d = tempfile.mkdtemp(prefix="simlib-")
    for p in glob.glob(SH + "/*.c") + glob.glob(SH + "/*.h"):
        shutil.copy(p, d)
    src = open(os.path.join(d, "sh3emu.c")).read()
    old = '    fatal(m, "execution outside RAM at %08x", pc);'
    assert old in src                      # also run code in the flash (area 0), for the start-up stubs
    src = src.replace(old, '    if ((pc & 0x1C000000u) == 0 && pc < 0xE0000000u && !(pc & 1)) { const uint8_t *p = m->flash + (pc & (FLASH_SIZE - 1)); return (uint32_t)(p[0] << 8 | p[1]); }\n' + old)
    open(os.path.join(d, "sh3emu.c"), "w").write(src + EXTRA)
    here = navbox.HERE; navbox.HERE = d
    try: l = navbox.build(d)
    finally: navbox.HERE = here
    l.sh3_flash_read.argtypes, l.sh3_flash_read.restype = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32], ctypes.c_int
    for n in ("sh3_flash_programs", "sh3_flash_erases"):
        getattr(l, n).argtypes, getattr(l, n).restype = [ctypes.c_void_p], ctypes.c_uint32
    return l
def flash(box, offset=0, length=0x400000):
    out = ctypes.create_string_buffer(length)
    assert box.lib.sh3_flash_read(box.m, offset, out, length) == 0
    return out.raw
