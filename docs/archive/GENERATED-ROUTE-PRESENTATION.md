# Original route publication and co-located connectors

November 7, 2026. Both firmware builds publish the selected route keys
into the original route object. The builder publishes co-located movement
links as separate route keys. Each adds zero distance in these controls.
Its zero-length geometry supplies a heading of zero, which the original
turn calculation uses between its adjacent roads.
[Independent verification](../../outputs/generated-route-presentation-2026-11-07/verification-v1.json)

| Control | Keys in travel order | Distance | Scaled distance | Turn accumulator |
| --- | --- | ---: | ---: | ---: |
| Plain B→T | B, P, G, T | 227 | 39,446 | 4,844 |
| Connector B→T | B, j#move-1, P, G, T | 227 | 39,446 | 8,107 |
| Connector A→T | A, j#move-0, D, H, T | 235 | 40,837 | 6,673 |
| Blocked A→G | No presentation call | | | |

The matched B controls have the same physical road geometry. In the plain
route the transition from B to P contributes 247. The connector replaces
that transition with contributions of 1,879 and 1,631, increasing the
aggregate by 3,263. The original code writes one additional key and
increments the published slot count from four to five. These numbers use
the declared fixture coefficients and route weights.

## Original return and publication

After the bounded scout returns, the harness resumes at caller 2817180
with its live registers, selected row and node pool. The firmware writes
the meeting row at `0xc5df9b4` and the first node at `0xc5df9b0`. Call
2817232 → 2818860 consumes that node and the unsigned byte at meeting-row
offset 16. The route builder relinks the forward predecessors, joins the
reverse chain and visits each key in travel order. Original 2226804
writes the packed key. Original 2228624 updates the route object with
distance, scaled distance, turn cost and counts. Original 2227642 sets
the object to ready and the registry epoch advances to two.

The blocked request resumes after the original scout returns zero. The
caller clears both pointers, reads the clock and reaches the original
zero-result branch at 2817240 with the route object and key buffer intact.
The positive caller stops at 2817258 after the original presentation
routine returns zero and restores its stack and saved registers.

The harness supplies the route owner, a 64-key buffer, the time owner and
bounded lock services. The original runtime owns key order, buffer
writes, arithmetic and publication. The verifier reads raw geometry and
key offsets independently, corroborates them with the frozen Swift
readback and checks every byte of the completed route object and key
buffer. It checks original arithmetic from the raw geometry, coefficients
and firmware scaling constant. The paired audit covers 14,780 code
locations across four paired requests.

The retained first attempt exposes the original u32 scratch store at
`0xc646a98`. Declaration v2 was rejected during input validation because
it sampled a report digest before the writer finished. Subsequent
attempts retain the corrected map, the original branch-table transfer
and the neighbor scratch writes before the full paired run.

Connector presentation now has a measurable cost and capacity effect.
Follow the downstream maneuver and geometry consumers and test the
capacity boundary before admitting connectors to provider conversion.
Address ownership, hierarchy, provider conversion and derived-image
acceptance remain open.
