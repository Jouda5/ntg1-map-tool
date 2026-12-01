import unittest
from sh_consumer_machine import Machine, Memory


def cpu(*words):
    image = b''.join(w.to_bytes(2, 'big') for w in words)
    return Machine(image, 0x1000, [(0, len(image))])


class ConsumerMachineTests(unittest.TestCase):
    def test_negc_borrow_and_same_register(self):
        for value,flag,expected,borrow in [(0,0,0,0),(0,1,0xffffffff,1),
            (0xffffffff,1,0,1),(0x80000000,0,0x80000000,1)]:
            m=cpu(0x611a)
            m.r[1],m.t=value,flag
            m.instruction(0x1000)
            self.assertEqual((m.r[1],m.t),(expected,borrow))

    def test_decrement_test_wrap_and_swaps(self):
        for value,expected,flag in [(0,0xffffffff,0),(1,0,1),(2,1,0)]:
            m=cpu(0x4110)
            m.r[1],m.t=value,1-flag
            m.instruction(0x1000)
            self.assertEqual((m.r[1],m.t),(expected,flag))
        m=cpu(0x6128,0x6329)
        m.r[2],m.t=0x12345678,1
        m.instruction(0x1000)
        m.instruction(0x1002)
        self.assertEqual((m.r[1],m.r[2],m.r[3],m.t),
                         (0x12347856,0x12345678,0x56781234,1))

    def test_signed_double_product_matches_manual_and_boundary_words(self):
        for a,b,high,low in [(0xfffffffe,0x5555,0xffffffff,0xffff5556),
                              (0x80000000,0x80000000,0x40000000,0),
                              (0x7fffffff,0x7fffffff,0x3fffffff,1),
                              (0xffffffff,0xffffffff,0,1)]:
            m=cpu(0x312d)
            m.r[1],m.r[2],m.t=a,b,1
            m.instruction(0x1000)
            self.assertEqual((m.mach,m.macl,m.t),(high,low,1))

    def test_unsigned_division_steps_match_exact_integer_quotient(self):
        # Renesas unsigned division sequence, exercising DIV1's Q/M/T state.
        m = cpu(0x0019, 0x4224, 0x3104)
        values = (0, 1, 2, 7, 65535, 65536, 0x7fffffff, 0x80000000, 0xffffffff)
        for dividend in values:
            for divisor in values[1:]:
                m.r[0], m.r[1], m.r[2] = divisor, 0, dividend
                m.q, m.m, m.t = 1, 1, 1
                m.instruction(0x1000)
                for _ in range(32):
                    m.instruction(0x1002)
                    m.instruction(0x1004)
                m.instruction(0x1002)
                self.assertEqual(m.r[2], dividend//divisor)
                self.assertEqual(m.m, 0)

    def test_rotations_distinguish_old_carry_from_high_bit(self):
        for word, value, flag, expected, expected_t in [
            (0x4124, 0x80000000, 0, 0, 1),
            (0x4124, 0, 1, 1, 0),
            (0x4125, 1, 0, 0, 1),
            (0x4125, 0, 1, 0x80000000, 0),
            (0x4104, 0x80000000, 0, 1, 1),
            (0x4104, 0, 1, 0, 0)]:
            m = cpu(word)
            m.r[1], m.t = value, flag
            m.instruction(0x1000)
            self.assertEqual((m.r[1], m.t), (expected, expected_t))

    def test_addc_subc_unsigned_carry_and_borrow(self):
        for word, a, b, flag, value, expected_t in [
            (0x312e, 0xffffffff, 0, 1, 0, 1),
            (0x312e, 0xffffffff, 1, 0, 0, 1),
            (0x312e, 1, 2, 1, 4, 0),
            (0x312a, 0, 0xffffffff, 1, 0, 1),
            (0x312a, 0, 0, 1, 0xffffffff, 1),
            (0x312a, 5, 2, 1, 2, 0)]:
            m = cpu(word)
            m.r[1], m.r[2], m.t = a, b, flag
            m.instruction(0x1000)
            self.assertEqual((m.r[1], m.t), (value, expected_t))
        m = cpu(0x311a, 0x0008)
        m.r[1], m.t = 0xffffffff, 1
        m.instruction(0x1000)
        self.assertEqual((m.r[1], m.t), (0xffffffff, 1))
        m.instruction(0x1002)
        self.assertEqual(m.t, 0)

    def test_wide_product_and_low_product_preserve_high_register(self):
        m = cpu(0x3125, 0x030a, 0x041a, 0x0127)
        m.r[1], m.r[2] = 0xffffffff, 0xfffffffe
        m.instruction(0x1000)
        m.instruction(0x1002)
        m.instruction(0x1004)
        self.assertEqual((m.r[3], m.r[4]), (0xfffffffd, 2))
        m.instruction(0x1006)
        self.assertEqual((m.mach, m.macl), (0xfffffffd, 2))

    def test_negate_extract_and_arithmetic_shift(self):
        m = cpu(0x612b, 0x212d, 0x4121)
        m.r[2], m.t = 0x80000000, 1
        m.instruction(0x1000)
        self.assertEqual((m.r[1], m.t), (0x80000000, 1))
        m.r[1], m.r[2] = 0x89abcdef, 0x01234567
        m.instruction(0x1002)
        self.assertEqual(m.r[1], 0x456789ab)
        m.r[1] = 0x80000001
        m.instruction(0x1004)
        self.assertEqual((m.r[1], m.t), (0xc0000000, 1))

    def test_mova_alignment_and_braf_target_before_slot(self):
        m = cpu(9, 0xc701, 0x0123, 0xe100, 9, 9)
        m.instruction(0x1002)
        self.assertEqual(m.r[0], 0x1008)
        m.r[1], m.pr = 0xfffffffc, 0xdeadbeef
        self.assertEqual(m.instruction(0x1004), 0x1004)
        self.assertEqual((m.r[1], m.pr), (0, 0xdeadbeef))

    def test_unsigned_word_multiply_ignores_high_words(self):
        m = cpu(0x212e, 0x031a)
        m.r[1], m.r[2] = 0x1234ffff, 0xdeadffff
        m.instruction(0x1000)
        m.instruction(0x1002)
        self.assertEqual(m.r[3], 0xfffe0001)

    def test_not_masks_word_and_preserves_flag_and_source(self):
        m = cpu(0x6127)
        m.r[2], m.t = 0x12345678, 1
        m.instruction(0x1000)
        self.assertEqual((m.r[1], m.r[2], m.t), (0xedcba987, 0x12345678, 1))

    def test_compare_nonnegative_and_movt_preserve_other_state(self):
        for value, expected in [(0, 1), (1, 1), (0x7fffffff, 1),
                                (0x80000000, 0), (0xffffffff, 0)]:
            m = cpu(0x4311, 0x0429)  # CMP/PZ R3; MOVT R4
            m.r[3], m.t = value, 1 - expected
            m.instruction(0x1000)
            m.instruction(0x1002)
            self.assertEqual((m.t, m.r[3], m.r[4]), (expected, value, expected))

    def test_explicit_runtime_overlay_preserves_source_bytes(self):
        source = bytes.fromhex('123456789abcdef0')
        mem = Memory(source, 0x1000)
        with self.assertRaises(ValueError):
            mem.write(0x1004, 4, 0)
        mem.map_overlay(0x1004, 4)
        self.assertEqual(mem.read(0x1004, 4), 0)
        mem.write(0x1004, 4, 0xfeedface)
        self.assertEqual(mem.read(0x1004, 4), 0xfeedface)
        self.assertEqual(mem.read(0x1000, 4), 0x12345678)
        self.assertEqual(mem.image, source)
        with self.assertRaises(ValueError):
            mem.read(0x1000, 8)
        with self.assertRaises(ValueError):
            mem.write(0x1000, 8, 0)
        for mapper in (mem.map, mem.map_overlay):
            with self.assertRaises(ValueError):
                mapper(0x1006, 4)

    def test_compare_positive_is_signed_and_preserves_register(self):
        for value, expected in [(0, 0), (1, 1), (0x7fffffff, 1),
                                (0x80000000, 0), (0xffffffff, 0)]:
            m = cpu(0x4315)  # CMP/PL R3
            m.r[3], m.t = value, 1 - expected
            self.assertEqual(m.instruction(0x1000), 0x1002)
            self.assertEqual((m.t, m.r[3]), (expected, value))

    def test_branch_decision_precedes_delay_slot_flag_change(self):
        m = cpu(0x8d02, 0x2118, 9, 9, 9)  # BT/S; TST R1,R1
        m.t, m.r[1] = 1, 1
        self.assertEqual(m.instruction(0x1000), 0x1008)
        self.assertEqual(m.t, 0)
        m.t, m.r[1] = 0, 0
        self.assertEqual(m.instruction(0x1000), 0x1004)
        self.assertEqual(m.t, 1)

    def test_sign_extended_immediate_compare(self):
        m = cpu(0x88ff)
        m.r[0] = 0xffffffff
        m.instruction(0x1000)
        self.assertEqual(m.t, 1)
        m.r[0] = 255
        m.instruction(0x1000)
        self.assertEqual(m.t, 0)

    def test_jump_target_precedes_delay_slot_register_change(self):
        m = cpu(0x410b, 0xe108, 9, 9, 9)
        m.r[1] = 0x1008
        self.assertEqual(m.instruction(0x1000), 0x1008)
        self.assertEqual(m.r[1], 8)
        self.assertEqual(m.pr, 0x1004)

    def test_pc_long_load_uses_aligned_pc(self):
        m = cpu(9, 0xd101, 9, 9, 0x89ab, 0xcdef)
        m.instruction(0x1002)
        self.assertEqual(m.r[1], 0x89abcdef)

    def test_signed_byte_word_loads_and_same_register_postincrement(self):
        m = cpu(0x6120, 0x6121, 0x6226)
        m.memory.map(0x2000, 16)
        m.memory.write(0x2000, 4, 0x80ff1234)
        m.r[2] = 0x2000
        m.instruction(0x1000)
        self.assertEqual(m.r[1], 0xffffff80)
        m.instruction(0x1002)
        self.assertEqual(m.r[1], 0xffff80ff)
        m.instruction(0x1004)
        self.assertEqual(m.r[2], 0x80ff1234)

    def test_signed_word_multiply_and_signed_comparisons(self):
        m = cpu(0x212f, 0x031a, 0x3123, 0x3126)
        m.r[1], m.r[2] = 0xfffffffe, 0x5555
        m.instruction(0x1000)
        m.instruction(0x1002)
        self.assertEqual(m.r[3], 0xffff5556)  # Manual's -2 * 0x5555 example.
        m.instruction(0x1004)
        self.assertEqual(m.t, 0)
        m.instruction(0x1006)
        self.assertEqual(m.t, 1)

    def test_dynamic_shift_zero_low_count_right_32(self):
        for word, expected in [(0x412d, 0), (0x412c, 0xffffffff)]:
            m = cpu(word)
            m.r[1], m.r[2] = 0x80000000, 0xffffffe0
            m.instruction(0x1000)
            self.assertEqual(m.r[1], expected)

    def test_predecrement_preserves_old_source_value_when_same_register(self):
        m = cpu(0x2116)
        m.memory.map(0x2000, 16)
        m.r[1] = 0x2008
        m.instruction(0x1000)
        self.assertEqual(m.r[1], 0x2004)
        self.assertEqual(m.memory.read(0x2004, 4), 0x2008)

    def test_stack_pr_roundtrip_and_return_delay(self):
        m = cpu(0x4f22, 0x4f26, 0x000b, 0xe001)
        m.memory.map(0x2000, 16)
        m.r[15], m.pr = 0x2010, 0x12345678
        m.instruction(0x1000)
        m.pr = 0
        m.instruction(0x1002)
        self.assertEqual(m.instruction(0x1004), 0x12345678)
        self.assertEqual((m.r[15], m.r[0]), (0x2010, 1))

    def test_unmapped_unknown_and_delay_control_refuse(self):
        for m, address in [(cpu(0xffff), 0x1000), (cpu(9), 0x1002),
                           (cpu(0xa000, 0xa000), 0x1000), (cpu(0x6122), 0x1000)]:
            with self.assertRaises(ValueError):
                m.instruction(address)
