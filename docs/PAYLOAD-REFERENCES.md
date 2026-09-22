# Link payload backward references — version 0.6

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

## Address rule

The first word after a forward link descriptor has a reference form when bit 11 (`0x0800`) is set. Its low 11 bits hold an unsigned backward distance in **16-bit words**, measured from the referring forward descriptor to an earlier forward descriptor in the **same vector block**:

```
distanceWords = firstPayloadWord & 0x07FF
targetDescriptorWord = referringDescriptorWord - distanceWords
```

The distance must be 1–2047 and the target must be an independently parsed forward descriptor. A value merely resembling a descriptor inside a coordinate, node metadata, or another payload is not a valid target. The remaining high bits and subsequent payload words are retained unchanged. Existing continuation framing still applies to the referring payload.

When bit 11 is clear, the low 11 bits are an inline value. They are consistent in width with the 2,048-entry global `ATTRIBUTE` table, but an 11-bit range match alone does not establish the complete attribute decoding contract. Do not label these values as road classes or travel permissions.

## Concrete examples

In `ED722_VA01_1.xac`, vector section at member-relative `0x17C`:

| Referring descriptor word | First payload word | Distance | Target descriptor word |
|---|---|---|---|
| `0x62` | `0x0809` | 9 words | `0x59` |
| `0xA5` | `0x084C` | 76 words | `0x59` |
| `0x107` | `0xA84E` | 78 words | `0xB9` |

The first example's member-relative descriptor byte offsets are `0x240` and `0x22E`. The earlier payload is `87F7 90AE 8102 0000`; the referring payload is the single word `0809`. Other references have their own following words and different upper flags. Resolving an address does not prove which fields are inherited, overridden, or combined. The reader therefore exposes the reference without substituting the entire target payload.

## Encoding and relocation

`PayloadReference.encode` regenerates the low 11 bits from new descriptor addresses, preserving `firstPayloadWord & 0xF800`. Moving only the referring descriptor forward by 16 words changes `A84E` to `A85E`; moving both descriptors equally leaves `A84E` unchanged.

The primitive rejects a forward target, a zero distance, a target before section data, and distances above 2,047 words. If relocation exceeds this range, a future encoder must select a nearer reusable record or emit a valid inline representation. That fallback requires the remaining payload semantics and is not implemented. The primitive does not validate the target record by itself; callers must use the parsed descriptor table, as the reader does.

Synthetic checks cover every combination of the 16 upper-bit patterns and 2,047 representable distances (32,752 combinations), unchanged reconstruction, independent source/target movement, and invalid destinations. `sh explorer/test-payloads.sh` performs an independent read-only disc scan using node framing and verifies candidate targets against actual forward descriptors. Its machine-readable results are in `payload-validation-v06.json`.

## Disc validation result

The September 10 scan inspected 5,843 `.xac`/`.b` members and parsed 66,072 readable vector-block copies containing 108,552,368 forward-link payloads. All **22,687,835** backward references addressed an earlier independently framed forward descriptor: zero invalid targets and zero reference chains. Every target's first payload word had the continuation bit set; none was a single-word inline payload. Higher-level duplicate block copies are included in these counts, not deduplicated. Unresolved or undiscoverable sections are excluded; this is not complete recovery of the disc.

This scan used the current `ntg1.map` (17,113 bytes, ddrescue timestamp 2026-09-10 16:57:41), reporting 8,509,440 unresolved bytes. Its SHA-256 is `788ac61c0afb3e0a3eb8339f553bac5cf9dbd3eba7632671ab5e8283ce32fb03`. The source ISO is 4,671,111,168 bytes. These inputs differ from earlier audits, so their coverage counts should not be attributed solely to decoder changes.

The updated app also passes all 29 real-disc regression tiles with no payload-reference warnings. The app build and synthetic suite pass. Only decoder code, the app bundle and derived analysis outputs were written.

## Reader and remaining work

Geometry JSON now includes `payloadReferenceOffset` on matched links using this form. It is the target descriptor's byte offset relative to the containing member, in the same address space as `recordOffset`. Raw `attributeWords` remain available. An absent field means no validated reference was exported; malformed references produce a coverage note.

Next, determine exactly which target fields are reused, decode the upper mode bits and extra words, and relate the inline values to `ATTRIBUTE`, shape data and routing extensions. Full name decoding and graph hierarchy construction remain separate encoder blockers. No source recovery bytes are changed by this analysis.
