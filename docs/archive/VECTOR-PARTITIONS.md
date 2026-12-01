# Vector subpartitions and reference domains — analysis 0.13

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

Follow-up [LOCAL-LINK-REFERENCES.md](LOCAL-LINK-REFERENCES.md) identifies encoded relationships reaching the eight unexplained class-01 blocks below, while retaining counterexamples to complete list generation.

Two more XAC header boundaries and the empty-vector representation are now decoded and inverse-encoded. Across the verified replacement disc, **5,810 XAC members**, containing **59,886 vector blocks**, pass the new checks with zero errors. Separately, a block-domain hypothesis narrows **161 of 358** ambiguous sampled paths to one compatible walk. These 161 candidates are exported separately because they require an additional, unproven constraint.

## Header boundaries and empty members

All field offsets below are relative to the start of a version-9 XAC member. Integers are big-endian u32. Vector section sizes include their 20-byte section headers.

| Field | Structurally established interpretation |
|---|---|
| 112 | Number of vector blocks |
| 116 | Member-relative vector-region base; `FFFFFFFF` when absent |
| 120 | Contiguous vector-region byte span |
| 124, 128, 132, 136 | Four previously decoded cutoffs relative to the vector-region base |
| **164** | **Additional block boundary within the first partition band**, relative to the same base |
| **168** | **Additional block boundary within the third partition band**, relative to the same base |

Call the four original exclusive block ordinals `c0..c3`, and the additional ordinals `s0,s1`. Every member satisfies:

```
0 <= s0 <= c0 <= c1 <= s1 <= c2 <= c3 <= blockCount
```

Every stored cutoff is a block start or the end of the region. Equality represents an empty band. The relative base is important: moving the entire vector region does not change these six offsets, whereas resizing a preceding block does. No routing, access, road-class or display-level meaning is assigned to the bands.

| Member | Original cutoffs `c0/c1/c2/c3` | Additional `s0/s1` |
|---|---|---|
| CZ00_1 | 3 / 7 / 9 / 9 | 3 / 9 |
| FRDX_1 | 4 / 13 / 17 / 19 | 2 / 16 |
| GR0V_1 | 1 / 1 / 2 / 2 | 0 / 1 |

Full names have the `ED722_` prefix and `.xac` suffix. Coverage now includes all 2,905 detailed and 2,905 sparse members, expanding the earlier 2,772-member reference-linked sample.

There are **69 empty vector regions**: 25 detailed members and 44 sparse members. They contain no `VEKTORBLOCK` sections, have zero count/span and all six cutoffs zero, and use the base-address sentinel `FFFFFFFF`. For example, `ED722_AB0B_1.xac` is an intact empty member. Treating that sentinel as a seek address, accepting it for a nonempty region, or rejecting every empty region would be incorrect.

`VectorBlockPartitions` now validates this form, the two additional boundaries, header length, member bounds and contiguous section layout. Its two inverse functions rebuild fields `112..<140` and `164..<172`: **36 bytes per member, 209,160 exact byte comparisons**. They return buffers only. Unknown intervening header fields are not regenerated. Tests change block sizes, the region base and boundary ordinals; malformed cases cover interior-of-block offsets, invalid partition bands, truncated headers, out-of-member spans and invalid empty forms. These primitives still do not rebuild complete XAC members.

## Count and global-ID cross-checks

The same whole-disc inventory independently reconciles these fields against each vector block's header:

| XAC field | Check across all 5,810 members |
|---|---|
| 100 | Sum of block node counts; each count is a u16 at vector-section offset 50 |
| 104 | Sum of block link counts; each count is a u16 at vector-section offset 48 |
| 108 | First global block ID; block ordinal `i` stores `firstID+i` as a u16 at section offset 52 |
| — | Every block repeats the member's first global ID as a u16 at section offset 54 |

All comparisons pass. Empty members still retain a first-ID field despite having no block IDs to allocate. These are checks of declared counts, not a fresh traversal of every node record. The counts and ID fields are not included in the 36-byte inverse comparison above.

An encoder that inserts or removes blocks must coordinate local block ordinals, global IDs, the repeated first-ID field, all six cutoffs and every external reference to affected IDs. Merely relocating the vector base is insufficient. Existing boundary-peer references and duplicate higher-level block copies remain separate dependencies.

## What the reference lists cover

The following comparisons use the existing **4,063 unique conditional paths** in 19 detailed tiles. Those paths were obtained without using either compact list to select edges. They still depend on the additional-link-count and within-run no-immediate-backtracking hypotheses from [REFERENCE-BLOCK-LISTS.md](REFERENCE-BLOCK-LISTS.md).

