"""Tests of sh3emu.c: instruction by instruction against sh_consumer_machine.py (written
separately from the same manual), and the privileged parts (interrupts, exceptions, register
banks, SLEEP, the timer, serial output) on small hand-assembled programs.

    cd tools/sh && python3 -m unittest test_sh3emu

Needs a C compiler (cc, or $CC); skipped without one. No firmware is involved.
"""
import ctypes
import os
import random
import shutil
import subprocess
import tempfile
import unittest

import navbox
from sh_consumer_machine import Machine

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = 0x0C002000
SCRATCH = 0x0C100000
_LIB = None
_DIR = None


def library():
    global _LIB, _DIR
    if _LIB is None:
        cc = os.environ.get("CC") or shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
        if not cc:
            raise unittest.SkipTest("no C compiler")
        _DIR = tempfile.mkdtemp(prefix="sh3emu-")
        out = os.path.join(_DIR, "libsh3emu.so")
        subprocess.check_call([cc, "-O1", "-shared", "-fPIC", "-DSH3EMU_LIB", "-o", out, os.path.join(HERE, "sh3emu.c")])
        lib = ctypes.CDLL(out)
        lib.sh3_new.restype = ctypes.c_void_p
        lib.sh3_free.argtypes = [ctypes.c_void_p]
        lib.sh3_load.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32]
        lib.sh3_read.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32]
        lib.sh3_get.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.sh3_get.restype = ctypes.c_uint32
        lib.sh3_set.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32]
        lib.sh3_run.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        lib.sh3_message.argtypes = [ctypes.c_void_p]
        lib.sh3_message.restype = ctypes.c_char_p
        lib.sh3_interrupts.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.sh3_interrupts.restype = ctypes.c_uint64
        lib.sh3_console.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        lib.sh3_device_read.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int]
        lib.sh3_device_read.restype = ctypes.c_uint32
        lib.sh3_device_write.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        lib.sh3_dvd.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        lib.sh3_most_ring.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.sh3_most_receive.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        lib.sh3_most_sent.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        _LIB = lib
    return _LIB


def tearDownModule():
    if _DIR:
        shutil.rmtree(_DIR, ignore_errors=True)


PC, PR, SR, GBR, VBR, MACH, MACL, SSR, SPC = 16, 17, 18, 19, 20, 21, 22, 23, 24
LIMIT, BREAK, FATAL, DEADLOCK = 1, 2, 3, 4


class Cpu:
    def __init__(self):
        self.lib = library()
        self.m = self.lib.sh3_new()

    def __del__(self):
        self.lib.sh3_free(self.m)

    def load(self, address, data):
        assert self.lib.sh3_load(self.m, address, bytes(data), len(data)) == 0

    def read(self, address, length):
        buf = ctypes.create_string_buffer(length)
        assert self.lib.sh3_read(self.m, address, buf, length) == 0
        return buf.raw

    def word(self, address):
        return int.from_bytes(self.read(address, 4), "big")

    def get(self, reg):
        return self.lib.sh3_get(self.m, reg)

    def set(self, reg, value):
        self.lib.sh3_set(self.m, reg, value & 0xFFFFFFFF)

    def run(self, steps):
        return self.lib.sh3_run(self.m, steps)

    def message(self):
        return self.lib.sh3_message(self.m).decode()


class Asm:
    """Just enough of an assembler: 16-bit words, literals collected into a pool at the end."""

    def __init__(self, base):
        self.base, self.words, self.literals = base, [], []

    def w(self, *words):
        self.words.extend(words)
        return self

    def lit(self, reg, value):                      # mov.l @(disp,PC),Rreg
        self.literals.append((len(self.words), value))
        self.words.append(0xD000 | reg << 8)
        return self

    def here(self):
        return self.base + 2 * len(self.words)

    def code(self):
        words = list(self.words)
        if len(words) % 2:
            words.append(0x0009)
        pool = self.base + 2 * len(words)
        out = b""
        for k, (at, value) in enumerate(self.literals):
            pc = self.base + 2 * at
            disp = (pool + 4 * k - ((pc & ~3) + 4)) // 4
            assert 0 <= disp < 256
            words[at] |= disp
            out += value.to_bytes(4, "big")
        return b"".join(x.to_bytes(2, "big") for x in words) + out


