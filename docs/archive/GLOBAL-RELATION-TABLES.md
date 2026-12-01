# Global relation table storage and context — v71–v73

## Scope and phase status

These are Phase 2 source-context and physical-storage results. Phase 2 remains incomplete: no FE operand execution, relationship applicability, access, one-way or turn rule follows. See the [phase review](PHASE-DEPENDENCY-REVIEW.md) for priorities.

V71 captures every byte of `FE_MIX_INFO` (177,468 bytes, version 2) and `VIA-LISTE` (56,608 bytes, version 3). Native and independent Python admission recheck the current source and nine vendor MD5 payloads. V72's native auditor reuses that capture; its independent Python verifier rereads the source. Their complete fields and model reports agree.

## VIA physical storage

The section contains 943 fixed 60-byte records after a 28-byte prefix: `28 + 943 × (28 + 32) = 56,608`. Each record carries an explicit signed point, signed rectangle, two supplied u16 words and 32 raw label bytes. The serializer derives counts and extents and reconstructs the complete section exactly. Label encoding and the two words' meanings remain unassigned.

All rectangles are ordered. All 943 points satisfy both floor-midpoint and truncation-midpoint checks; those policies cannot be distinguished by this source. Synthetic negative odd inputs distinguish them but add no vendor evidence. Coordinate units, reference/routing roles and independent label edits remain unproven.

## MIX retained failure

The declared candidate starts at +32, treats the little-endian u32 at +28 as a count of 7,349, and uses an eight-byte row prefix followed by high-prefix-byte-counted four-byte tuples. It reaches the exact section end but yields **10,758 rows**, so the count model fails. Seven fixed controls also fail complete count/extent admission. No MIX inverse is admitted; tuple values and field namespaces remain uninterpreted. Complete consumption alone does not validate a layout.

## Evidence and pending work

- [V71 capture ledger](../../work/global-relation-v71-evidence.json).
- [V72 final ledger](../../work/global-relations-v72-evidence.json): 3,964 bindings, eight new tests, recorded complete suite **813 passing tests**.
- [V72 independent verification](../../outputs/global-relations-v72/verification.json) and [native audit](../../outputs/global-relations-v72/native.json).
- [V73 selection](../../work/mix-field-context-selection-v73.json), [complete projection](../../outputs/mix-field-context-v73/context.json) and [final ledger](../../work/mix-field-context-v73-evidence.json): 3,969 bindings verified; no revised count/reference model scored.

## V73 descriptive context and next question

The complete native/raw candidate rows agree before projection. All 10,758 candidate header words are zero; scalars range from 9 to 3,975,276, are unique and are strictly ordered. Unique header/scalar keys also number 10,758, so they do not supply the proposed 7,349 count. High prefix bytes range from two to five. The complete low-byte histogram is retained in the report, without assigning flag classes.

There are 22,843 candidate tuples. Every first word has bit 15 set and bits 12–14 clear; first words range from 32,781 to 35,672 (lower values 13–2,904), with 2,482 distinct values. Second words range from zero to 12,723, with 6,838 distinct values. These are reused-source descriptions, not a validated MIX grammar or reference namespace.

The next bounded question is whether the tagged lower values and second words identify tile/node records in independently established source inventories. Declare competing global-block, local-ordinal and byte-offset models before scoring, and require actual source identity/geometry corroboration rather than range membership. The original count failure remains unchanged. This projection adds no tests; the latest recorded full suite remains 813 at v72.

Exports remain refused. Review any subsequent source-association result against the Phase 1/2 foundation gates before choosing more storage work. Source images and frozen evidence remain unchanged.

## Subsequent association stops

[V74/v75](MIX-NODE-ASSOCIATIONS.md) execute the proposed address/FE questions with separately frozen controls. All 24 common-point models fail discovery and all eight FE scalar/row local-context models have zero source/neighbor hits; 822 tests pass. V74 withheld associations remain untested. Its prior next question above is historical; use the current plan for source entity/order work. The original MIX count failure and VIA semantic gaps remain unchanged.

## Subsequent name-record association

[V80/v81](MIX-NAME-IDENTITY.md) supports fine-member zero-based ZE-NAMEN record IDs on eight discovery/eight reserved MIX rows, with common raw text/class on all 56 tuples and 836 tests. The original MIX count failure and earlier stopped models remain unchanged. Optional tag/trailer context is the next separate question; no FE/travel generator or integrated export is admitted. Earlier next-task paragraphs above are historical.
