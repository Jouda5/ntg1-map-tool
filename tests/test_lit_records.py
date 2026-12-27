"""LIT record decoder: the TTD schema interpreter (ntg1/lit_records.py)."""
from __future__ import annotations

import gc
import unittest

from tests.support import require_iso, member_range, member

from ntg1.lit import LitError, LitFile, TokenTable
from ntg1.lit_records import (Interpreter, Ref, Schema, Struct, decode_block, decode_block_interpreted,
                              house_numbers, iter_names, sharing, EV_END, _decode_compiled)

LIT = "ED722a.LIT"
DIRECTORY_END = 0x1FF8 + 44401 * 6


def ins(op, dest=0, fid=0, sub=0, a=0, b=0, mask=0, value=0):
    return [op, dest, fid, sub, a, b, mask >> 16, mask & 0xFFFF, value >> 16, value & 0xFFFF]


def schema(*instructions) -> Schema:
    words = [0, 10, 0, 0, 10, 10 * (len(instructions) + 1), 0, 0, 0, 0]
    for i in instructions:
        words += i
    return Schema(words)


# A small format in the style of the real one: block header, dispatcher, one record type, end marker.
MINI = schema(
    ins(0x10),                                    # 1  block header
    ins(0x26, dest=3),                            # 2  u8 -> coordinate bits
    ins(0x11, a=40),                              # 3  END -> dispatcher (instruction 4)
    ins(0x10),                                    # 4  dispatcher
    ins(0x26, dest=4),                            # 5  u8 -> flags
    ins(0x8C0, a=90, mask=0x80, value=0x00),      # 6  GOTO record if bit 7 clear
    ins(0x8C0, a=230, mask=0xFF, value=0x80),     # 7  GOTO end marker
    ins(0xC3),                                    # 8  TRAP
    ins(0x10, fid=9),                             # 9  record type 9
    ins(0x4026, dest=4),                          # 10 header byte (skipped after GOTO)
    ins(0x25, fid=1),                             # 11 uvar
    ins(0x20, fid=2),                             # 12 svar
    ins(0x41, fid=3),                             # 13 ref
    ins(0x41, fid=3, sub=1),                      # 14 ref
    ins(0x40, fid=4),                             # 15 coord
    ins(0x881, fid=6, a=4, b=2, mask=0x40, value=0x40),   # 16 bits, only if bit 6
    ins(0xC81, fid=7, a=4, b=2, mask=0x40, value=0x40),   # 17 bits, only if not bit 6
    ins(0x2026, dest=9),                          # 18 peek u8 -> blob length
    ins(0x26, dest=8),                            # 19 u8 -> repeat count
    ins(0xA2, fid=16),                            # 20 REPEAT
    ins(0x1025, fid=5),                           # 21 uvar, accumulate
    ins(0x11, a=40),                              # 22 END -> dispatcher
    ins(0x10, fid=128),                           # 23 end marker
    ins(0x4026, dest=4),
    ins(0x11),
)


def outcome(decode, data):
    try:
        return decode(MINI, data, 7), None
    except (LitError, IndexError) as e:
        return None, (type(e), str(e))


class CompiledTests(unittest.TestCase):
    """The functions ``lit_compiled`` writes give what the interpreter gives."""

    DATA = bytes([12, 0x41, 0xFC, 0x01, 0x02, 0x84, 0xFF, 0xFE, 0xFC, 0x00, 0x05, 0xE0, 0x12, 0x34, 0xFF,
                  0x10, 0x20, 0x35, 0x02, 0x07, 0x03, 0x80])

    def test_the_block_is_read_by_the_compiled_functions(self):
        self.assertEqual(_decode_compiled(MINI, self.DATA, 7), decode_block_interpreted(MINI, self.DATA, 7))
        with sharing():
            self.assertEqual(_decode_compiled(MINI, self.DATA, 7), decode_block_interpreted(MINI, self.DATA, 7))

    def test_the_collector_is_left_as_it_was(self):
        self.addCleanup(gc.enable if gc.isenabled() else gc.disable)
        for switch, on in ((gc.enable, True), (gc.disable, False)):
            switch()
            decode_block(MINI, self.DATA, 7)
            self.assertIs(gc.isenabled(), on)
            self.assertRaises(LitError, decode_block, MINI, self.DATA[:-1], 7)
            self.assertIs(gc.isenabled(), on)

    def test_every_changed_byte_and_every_cut(self):
        data = self.DATA
        changed = [data[:i] + bytes((b,)) + data[i + 1:] for i in range(len(data)) for b in range(256)]
        for bad in changed + [data[:n] for n in range(len(data))] + [data + b"\x80"]:
            self.assertEqual(outcome(decode_block, bad), outcome(decode_block_interpreted, bad), bad.hex())


