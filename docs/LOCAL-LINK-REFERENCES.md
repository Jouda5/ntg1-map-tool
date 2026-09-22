# Detailed local link references — analysis 0.14

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

**Analysis 0.15 update:** [LOCAL-ENDPOINT-GROUPS.md](LOCAL-ENDPOINT-GROUPS.md) resolves the payload modes, target low bit and short-form control bit 5 as ordered stored-end groups and reciprocal endpoint tags. Statements below describing those fields as unassigned record the earlier state. Other control fields, longer-record prefix values and relationship applicability remain unresolved.

The previously opaque local tails contain structured references to **other forward link descriptors**. Both their short and long record forms now have a checked parser and inverse encoder. This identifies another set of addresses that must be relocated when editing a map.

The 19-tile reference fixtures contain **92,282 nonzero-mode tails**, with **159,728 records**. Every target resolves to a forward descriptor in the specified vector block; all **604,728 tail words** reconstruct exactly. A separate Swift audit of **48 fresh detailed tiles plus NL01/FI01 regression fixtures** validates **396,330 references** in **245,035 tails**, with **1,574,792 exact word comparisons** and zero errors. This is sample coverage, not a whole-disc local-reference audit.

## Record grammar

This grammar is validated for the detailed `_1.xac` local tails in payload modes 1, 2 and 3. Those mode bits themselves retain their original values; the encoder does not yet derive the appropriate mode for newly generated records. Higher-level payloads have additional quantity suffixes and are deliberately outside this parser's scope.

Every physical word participates in the existing outer payload continuation: bit 15 is set on every word except the last word of the payload. Strip that bit before interpreting the values below.

Each local-tail record contains, in order:

1. A control word.
2. **Three additional u15 values if control bit 8 is set.** Their meaning is unassigned.
3. A u15 target word: its low bit is preserved separately, and `target & 0x7FFE` is an even byte offset from the target vector section's start to a forward descriptor.
4. A u15 vector-block ordinal if control bit 13 is set. Otherwise the target is in the source descriptor's own block.

Control bit 14 means another local-tail record follows. It must be clear on the final record. The record sizes are therefore **2, 3, 5 or 6 words**. In the longer form, the three additional values precede the target; interpreting the first of those values as an address was disproved by target-resolution checks.

| Control bit | Established storage role |
|---|---|
| 8 | Three extra values precede the target word |
| 13 | An explicit target block ordinal follows the target word |
| 14 | Another record follows in this local list |
| 15 | Outer payload continuation, also present on all other words |

Other control bits and the target word's low bit are retained without assigning travel, turn, direction or instruction semantics. The three extra values are not labeled as distances, times or coordinates. In the 19-tile sample, 84,762 records use the longer form and 74,966 the short form; every record in both groups resolves to a forward descriptor.

The target byte offset includes the vector section's 20-byte header. It is **not a word offset**, node index, global block ID or member-relative offset. The optional block ordinal indexes the detailed member's complete physical `VEKTORBLOCK` sequence, including any block omitted from visible geometry. Validation confirms both that the target exists and that it belongs to the requested block, preventing an oversized offset from accidentally resolving into a following block.

## Concrete examples

In `ED722_FI01_1.xac`, forward descriptor byte **60344** has this mode-1 tail:

```
CA90 D674  DA90 D71D  CA90 D636  8A90 56FB
```

Its source block begins at member byte 38140. Removing the outer continuation and separating the target low bit gives:

| Target word | Even block-relative byte offset | Retained low bit | Resolved member byte |
|---|---:|---:|---:|
| D674 | 22132 | 0 | 60272 |
| D71D | 22300 | 1 | 60440 |
| D636 | 22070 | 0 | 60210 |
| 56FB | 22266 | 1 | 60406 |

All four are actual forward descriptors. Link 60406 connects a node in block 1 to a node in block 2. That supplies a concrete encoded dependency reaching block 2 in the earlier higher-level path-7744 counterexample, whose visible walk and immediate neighbors did not visit block 2.

A longer record observed in CZ00 is:

```
A700 9067 B4B1 869B A01F 0002
```

It retains three values `[4199, 13489, 1691]`, then target word 8223, then block ordinal 2. The even target offset is 8222; CZ00 block 2 begins at 66104, giving forward descriptor byte **74326**. Its target low bit is 1. The standalone record ends its local list, while its intermediate words still carry outer continuation bits.

## Decoder, encoder and Explorer exports

`LocalLinkTail.parse` returns `LocalLinkReference` records with:

