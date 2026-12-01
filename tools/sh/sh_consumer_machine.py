"""Bounded SH integer execution for read-only firmware consumer experiments.

Instruction masks/semantics are implemented directly from the Renesas manual;
this does not import the earlier disassembler or any high-level field model.
Unmapped memory, unknown instructions and undeclared transfers fail closed.
No devices, interrupts, timing or full-system behavior are emulated.
"""
MASK = 0xffffffff


def signed(value, bits=32):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


class Memory:
    def __init__(self, image, base):
        self.image, self.base = image, base
        self.regions = []
        self.overlays = []

    def map(self, address, size):
        if size <= 0 or any(address < a + len(b) and a < address + size
                            for a, b in self.regions + self.overlays):
            raise ValueError('Invalid/overlapping memory map')
        self.regions.append((address, bytearray(size)))

    def map_overlay(self, address, size):
        """Explicit mutable runtime storage over immutable source-image bytes."""
        if size <= 0 or any(address < a + len(b) and a < address + size
                            for a, b in self.regions + self.overlays):
            raise ValueError('Invalid/overlapping runtime overlay')
        self.overlays.append((address, bytearray(size)))

    def read(self, address, size):
        if size in (2, 4) and address % size:
            raise ValueError('Unaligned memory read')
        for start, data in self.overlays:
            if start <= address and address + size <= start + len(data):
                return int.from_bytes(data[address-start:address-start+size], 'big')
            if address < start + len(data) and start < address + size:
                raise ValueError('Read crosses runtime overlay boundary')
        if self.base <= address and address + size <= self.base + len(self.image):
            return int.from_bytes(self.image[address-self.base:address-self.base+size], 'big')
        for start, data in self.regions:
            if start <= address and address + size <= start + len(data):
                return int.from_bytes(data[address-start:address-start+size], 'big')
        raise ValueError('Unmapped read: %#x/%d' % (address, size))

    def write(self, address, size, value):
        if size in (2, 4) and address % size:
            raise ValueError('Unaligned memory write')
        for start, data in self.overlays + self.regions:
            if start <= address and address + size <= start + len(data):
                data[address-start:address-start+size] = (value & ((1 << (size*8))-1)).to_bytes(size, 'big')
                return
        raise ValueError('Unmapped/ROM write: %#x/%d' % (address, size))


