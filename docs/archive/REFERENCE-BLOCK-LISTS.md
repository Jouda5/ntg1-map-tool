# Ordered reference groups and block lists — analysis 0.12

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

Analysis 0.13 extends these results in [VECTOR-PARTITIONS.md](VECTOR-PARTITIONS.md): all-member header coverage, two additional cutoffs, empty-vector handling and separately qualified block-domain path candidates. The baseline counts and assumptions below are retained for comparison.

## Resolved structure

Every indexed `LAYER 1 VERWEISE` path has the grammar **`00+ 01* 10*`**, where the two digits are the opcode's top two bits:

1. One or more five-byte absolute-reference records.
2. An optional list of one-byte class-`01` records.
3. An optional list of one-byte class-`10` records.

Each indexed path starts with bit 14 set in its first absolute reference word. The groups reset at the next indexed start. No absolute record appears after either compact group within a path, and class `01` never follows class `10`. Class `11` is unobserved and unsupported by the grouped decoder.

The strict verified replacement-image audit checks **4,843 sections**, **491,182 indexed paths**, and **2,574,772 records**, with **zero errors**. Counts include repeated physical copies in regional/hierarchy containers.

| Observed group sequence | Paths |
|---|---:|
| Absolute only | 11,998 |
| Absolute, then `01` | 432 |
| Absolute, then `10` | 437,107 |
| Absolute, then `01`, then `10` | 41,645 |

This resolves an important framing ambiguity from the earlier work: compact bytes form suffix groups, rather than interleaved turns between absolute-reference runs. Their block addresses can now be decoded separately from the candidate road walks.

## Compact block-ordinal encoding

Each compact group independently starts its accumulator at zero. Add each byte's low six bits to that accumulator to obtain the next block ordinal. The first delta may be zero; every later delta is strictly positive. Thus each group represents an increasing list of zero-based ordinals in the detailed member's `VEKTORBLOCK` sequence.

Examples:

- `42` → class `01`, block list `[2]`.
- `87` → class `10`, block list `[7]`.
- `80 82 83` → class `10`, block list `[0, 2, 5]`.

The ordinal resolves to the corresponding vector section's member-relative byte offset. The high class bits distinguish the two lists; their engine roles are not assigned yet.

Across all indexed paths:

- All **42,782** class-`01` and **1,935,581** class-`10` bytes reconstruct exactly from cumulative values: **1,978,363** checked bytes.
- Each compact list is disjoint from the block ordinals used by that path's absolute references.
- The two compact lists are also disjoint from one another.
- Both lists satisfy distinct bounds derived independently from the XAC header's vector partitions.

These checks identify the referenced blocks and the relocation dependency. They do not establish whether the engine loads, searches, excludes, or otherwise treats each listed block. A writer must retain the class distinction until that behavior is understood. The lists must not be silently discarded because the absolute group can already account for the displayed line geometry.

`ReferenceCompactDeltas.encode` regenerates class bits, first value, positive gaps and stream offsets. A gap above 63 is rejected: no escape form has been established, and splitting one gap would invent another list element. Tests cover zero-first values, the maximum six-bit delta, relocation, duplicate/negative values, a zero delta after the first, wrong class tags and oversized gaps.

## XAC vector partitions

`VectorBlockPartitions` decodes these fields from a version-9 XAC header. The offsets below are **member-relative field locations**, not payload-relative locations. All values are big-endian u32.

| Header field offset | Meaning established structurally |
|---|---|
| 112 | Number of vector blocks |
| 116 | Member-relative byte offset of the first vector block |
| 120 | Total byte span of the contiguous vector-block region |
| 124, 128, 132, 136 | Four nondecreasing boundary offsets relative to the vector-region base |

The region includes each block's 20-byte section header. Every boundary must address a block start or the end of the vector region. Converting boundaries to exclusive block ordinals yields the corresponding prefixes of the block list.

For all audited reference paths, absolute-reference block ordinals and class-`01` ordinals are below the first boundary (field 124). Class-`10` ordinals are below the third boundary (field 132). The audit validates partitions for **2,772 distinct detailed members** supplying nonempty reference entries; this does not assert coverage of every XAC member or every dataset version.

