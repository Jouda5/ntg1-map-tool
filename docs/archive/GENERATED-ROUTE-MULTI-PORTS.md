# Multi-arrival turn projection and full route retry

November 7, 2026. The detailed writer now represents a class of
multi-arrival and bidirectional turn restrictions by changing physical
junction membership while preserving the original road coordinates and
direction. Both original firmware builds route through the generated
frames, including opposite travel directions and a road stored in reverse.
[Single-arrival wrapper checkpoint](GENERATED-ROUTE-WRAPPER.md)

## When a split is possible

Each allowed directed movement requires its two incidences to share a
physical node. Those requirements partition the incidences into connected
groups. If a prohibited movement falls within one group, a split alone
cannot represent the declared permissions. Otherwise one physical node per
group preserves the complete allowed movement set. The compiler refuses
before emitting a frame when the requirements conflict.

An independent enumeration checks every partition and permission matrix for
four incidences. A split represents 12 of 16 two-arrival, two-departure
one-way matrices and 15 of 4,096 matrices with four bidirectional roads.
The firmware fixtures include the two disjoint arrival groups, a fully
isolated arrival, symmetric bidirectional groups and an opposite-storage
case. The asymmetric bidirectional and overlapping one-way examples
refuse plain splitting. The supported rule covers distinct links and
preserves each original incidence once.

## Overlapping one-way turns

For the overlapping fixture, separate co-located ports retain each original
road and three directed connector links encode A→D, B→P and B→D. Independent
readback checks that every connector has one permitted incoming and one
permitted outgoing transition. The raw, Python and Swift readers agree on
the complete geometry, endpoint addresses and short relationship groups of
all six frames.

| Control | Selected projected roads | Final meeting rows |
|---|---|---:|
| Disjoint arrivals, A→T | A→P→G→T | 8 |
| Disjoint arrivals, B→T | B→D→H→T | 8 |
| Isolated A→T | KEINWEG after retry | 0 |
| Other arrival B→T | B→P→G→T | 16 |
| Bidirectional split, reverse T→A | T→H→D→A | 8 |
| Bidirectional split, reverse T→B | T→G→P→B | 8 |
| Reversed stored B→T | B→D→H→T | 8 |
| Connectors, A→T | A→D→H→T | 10 |
| Connectors, B→T | B→P→G→T | 20 |
| Connectors, A→G | KEINWEG after retry | 0 |
| Connectors, B→G | B→P→G | 8 |

The selector's physical chains contain the connector where needed.
The verifier projects those chains onto the authored roads and checks
every movement against the independent permission matrix. It verifies the
first minimum from the original candidate costs. The harness supplies
endpoint registry records. The original preparation and seed readers
consume their exact relocated road keys and directional selectors.

## Periodic generation check

Longer routes reach the original poll at 3400252 after 16 expansions.
The original surrounding caller reads the live u16 at `0xc4c82d8` and
stores it to `0xc52bce4` at 2282812. Original 2283364 compares a fresh
read against the cached value. With both values seven, the two connector
requests and the reverse T→B route proceed to the original selector.
Changing the live value to eight after the copy takes original error
code two, restores the saved context and returns `BREAK` and zero.
The ten partial meeting rows remain in memory. No selection is returned.

The harness supplies the live value and its timed change. The two
underlying synchronization services are modeled without supplying the
comparison values or result. The first longer runs stop at the
previously unadmitted poll. The checker correction distinguishes the
weighted meeting counter from the physical table, which has 10 or 20
rows in the stable connector requests and weights of 12 or 22.

## Verification scope

Fourteen paired wrapper controls produce 28 complete reports. They
check 120 meeting rows in each build, including the ten partial rows
on the abort path. The paired code audit covers 13,749 locations.
The connector writer covers one-way incidences and distinct turns.
Endpoint discovery by coordinate, route presentation, connector
quantities and cross-table ownership remain open. These are standalone
frames and controlled firmware replays. Provider conversion and
derived-image acceptance remain open.
[Independent verification](../../outputs/generated-route-multi-ports-2026-11-07/verification-v2.json)