class Machine:
    def __init__(self, image, base, executable_ranges, hooks=None):
        self.memory = Memory(image, base)
        self.r = [0] * 16
        self.t = 0
        self.q = 0
        self.m = 0
        self.pr = 0
        self.macl = 0
        self.mach = 0
        self.pc = 0
        self.ranges = [(base+a, base+b) for a, b in executable_ranges]
        self.hooks = hooks or {}
        self.visited = set()
        self.branches = set()
        self.calls = []
        self.call_args = []
        self.steps = 0

    def instruction(self, pc, slot=False):
        if not any(a <= pc < b for a, b in self.ranges):
            raise ValueError('Execution outside declared code: %#x' % pc)
        self.visited.add(pc)
        self.steps += 1
        w = self.memory.read(pc, 2)
        n, m, top = (w >> 8) & 15, (w >> 4) & 15, w >> 12
        pair, unary, byte = w & 0xf00f, w & 0xf0ff, w >> 8
        r, mem = self.r, self.memory

        def jump(target, delayed, call=False):
            if slot:
                raise ValueError('Control transfer in delay slot')
            if call:
                self.pr = pc + 4
                self.calls.append((pc, target))
            if delayed:
                self.instruction(pc + 2, slot=True)
            if call:
                self.call_args.append((pc, target, tuple(r[4:8])))
            self.branches.add((pc, target))
            if call and target in self.hooks:
                self.hooks[target](self)
                return self.pr
            return target

        if top in (0xa, 0xb):
            return jump(pc + 4 + 2*signed(w & 4095, 12), True, top == 0xb)
        if byte in (0x89, 0x8b, 0x8d, 0x8f):
            take = bool(self.t) if byte in (0x89, 0x8d) else not self.t
            delayed = byte in (0x8d, 0x8f)
            target = pc + 4 + 2*signed(w & 255, 8) if take else pc + (4 if delayed else 2)
            return jump(target, delayed)
        if unary in (0x400b, 0x402b):
            return jump(r[n], True, unary == 0x400b)
        if unary == 0x0023:
            return jump((pc+4+r[n]) & MASK, True)
        if w == 0x000b:
            return jump(self.pr, True)
        if top == 0xe:
            r[n] = signed(w & 255, 8) & MASK
        elif top == 7:
            r[n] = (r[n] + signed(w & 255, 8)) & MASK
        elif top == 0xd:
            r[n] = mem.read((pc & ~3) + 4 + 4*(w & 255), 4)
        elif top == 9:
            r[n] = signed(mem.read(pc + 4 + 2*(w & 255), 2), 16) & MASK
        elif byte == 0xc7:
            r[0] = (pc & ~3)+4+4*(w & 255)
        elif top == 5:
            r[n] = mem.read(r[m] + (w & 15)*4, 4)
        elif top == 1:
            mem.write(r[n] + (w & 15)*4, 4, r[m])
        elif pair == 0x6003:
            r[n] = r[m]
        elif pair == 0x6007:
            r[n] = (~r[m]) & MASK
        elif pair == 0x600b:
            r[n] = (-r[m]) & MASK
        elif pair == 0x600a:
            value = -r[m]-self.t
            r[n], self.t = value & MASK, int(value < 0)
        elif pair == 0x6008:
            r[n] = (r[m] & 0xffff0000) | ((r[m] & 255) << 8) | ((r[m] >> 8) & 255)
        elif pair == 0x6009:
            r[n] = ((r[m] << 16) | (r[m] >> 16)) & MASK
        elif pair in (0x6000, 0x6001, 0x6002, 0x6004, 0x6005, 0x6006):
            size = 1 << (w & 3)
            address = r[m]
            value = mem.read(address, size)
            if w & 4 and n != m:
                r[m] = (address + size) & MASK
            r[n] = signed(value, 8*size) & MASK if size < 4 else value
        elif pair in (0x2000, 0x2001, 0x2002, 0x2004, 0x2005, 0x2006):
            size = 1 << (w & 3)
            value = r[m]
            if w & 4:
                r[n] = (r[n] - size) & MASK
            mem.write(r[n], size, value)
        elif pair in (0x000c, 0x000d, 0x000e):
            size = 1 << ((w & 15)-12)
            value = mem.read((r[0] + r[m]) & MASK, size)
            r[n] = signed(value, 8*size) & MASK if size < 4 else value
        elif pair in (0x0004, 0x0005, 0x0006):
            mem.write((r[0]+r[n]) & MASK, 1 << ((w & 15)-4), r[m])
        elif byte in (0x80, 0x81, 0x84, 0x85):
            register = (w >> 4) & 15
            size = 2 if byte in (0x81, 0x85) else 1
            address = r[register] + (w & 15)*size
            if byte < 0x84:
                mem.write(address, size, r[0])
            else:
                r[0] = signed(mem.read(address, size), size*8) & MASK
        elif pair in (0x600c, 0x600d, 0x600e, 0x600f):
            bits = 16 if w & 1 else 8
            r[n] = signed(r[m], bits) & MASK if w & 2 else r[m] & ((1 << bits)-1)
        elif pair == 0x300c:
            r[n] = (r[n]+r[m]) & MASK
        elif pair == 0x3008:
            r[n] = (r[n]-r[m]) & MASK
        elif pair == 0x300e:
            value = r[n]+r[m]+self.t
            r[n], self.t = value & MASK, int(value > MASK)
        elif pair == 0x300a:
            value = r[n]-r[m]-self.t
            r[n], self.t = value & MASK, int(value < 0)
        elif pair == 0x200d:
            r[n] = ((r[m] & 65535) << 16) | (r[n] >> 16)
        elif pair in (0x2009, 0x200a, 0x200b):
            r[n] = {9: lambda: r[n]&r[m], 10: lambda: r[n]^r[m], 11: lambda: r[n]|r[m]}[w & 15]()
        elif pair == 0x2008:
            self.t = int((r[n]&r[m]) == 0)
        elif pair in (0x3000, 0x3002, 0x3003, 0x3006, 0x3007):
            self.t = int({0: lambda: r[n] == r[m], 2: lambda: r[n] >= r[m],
                          3: lambda: signed(r[n]) >= signed(r[m]), 6: lambda: r[n] > r[m],
                          7: lambda: signed(r[n]) > signed(r[m])}[w & 15]())
        elif byte == 0x88:
            self.t = int(r[0] == (signed(w & 255, 8) & MASK))
        elif byte in (0xc8, 0xc9, 0xca, 0xcb):
            v = w & 255
            if byte == 0xc8: self.t = int((r[0] & v) == 0)
            elif byte == 0xc9: r[0] &= v
            elif byte == 0xca: r[0] ^= v
            else: r[0] |= v
        elif pair == 0x200f:
            self.macl = (signed(r[n], 16)*signed(r[m], 16)) & MASK
        elif pair == 0x200e:
            self.macl = ((r[n] & 65535)*(r[m] & 65535)) & MASK
        elif pair == 0x0007:
            self.macl = (r[n]*r[m]) & MASK
        elif pair == 0x3005:
            value = r[n]*r[m]
            self.mach, self.macl = (value >> 32) & MASK, value & MASK
        elif pair == 0x300d:
            value = signed(r[n])*signed(r[m])
            self.mach, self.macl = (value >> 32) & MASK, value & MASK
        elif pair == 0x3004:
            old_q, high = self.q, r[n] >> 31
            shifted, divisor = ((r[n] << 1) | self.t) & MASK, r[m]
            subtract = old_q == self.m
            value = shifted-divisor if subtract else shifted+divisor
            carry = int(value < 0) if subtract else int(value > MASK)
            r[n] = value & MASK
            self.q = carry ^ high ^ self.m
            self.t = int(self.q == self.m)
        elif unary == 0x001a:
            r[n] = self.macl
        elif unary == 0x000a:
            r[n] = self.mach
        elif unary == 0x002a:
            r[n] = self.pr
        elif unary == 0x0029:
            r[n] = self.t
        elif unary == 0x4022:
            r[n] -= 4
            mem.write(r[n], 4, self.pr)
        elif unary == 0x4026:
            self.pr = mem.read(r[n], 4)
            r[n] += 4
        elif unary in (0x4000, 0x4001, 0x4008, 0x4009, 0x4018, 0x4019, 0x4028, 0x4029):
            amount = {0x4000: 1, 0x4001: 1, 0x4008: 2, 0x4009: 2,
                      0x4018: 8, 0x4019: 8, 0x4028: 16, 0x4029: 16}[unary]
            if amount == 1:
                self.t = (r[n] & 1) if w & 1 else (r[n] >> 31)
            r[n] = r[n] >> amount if w & 1 else (r[n] << amount) & MASK
        elif pair in (0x400c, 0x400d):
            count = signed(r[m])
            if count >= 0:
                r[n] = (r[n] << (count & 31)) & MASK
            else:
                amount = ((-count) & 31) or 32
                value = signed(r[n]) if pair == 0x400c else r[n]
                r[n] = (value >> amount) & MASK
        elif unary == 0x4015:
            self.t = int(signed(r[n]) > 0)
        elif unary == 0x4011:
            self.t = int(signed(r[n]) >= 0)
        elif unary == 0x4010:
            r[n] = (r[n]-1) & MASK
            self.t = int(r[n] == 0)
        elif unary == 0x4021:
            self.t = r[n] & 1
            r[n] = (signed(r[n]) >> 1) & MASK
        elif unary == 0x4024:
            r[n], self.t = ((r[n] << 1) | self.t) & MASK, r[n] >> 31
        elif unary == 0x4025:
            r[n], self.t = (r[n] >> 1) | (self.t << 31), r[n] & 1
        elif unary == 0x4004:
            self.t = r[n] >> 31
            r[n] = ((r[n] << 1) | self.t) & MASK
        elif w == 0x0008:
            self.t = 0
        elif w == 0x0019:
            self.q, self.m, self.t = 0, 0, 0
        elif w == 9:
            pass
        else:
            raise ValueError('Unsupported instruction %#06x at %#x' % (w, pc))
        return pc + 2

    def run(self, start, stops, limit=20000):
        self.pc = start
        while self.pc not in stops:
            if self.steps >= limit:
                raise ValueError('Instruction budget exceeded')
            self.pc = self.instruction(self.pc)
        return self.pc
