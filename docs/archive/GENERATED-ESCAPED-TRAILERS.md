# Generated escaped block trailers

November 14, 2026. The block stream writer now generates ZE trailers for local
block ordinals 0 through 32,767. It derives memberships from emitted associations,
encodes the lead-byte continuation and extension bytes, and rebuilds the name
flags, stream, anchor pointers, aligned regions and complete frame header.
The input is a matching trailer-free ZE frame from the existing name writer.
[Stream writer and typed Python reader](../../webapp/ntg/street_block_stream.py)

| Ordinal | Final-element bytes |
|---|---|
| 125 | `7d` |
| 126 | `7e 00` |
| 381 | `7e ff` |
| 382 | `7f 01 7e` |
| 32,767 | `7f 7f ff` |

Only the lead byte carries continuation. Extension data can contain `ff`.
The writer preserves text, class catalog values, tags, keys, dictionary and road
association values while regenerating their physical placement. Three direct
format regression cases remain byte-identical to the previous writer's output.

The typed Python and Swift readers expose each name's text, record boundaries,
tag, block ordinals and exact trailer bytes. Every field agrees with independent
raw reconstruction across 144 records. The Python general name decoder's saved
observations show an error at the 126 control and incorrect text at the 381
control because it uses a different trailer boundary rule. The typed reader
profile needs integration into the viewer name flows during image acceptance.
[Swift reader](../../explorer/Sources/StreetBlockNames.swift)

| Control | Name records | Real vector blocks | Stream growth | Frame growth |
|---|---:|---:|---:|---:|
| Blocks 126/127 | 48 | 128 | 20 bytes | 20 bytes |
| Blocks 381/382 | 48 | 383 | 24 bytes | 24 bytes |
| Maximum field 32,766/32,767 | 48 | Field control | 30 bytes | 32 bytes |

The maximum control exercises the standalone encoded field and complete name
stream. Geometry and registered-vector readback cover the first two controls.
The raw audit independently validates all graph coordinates and reciprocal road
descriptors, semantic ZE ownership, every name and metadata value, all nine
anchor pointers and every generated frame byte.
[Independent verification](../../outputs/generated-escaped-trailers-2026-11-14/independent-verification.json)

Both original builds return every 224-byte public name buffer correctly across
288 calls and 2,262,068 instructions. This covers names following escaped
trailers and all anchor blocks. Eighteen original public trailer-window calls
check the decoded values, runtime-base wrap, skipped elements, complete guarded
output buffers and the actual per-element table reads. The original setter
selects profile 1 under the existing initialized owner and namespace-1 contract.

Eight original fallback calls and both address reader libraries agree on four
queries. The full state model checks publication, the name cache, metadata owner,
iterator, geometry cache, outputs and guards. It also checks 3,122 source reads.
Returned physical member offsets are 14,716 and 14,868 for blocks 126/127, and
44,296 and 44,448 for blocks 381/382. The input HNR rows are empty for these
fallback controls. The inherited registry, allocation, lock and file services
remain the runtime boundaries.

The completed code audit covers 2,986 original locations, 337 relative targets
and 270 literal references using 543 retained captures. Its evidence inventory
has zero missing instructions or literal bytes. Twelve invalid inputs and three
corrupted outputs refuse. Controls include truncated extensions/continuations,
type and range violations, ordinal overflow, wrong extension data, continuation
loss and a stale anchor that still points at a valid reset name.
[Code audit](../../outputs/generated-escaped-trailers-2026-11-14/trial-v2/code-audit.json)

The first artifact trial stopped before emission because an artificial padding
name reached anchor 48 with a digit outside the inherited key writer's domain.
V2 replaces the existing padding row in the 48-name template with the east-only
street. The initial declaration, source and failure log are preserved. Production
codec and reader code retain their predeclared hashes. The controls are authored
validation, with existing source contracts reused for corroboration.

Remaining work includes reader-profile integration in the viewers, address
side/count generation, locality/postcode membership, class and area selection,
auxiliary values, empty-POI and container/image integration. Independent quantity,
relationship/legal-travel and hierarchy generation, and the licensed provider
conversion remain required phase exits. Hardware acceptance and Phase 7 remain
deferred.

The checkpoint preserves the completed direct-trailer parent and all new
sources, declarations, retained fixture failure, generated members, original
reports and independent checks. Original ISO verification remains inherited.
[Checkpoint manifest](../../outputs/generated-escaped-trailers-2026-11-14/manifest.json)