class UnusualSchemaTests(unittest.TestCase):
    """Schemas no disc has, where the compiled code once read another block."""

    def check(self, dispatcher, record, data):
        start = 9 + len(dispatcher)                     # the record's BEGIN
        s = schema(ins(0x10), ins(0x26, dest=3), ins(0x11, a=40),
                   ins(0x10), ins(0x26, dest=4), *dispatcher,
                   ins(0x8C0, a=start * 10, mask=0x80, value=0),
                   ins(0x8C0, a=(start + len(record) + 2) * 10, mask=0x80, value=0x80), ins(0xC3),
                   ins(0x10, fid=9), *record, ins(0x11, a=40),
                   ins(0x10, fid=128), ins(0x4026, dest=4), ins(0x11))
        self.assertEqual(decode_block(s, data), decode_block_interpreted(s, data))

    def test_a_disabled_endloop(self):
        self.check([], [ins(0x26, dest=1), ins(0xA0),
                        ins(0x80, fid=1), ins(0x80A1), ins(0x80, fid=2)], bytes([8, 0, 2, 0x80]))

    def test_a_repeat_count_set_by_the_dispatcher(self):
        self.check([ins(0x26, dest=8)], [ins(0x65, fid=4)], bytes([8, 0, 3, 0x80, 0]))

    def test_a_repeat_index_read_by_the_dispatcher(self):
        self.check([ins(0x863, dest=5, mask=1, value=1)],
                   [ins(0x26, dest=8), ins(0x81, fid=1, a=8, b=8), ins(0xA2, fid=16)], bytes([8, 0, 2, 1, 0, 0x80]))


class InterpreterTests(unittest.TestCase):
    def test_mini_format(self):
        data = bytes([12,                         # header: 12-bit coordinates
                      0x41,                       # record, flags 0x41
                      0xFC, 0x01, 0x02,           # uvar 0x0102
                      0x84, 0xFF, 0xFE,           # svar -2 (two bytes)
                      0xFC, 0x00, 0x05,           # ref: own block, entry 5
                      0xE0, 0x12, 0x34, 0xFF,     # ref: block 0x1234, entry 5 - 1
                      0x10, 0x20, 0x35,           # coord (0x510, 0x320)
                      0x02,                       # peeked, then repeat count 2
                      0x07, 0x03,                 # accumulated: 7, 10
                      0x80])                      # end marker
        block = decode_block(MINI, data, index=7)
        self.assertEqual((block.coord_bits, len(block.records)), (12, 2))
        rec = block.records[0]
        self.assertEqual((rec.type, rec.entry, block.records[1].type, block.records[1].entry), (9, 0, 128, 3))
        self.assertEqual(rec.get(1), 0x0102)
        self.assertEqual(rec.get(2), -2)
        self.assertEqual(rec.get(3), Ref(7, 5))
        self.assertEqual(rec.get(3, 1), Ref(0x1234, 4))
        self.assertEqual(rec.get(4), (0x510, 0x320))
        self.assertEqual(rec.get(6), 0)           # (flags >> 4) & 3 with flags 0x41
        self.assertIsNone(rec.get(7))
        self.assertEqual([rec.get(5, item=i) for i in range(2)], [7, 10])

    def test_references(self):
        prog = schema(ins(0x10), ins(0x41, fid=3), ins(0x41, fid=3), ins(0x41, fid=3), ins(0x41, fid=3),
                      ins(0x41, fid=3), ins(0x41, fid=3), ins(0x41, fid=3), ins(0x11))
        data = bytes([0xFC, 0x00, 0x09,           # own block, entry 9
                      0x03,                       # entry + 3
                      0xEC, 0xFE,                 # own block, entry - 2
                      0x82, 0x01,                 # block + 2, entry + 1
                      0xA1, 0x00,                 # block - 1
                      0xCF, 0xFF, 0x00,           # block + (-1)
                      0xFF])                      # none
        vm = Interpreter(prog, data, block=100)
        refs = []
        while True:
            ev = vm.step()
            if ev[0] == EV_END:
                break
            refs.append(ev[3])
        self.assertEqual(refs, [(100, 9), (100, 12), (100, 10), (102, 11), (101, 11), (100, 11), (-1, -1)])
        self.assertFalse(Ref(-1, -1))

    def test_next_id_rolls_over_to_the_next_block(self):
        prog = schema(ins(0x10), ins(0x27, fid=70), ins(0x11, a=40),          # header: u16 entry count
                      ins(0x10), ins(0x26, dest=4),
                      ins(0x8C0, a=90, mask=0xFF, value=0x01), ins(0x8C0, a=120, mask=0xFF, value=0x80), ins(0xC3),
                      ins(0x10, fid=6), ins(0x65, fid=87), ins(0x11, a=40),       # record: next_id
                      ins(0x10, fid=128), ins(0x11))
        block = decode_block(prog, bytes([0, 2, 0x01, 0x01, 0x80]), index=9)
        self.assertEqual([r.get(87) for r in block.records[:2]], [Ref(9, 1), Ref(10, 0)])

    def test_house_numbers(self):
        def item(v):
            from ntg1.lit_records import Field
            return [Field(139, 0, 0), Field(515, 0, v)]
        numbers = Struct(4098, [], [item(v) for v in (4, 20, 10, 1, 25, 3, 7, 2)])
        self.assertEqual(house_numbers(numbers), [(1, 1, 1), (5, 5, 1), (5, 7, 2), (12, 18, 2), (1, 3, 1)])


class LitRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        size = member(LIT).size
        head = member_range(LIT, 0, DIRECTORY_END)

        def read(off: int, n: int) -> bytes:
            if off + n <= len(head):
                return head[off:off + n]
            return member_range(LIT, off, n)
        cls.lit = LitFile(read, size)
        cls.cache = {}

    def test_schema(self):
        s = self.lit.schema()
        self.assertEqual((s.size, s.count), (10, 390))
        types = s.types()
        self.assertEqual(sorted(types), [1, 2, 3, 4, 5, 6, 7, 16, 18, 24, 32, 33, 34, 35, 36, 37,
                                         48, 49, 50, 51, 52, 128, 4097, 4098, 4099])
        self.assertEqual((types[48], types[7], types[128]), (283, 339, 353))
        text = "\n".join(s.disassemble())
        self.assertIn(" 20  GOTO @339   [if (flags & 0x80) == 0x0]", text)
        self.assertIn("296  text  field 59", text)

    def test_header_and_tokens_match_the_direct_parser(self):
        for index in (0, 20265, 44400):
            data = self.lit.block(index)
            block = self.lit.decode_block(index)
            direct = TokenTable.parse(data)
            self.assertEqual(block.tokens.codes, direct.codes)
            self.assertEqual(block.tokens.end, direct.end)
            self.assertEqual(block.entry_count, sum(1 + len(r.items) for r in block.records) - 1)
            self.assertEqual(block.records[-1].type, 128)

    def test_vatican_poi_index(self):
        block = self.lit.decode_block(44400)
        self.assertEqual((block.entry_count, block.shift, block.coord_bits, len(block.records)), (87, 5, 24, 35))
        root, categories = block.records[0], block.records[1]
        self.assertEqual((root.type, root.get(73, item=0), root.get(60, item=0)), (51, 2, Ref(44400, 2)))
        self.assertEqual([categories.get(73, item=i) for i in range(6)], [7, 10, 13, 34, 40, 74])
        self.assertIs(block.entry(2)[0], categories)
        names = [n for r in block.records if r.type == 48 for n in block.names(r)]
        for name in ("CAPPELLA SISTINA", "MUSEI VATICANI", "PINACOTECA VATICANA", "BASILICA DI SAN PIETRO"):
            self.assertIn(name, names)

    def test_vatican_country(self):
        block = self.lit.decode_block(20265)
        country = block.records[0]
        self.assertEqual((country.type, country.get(513), country.all(55)), (2, 19, [b"VA", b"VAT"]))
        towns = list(iter_names(self.lit, country.get(54, 4), self.cache))
        self.assertEqual([t[0] for t in towns], ["CITE DU VATICAN", "CITTA DEL VATICANO", "CIUDAD DEL VATICANO",
                                                 "VATICAN CITY", "VATIKANSTADT"])
        _, town, _ = self.lit.resolve(towns[0][1], self.cache)
        self.assertEqual((town.type, town.get(54, 16)), (3, Ref(44400, 0)))     # its POI index
        self.assertEqual([town.get(73, item=i) for i in range(len(town.items))], [7, 10, 13, 34, 40, 74])
        streets = {name: ref for name, ref, *_ in iter_names(self.lit, town.get(54, 7), self.cache)}
        self.assertEqual(len(streets), 43)
        _, street, _ = self.lit.resolve(streets["CENTRO DEL BOSCO, VIALE"], self.cache)
        lon, lat = block.lonlat(street.get(34))
        self.assertEqual(street.type, 7)
        self.assertAlmostEqual(lon, 12.4493, places=3)       # the Vatican Gardens
        self.assertAlmostEqual(lat, 41.9038, places=3)

    def test_monaco_streets_and_house_numbers(self):
        block = self.lit.decode_block(12916)
        town = block.entry(10)[0]
        self.assertEqual(town.type, 3)
        streets = {name: ref for name, ref, *_ in iter_names(self.lit, town.get(54, 7), self.cache)}
        self.assertEqual(len(streets), 153)                   # the letter index's own count
        monte_carlo = block.entry(1240)[0]
        more = {name: ref for name, ref, *_ in iter_names(self.lit, monte_carlo.get(54, 7), self.cache)}
        self.assertEqual(len(more), 110)
        _, casino, _ = self.lit.resolve(more["CASINO, PLACE DU"], self.cache)
        lon, lat = block.lonlat(casino.get(34))
        self.assertAlmostEqual(lon, 7.4275, places=3)
        self.assertAlmostEqual(lat, 43.7396, places=3)
        _, grimaldi, _ = self.lit.resolve(streets["GRIMALDI, RUE"], self.cache)
        ranges = house_numbers(grimaldi.get(52))
        self.assertEqual(ranges[:7], [(1, 1, 1), (2, 2, 1), (3, 3, 1), (5, 5, 1), (5, 7, 2), (8, 8, 1), (9, 15, 2)])
        self.assertEqual(ranges[-1], (49, 49, 1))


if __name__ == "__main__":
    unittest.main()
