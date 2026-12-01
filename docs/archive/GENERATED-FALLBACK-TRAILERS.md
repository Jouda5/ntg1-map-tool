# Generated street block trailers and fallback positions

November 14, 2026. The direct-block trailer writer now derives each name's
ordered vector-block membership from its emitted ZE road associations. The
compiled trailer sets the continuation bits, preserves explicit width when
ordinal zero is last, and marks only names that have associated roads.
The existing literal serializer regenerates the stream, anchor pointers,
name flags, section offsets and enclosing frame length.
[Metadata-checked entry point](../../webapp/ntg/street_block_trailers_v2.py)

The V2 entry point verifies class codes and parent-normalization flags against
the serialized catalog and word table, in addition to the original text and
tag checks. The audit records a class mismatch accepted by V1 and rejected by
V2. Both versions produce the same bytes for every declared valid input.
The earlier source and its declaration remain preserved.

Three authored members exercise base and edited graphs and a 126-vector boundary
control. They contain 144 name records, 19 populated trailers and 130 vector
blocks across the three trials. The street frames grow by 8, 8 and 12 bytes.
The raw checker reconstructs every trailer from semantic road ownership and
checks exact ordinal and continuation bytes. HNR offsets move with the new ZE
extent. Association and dictionary bytes and catalog values remain consistent.
[Independent verification](../../outputs/generated-fallback-members-2026-11-09/independent-verification.json)

Both original firmware builds pass all six nonpositive-number queries, giving
12 original calls. The Python and Swift address readers agree with every
returned reference and midpoint. The edited west street moves from block 0,
member offset 100, to block 1, member offset 238. The boundary control generates
`[124, 125]` for one street and `[125]` for another. The fallback and numeric
queries for the shared street select their respective first road references.
[Reader results](../../outputs/generated-fallback-members-2026-11-09/reader-verification.json)

Original code executes ZE publication, header/context extraction, name-cache
production, trailer and association iteration, geometry materialization and
midpoint calculation. The retained full-state model checks the complete name
cache, metadata owner, fallback iterator, publication state, outputs and guards.
The run includes 4,460 checked source reads. Retained REA evidence covers 2,515
executed locations, 283 relative targets and 222 literal references in both
builds. Seven invalid generation inputs and two corrupted trailers refuse.

The supported literal-serializer profile covers direct block ordinals 0 through
125. Block 126 requires the escaped block stream grammar and is rejected by this
entry point. Runtime registry, owner/cache allocation and file services use the
retained initialized harness. The controls pad name tables to complete sixteen
record cache blocks for the inherited full-state checker. Additional cache
layouts and profiles require their own evidence.

Remaining work includes escaped trailer generation, class and area selection,
MMI auxiliary values, address sides and count provenance, locality/postcode
membership, and final container/image integration. Independent quantities,
relationships, legal travel, hierarchy generation and the licensed provider
conversion remain required phase exits. Hardware acceptance and Phase 7 remain
deferred.

The checkpoint is additive to the generated numeric-address checkpoint. The
November 9 folder preserves the original trial date. The November 14 audit and
metadata check complete the checkpoint.
[Checkpoint manifest](../../outputs/generated-fallback-members-2026-11-09/manifest.json)