- `tailWordOffset`: control-word position within the local tail.
- `controlWord`: preserved control bits 0–12, including the longer-form selector.
- `prefixValues`: the three additional values, or an empty array.
- `targetDescriptorByteOffset`, `targetLowBit`, and optional `explicitBlockOrdinal`.
- `resolvedTargetByteOffset` when the detailed geometry loader has validated the target against an actual forward descriptor in the correct block.

For source provenance, the local tail begins at:

```
sourceForwardDescriptorByte + 2 + 2*(attributeWords.count - localTail.count)
```

Add `2*tailWordOffset` to locate an individual record's control word. Its target word follows the control and any three prefix values.

`LocalLinkTail.encode` reconstructs record widths, optional block fields, list termination and outer continuation. `relocating` changes a target address and explicit-block selection while retaining the low bit, control bits and the three extra values. Tests move an address, move it to another block, and change an explicit target into an implicit same-block target; they also reject odd/out-of-range addresses, missing blocks, malformed list endings and truncated longer records. These operations return buffers only and do not write to the ISO. They do not choose valid semantic relationships between newly created roads.

The rebuilt Explorer includes `attributeDecoding.localReferences` in **detailed geometry JSON exports**. Raw `localTail` words remain available. Invalid or unresolved local references produce diagnostic notes. The geometry integration test validates all **25,186 references** exported from the NL01 and FI01 regression tiles against the independent structural audit. Map lines still represent decoded graph geometry; these local relationships have not been interpreted as additional roads or routing permissions.

## Revisiting the eight class-01 counterexamples

For each baseline path, start with its immediate-neighbor blocks below the first partition cutoff. Then inspect the local references on links incident to its nodes, including each referenced link's two endpoint blocks.

This finds explicit encoded relationships reaching the previously unexplained block in **all eight** counterexamples listed in [VECTOR-PARTITIONS.md](VECTOR-PARTITIONS.md). The JSON report includes every source descriptor, local record and target descriptor supplying that evidence. It does not prove which relationship caused the vendor to include that block.

The distinction between the two record forms matters:

| Candidate class-01 generation rule, after removing explicit blocks | Exact matches among 4,063 baseline paths | Covers every recorded class-01 block |
|---|---:|---:|
| Immediate neighbors only, previous analysis | 4,055 | 4,055 |
| Neighbors plus all incident-link local references | 3,399 | 4,063 |
| Neighbors plus only short-form incident-link references | 4,024 | 4,063 |

Thus indiscriminate expansion overreferences blocks. The short-form rule accounts for the missing blocks but introduces extra blocks on 39 paths. A further speculative bit-5 endpoint filter reduces that to 35 counterexamples; it is not installed as a semantic decoder. Those exact failure locations are preserved in the report. Outgoing-only, incoming-only and combined path-link reference checks also fail as universal list-generation rules.

The address structure is established independently of these class-01 hypotheses. An encoder can now preserve and relocate this relationship data, but it cannot yet regenerate its control words, extra values or the hierarchy block lists from new road geometry.

## Validation and reproduction

```sh
# Independent Python framing, inverse and target checks on the existing 19 tiles:
python3 work/local_tail_probe.py
# Swift fresh-tile audit and two real geometry-export integration checks:
sh explorer/test-local-links.sh
# Block-dependency experiments and retained counterexamples:
python3 work/local_link_dependencies.py
# Malformed inputs, address relocation and geometry-export tests:
sh explorer/test.sh
# Rebuild the native app with the new export fields:
sh explorer/build.sh
```

The fresh audit selects sorted detailed-member indices congruent to 17 modulo 61, excluding all 19 earlier reference tiles, and adds NL01/FI01 as regressions. Its 50 members contain 1,066 blocks and 2,029,642 forward descriptors. Fresh tiles alone contribute 371,144 references; the two regression members overlap the earlier Python sample and must not be double-counted as new coverage. `sh explorer/test-local-links.sh --all` is available for a future complete detailed-member scan, which has not been run in this analysis.

Outputs:

- `outputs/local-link-fixture-validation-v14.json`: 19-tile counts, exact word reconstruction and target checks.
- `outputs/local-link-validation-v14.json`: fresh/regression selection, counts, target examples, geometry-export integration samples and errors.
- `outputs/local-link-dependencies-v14.json`: all eight earlier counterexamples with reference evidence, candidate-rule comparisons, and new overinclusion counterexamples.

The verified source is `mbndvdca-entg1v19.iso`; normal Swift admission verifies all nine vendor MD5 files. The original recovery files and source image remain unchanged.

Next priorities are the control fields and applicability of these local relationships, the three longer-record values, and validation across every detailed member. Then test the still-ambiguous hierarchy walks against established relationship semantics. Complete curves, names, legal routing and cost aggregation remain separate encoder requirements.