class Differential(unittest.TestCase):
    """One instruction at a time on random state, compared with the Python interpreter."""

    def test_random_instructions(self):
        rng = random.Random(1213)
        compared = {}
        scratch_len = 0x400
        for trial in range(60000):
            op = rng.randrange(0xF000)
            image = op.to_bytes(2, "big") + b"\x00\x09" * 3 + rng.randbytes(8)
            scratch = rng.randbytes(scratch_len)
            regs = []
            for _ in range(16):
                kind = rng.randrange(6)
                if kind == 0:
                    regs.append(rng.getrandbits(32))
                elif kind == 1:
                    regs.append(rng.randrange(0, 64))
                elif kind == 2:
                    regs.append((-rng.randrange(1, 40)) & 0xFFFFFFFF)
                else:
                    regs.append(SCRATCH + 0x100 + 4 * rng.randrange(0, 0x80) + (rng.randrange(4) if kind == 5 else 0))
            flags = [rng.randrange(2) for _ in range(3)]
            pr, mach, macl = rng.getrandbits(32) & ~1, rng.getrandbits(32), rng.getrandbits(32)

            ref = Machine(image, BASE, [(0, len(image))])
            ref.memory.map(SCRATCH, scratch_len)
            for i, b in enumerate(scratch):
                ref.memory.regions[0][1][i] = b
            ref.r[:] = regs
            ref.t, ref.q, ref.m = flags
            ref.pr, ref.mach, ref.macl = pr, mach, macl
            try:
                next_pc = ref.instruction(BASE)
            except (ValueError, KeyError, IndexError, RecursionError):
                continue
            cpu = Cpu()
            cpu.load(BASE, image)
            cpu.load(SCRATCH, scratch)
            for i, v in enumerate(regs):
                cpu.set(i, v)
            cpu.set(SR, 0x700000F0 | flags[2] << 9 | flags[1] << 8 | flags[0])
            cpu.set(PR, pr), cpu.set(MACH, mach), cpu.set(MACL, macl)
            cpu.set(PC, BASE)
            stop = cpu.run(1)
            self.assertEqual(stop, LIMIT, "op %04x: %s" % (op, cpu.message()))
            sr = cpu.get(SR)
            got = ([cpu.get(i) for i in range(16)], sr & 1, sr >> 8 & 1, sr >> 9 & 1, cpu.get(PR), cpu.get(MACH),
                   cpu.get(MACL), cpu.get(PC), cpu.read(SCRATCH, scratch_len))
            want = ([v & 0xFFFFFFFF for v in ref.r], ref.t, ref.q, ref.m, ref.pr & 0xFFFFFFFF, ref.mach, ref.macl,
                    next_pc & 0xFFFFFFFF, bytes(ref.memory.regions[0][1]))
            self.assertEqual(got, want, "op %04x regs %s flags %s" % (op, ["%08x" % v for v in regs], flags))
            key = (op >> 12, op & 15)
            compared[key] = compared.get(key, 0) + 1
        self.assertGreater(sum(compared.values()), 25000)
        self.assertGreater(len(compared), 100)


