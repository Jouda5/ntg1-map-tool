"""Border slots that lead to a node without links are emptied (docs/LONG-ROUTES.md):
``xac_vector.tailed_nodes`` / ``clear_slots`` on blocks built from a small graph."""
from __future__ import annotations

import unittest
from struct import pack_into, unpack_from

from ntg1 import xac_vector as xv


def _header(block_id: int) -> bytes:
    h = bytearray(56)
    pack_into(">HH", h, 32, block_id, block_id)
    return bytes(h)


def _link(lid, a, b):
    return xv.LLink(lid, a, b, lambda addr: [5])


def _tail(*slots):
    """Nine tail words: a zero word, then (block, node address) for levels 1-4; None empty."""
    words = [0]
    for k, slot in enumerate(slots):
        words += list(slot) if slot else list(xv.empty_slot(k))
    return words


class DeadSlotTests(unittest.TestCase):
    def build(self):
        # tile A (block 100): a road a1 - a2 ending at border node a1, and the old border
        # node a3 that the new network does not reach (no links)
        nodes = {"a1": xv.LNode("a1", 1000, 5000, [("fwd", 1)], tail=_tail(None, None, None, None)),
                 "a2": xv.LNode("a2", 1500, 5000, [("rev", 1)]),
                 "a3": xv.LNode("a3", 1000, 6000, [], tail=_tail(None, None, None, None))}
        addr_a = {}
        xv.layout_blocks([xv.LBlock(_header(100), [["a1", "a2", "a3"]])], nodes, {1: _link(1, "a2", "a1")},
                         addresses=addr_a)
        a1, a3 = 2 * addr_a[("N", "a1")][1], 2 * addr_a[("N", "a3")][1]
        # tile B (block 200): its border nodes name a1 at level 1 and a3 at levels 1 and 2
        b_nodes = {"b1": xv.LNode("b1", 990, 5000, [("fwd", 2)], tail=_tail((100, 0x8000 | a1), None, None, None)),
                   "b2": xv.LNode("b2", 500, 5000, [("rev", 2)]),
                   "b3": xv.LNode("b3", 990, 6000, [("fwd", 3)], tail=_tail((100, 0x8000 | a3), (100, 0x8000 | a3),
                                                                             None, (300, 76))),
                   "b4": xv.LNode("b4", 500, 6000, [("rev", 3)])}
        block_b = xv.layout_blocks([xv.LBlock(_header(200), [["b1", "b2", "b3", "b4"]])], b_nodes,
                                   {2: _link(2, "b2", "b1"), 3: _link(3, "b4", "b3")})[0]
        block_a = xv.layout_blocks([xv.LBlock(_header(100), [["a1", "a2", "a3"]])], nodes,
                                   {1: _link(1, "a2", "a1")})[0]
        return block_a, block_b, a1, a3

    def test_tailed_nodes_tell_nodes_without_links(self):
        block_a, _, a1, a3 = self.build()
        found = {addr: linked for addr, _, _, linked in xv.tailed_nodes(block_a)}
        self.assertEqual(found, {a1: True, a3: False})

    def test_slots_to_a_node_without_links_are_emptied(self):
        block_a, block_b, a1, a3 = self.build()
        bid = unpack_from(">H", block_a, 32)[0]
        dead = {(bid, addr) for addr, _, _, linked in xv.tailed_nodes(block_a) if not linked}
        new, cleared = xv.clear_slots(block_b, dead)
        self.assertEqual(len(new), len(block_b))
        self.assertEqual(dict(cleared), {1: 1, 2: 1})
        tails = [t for _, _, t, _ in xv.tailed_nodes(new)]
        self.assertEqual(tails[0], _tail((100, 0x8000 | a1), None, None, None))     # live: kept
        self.assertEqual(tails[1], _tail(None, None, None, (300, 76)))              # dead: emptied
        self.assertEqual(xv.encode_block(xv.parse_block(new)), new)
        again, c = xv.clear_slots(new, dead)                                        # nothing left
        self.assertEqual((again, dict(c)), (new, {}))


if __name__ == "__main__":
    unittest.main()
