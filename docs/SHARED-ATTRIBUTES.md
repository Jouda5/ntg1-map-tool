# Shared attribute records — version 0.7

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

## Dictionary and record order

The intact `ATTRIBUTE` section in `ED722.xah` has a version-1 payload of 8,200 bytes. Bytes 0–1 are the version; bytes 2–3 remain reserved/uninterpreted; bytes 4–7 contain the unidentified identity word `5959DDA5`. The remaining bytes hold 2,048 big-endian u32 entries. The dictionary index is the low 11 bits of a direct link's first payload word, when bit 11 is clear.

The following order accounts for the observed payload fields:

1. First payload word: dictionary index or backward distance, local flags, and outer continuation bit.
2. If first-word bit 14 is set: one link-local scalar word.
3. For a direct record: expand the selected dictionary word and consume its optional extensions, as described below.
4. Retain the remaining words as the link-local tail. A backward reference omits step 3; its shared record is selected from the earlier direct descriptor.

First-word bits 12–13 give a local mode (0–3). The meaning of the scalar and the nonzero modes remains unknown. They are not assigned travel permissions or road classes.

## Expanding the dictionary word

| Condition | Consumed data | Operation |
|---|---|---|
| Dictionary word bit 31 set | One word | Replace the high 16 bits with this word's low 15 bits |
| Dictionary word bit 15 set | One word, after any high replacement | Replace the low 16 bits with this word's low 15 bits |
| Expanded word bit 30 set | Two words | Preserve a pair of 15-bit data words |
| Expanded word bit 29 set | One or more words, after any pair | Bit 14 continues the list; the first word with bit 14 clear ends it; low 14 bits are the stored values |

Bit 15 on payload words belongs to the previously decoded outer continuation framing. It is separate from the list's bit-14 continuation rule. The expanded dictionary word retains bits 29–30 and all other non-escape bits. The semantic meaning of these flags, the pair, the list and the remaining packed fields is not yet established.

For example, dictionary entry 2047 is `80008000`. A direct payload beginning `97FF C201 88B3 8000 9000 ...` selects that entry, expands its high word to `4201` and low word to `08B3`, yielding `420108B3`. Bit 30 then consumes the pair `8000 9000`. Remaining words belong to local mode 1. A bit-14 local scalar, when present, is consumed before these overrides.

## What a backward reference selects

The referenced descriptor supplies the dictionary index, expanded dictionary word, optional pair and optional list. The current link retains its own first-word mode, optional scalar and local tail. The earlier link's local fields are not copied. Geometry JSON exposes this structural resolution under `attributeDecoding`, including `sharedRecordOffset`, `dictionaryIndex`, `expandedDictionaryWord`, `pairWords`, `listWords`, `localMode`, `localScalarWord` and `localTail`.

Offsets are member-relative byte offsets to descriptors. Exported scalar/pair/list/tail words retain original continuation bits; their data widths are given above. Raw `attributeWords` remain available. Semantic inheritance or override behavior beyond this structural division still requires firmware behavior or further independent format evidence.

## Additional higher-level suffix

With local mode 0, detailed `_1.xac` payloads end immediately after their shared record (or local scalar for a reference). Higher-level `_2.xac` and `.b` records instead retain exactly two local words. Those two words are present even when shared attributes come from a backward reference. Their units and meaning are unresolved; they must not be called distance or route cost yet.

Nonzero local modes retain a longer opaque tail. Their internal boundaries, relationship to intermediate geometry and routing behavior remain future work. The mode-0 endings provide a stronger independent boundary check than the nonzero-mode tails, whose complete grammar has not been decoded.

## Structural encoding and tests

`AttributeDecoder.encodeDirect` accepts a selected dictionary index, expanded packed word, pair/list values and preserved local data. It emits required high/low overrides, regenerates list continuation flags, and regenerates outer continuation flags after assembling the payload. It rejects incompatible dictionary entries, missing or extra extension fields, and values outside the representable widths. It does not choose a dictionary entry, rebuild the dictionary, assign semantic attributes, encode local shape grammar or relocate a whole graph.

The 66-member encoding sample covers 1,474 blocks and 1,139,501 payloads. All **893,582 direct records** re-encode exactly from the decoded packed word, extension values and preserved local tail. It also checks 245,919 references. There are zero reported errors. Synthetic tests alter an expanded word, scalar and list length, then verify the decoded result; they also check that a reference does not inherit another link's local tail. These are structural mutations, not proof of valid navigation behavior.

Reproduce the sample with `sh explorer/test-attributes.sh --sample`; output is `attribute-encoding-sample-v07.json`. The whole-disc structural scan is `attribute-validation-v07.json`, reproducible with `sh explorer/test-attributes.sh`. The initial whole-disc scan predates the structured encoder check; distinguish its raw field reconstruction from the sample's structured re-encoding. Future runs of the script include both checks.

The completed whole-disc scan covers **108,552,368 payloads in 66,072 readable block copies across 5,843 members**, with zero structural errors. It resolves all 22,687,835 references to direct shared records. Direct records include 1,259,760 high-word overrides, 1,724,520 low-word overrides, 2,025,199 pair extensions and 3,156,187 list extensions. There are 10,251,163 link-local scalar fields across direct and referring records.

The mode-0 ending checks account for 92,717,557 detailed records with no remaining words and 2,763,857 higher-level records with exactly two remaining words. Nonzero-mode tails remain opaque. Block copies are not deduplicated, and unreadable/undiscoverable sections are excluded. Inputs match the version-0.6 payload scan's recovery files; see [PAYLOAD-REFERENCES.md](PAYLOAD-REFERENCES.md) for map identity and recovery scope. All 29 existing real-disc regression tiles pass without attribute warnings, and the app build and synthetic field tests pass.

## Next decoding target

Resolve the two higher-level suffix values and the local mode grammar using corresponding links across graph levels and the `ETA-KOSTEN` data. The expanded attribute words also provide consistent values against which road class, access and direction hypotheses can be tested. Full names, geographical projection, shape data and hierarchy construction are still required before a replacement-map encoder is viable. The recovered ISO and ddrescue map were only read.