class System(unittest.TestCase):
    def test_timer_interrupt_banks_and_rte(self):
        vbr, counter = 0x0C003000, 0x0C004000
        main = Asm(BASE)
        main.lit(0, vbr).w(0x402E)                          # ldc r0,vbr
        main.lit(1, 0xFFFFFEE2).lit(2, 0xF000).w(0x2121)    # IPRA: TMU0 at level 15
        main.lit(1, 0xFFFFFE94).w(0xE264, 0x2122, 0x1121)   # TCOR0 = TCNT0 = 100
        main.w(0xE020, 0x8114)                              # TCR0 = UNIE, clock/4
        main.w(0x6313, 0x73FE, 0xE001, 0x2300)              # TSTR = 1
        main.w(0xE677)                                      # mov #0x77,r6 (bank 1)
        main.lit(0, 0x40000000).w(0x400E)                   # ldc r0,sr: bank 0, interrupts open
        loop = main.here()
        main.w(0x7101, 0xAFFD, 0x0009)                      # add #1,r1 ; bra loop ; nop
        handler = Asm(vbr + 0x600)
        handler.lit(0, counter).w(0x6102, 0x7101, 0x2012)   # counter += 1
        handler.lit(2, 0xFFFFFFD8).w(0x6222, 0x1021)        # INTEVT -> counter+4
        handler.lit(2, 0xFFFFFE9C).w(0xE120, 0x2211)        # TCR0 = UNIE (clears UNF)
        handler.w(0x002B, 0x0009)                           # rte ; nop
        cpu = Cpu()
        cpu.load(BASE, main.code())
        cpu.load(vbr + 0x600, handler.code())
        cpu.set(PC, BASE)
        self.assertEqual(cpu.run(100000), LIMIT, cpu.message())
        ticks = cpu.word(counter)
        # one underflow every (100 + 1) * 4 peripheral clocks, one instruction per clock
        self.assertTrue(240 <= ticks <= 250, ticks)
        self.assertEqual(cpu.word(counter + 4), 0x400)
        self.assertEqual(cpu.lib.sh3_interrupts(cpu.m, 0), ticks)
        self.assertEqual(cpu.get(SR) & 0x700000F0, 0x40000000)
        self.assertGreater(cpu.get(1), 20000)               # the loop's r1, untouched by the handler's r1
        self.assertEqual(cpu.get(32 + 6), 0x77)             # bank 1's r6
        self.assertTrue(loop <= cpu.get(PC) < loop + 6)

    def test_analog_scan_interrupt(self):
        vbr, counter = 0x0C003000, 0x0C004000
        main = Asm(BASE)
        main.lit(0, vbr).w(0x402E)                          # ldc r0,vbr
        main.lit(1, 0xA400001A).w(0xE20E, 0x2121)           # IPRE: ADC at level 14
        main.lit(1, 0xA4000090).w(0xE273, 0x2120)           # ADCSR = ADIE, ADST, scan of inputs 0-3
        main.lit(0, 0x40000000).w(0x400E)                   # ldc r0,sr: interrupts open
        main.w(0x7101, 0xAFFD, 0x0009)                      # add #1,r1 ; bra . ; nop
        handler = Asm(vbr + 0x600)
        handler.lit(0, counter).w(0x6102, 0x7101, 0x2012)   # counter += 1
        handler.lit(2, 0xFFFFFFD8).w(0x6222, 0x1021)        # INTEVT -> counter+4
        handler.lit(2, 0xA4000000).w(0x6222, 0x1022)        # INTEVT2 -> counter+8
        handler.lit(2, 0xA4000084).w(0x6220, 0x622C, 0x1023)    # upper 8 bits of input 1 -> counter+12
        handler.lit(2, 0xA4000090).w(0xE113, 0x2210)        # ADCSR = 0x13: stop, clear ADF
        handler.w(0x002B, 0x0009)                           # rte ; nop
        cpu = Cpu()
        cpu.load(BASE, main.code())
        cpu.load(vbr + 0x600, handler.code())
        cpu.set(PC, BASE)
        self.assertEqual(cpu.run(20000), LIMIT, cpu.message())
        self.assertEqual(cpu.word(counter), 1)
        self.assertEqual(cpu.word(counter + 4), 0x220)      # the level, 14, as an IRL code
        self.assertEqual(cpu.word(counter + 8), 0x980)
        self.assertEqual(cpu.word(counter + 12), 0x80)      # inputs rest at mid-scale

    def test_trapa(self):
        vbr = 0x0C003000
        main = Asm(BASE)
        main.lit(0, vbr).w(0x402E, 0xC305, 0xE155, 0xAFFE, 0x0009)   # trapa #5 ; mov #0x55,r1 ; bra . ; nop
        handler = Asm(vbr + 0x100)
        handler.lit(0, 0xFFFFFFD0).w(0x6402, 0x5501, 0x002B, 0x0009)  # r4 = TRA, r5 = EXPEVT ; rte
        cpu = Cpu()
        cpu.load(BASE, main.code())
        cpu.load(vbr + 0x100, handler.code())
        cpu.set(PC, BASE)
        self.assertEqual(cpu.run(50), LIMIT, cpu.message())
        self.assertEqual((cpu.get(4), cpu.get(5), cpu.get(1)), (5 << 2, 0x160, 0x55))

    def test_delay_slots(self):
        # jsr @r1 with the slot changing r1; rts with the slot restoring pr
        main = Asm(BASE)
        main.lit(1, BASE + 0x40).w(0x410B, 0xE100, 0xE233, 0xAFFE, 0x0009)   # jsr @r1 ; mov #0,r1 ; mov #0x33,r2 ; bra .
        sub = Asm(BASE + 0x40)
        sub.w(0x4F22, 0xE344, 0x000B, 0x4F26)               # sts.l pr,@-r15 ; mov #0x44,r3 ; rts ; lds.l @r15+,pr
        cpu = Cpu()
        cpu.load(BASE, main.code())
        cpu.load(BASE + 0x40, sub.code())
        cpu.set(15, 0x0C010000)
        cpu.set(PC, BASE)
        self.assertEqual(cpu.run(20), LIMIT, cpu.message())
        self.assertEqual((cpu.get(1), cpu.get(2), cpu.get(3), cpu.get(15)), (0, 0x33, 0x44, 0x0C010000))

    def test_bt_s_uses_t_before_the_slot(self):
        main = Asm(BASE)
        main.w(0x0018, 0x8D02, 0x0008, 0xE111, 0x0009, 0xE222, 0xAFFE, 0x0009)   # sett ; bt/s +2 ; clrt ; ...
        cpu = Cpu()
        cpu.load(BASE, main.code())
        cpu.set(PC, BASE)
        self.assertEqual(cpu.run(10), LIMIT, cpu.message())
        self.assertEqual((cpu.get(1), cpu.get(2), cpu.get(SR) & 1), (0, 0x22, 0))

    def test_sleep_without_a_timer_is_reported(self):
        cpu = Cpu()
        cpu.load(BASE, bytes.fromhex("001b0009"))
        cpu.set(PC, BASE)
        self.assertEqual(cpu.run(10), DEADLOCK)

    def test_serial_output(self):
        out = []
        callback = ctypes.CFUNCTYPE(None, ctypes.c_int, ctypes.c_int)(lambda channel, c: out.append((channel, c)))
        main = Asm(BASE)
        main.lit(1, 0xA4000156).lit(2, 0xFFFFFE86)
        main.w(0xE048, 0x2100, 0xE069, 0x2200, 0xAFFE, 0x0009)   # 'H' to the SCIF, 'i' to the SCI
        cpu = Cpu()
        cpu.lib.sh3_console(cpu.m, callback)
        cpu.load(BASE, main.code())
        cpu.set(PC, BASE)
        self.assertEqual(cpu.run(10), LIMIT, cpu.message())
        self.assertEqual(out, [(2, ord("H")), (0, ord("i"))])

    def test_mac_l_and_division(self):
        # 64-bit accumulate, then 32/16 unsigned division by repeated div1
        data = 0x0C005000
        main = Asm(BASE)
        main.lit(1, data).lit(2, data + 4).w(0x0028, 0x021F, 0xAFFE, 0x0009)   # clrmac ; mac.l @r1+,@r2+
        cpu = Cpu()
        cpu.load(BASE, main.code())
        cpu.load(data, (0xFFFFFFFD).to_bytes(4, "big") + (7).to_bytes(4, "big"))
        cpu.set(PC, BASE)
        self.assertEqual(cpu.run(10), LIMIT, cpu.message())
        self.assertEqual((cpu.get(MACH), cpu.get(MACL)), (0xFFFFFFFF, (-21) & 0xFFFFFFFF))
        # r1 (dividend 32 bit) / r0 (divisor 16 bit): shll16 r0 ; div0u ; 16 x div1 r0,r1 ; rotcl r1 ; extu.w r1,r1
        div = Asm(BASE)
        div.w(0x4028, 0x0019, *([0x3104] * 16), 0x4124, 0x611D, 0xAFFE, 0x0009)
        cpu = Cpu()
        cpu.load(BASE, div.code())
        cpu.set(0, 357), cpu.set(1, 1000000)
        cpu.set(PC, BASE)
        self.assertEqual(cpu.run(30), LIMIT, cpu.message())
        self.assertEqual(cpu.get(1), 1000000 // 357)


FLASH = 0xA0000000
DVD = 0xB8300000
FLAGS, DATA, ERROR, COUNT, LOW, HIGH, COMMAND, WORDS = 0x90, 0xC0, 0xC4, 0xC8, 0xD0, 0xD4, 0xDC, 0x80


class Devices(unittest.TestCase):
    """The flash chip and the DVD drive behind the FPGA, register by register as the software uses them."""

    def setUp(self):
        self.cpu = Cpu()
        self.lib, self.m = self.cpu.lib, self.cpu.m

    def rd(self, address):
        return self.lib.sh3_device_read(self.m, address, 2)

    def wr(self, address, value):
        self.lib.sh3_device_write(self.m, address, 2, value)

    def unlock(self, command):
        self.wr(FLASH + 0xAAAA, 0xAA), self.wr(FLASH + 0x5554, 0x55), self.wr(FLASH + 0xAAAA, command)

    def test_flash_program_and_erase(self):
        at = FLASH + 0x10000
        self.assertEqual(self.rd(at), 0xFFFF)
        self.wr(at, 0x1234)                                 # without the command sequence: nothing
        self.assertEqual(self.rd(at), 0xFFFF)
        self.unlock(0xA0), self.wr(at, 0x1234)
        self.unlock(0xA0), self.wr(at + 0x10000, 0x5678)
        self.assertEqual(self.rd(at), 0x1234)
        self.unlock(0xA0), self.wr(at, 0xFF00)              # programming only clears bits
        self.assertEqual(self.rd(at), 0x1200)
        self.unlock(0x80), self.wr(FLASH + 0xAAAA, 0xAA), self.wr(FLASH + 0x5554, 0x55), self.wr(at + 0x400, 0x30)
        self.assertEqual(self.rd(at), 0xFFFF)               # that sector is erased
        self.assertEqual(self.rd(at + 0x10000), 0x5678)     # the next one is not

    def disc(self, sectors=40):
        path = os.path.join(_DIR, "disc.iso")
        self.image = b"".join(bytes((n * 7 + i * 3 + (i >> 8)) & 0xFF for i in range(2048)) for n in range(sectors))
        with open(path, "wb") as f:
            f.write(self.image)
        self.assertEqual(self.lib.sh3_dvd(self.m, path.encode(), 1), 0)

    def packet(self, *command, limit=0xFFFE):
        self.wr(DVD + LOW, limit & 0xFF), self.wr(DVD + HIGH, limit >> 8)
        self.wr(DVD + COMMAND, 0xA0)
        packet = bytes(command) + bytes(12 - len(command))
        for i in range(0, 12, 2):
            self.wr(DVD + DATA, packet[i] << 8 | packet[i + 1])
        return self.rd(DVD + COMMAND)                       # status; bit 15 says the value is there

    def fetch(self, words):
        """What the software does for each block: the count, one read to start the FPGA, then the words."""
        self.assertEqual(self.rd(DVD + FLAGS) & 1, 0)       # nothing waits before the count is set
        self.wr(DVD + WORDS, words)
        self.assertEqual(self.rd(DVD + DATA), 0)
        out = b""
        for _ in range(words):
            self.assertEqual(self.rd(DVD + FLAGS) & 1, 1)
            out += self.rd(DVD + DATA).to_bytes(2, "big")
        return out

    def test_drive_identifies_itself(self):
        self.assertEqual((self.rd(DVD + LOW), self.rd(DVD + HIGH)), (0x8014, 0x80EB))     # ATAPI signature
        self.wr(DVD + COMMAND, 0xA1)
        self.assertEqual(self.rd(DVD + COMMAND) & 0x80C9, 0x8048)                      # ready, data waits, no error
        data = self.fetch(256)
        model = bytes(data[54 + (i ^ 1)] for i in range(40)).decode().strip()
        self.assertEqual(model, "FJ-TEN DVD-ROM DV-01")
        self.assertEqual(self.rd(DVD + COMMAND) & 0x80C9, 0x8040)                      # all taken: no more data

    def test_drive_without_disc_and_disc_change(self):
        self.assertEqual(self.packet(0x00) & 0x8001, 0x8001)                           # TEST UNIT READY fails
        self.packet(0x03, 0, 0, 0, 18)
        sense = self.fetch(9)
        self.assertEqual((sense[2] & 15, sense[12]), (2, 0x3A))                        # not ready, no medium
        self.disc()
        self.assertEqual(self.packet(0x00) & 0x8001, 0x8001)                           # once: the disc was changed
        self.assertEqual(self.rd(DVD + ERROR) >> 4 & 15, 6)
        self.assertEqual(self.packet(0x00) & 0x8001, 0x8000)
        self.packet(0x25)                                                              # READ CAPACITY
        capacity = self.fetch(4)
        self.assertEqual((int.from_bytes(capacity[:4], "big"), int.from_bytes(capacity[4:], "big")), (39, 2048))

    def test_drive_reads_sectors_in_blocks(self):
        self.disc()
        self.packet(0x00)
        status = self.packet(0x28, 0, 0, 0, 0, 3, 0, 0, 5, limit=4096)                 # READ(10): 5 sectors from 3
        self.assertEqual(status & 0x80C9, 0x8048)
        out = b""
        for expect in (4096, 4096, 2048):                                              # whole sectors, at most the limit
            self.assertEqual((self.rd(DVD + LOW) & 0xFF) | (self.rd(DVD + HIGH) & 0xFF) << 8, expect)
            self.assertEqual(self.rd(DVD + COUNT) & 3, 2)                              # data, to the host
            out += self.fetch(expect // 2)
        self.assertEqual(out, self.image[3 * 2048:8 * 2048])                           # in the disc's byte order
        self.assertEqual(self.rd(DVD + COMMAND) & 0x80C9, 0x8040)
        self.assertEqual(self.packet(0x28, 0, 0, 0, 0, 39, 0, 0, 2) & 0x8001, 0x8001)  # past the end of the disc

    def test_dma_collects_a_block(self):
        self.disc()
        self.packet(0x00)
        self.packet(0x28, 0, 0, 0, 0, 9, 0, 0, 1)
        io = lambda address, value: self.lib.sh3_device_write(self.m, address, 4, value)
        io(0xA4000030, DVD + DATA), io(0xA4000034, SCRATCH), io(0xA4000038, 1024)       # channel 1: from, to, words
        self.lib.sh3_device_write(self.m, 0xA4000060, 2, 0x0301)                       # DMA on
        io(0xA400003C, 0x4009)                                                          # words, count the target up, go
        self.cpu.load(BASE, Asm(BASE).w(0xAFFE, 0x0009).code())                         # the CPU idles in a loop
        self.cpu.set(PC, BASE)
        self.assertEqual(self.cpu.run(10), LIMIT, self.cpu.message())
        self.assertEqual(self.cpu.read(SCRATCH, 4), bytes(4))                           # the FPGA has not been asked yet
        self.wr(DVD + WORDS, 1024)
        self.assertEqual(self.rd(DVD + DATA), 0)
        self.assertEqual(self.cpu.run(10), LIMIT, self.cpu.message())
        self.assertEqual(self.cpu.read(SCRATCH, 2048), self.image[9 * 2048:10 * 2048])
        self.assertEqual(self.lib.sh3_device_read(self.m, 0xA400003C, 4) & 2, 2)        # transfer end


MOST = 0xB8200080
M_DATA, M_HIGH, M_LOW, M_CONTROL = 0x0C, 0x14, 0x18, 0x24
XSR, MSGC, MSGS, NPR, CM2, MPR, SBC, XCMB, XTS = 0x81, 0x85, 0x86, 0x87, 0x8E, 0x90, 0x96, 0xC0, 0xD5
IE, RCMB = 0x88, 0xA0
I_ENA, I_ACK, I_SRC = 0xB8000000, 0xB8000004, 0xB8000008     # the FPGA's interrupt registers; bit 1: MOST control


class Transceiver(unittest.TestCase):
    """The MOST transceiver behind its FPGA port: what the software's network layer reads and writes."""

    def setUp(self):
        self.cpu = Cpu()
        self.lib, self.m = self.cpu.lib, self.cpu.m

    def at(self, register):
        self.lib.sh3_device_write(self.m, MOST + M_HIGH, 2, register >> 8)
        self.lib.sh3_device_write(self.m, MOST + M_LOW, 2, register & 0xFF)
        self.lib.sh3_device_write(self.m, MOST + M_CONTROL, 2, 0x10)

    def get(self, register, count=1):
        self.at(register)
        values = [self.lib.sh3_device_read(self.m, MOST + M_DATA, 2) for _ in range(count)]
        return values[0] if count == 1 else values

    def put(self, register, *values):
        self.at(register)
        for v in values:
            self.lib.sh3_device_write(self.m, MOST + M_DATA, 2, v)

    def test_after_reset(self):
        revision = self.get(XCMB + 4, 3)
        self.assertNotEqual(revision, [0, 0, 0])                    # zeros: "ERROR in chip revision"
        self.assertEqual(self.get(MSGS), 0x04)                      # power-on
        self.put(MSGC, 0x04)                                        # the software resets that bit
        self.assertEqual(self.get(MSGS), 0)
        self.put(MSGS, 0xFF)                                        # the status itself is read only
        self.assertEqual(self.get(MSGS), 0)

    def test_registers_keep_values_and_the_pointer_counts_up(self):
        self.put(0x8A, 0x01, 0x70)                                  # node address, two bytes in one access
        self.assertEqual(self.get(0x8A, 2), [0x01, 0x70])
        self.put(MSGC, 0x40)                                        # receive buffer enable stays, commands do not
        self.assertEqual(self.get(MSGC), 0x40)
        self.put(MSGC, 0x41)
        self.assertEqual(self.get(MSGC), 0x40)

    def test_ring_off_no_light(self):
        self.put(CM2, 0x00), self.put(XSR, 0x63)
        self.assertEqual(self.get(CM2) & 0x40, 0)                   # no activity at the receiver
        self.assertEqual(self.get(SBC), 0)
        self.assertEqual(self.get(XSR), 0x63)
        self.put(XCMB, 0, 0, 0x01, 0x00, 1, 2, 3)
        self.put(MSGC, 0x80)                                        # send: nobody takes it
        self.assertEqual(self.get(MSGS) & 0x42, 0x02)               # finished, not delivered
        self.assertEqual(self.get(XTS), 0x00)

    def test_ring_on_light_lock_and_a_delivered_message(self):
        self.lib.sh3_most_ring(self.m, 1)
        self.put(XSR, 0x63)
        self.assertEqual(self.get(CM2) & 0x40, 0x40)                # activity
        self.assertEqual(self.get(XSR) & 0x01, 0)                   # no lock error; the masks stay
        self.assertEqual(self.get(XSR) & 0x60, 0x60)
        self.assertGreater(self.get(SBC), 5)                        # the timing master's bandwidth value
        self.assertEqual((self.get(NPR), self.get(MPR)), (1, 2))    # second of two nodes
        self.put(XCMB, 0, 0, 0x01, 0x00, 1, 2, 3)
        self.put(MSGC, 0x80)
        self.assertEqual(self.get(MSGS) & 0x42, 0x42)               # finished and delivered
        self.assertEqual(self.get(XTS), 0x10)
        self.put(MSGC, 0x02)                                        # the software acknowledges
        self.assertEqual(self.get(MSGS) & 0x02, 0)

    def test_sent_messages_can_be_taken(self):
        out = ctypes.create_string_buffer(21)
        self.assertEqual(self.lib.sh3_most_sent(self.m, out), 0)
        self.lib.sh3_most_ring(self.m, 1)
        for first in (0x11, 0x22):
            self.put(XCMB, 0, 0, 0x01, 0x00, first, 2, 3)
            self.put(MSGC, 0x80)
        self.assertEqual(self.lib.sh3_most_sent(self.m, out), 1)
        self.assertEqual(out.raw[:7], bytes([0, 0, 0x01, 0x00, 0x11, 2, 3]))        # oldest first
        self.assertEqual(self.lib.sh3_most_sent(self.m, out), 1)
        self.assertEqual(out.raw[4], 0x22)
        self.assertEqual(self.lib.sh3_most_sent(self.m, out), 0)

    def test_received_messages_wait_for_the_buffer(self):
        one, two = bytes(range(1, 21)), bytes(range(101, 121))
        self.put(IE, 0x01)                                          # interrupt on a received message
        self.assertEqual(self.lib.sh3_most_receive(self.m, one), 0)
        self.assertEqual(self.get(MSGS) & 0x01, 0)                  # no ring: nothing arrives
        self.lib.sh3_most_ring(self.m, 1)
        self.assertEqual(self.lib.sh3_most_receive(self.m, two), 0)
        self.assertEqual(self.get(MSGS) & 0x01, 0x01)
        self.assertEqual(bytes(self.get(RCMB, 20)), one)
        self.assertEqual(self.lib.sh3_device_read(self.m, I_SRC, 2) & 0x02, 0x02)   # the chip's line, as the FPGA shows it
        self.put(MSGC, 0x01)                                        # the software takes the message ...
        self.assertEqual(self.get(MSGS) & 0x01, 0)
        self.assertEqual(self.lib.sh3_device_read(self.m, I_SRC, 2) & 0x02, 0)
        self.assertEqual(bytes(self.get(RCMB, 20)), one)            # ... and the buffer keeps it
        self.put(MSGC, 0x40)                                        # until the buffer is given back
        self.assertEqual(self.get(MSGS) & 0x01, 0x01)
        self.assertEqual(bytes(self.get(RCMB, 20)), two)

    def counting(self):
        """The processor on a loop, with a handler that counts the interrupts at 0x0C004000, keeps the last one's
        event at 0x0C004004 and has the FPGA forget the edge."""
        vbr, counter = 0x0C003000, 0x0C004000
        main = Asm(BASE)
        main.lit(0, vbr).w(0x402E)                          # ldc r0,vbr
        main.lit(0, 0x40000000).w(0x400E)                   # ldc r0,sr: interrupts open
        main.w(0x7101, 0xAFFD, 0x0009)                      # add #1,r1 ; bra ; nop
        handler = Asm(vbr + 0x600)
        handler.lit(0, counter).w(0x6102, 0x7101, 0x2012)   # counter += 1
        handler.lit(2, 0xFFFFFFD8).w(0x6222, 0x1021)        # INTEVT -> counter+4
        handler.lit(2, I_ACK).w(0xE102, 0x2211)             # the FPGA forgets the edge
        handler.w(0x002B, 0x0009)                           # rte ; nop
        cpu = self.cpu
        cpu.load(BASE, main.code())
        cpu.load(vbr + 0x600, handler.code())
        cpu.set(PC, BASE)
        self.lib.sh3_most_ring(self.m, 1)
        self.put(IE, 0x01)
        return cpu, counter

    def test_a_received_message_interrupts_once_at_level_9(self):
        cpu, counter = self.counting()
        self.lib.sh3_most_receive(self.m, bytes(20))
        self.assertEqual(cpu.run(1000), LIMIT, cpu.message())
        self.assertEqual(cpu.word(counter), 0)              # not let through by the FPGA
        self.lib.sh3_device_write(self.m, I_ENA, 2, 0x02)
        self.assertEqual(cpu.run(1000), LIMIT, cpu.message())
        self.assertEqual(cpu.word(counter), 1)              # the line stays active, the edge counts once
        self.assertEqual(cpu.word(counter + 4), 0x2C0)      # IRL level 9
        self.lib.sh3_most_receive(self.m, bytes(20))
        self.put(MSGC, 0x01)
        self.assertEqual(cpu.run(1000), LIMIT, cpu.message())
        self.assertEqual(cpu.word(counter), 1)
        self.put(MSGC, 0x40)                                # buffer free: the second message, a new edge
        self.assertEqual(cpu.run(1000), LIMIT, cpu.message())
        self.assertEqual(cpu.word(counter), 2)

    def test_each_waiting_message_is_an_edge(self):
        """The software has the FPGA forget the edge, then takes the message and gives the buffer back in one write.
        With the next message in the buffer within that write the line stayed up, and it was never told again."""
        cpu, counter = self.counting()
        self.lib.sh3_device_write(self.m, I_ENA, 2, 0x02)
        for n in range(1, 4):
            self.assertEqual(self.lib.sh3_most_receive(self.m, bytes([n] * 20)), 0)
        for n in range(1, 4):
            self.assertEqual(cpu.run(1000), LIMIT, cpu.message())
            self.assertEqual((cpu.word(counter), bytes(self.get(RCMB, 20))), (n, bytes([n] * 20)))
            self.put(MSGC, 0x41)
        self.assertEqual(self.get(MSGS) & 0x01, 0)          # nothing more
        self.assertEqual(cpu.run(1000), LIMIT, cpu.message())
        self.assertEqual(cpu.word(counter), 3)


class HeadUnit(unittest.TestCase):
    """navbox.py's side of the MOST network: how messages and their contents are packed. No firmware needed."""

    def test_a_long_message_travels_in_segments(self):
        data = bytes(range(100, 130))
        parts = navbox.Message(0x0100, 0x52, 0, 0x260, 2, data).segments()
        self.assertEqual([p.tel_id for p in parts], [1, 2, 3])              # first, middle, last
        self.assertEqual([p.data[0] for p in parts], [0, 1, 2])             # the counter byte
        back = [navbox.Message.decode(0x0100, 0, p.body()) for p in parts]
        self.assertEqual(b"".join(p.data[1:] for p in back), data)
        self.assertEqual((back[0].fblock, back[0].inst, back[0].fkt, back[0].op), (0x52, 0, 0x260, 2))
        short = navbox.Message(0x0100, 0x01, 1, 0x000, 1, b"\x01\x02")
        self.assertEqual(short.segments(), [short])
        self.assertEqual(short.body(), bytes([0x01, 0x01, 0x00, 0x01, 0x02, 0x01, 0x02]).ljust(17, b"\0"))

    def test_function_lists(self):
        # present from 0 up to 002, absent up to 100, present up to 102, absent from there
        self.assertEqual(navbox.function_ids(bytes.fromhex("002100102000")), [0, 1, 0x100, 0x101])

    def test_location_descriptions(self):
        packed = navbox.location((1, "CZ"), (2, "PRAHA"))
        self.assertEqual(packed, bytes.fromhex("00000002" "0001" "0101" "435a00" "0002" "0101" "505241484100"))
        self.assertEqual(navbox.read_location(b"\xee" + packed + b"\xee", 1), ([(1, b"CZ"), (2, b"PRAHA")], 1 + len(packed)))
        self.assertEqual(navbox.location(), bytes(4))

    def test_routes_are_read_from_the_guidance_trace(self):
        lines = ["[irda/3] ~KDV WI 4 wid=11 fid=3 ws=OK vf=0x0 i.len=12345 i.eta=1 i.etari=2 i.tw=7",
                 "[irda/3] ~KDV WP abc", "[irda/3] ~KDV WE twids=7 sum=0badcafe",
                 "[irda/3] ~KDV WI 4 wid=14 fid=3 ws=OK vf=0x0 i.len=12400 i.eta=1 i.etari=2 i.tw=30",
                 "[irda/3] ~KDV WE twids=29 sum=00000000"]                  # does not close the second one
        self.assertEqual(navbox.routes_in(lines), [dict(id=11, state="OK", metres=12345, links=7, checksum="0badcafe")])


if __name__ == "__main__":
    unittest.main()