| Member | Total blocks | Boundary ordinals at 124 / 128 / 132 / 136 |
|---|---:|---|
| CZ00_1 | 20 | 3 / 7 / 9 / 9 |
| FRDX_1 | 23 | 4 / 13 / 17 / 19 |
| GR0V_1 | 11 | 1 / 1 / 2 / 2 |

The 28 header bytes at offsets 112–139 regenerate exactly for all 2,772 checked members. `VectorBlockPartitions.encodeFields` also supports controlled changes to the base, block sizes and cutoff ordinals; it checks alignment and u32 bounds. It writes these fields to an in-memory buffer only. Every other affected index and reference still requires separate relocation.

The routing or display meanings of the four boundaries remain unknown. The complete member names have the `ED722_` prefix and `.xac` suffix. These compact values do not index the `NACHBARN` list: for example FRDX has six recorded neighboring tiles but valid class-`10` block ordinals reach 16.

## Complete absolute-group path constraints

Separating the suffixes allows the last absolute run of each sampled path to be constrained against the paired higher-level destination. Earlier analysis 0.11 only considered runs ending at another absolute reference.

The extended solver covers **all 4,421 sampled higher-level paths** in 19 tiles:

| Result | Whole paths | Absolute runs |
|---|---:|---:|
| Unique compatible walk | **4,063** | **4,803** |
| Multiple compatible walks | **358** | **404** |
| No compatible walk | **0** | **0** |
| Budget exceeded | **0** | **0** |

These remain **conditional** on interpreting opcode N as N additional links after the explicit edge, and excluding immediate edge backtracking within that run. The ordered-group grammar and compact block addresses have stronger independent structural evidence than this path-execution hypothesis. A unique constrained walk is not proof of vendor traversal selection or legal routing.

For the terminal endpoint, the solver considers **every** detailed node with the exact higher-level coordinate. It does not arbitrarily choose one physical copy of a coincident boundary node. Internal run boundaries use the next explicitly addressed source node. Longer cycles and parallel edges remain valid alternatives; budgets never count as uniqueness. Explicit absolute-run boundaries are preserved, including any explicit change of orientation.

Every exported unique whole path is independently reconnected from its ordered descriptor-byte addresses and checked against both higher-level endpoints, its declared aggregate link count and its geographic coordinates. Exported lines still join graph nodes; intermediate curves are not supplied by this analysis.

## Code and reproduction

The source ISO and recovery files remain unchanged. `mbndvdca-entg1v19.iso` passes all nine vendor MD5 checks through normal strict source admission.

```sh
# Whole-disc grammar, partitions, disjoint lists and exact delta reconstruction:
sh explorer/test-reference-phases.sh
# Swift parser/encoder tests:
sh explorer/test.sh
# Whole-path constraints, Python tests and independent export verification:
sh explorer/test-reference-full-paths.sh
```

The last command uses `outputs/reference-context-fixtures-v11.json`; regenerate it with `sh explorer/test-reference-context.sh` if needed. The phase audit accepts an optional verified ISO path. All generated outputs are derived files and may be replaced.

New/revised components:

- `ReferencePathGroups` and `LayerReferences.groupedPaths`: explicit ordered groups with unsupported-order rejection, while the raw framing parser remains available.
- `ReferenceCompactDeltas`: cumulative block-list values and checked inverse encoding.
- `VectorBlockPartitions`: validated vector-region base, span, section boundaries and cutoffs, plus checked inverse encoding of their 28 header bytes.
- `reference_full_paths.py`: complete absolute-group constraint analysis and compact block-address resolution.

Outputs:

- `outputs/reference-phase-validation-v12.json`: whole-disc counts, errors, all checked member partitions and the 491,182 disjointness checks.
- `outputs/reference-full-paths-v12.json`: every sampled whole path, per-run status, compact ordinals and member-relative block addresses; unique paths additionally contain ordered link addresses and coordinates.
- `outputs/reference-full-paths-v12.geojson`: the 4,063 unique conditional whole-path candidates, explicitly labeled with their limitations.

Next investigate the engine role of the two block lists and the exact selection rule for the 358 ambiguous paths. The structural writer can now rebuild and relocate these lists and vector-region boundaries, but generating valid lists for newly encoded roads, routing permissions, shape payloads and complete cost aggregation remain open.
