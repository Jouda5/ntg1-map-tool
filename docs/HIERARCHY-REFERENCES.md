# Higher-level path reference sections — analysis 0.9

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

Geographic update (September 11): [FORMAT-NOTES.md](FORMAT-NOTES.md) now documents the independently checked ED722 conversion `longitude = x / 72000`, `latitude = y * 0.000009`. Existing native-coordinate equality checks remain valid and can be displayed geographically using those constants. The 653 internal hierarchy anchors are still not independent geographic controls, and this update does not resolve compact commands, aggregation or opcode semantics.

## What is now established

The `.v` smart containers pair with same-named `.b` containers through their tile IDs. Each non-empty `LAYER 1 VERWEISE` section indexes the forward descriptors of its paired higher-level vector block, in increasing byte-offset order. It then stores a variable-width command stream partitioned into paths.

All **4,843 non-empty sections** pass structural checks and byte-for-byte reconstruction. Their indexes match **491,182** independently decoded forward descriptors in the paired `.b` blocks. The streams contain **2,574,772 commands**. Indexes regenerated from those descriptor addresses and path-start positions exactly match all 4,843 originals. These counts include physical copies across regional/level containers.

This identifies an explicit connection between graph levels. Complete path expansion is still blocked by command semantics, so it does not yet establish sums of length or cost over lower-level paths.

## Header and index layout

All fixed-width integers are big-endian. Offsets in the header are relative to the start of the section, including its 20-byte framing header.

| Payload offset | Field |
|---|---|
| 0 | u16 version, observed 1 |
| 2 | Reserved u16, preserved |
| 4 | u32 number of index rows |
| 8 | u32 index offset, observed 48 |
| 12 | u32 index size, 24 × row count |
| 16 | u32 command count |
| 20 | u32 command-stream offset, 48 + index size |
| 24 | u32 command-stream byte length |

The 24-byte index rows start at payload byte 28. Each row contains a u32 higher-level descriptor byte offset, a u32 offset within the command stream, and sixteen u8 descriptor deltas. The absolute address identifies the first path; each nonzero delta identifies another. One row therefore holds up to **17 paths**, not 16. Zero deltas pad the unused end of a row. Addresses and deltas are even.

A new row begins when the prior row has sixteen deltas or the next delta would exceed 255. Because descriptor offsets are even, the largest usable delta is 254. Its stream offset addresses the first command of the corresponding path. Regenerating this packing matches every source index. The stream has zero padding to four-byte alignment, excluded from its declared byte length.

## Command framing and absolute references

An opcode byte below `0x40` is followed by a big-endian u32 absolute reference word. Other opcodes occupy one byte. Observed classes are:

| Opcode class | Physical commands | Current interpretation |
|---|---:|---|
| `00xxxxxx` | 596,409 | Five-byte command containing an absolute reference |
| `01xxxxxx` | 42,782 | One-byte compact command; semantics unresolved |
| `10xxxxxx` | 1,935,581 | One-byte compact command; semantics unresolved |
| `11xxxxxx` | 0 | Not observed; no execution semantics assigned |

For absolute commands, the reference word separates into a high u16 block ordinal, a low 14-bit descriptor word offset, and two flags. Bit 14 identifies a path start; these starts match every indexed higher-level descriptor. Bit 15 selects traversal in the referenced link's stored orientation when set and the opposite orientation when clear in the checked level-3 samples. This is a stored path orientation, not a legal-access flag.

The lower-level address in the checked samples is:

```
memberByteOffset = lowerVectorSections[blockOrdinal].offset + 2 * descriptorWord
```

The targets are forward descriptors in the detailed `_1.xac` member. The opcode's low six bits remain uninterpreted; do not discard them. No compact command has been turned into an invented road edge or inferred path step.

## Independent graph checks

The anchor audit covers CZ00, FRDX, DE28 and GR0V at level 3. All **653 path starts** resolve to exact native coordinates of the higher-level link's stored source endpoint, with no unresolved or mismatched starts. UK00 was also requested by the sample selector but had no non-empty matching level-3 entry, so it is not counted.

Four paths contain just one absolute command with opcode zero. All four match both higher-level endpoints. Twenty adjacent absolute-command pairs following opcode zero have identical connecting node coordinates. These checks support the address and orientation interpretation. They do not establish the effect of nonzero opcodes or compact commands, or validate every absolute target throughout all levels.

Example: CZ00's first higher-level descriptor is at byte `0x6A` of the vector section in `ED722_6_3.b`. Its first command references packed word `0x0001E96F`: lower block ordinal 1, descriptor word `0x296F`, path-start flag set, stored-forward orientation. The referenced lower edge starts at native `(1013571, 5410707)`, exactly the higher edge's source. It ends at an intermediate node, so further commands are necessary to reach the higher edge's destination.

## Encoder primitives and limits

`LayerReferences.makeIndex` rebuilds absolute addresses, short deltas and stream anchors after higher-level descriptor relocation. The serializer recalculates region sizes, offsets, command count and alignment. A test moves an indexed descriptor beyond the u8 delta range and verifies the resulting extra index row without altering the command stream.

`ReferenceCommand.relocatingAbsolute` changes the referenced block ordinal and descriptor word offset while preserving the opcode, path-start flag and stored-orientation flag. It rejects compact commands and out-of-range targets. Callers must still verify that the new address identifies the intended lower-level link. This does not regenerate path commands from a new graph.

Unknown opcodes and ordering are preserved. Tests cover count mismatches, padding, duplicate index addresses, relocation range, and the two address spaces. No original ISO or recovery-map bytes were modified.

## Reproduce and next work

- `sh explorer/test-references.sh`: all companion sections, paired-vector address checks and index regeneration; `reference-validation-v09.json`.
- `sh explorer/test-reference-anchors.sh`: lower-level graph coordinate checks; `reference-anchor-validation-v09.json`.
- `sh explorer/test.sh`: synthetic serialization and relocation tests.

`cz00-layer-references-v09.json` contains decoded index rows and raw framed commands. The anchor report also groups CZ00's commands by path and records endpoint coordinates.

Next decode the `01`/`10` compact command classes and the low six bits of absolute-command opcodes. Use the explicit anchors and final higher-level endpoint as independent constraints. Only after each path is expanded and validated should its lower-level quantities be summed to test the cost/length packing and aggregation hypotheses.

## Follow-up on the verified replacement image

[REFERENCE-COMMANDS.md](REFERENCE-COMMANDS.md) records analysis 0.10, its 11-tile anchor audit, count controls and exact continuation counterexamples. Use `test-reference-commands.sh` for this newer verified-source workflow; the older scripts above retain their historical recovery-image defaults and are rejected by current strict source admission.

## Analysis 0.12 follow-up

[REFERENCE-BLOCK-LISTS.md](REFERENCE-BLOCK-LISTS.md) resolves the compact suffix grouping and block-ordinal encoding across the verified disc, decodes the corresponding XAC partition bounds, and extends constrained reconstruction to whole absolute-reference groups. Compact block addresses are resolved; their engine role is still unknown.