For each path, let `E` be its explicitly addressed block set and `C01` its decoded class-01 list. Across all 4,063 paths:

- Every traversed forward descriptor and node is in `E union C01`.
- Every immediate neighbor of a path node that lies below the first partition cutoff is also in `E union C01`.
- Class-01 equals the blocks containing traversed nodes, minus `E`, in only **3,959** cases. Thus it cannot generally be generated from visited nodes alone.
- Class-01 equals the first-partition blocks containing path nodes and their immediate neighbors, minus `E`, in **4,055** cases. The remaining **eight** contain an additional class-01 block.

The neighborhood comparison is exact for all 1,850 baseline unique paths in the original cohort and 2,205 of 2,213 in the later cohort. The later cohort had already participated in earlier analyses; it is not a newly untouched validation sample for this turn. No candidate list has replaced source data in the decoder.

The eight counterexamples are precise next fixtures. The descriptor is a byte offset within the paired higher-level vector section; block ordinals refer to the detailed member.

| Detailed member | Higher descriptor bytes | Block present in C01 but absent from the immediate-neighbor candidate |
|---|---|---|
| NL01_1 | 5862, 5882, 5914, 5958 | 1 |
| FI01_1 | 6782 | 4 |
| FI01_1 | 7744, 7800, 7808 | 2 |

All 465 class-01 entries in this baseline sample have block extents intersecting their path's node bounding box. That is insufficient as a list-generation rule: other intersecting blocks are omitted. Of 18,973 class-10 entries, **5,592 do not intersect** that box. Exact generation from all intersecting block extents, after subtracting `E union C01`, matches only 11 paths. Another candidate—whole connected components between the first and third cutoffs, attached directly to path nodes—matches only 195 paths. Neither is a general class-10 generation rule. These tests concern decoded node chords and stored block rectangles; intermediate curves are still unknown.

## Additional domain hypothesis: 161 candidates

The observed containment suggests testing whether each absolute-group walk stays entirely in the induced graph of nodes in `E union C01`. This uses the recorded lists as a constraint; it does not explain how the vendor generated them.

Applying that additional assumption to all 358 baseline ambiguous paths gives:

| Result | Original cohort | Later cohort | Total |
|---|---:|---:|---:|
| One remaining compatible walk | 88 | 73 | **161** |
| Multiple compatible walks | 90 | 107 | **197** |
| No walk, invalid anchor or budget exhaustion | 0 | 0 | **0** |

All 161 new candidates also satisfy the exact immediate-neighbor class-01 comparison, which was **not** imposed by the induced-graph filter. A separate verifier reconnects every run from stored descriptor addresses, checks each explicit orientation and run boundary, confirms both higher-level endpoint coordinates, verifies the declared link counts and allowed block domain, and checks every exported GeoJSON coordinate.

The baseline 4,063 candidates retain their original status and files. The 161 additional candidates are stored in a separate GeoJSON with the extra domain hypothesis stated on every feature. Their lines still join nodes; they do not include decoded curve points or establish legal travel. The vendor's block-loading/search behavior and actual continuation rule remain unproven. Do not describe the total 4,224 as fully decoded vendor routes.

## Reproduction and outputs

Read-only source admission uses `mbndvdca-entg1v19.iso` and verifies all nine vendor MD5 files. Source ISO and recovery-map files were not modified.

```sh
sh explorer/test-vector-headers.sh
sh explorer/test-reference-block-context.sh
sh explorer/test.sh
sh explorer/test-reference-phases.sh
```

The context script consumes the existing v11 reference-context fixtures and v12 full-path report, plus the v13 header inventory produced by the first command. If missing, regenerate the earlier inputs with `sh explorer/test-reference-context.sh` followed by `sh explorer/test-reference-full-paths.sh`. All inputs must identify the same verified source image.

- `outputs/vector-header-inventory-v13.json`: header fields, block headers, all cutoff ordinals, exact reconstruction counts and errors for every XAC member.
- `outputs/reference-block-context-v13.json`: per-member/cohort comparisons, the eight exact neighborhood counterexamples and results for every baseline ambiguous path.
- `outputs/reference-domain-candidates-v13.geojson`: the 161 additional conditional candidates, separately labeled.

Next inspect the eight neighborhood counterexamples for additional nonlocal references or junction structures, then use fresh tiles to test the domain constraint before incorporating it into the production path decoder. Class-10 generation and the 197 still-ambiguous sample paths remain open. Complete shape grammar, routing permissions, costs and names are still required for a working map encoder.
