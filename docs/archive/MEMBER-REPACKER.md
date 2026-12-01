# Restricted member repacker — Phase 5A

Latest restricted key result (October 4, v27): The [v27 restricted street key inverse](STREET-SEARCH-KEYS.md) matches **30/30 admitted anchor keys** across Vatican/Monaco and header-reserved French FR5D. Retain uppercase ASCII letters/spaces and delete commas before eight-byte truncation/padding; unknown bytes anywhere in anchor text refuse. Independent raw Python/native Swift agree on **646 source records / 416 admitted records**, **340/340 ordered adjacent admitted pairs** and informative reserved comma cases. All **498 Python tests**, native controls and seven report-tamper refusals pass. This is scoped key storage plus necessary ordering consistency, not complete vendor search behavior. Repeated-space collapse and several alphabet-prefix cases remain undiscriminated; classification/opaque metadata, FLDB/ISO and device gates still block member export. Apps, production writer and source ISO remain unchanged. The key inverse is not yet integrated into section/member production.

Previous current dependency result (October 4, v26): The [v26 current street-edit contract](STREET-EDIT-CURRENT.md) passes independent raw Python/native Swift checks for the reused Vatican record-1 edit using v25 generation. Catalog/ordinals remain identical; +88/+92/+96 and padding are valid; 143 road links, two house references and 48 MMI rows remain consistent. All **482 Python tests**, three native/raw structural refusals and six source-report tamper refusals pass. Recompression adds 584 bytes; the incremental edit adds 12 aligned bytes. The edited member fits the numerical source allocation interval with 152 bytes remaining, but FLDB updates are unproven. Raw neighbor/anchor byte-order diagnostics pass without establishing vendor search behavior. Only sections/audit files were saved; apps, production writer and source ISO are unchanged. Export remains refused for classification/search, opaque metadata, container/ISO and device gates. These diagnostic sections remain separate from the unchanged-only production writer.


Previous standalone result (October 4, v25): The [v25 class-catalog generator](STREET-CLASS-CATALOG.md) derives the name-word high byte and trailing catalog from explicit per-record u16 class codes. All five selected sources have unique, fully used catalogs ordered by first name-record use; the reserved `DE5T` table passes with 40 names / 35 rows. Independent raw/native checks cover **22 sections / 34,059 names / 656 catalog rows / 4,074 road links**, including **631 source names / 109 rows**. All **466 Python tests** and nine native mutation/schema controls pass. Codes remain supplied context; their byte meanings and a text-to-class rule are unproven, and catalog-relative word units are equivalent to ordinals. Production writer/verifier, apps and source ISO remain unchanged; member export stays refused. These prototypes remain separate from the unchanged-only member writer.

Latest dependency result (October 4, v24): The [v24 trailing-row study](STREET-ROW-DEPENDENCIES.md) reaches a bounded stop: none of ten declared metadata/dictionary membership/order models explains the rows in three reused tables or the header-reserved 14-name `MK02` table. Independent raw/native checks agree on **591 names / 74 rows**; all **452 Python tests** and native synthetic controls pass. The name-word high byte uses exactly `0..row_count-1` in all four tables, supplying a descriptive observation for a separate ordinal/catalog audit. V23 physical storage remains valid in scope; row-code meanings and member export stay unresolved. Production writer/verifier, apps, ISO and previous evidence remain unchanged.

Latest standalone result (October 3, v23): The [v23 trailing-region generator](STREET-TRAILING-REGION.md) corrects the stale v19 street locator. Framed +88/+92/+96 and ordered u16 row storage/zero padding now derive from explicit values, with no source footer addresses or lengths. Independent raw/native checks pass on **20 sections / 33,487 names / 3,882 road links**, including **577 reused source names / 3,872 links** across Vatican/Monaco/Belgrade. All **439 Python tests** and nine native structural corruption controls pass. Row meanings/selection/order and remaining opaque/search/container dependencies still block member export. Production writer/verifier, apps and source ISO remain unchanged. These section encoders remain separate from the unchanged-only member writer.

October 3, 2026. POI research is parked for a later update. The first non-POI writer step is an unchanged-member repacker, implemented in [member_repacker.py](../../work/member_repacker.py). It constructs a new output buffer from parsed section/field objects and separately preserved spans. It does not copy the entire member as its serialization operation.

This is a **partial Phase 5A milestone**. Supported XAC header fields, vector IDs, groups, coordinates, backlinks, descriptors, boundary slots, attribute/local payloads, street words/compressed text, supported house-number fields and sampled locality headers/words/text and packed tail codes now regenerate from parsed fields. Node metadata, name dictionaries and other regions remain preserved; full known-structure integration and the dependency gate are not complete. No new roads, POI removal, relocations or device compatibility are claimed.

The separate [v17 locality section encoder](LOCALITY-SECTION-GENERATION.md) now generates compression and layout from text/explicit metadata, with independent raw/native readback on 21 sections / 476 records and all 396 Python tests passing. It is not called by this repacker. The member writer/verifier remain byte-for-byte v16; previous exact member outputs and coverage remain unchanged. Standalone synthetic text edits do not admit real-member edits.

The [v19 standalone street encoder](STREET-SECTION-GENERATION.md) now generates text compression, metadata words, layout, counts, anchor pointers and validated road-association framing from explicit inputs. Independent raw/native readback passes for **13 sections / 33,238 names / 2,243 road links**, including **334 reused Vatican/Monaco names / 2,233 links**; **415 Python tests** and nine native corruption controls pass. The first v18 source check found an omitted 32-byte footer; that failed trial is retained, and separately frozen v19 preserves the footer explicitly. Footer/integrity independence, keys/search and real-member edits remain unresolved. Production writer/verifier, exact member outputs and app UIs remain unchanged.

The [v22 street-edit audit](STREET-EDIT-DEPENDENCIES.md) identifies framed **+92 as the trailing-region byte locator** and **+96 as its extent**, independently checked on Vatican/Monaco/Belgrade layouts. The former v19 copied word becomes stale even after no-edit recompression. A Vatican record-1 text edit preserves **143 road associations, two house-number references and 48 MMI rows**, but its export correctly refuses that locator and remaining opaque/search/container dependencies. Recompression adds 584 bytes; the incremental edit adds 12 aligned bytes. All **426 Python tests** and native/raw dependency checks pass. No candidate member/ISO or app changes were written.

September 29 follow-up: the [address-edit dependency contract](ADDRESS-EDIT-CONTRACT.md) checks a one-byte Vatican value change in memory but refuses export. Entry-count and opaque metadata independence remain unresolved; all seven frozen count hypotheses fail Monaco. The count study then reached a bounded stop. V10 below adds locality reconstruction and raises the full suite to 326 tests; edits remain blocked.

## Scope and result

The Vatican member is the small primary fixture; Monaco is a larger regression fixture. Both were previously studied. This is writer integration and source reconstruction, not a fresh semantic hypothesis trial. All v1–v7, v10 and v14 source comparisons passed. V2 added structured vector coverage; v3 added attribute/local payloads; v4 added street words/text; v5 checked the merged reader; v6 added established XAC fields and vector IDs; v7 adds supported house-number storage; v10 adds locality headers, words/text and anchor pointers under the same no-mutation contract. V14 adds the complete four-byte locality tail code inverse. Neither whole-member fixture is a fresh semantic validation cohort.

| Member | Entire member | Regenerated bytes | Explicitly preserved bytes | Result |
|---|---:|---:|---:|---|
| `ED722_VA01_1.xac` | 11,540 | 4,313 | 7,227 | Every byte equal |
| `ED722_MO00_1.xac` | 81,544 | 48,514 | 33,030 | Every byte equal |

V1 regenerated 772 Vatican / 5,376 Monaco bytes. Its original report and binary results remain under `outputs/member-repacker-v1/`; v1 writer/verifier source snapshots are retained there with their original hashes.

V2 regenerated 2,754 Vatican / 29,785 Monaco bytes. Its report/binaries remain intact; the v2 writer/vector/verifier/test sources are archived under `outputs/member-repacker-v2/sources/`.

V3 regenerated 3,644 Vatican / 40,835 Monaco bytes. Its report/binaries remain intact; source dependencies, audit and test snapshots are archived under `outputs/member-repacker-v3/sources/`.

V4 regenerated 3,926 Vatican / 43,422 Monaco bytes. Its unchanged outputs and source commit remain historical after PR #2 changed `geometry.py`; v5 repeats exact reconstruction under the merged dependency hash.

V6 adds 60 regenerated bytes per member: 48 XAC header bytes and 12 vector-ID bytes. Earlier report/binary bytes remain intact; the 24 v5 implementation/audit/test sources were checked against their recorded hashes where available and copied to `outputs/member-repacker-v5-source-snapshot/` before editing.

V7 adds 176 Vatican / 4,566 Monaco regenerated bytes. Before editing, all 28 v6 implementation/audit/test files were verified against the v6 evidence and archived under `outputs/member-repacker-v6-source-snapshot/`. V6 reports and member bytes remain unchanged.

V10 adds 151 Vatican / 462 Monaco regenerated bytes. Before changing shared code, all 40 implementation/audit/test files recorded by v7/v8/v9 were hash-checked and archived under `outputs/pre-locality-v10-sources/`, with a manifest. Use that snapshot for historical code reproduction; old reports/evidence/member bytes remain unchanged.

V15 now derives tail row selection/count/size/order directly from decoded text in the canonical, unique-code subset. Byte totals remain v14; all 373 tests and independent native/raw/member checks pass. The existing four v14 native reports are rechecked rather than rerun. Before shared edits, 90 historical source files were preserved under `outputs/pre-locality-tail-order-v15-sources/`.

V16 derives anchor ordinal/count/size and stream byte pointers from compressed record widths, with keys preserved. All 168 records / 15 anchors, including four reserved PO07 anchors, agree with independent native/raw generation. Byte totals remain v15; all 384 tests and complete member checks pass. Before shared writer/verifier changes, 96 historical source files were preserved under `outputs/pre-locality-anchor-v16-sources/`. Existing four v14 native reports are rechecked and reused.

V14 adds four Monaco regenerated bytes, with Vatican unchanged. Before this integration, the 59 recorded historical implementation/audit/test files were hash-checked and archived under `outputs/pre-locality-tail-v13-sources/`. Earlier outputs and evidence remain unchanged.

Each contains ten sections. Before reading members, the production `Disc` reader opens the ISO read-only and verifies all nine vendor MD5 payloads. The [current compact evidence record](../../work/locality-anchor-v16-evidence.json) retains source, implementation, verifier and test hashes. The [run report](../../outputs/member-repacker-v16/report.json) records member ISO offsets, source/output SHA-256 hashes, implementation/dependency hashes, per-block vector/payload counts, per-table name/operation counts, XAC derivations, address statistics, byte counts and an exhaustive span inventory. The binary results are derived files under `outputs/member-repacker-v16/`.

Regenerated structures:

- Space-padded section labels and payload lengths, assembled in original order.
- XAC aggregate node/link counts from parsed records, vector count/base/span from framed blocks, and six byte cutoffs from retained partition ordinals. The first global ID is checked against the first block; each block's consecutive ID and repeated first ID regenerate together.
- Version-3 vector header version, Q15 scale and signed bounds/reference coordinates serialized from parsed scalars; node/forward-link counts regenerated from record traversal. This pass does not derive the Q15 scale or choose new bounds.
- Group markers/counts, next-group section byte offsets and signed bounds; counts checked against backlink-framed record membership.
- Compact and extended coordinates regenerated from decoded native positions and origins, retaining the source coordinate mode. The extended inverse ports the established `Geometry.swift` rule. Its unresolved upper prefix byte remains counted as preserved.
- Node backlinks and local/cross-block descriptors regenerated using explicit section byte addresses converted to word units. Every forward descriptor must have exactly one reciprocal reverse reference across the member.
- Boundary terminator and four ordered peer slots, retaining global block IDs and section-relative node byte addresses. Slot storage is rebuilt; external target resolution and travel semantics are outside this run.
- Version-2 street-table counts and table offset/length pairs; name counts checked through the existing full street decoder, association counts recomputed from parsed groups.
- Attribute dictionary selectors or backward-reference distances, optional scalar, dictionary high/low overrides, pair/list extensions, and nested list/outer continuation flags. Source dictionary choice and expanded packed values are retained.
- Local-reference control/width flags, three-word wide prefixes, exact byte targets/low bits, optional block ordinals and continuation flags. Payload mode is regenerated from independently checked reciprocal endpoint groups. Wide source-linked summary bits are checked against the resolved shared attribute word; unassigned controls and quantities are retained numerically.
- Street word metadata and compressed token/literal/prefix records, optional big-endian tags and width-preserving base-128 trailers. Source choices and metadata values remain explicit inputs.
- Street search-anchor stream offsets; keys remain preserved.
- Street-association block ordinals, group lengths, name markers, descriptor byte offsets and terminator. The unassigned group word and alignment bytes remain explicitly preserved nested spans.

- House-number known side values, source-width link references and continuation flags, record indexes and supported header counts/sizes. Exact target/street checks and opaque exceptions are detailed below.

- Locality version-3 counts/region fields, matching global dictionary identity, prefix/class words and compressed text. Every-sixteenth-record anchor ordinals/count/size and stream pointers now derive from encoded record widths. Keys, source text order/compression, layout, class meanings and dictionary choices remain source supplied.
- Complete packed locality tail codes from canonical class-4 text fields. V15 derives row targets/count/size/order from decoded text; source text/classes/text order and external meanings remain explicit inputs.

All other payload bytes are preserved and individually inventoried: remaining XAC header fields, locality anchor keys/reserved bytes/alignment, the unassigned vector-header region, node metadata, final alignment words, unassigned street-header bytes and dictionaries, ZE-NAMEN-MMI, unresolved house-number controls/side bytes/counts, local POIs and raster information. “Preserved” means outside this writer's current structured coverage, not necessarily wholly undecoded elsewhere in the repository. Preserving POI bytes in these unchanged fixtures does not reopen POI decoding.

Merged [PR #2](PR-2-MERGE-REVIEW.md) reads house numbers by street name ID and vector-link address. V7 now integrates supported house-number inverses without changing the reader or enabling edits. The changed `geometry.py` dependency hash is pinned in v5 evidence; v4 reports remain historical.

## Vector coverage and independent audit

| Member | Groups | Nodes | Extended nodes | Forward links | Cross-block reverse links | Boundary nodes | Payload reuse references |
|---|---:|---:|---:|---:|---:|---:|---:|
| Vatican | 6 | 163 | 0 | 178 | 14 | 8 | 144 |
| Monaco | 46 | 2,105 | 203 | 2,332 | 187 | 53 | 393 |

All 2,510 forward descriptors have one reciprocal reference. All 537 payload reuse references address earlier direct forward descriptors; v3 now regenerates those payloads as well. The boundary records contain 119 nonempty slots, whose external targets are not revalidated here. Monaco's 205 metadata words remain opaque; optional and extended-count framing is exercised further in synthetic tests. Street associations are now required to target an actual parsed forward descriptor.

The writer uses existing Python geometry framing; the verifier implements a separate raw backlink/group/node/descriptor walk and imports neither `GeometryDecoder` nor either writer module. It independently checks per-block counts, reciprocal relationships, payload reuse targets, exact structured-span classification and extended-prefix preservation. Whole-member byte equality remains a separate check. The audit establishes structural coverage, not legal travel or generation rules for new networks.

## Attribute/local-payload coverage (v3)

[Payload encoder](../../work/payload_repacker.py) ports the existing Swift direct-attribute and local-tail inverses. It retains dictionary choice and source data values while regenerating storage flags and references. References inherit only shared attributes; each keeps its own scalar, mode and local tail. Detailed mode zero must have no trailing words; unsupported layouts fail closed.

| Member | Direct payloads | Shared references | Scalar fields | Local records | Wide local records | Explicit block fields | Validated endpoint groups |
|---|---:|---:|---:|---:|---:|---:|---:|
| Vatican | 34 | 144 | 14 | 76 | 12 | 40 | 16 |
| Monaco | 1,939 | 393 | 187 | 841 | 296 | 50 | 345 |

Together: **2,510 exact payload inverses / 11,940 payload bytes / 917 resolved local records**. Direct records exercise 39 high overrides, 63 low overrides, 142 pair extensions and ten list extensions. All local targets resolve to actual forwards in their specified block; reciprocal endpoint groups and known source-summary bits agree. No costs or new relationships are generated.

The CLI reads the verified `ED722.xah:ATTRIBUTE` version-1 payload (8,200 bytes / 2,048 entries), records its ISO address/hash/identity word and exports `ATTRIBUTE.payload.bin` as an input dependency. The global dictionary is not modified or rebuilt. The low-level `parse_member(raw)` call still supports the earlier vector-only regression path; the v3 CLI always supplies the verified dictionary.

Each reconstructed payload span lists its **source-supplied fields**. “Regenerated bytes” measures structural serialization from fields, not recovered semantic meanings. Packed attribute bits, scalar/pair/list values, local controls and wide quantities still require source values; the encoder does not choose them for new roads. Raw node metadata remains separately preserved.

The [Swift payload audit](../../work/PayloadRepackerAudit.swift) independently parses the original source and invokes native `AttributeDecoder.encodeDirect`, `LocalLinkTail.encode` and `PayloadReference.encode`, then verifies every payload, local target, endpoint group and wide source-summary mask. The separate member verifier checks those results against raw member bytes, complete forward-descriptor coverage, span classifications and report counts. Both source readers verify all nine vendor MD5 payloads. This is implementation integration on reused fixtures, not fresh routing evidence.

## Street word/text coverage (v4)

[Name encoder](../../work/name_repacker.py) parses each compressed record into prefix/area/B5 fields, dictionary-token indexes, literal bytes/runs, explicit terminators and optional tag/trailer values. The word table regenerates presence flags; literal runs regenerate their lengths; trailers regenerate continuation bits using their source width, including nonminimal representations. Whole-name reuse includes the terminal `02`, so a duplicate can consume no text and sometimes no bytes at all. Dictionary expansion stops at NUL or through terminal `02`; unused slot tails remain preserved.

| Member | Names | Word bytes | Stream bytes | Prefix reuse | Zero-text records | Zero-byte records | Tags | Trailers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Vatican | 48 | 96 | 186 | 35 | 7 | 1 | 8 | 38 |
| Monaco | 286 | 572 | 2,015 | 250 | 19 | 3 | 11 | 272 |

Together: **334 names / 2,869 structurally regenerated bytes**. The source uses 1,615 dictionary tokens, 24 literal escapes, five literal runs and 60 explicit terminators. Nineteen names carry bit 5; its meaning is still unassigned. No nonminimal trailers occur in these two tables; synthetic tests cover them and trailers exceeding native Int64.

The new [Swift audit](../../work/StreetRepackerAudit.swift) independently decodes every original street name and association without entering POI sections. The [separate raw audit](../../work/verify_street_repacker.py) imports no writer or Python name decoder. It walks all word/text operations, verifies full consumption, all decoded fields, prefix-reset anchor targets, all **2,233** road-name references to actual forward descriptors, source dictionary preservation and structured-span classifications. It checks Swift overflow exports as explicit trailer bytes. Prior payload inverses and raw vector checks still run.

Dictionary/token/literal choices, prefix lengths, area/B5 values, tags and trailer values/widths remain source-supplied. Keys and dictionary bytes remain opaque. Latin-1 text parity verifies the readers' display convention, not a fully established character set. This milestone provides an inverse for existing structures; it does not generate new dictionaries, sorting, search keys or metadata semantics.

## Standalone street section generation (v18/v19)

The first frozen v18 candidate omitted an unassigned 32-byte source footer and failed the independent source check. Its code/evidence remains unchanged. Corrected v19 preserves that footer and unknown header/group words explicitly, generates compression/metadata/counts/layout/pointers/association framing, and independently checks every road target against actual supplied forward descriptors. All 13 sections / 33,238 names / 2,243 links pass Python/Swift readback; 415 tests and nine native corruption controls pass. Source-derived sections account for 12,388 generated / 5,280 directly supplied bytes in alternative layouts. These are separate section ledgers; whole-member byte totals and edit admission do not change. See [the detailed study](STREET-SECTION-GENERATION.md) and [v19 evidence](../../work/street-section-v19-evidence.json).

## Standalone locality section generation (v17)

The [v17 serializer](LOCALITY-SECTION-GENERATION.md) accepts ordered text/class bytes, a fixed dictionary, explicit reserved header word and keys. It chooses prefix/literal-run compression, generates words/counts, aligned region extents, anchor pointers and canonical tails, and receives no source operations/addresses. Fourteen synthetic cases plus seven reused source-text cohorts pass complete independent raw/native input and recipe readback. A synthetic text edit updates downstream pointers and resized layout. All 396 tests pass; source-derived standalone layouts use 3,006 generated / 134 supplied bytes, counting reserved-word/key bytes as supplied. Text/classes/order/dictionary remain logical inputs.

The production writer/verifier do not import or call the new serializer and remain unchanged from v16. Whole-member totals above remain v16; the previous member/native audits are hash-rechecked, not rerun. Search/key/class/integrity/device behavior and member edit admission stay unresolved. See [v17 evidence](../../work/locality-section-v17-evidence.json).

## Locality anchor positional generation (v16)

The [v16 study](LOCALITY-ANCHOR-POSITIONS.md) generates record ordinals `range(0, record_count, 16)`, count, twelve-byte row size and stream-relative byte pointers by summing encoded record widths. It receives no original anchor table/count/keys and requires nonempty prefix resets. All 168 records / 15 anchors match, including four reserved PO07 anchors; native/raw generation and all fourteen model predictions agree. Competing stride/phase/floor/unit/base/order controls fail the reserve. A terminal anchor on exact multiples of 16 remains indistinguishable in source data; empty/boundary cases are synthetic only. Keys, text order/compression and layout remain supplied.

The verified-source CLI enables this mode. `parse_member(..., locality_anchors=True)` opts in and requires the dictionary; earlier callers retain the explicit source-pointer inverse. Generated pointer, +24 count and +32 size spans declare remaining source inputs, while all key bytes remain preserved. The report adds `locality_anchor_generations`. The independent member verifier checks raw/native predictions, preserved keys and complete spans, using a projection for the earlier frozen storage audit. Exact member bytes and totals remain unchanged; all edits still refuse. See [evidence](../../work/locality-anchor-v16-evidence.json).

## Text-derived locality tail generation (v15)

The [v15 study](LOCALITY-TAIL-ORDER.md) generates tails from decoded text only. All 31 rows / 112 records match count/order/bytes, including 20 header-reserved AU1R rows. The canonical, unique-code subset selects each class-4 record in text-record order; malformed, duplicate and other-class canonical codes refuse. Source text/classes/text order and external meanings remain supplied; matching membership/deduplication controls do not establish general behavior. The CLI enables this mode. Low-level `parse_member(..., locality_tail_order=True)` requires the dictionary and opts in, while earlier inverse/preservation modes retain their explicit scope. The new `locality_tail_generations` report records every prediction; generated row and +64 count / +72 size spans carry source-input annotations. Complete member checks retain unchanged-only mutation refusal. Byte totals equal v14; the advance is removing raw row selection/count/order inputs. See [evidence](../../work/locality-tail-order-v15-evidence.json).

## Locality tail coverage (v14)

The [tail study](LOCALITY-TAIL.md) retains the failed v13 literal-F trial, then validates a separately frozen fixed-width code inverse on all 11 rows / 85 records, including six reserved FRDL rows. Each four-byte row regenerates its first decimal number, hex tag, leading-sign bit, separator code and final big-endian number from one canonical source class-4 text record. Native/raw checks confirm every row and alternative-model prediction. Membership/count/order and external/code-class meanings remain supplied, as recorded in each row span annotation. At v14 the verified-source CLI enabled the row-match codec; v15 now uses text-derived generation. Low-level `parse_member(..., locality_tail=True)` retains that earlier inverse. Unsupported, missing or ambiguous matches reject this mode. Earlier callers retain explicit tail preservation. Neither mode permits edits.

## Locality structure/text coverage (v10)

The [locality study](LOCALITY-NAMES.md) establishes version-3 framing and the explicit identity connecting `ZF-NAMEN` to global `ED722.xah:ZF-TOKEN`. Vatican/Monaco plus header-reserved DM0P yield 47 records, five anchors and 586 word/stream bytes, with independent native/raw verification. The table contains locality labels and rule-like text. At v10, record classes were unassigned and keys, tail rows and alignment remained preserved; v14 adds the supported tail inverse above. DM0P validates its section only; whole-member integration uses Vatican/Monaco.

The CLI supplies and exports the verified 2,528-byte global frame as `ZF-TOKEN.section.bin`; exact source, dictionary identity/hash and code dependencies appear in the report. The dictionary remains an input dependency, outside member byte totals. The low-level parser without this argument preserves locality data for earlier callers. Neither path accepts mutations.

## XAC header and partition coverage (v6)

[xac_repacker.py](../../work/xac_repacker.py) integrates the established [0.13 field rules](VECTOR-PARTITIONS.md). The source partition reader validates every boundary against framed vector sections. The inverse computes fields `112..<140` and `164..<172` from block sizes and retained boundary ordinals. Fields `100` and `104` come from actual parsed node/forward-descriptor counts; `108` comes from the first block's ID. Vector section fields `52` and `54` regenerate the consecutive ID and repeated base. All offsets here are member-relative for XAC and section-relative for vector headers; cutoffs themselves are vector-base-relative **bytes**, not words or absolute addresses.

| Field/result | Vatican | Monaco |
|---|---:|---:|
| Vector base / span | 380 / 3,104 | 712 / 36,304 |
| Framed block sizes | 1,132; 428; 1,544 | 23,120; 3,236; 9,948 |
| Nodes / forward descriptors | 163 / 178 | 2,105 / 2,332 |
| First global ID | 64,725 | 40,457 |
| Four cutoff ordinals | 0; 1; 1; 2 | 0; 1; 1; 2 |
| Two subcutoff ordinals | 0; 1 | 0; 1 |

The first global ID and all six partition ordinals remain **source-supplied choices**. This milestone does not allocate IDs or decide which band a new block belongs in. A synthetic empty member checks zero counts/span/cutoffs and the `FFFFFFFF` absent-base sentinel while retaining its first-ID field. Both source fixtures are nonempty and share one ordinal pattern; broader byte-layout examples are synthetic, not fresh source validation.

[XACRepackerAudit.swift](../../work/XACRepackerAudit.swift) rereads the verified source, independently traverses 2,268 nodes / 2,510 forwards, and invokes the existing native partition inverses. A [separate raw audit](../../work/verify_xac_repacker.py) imports neither writer nor production header reader. It checks the header against independent raw vector traversals and requires exact structured/preserved span classification. Both checks agree with the report and with whole-member equality.

## House-number coverage (v7)

[house_repacker.py](../../work/house_repacker.py) reconstructs the version-5 `HAUSNUMMERN` storage described in [HOUSE-NUMBERS.md](HOUSE-NUMBERS.md). Record position supplies the street-name ID. All supported references must hit an actual parsed forward descriptor and carry that same street ID in `ZE-NAMEN`; checking only address bounds is insufficient. The running block/word address crosses record boundaries, including empty records. Absolute references and one-/two-byte biased deltas retain their source widths; continuation flags regenerate from the parsed chain. Supported side numbers/ranges and derived-side shifts serialize from fields. Record offsets derive from encoded record sizes; index/header sizes and counts derive from that record inventory. Physical placement, order, side form and reference width remain source choices.

| Result | Vatican | Monaco |
|---|---:|---:|
| Street records / nonempty records | 48 / 1 | 286 / 143 |
| Reconstructed address groups | 1 | 648 |
| Validated reference occurrences | 2 | 902 |
| Absolute / one-byte / two-byte references | 1 / 0 / 1 | 261 / 193 / 448 |
| Index / record stream bytes | 147 / 7 | 861 / 3,691 |
| Unresolved zero-record IDs | none | 6, 256 |
| Unresolved side bytes | 0 | 4 (two nibble-8 sides) |
| Preserved declared entry count | 1 | 940 |
| Newly regenerated bytes | 176 | 4,566 |

**The two Monaco exceptions are not established road links.** Both records are exactly `00 00`, with no house numbers. Under the display reader's ordinary delta interpretation, record 6 targets block 0 byte 11,258 (member byte 11,970), a node backlink; record 256 targets block 0 byte 9,630 (member byte 10,342), inside an attribute payload. The earlier explanation that geometry merely skips two valid links is unsupported. Their meaning is unassigned; this audit does not prove an empty-record sentinel. They remain explicit opaque two-byte spans. The writer clears its running chain state after each and rejects a later relative reference until an absolute reset. Both source members satisfy that restriction. Other malformed records, unsafe relative references, wrong-street targets and non-descriptor targets reject the member; there is no general fallback to copying a failed record.

This narrows the original plan's “reject unsupported records” contract with one explicitly inventoried source-preserving exception for `00 00`; it does not claim those records were reconstructed semantically. They are excluded from group/reference totals above. The unchanged web reader still reports 904 Monaco links, including these two computed targets; its historical display counts are not the writer's 902 validated address references. Empty index records consume no bytes and do not invalidate state.

Nibbles 6/7/8 remain opaque; nibble 9 preserves its unidentified leading byte while rebuilding the number. Derived-side shifts are retained fields, not independently generated address relationships. The header word at section bytes 22–23, the address-entry count at 36–39, alignment and trailing bytes also remain preserved. Only nibble 8 occurs among the unresolved side forms in these fixtures; other side forms and limits are synthetic test coverage. No new semantic cohort, whole-disc address audit, native UI feature or new-map address generation is claimed.

[HouseRepackerAudit.swift](../../work/HouseRepackerAudit.swift) independently walks source records, regenerates supported sides/references/index/header fields and validates targets using native geometry and street associations. The [raw audit](../../work/verify_house_repacker.py) imports neither writer nor production house reader; it checks every reference, the complete structured/opaque span map and native per-reference offsets/widths/targets. All four native source audits and whole-member checks pass with nine verified manifest payloads. The original reader is additionally used as a chain cross-check on supported records.

## Dependency contract

Only unchanged reconstruction is accepted. The public `repack` function checks original section positions, contiguous part positions, original payload lengths, total member size and the caller-supplied source digest. The CLI additionally compares every byte against the verified source before writing anything. Every content change, including a same-size scalar or opaque-byte edit, is rejected. Outputs must use a new directory.

| Dependency / address space | Current handling | What prevents mutations |
|---|---|---|
| Section headers / member-relative positions | Regenerated headers; original positions enforced | Resizing moves downstream sections and may invalidate preserved references |
| XAC fields 100–136, 164 and 168 | Counts/base/span derive from parsed blocks; byte cutoffs derive from source ordinals | Band assignment is unknown; block insertion/resizing changes downstream boundaries and references |
| XAC first global ID and vector IDs | First block's ID retained; consecutive/repeated IDs checked and regenerated | Allocation, duplicate higher-level copies and external references must change together |
| Vector bounds, reference coordinates, Q15 scale and counts | Bounds/origin/scale serialized; counts derived from records | New coordinates, scale, bounds, counts and relationships must change together |
| Groups and node coordinates | Group fields, backlinks, compact/extended coordinates rebuilt | Coordinate mode selection, changed bounds and metadata generation remain unsupported |
| Link descriptors | Local/cross-block word references rebuilt; reciprocal targets validated | Relationship generation, relocation and payload dependencies remain unsupported |
| Payload reuse and attribute/local data | Structured inverses integrated; direct bases, local target blocks and reciprocal endpoint groups checked | Dictionary/attribute selection, quantities, relationship generation and other affected dependencies remain unresolved |
| Node metadata and extended-prefix upper byte | Framed and explicitly preserved | Incidence ordering, FE escapes and semantic generation unresolved |
| Boundary slots | Ordered global IDs and node byte addresses rebuilt | External peers, duplicate copies and cross-level updates remain unresolved |
| Street header pointers | Section-relative byte offsets, including the 20-byte header | Moving regions changes pointers, anchor locations and dependent data |
| Street words/text | Prefix/token/literal and optional-field storage rebuilt; word flags and lengths derived | Source dictionary/compression choices and metadata semantics remain required inputs |
| Street anchors | Compressed-stream-relative byte offsets regenerated; keys preserved | Text edits require compression, sorting/key and anchor generation |
| Street associations | Tile-local vector ordinal plus vector-section-relative descriptor byte offset | Relocated descriptors require new offsets; name order requires ID remapping |
| Association counts / alignment | Counts and lengths recomputed; unknown word/padding preserved | Unknown group-word semantics remain; changed lengths would affect layout |
| House-number index, sides and chain | Supported records reconstruct; exact descriptor/own-street checks; unknown sides/counts and zero records preserved | Name reordering changes implicit IDs; relocation changes word addresses/delta widths; derived-side values and entry-count semantics constrain edits |
| Locality header, words/text and anchor pointers | Supported layout/operations reconstructed against the verified global dictionary; keys and class values retained; anchor ordinal/count/size/pointers derive from compressed records; canonical tail codes/count/size/order derive from source text/classes/text order | General malformed/duplicate behavior, text ordering, dictionary/compression, key/class meanings and cross-section dependencies remain unresolved |
| Shared name/locality IDs, MMI and raster fields | Preserved spans | Complete generation and cross-section dependencies remain open |
| POI data and its references | Preserved wholesale within its section | Removal needs consistent empty structures/counts/references; not implemented here |
| FLDB directory, allocation, integrity and ISO | No external writes; source member location recorded | Member offsets/lengths, unknown directory word, manifest and disc requirements remain outside this writer |

This is an initial dependency inventory, not proof that every hidden internal address or integrity field has been identified. The blanket no-mutation gate protects unresolved dependencies; it does not establish that a particular mutation is safe. Association targets are checked for block/range/alignment and against the parsed forward-descriptor inventory. This does not establish name generation or road permissions.

### Preserved spans and external allocation inventory

In both fixtures the remaining XAC payload spans are member bytes `20..<100`, `140..<164` and `172..<196`. They include identities, geographic/header metadata and unassigned fields. Preservation does not prove the absence of hidden addresses or integrity fields. Vector section bytes `56..<76` remain unassigned; bounds, origins and Q15 scale are still supplied from source even where their storage is regenerated. Node metadata, dictionaries, shared locality/MMI rows and address records remain separate dependencies.

The [source allocation inventory](../../outputs/member-repacker-v6/container-dependencies.json), also embedded in compact evidence, rereads each 36-byte FLDB entry and checks its little-endian archive-relative start and byte length against the production directory:

| Source allocation | Vatican | Monaco |
|---|---:|---:|
| Parent archive | `kN172EUx13_2.db_XAC` | `kN172EUx13_1.db_XAC` |
| Directory entry ISO byte offset | 16,659,892 | 947,266,332 |
| Member archive-relative byte offset | 133,187,584 | 384,849,920 |
| Member ISO byte offset | 149,837,824 | 1,332,078,592 |
| Unidentified directory word (decimal) | 661,288,568 | 1,447,507,199 |

The unidentified word is preserved evidence, not a confirmed checksum. The repacker emits members only: it updates no FLDB entry, archive allocation, ISO directory, vendor manifest or hardware integrity structure. Growing a section can affect its frame, the vector base or cutoffs, subsequent section positions, association/address references, member length, archive placement and outer integrity data. A same-size text or coordinate edit can still invalidate search keys, metadata, quantities or associations. Removing POIs requires validated empty representations and consistent references; copying their existing spans does not create a non-POI map.

The [bounded numeric-edit contract](ADDRESS-EDIT-CONTRACT.md) now exists and refuses export. The [entry-count study](HOUSE-NUMBER-COUNT.md) has reached a bounded stop. The [October 3 key trial](LOCALITY-ANCHOR-KEYS.md) stops at one reserved counterexample, with 335 tests passing. Keys remain preserved. The [delimiter follow-up](LOCALITY-PUNCTUATION.md) matches all 52 keys but lacks informative reserved symbols; 343 tests pass and keys stay preserved. The [tail inverse](LOCALITY-TAIL.md) is now integrated; the [text-derived generator](LOCALITY-TAIL-ORDER.md) is integrated; the [anchor positional generator](LOCALITY-ANCHOR-POSITIONS.md) is integrated; the [v17 standalone locality encoder](LOCALITY-SECTION-GENERATION.md) is complete; v19 street text/association checks passed; the v22 dependency audit identifies its copied trailing-region locator defect; v23 subsequently corrects the locator and row framing; v25 derives catalog/ordinals and v26 refreshes the bounded edit contract; v27 subsequently validates restricted key storage with an informative reserve; follow the live plan for standalone key integration. Metadata/integrity independence remains a separate gate. The ordinary writer remains unchanged-only.

## Validation and reproduction

V13 adds eight study tests, v14 adds eight packed-code tests and three whole-member integration tests. **All 498 current Python tests pass.** V27 adds sixteen [restricted key/coverage/ordering/refusal tests](../../work/test_street_search.py), native synthetic controls and seven end-to-end report/native tamper refusals. V26 adds sixteen [current edit contract tests](../../work/test_street_edit_current.py), three native/raw structural refusal controls and six end-to-end source-report refusal controls. V25 adds fourteen [catalog/order/schema tests](../../work/test_street_catalog.py) plus nine native catalog mutation/schema refusal controls. V24 adds thirteen [row model/refusal tests](../../work/test_street_rows.py) plus native synthetic membership/order/padding controls. V23 adds thirteen [trailing-region regression/refusal tests](../../work/test_street_sections_v23.py) and nine native structural corruption controls. V22 adds eleven [street dependency tests](../../work/test_street_edit.py), including locator controls, variable footer extents, movement/relationship checks, native/opaque inventory tampering and unconditional export refusal. V18 adds fourteen [street storage tests](../../work/test_street_sections.py); v19 adds five [footer preservation tests](../../work/test_street_sections_v19.py). Native corruption checks reject nine controls. V17 adds twelve [standalone section tests](../../work/test_locality_sections.py), including text/schema/range refusal, long/empty/duplicate/boundary cases, independent recipe and metadata/native tampering, resized synthetic text and continued production mutation refusal. V16 adds eight [anchor study tests](../../work/test_locality_anchors.py) and three [integration tests](../../work/test_anchor_integration.py), including boundaries, width-dependent pointers, zero-byte aliases, competing models, reset/extent/flag refusal, preserved keys, native/ledger tampering and continued mutation rejection. V15 adds eight text-generation studies and three integration tests, including strict membership/refusal scope, missing/extra/reordered tails and count/size accounting. Earlier controls cover canonical width/ranges, signs/tag/separators, complete byte inverses, missing/duplicate/wrong-class targets, independent ledger/native tampering, and continued mutation refusal for every code field and opaque bytes. Historical milestone counts below remain dated.

[Ten focused tests](../../work/test_member_repacker.py) exercise signed header fields, nonzero preserved association words/padding, complete span coverage, same-size scalar/opaque edits, resize, relocation/reordering, truncation, overlapping name regions, invalid name IDs/addresses, count mismatches and a broken terminator. [Twelve vector tests](../../work/test_vector_repacker.py) add signed20/compact limits, byte-versus-word addresses, multi-group records, extended-count metadata, boundary flags, descriptor-shaped payload data, reuse targets, cross-block reciprocity, invalid backlinks/counts, exact street targets, rejected coordinate edits and verifier inventory-tampering controls. The original foundation fixture now contains valid node records and real forward targets instead of header-only vector placeholders. One initial vector test had an incorrect hand-written target; deriving it from fixture layout corrected the test without changing the writer or source results. That milestone passed 249 tests. V3 adds [ten payload tests](../../work/test_payload_repacker.py), covering both dictionary overrides, pair/list/scalar widths, nested continuation flags, reference-local ownership, every local record width, invalid targets/ordinals, endpoint mode and summary-bit disagreements, unsupported suffixes, and unchanged-member mutation rejection. That milestone passed 265 tests (including the intervening incidence-study tests). V4 adds [eleven street tests](../../work/test_name_repacker.py), covering terminator-inclusive and zero-byte reuse, literal/run/token boundaries, retained dictionary tails, optional zero values, nonminimal/large trailers, malformed controls/truncation, unchanged-member name/word mutation rejection, and independent audit tampering controls. The v4 Python suite passed 276 tests. PR #2 integration adds [one rejected-record state test](../../work/test_house_number_merge.py); that suite passed **277 tests**.

V6 adds [nine header tests](../../work/test_xac_repacker.py): byte units and changed sizes/base, ordinal/band and integer limits, derived counts/IDs, malformed stored counts/addresses, noncontiguous vectors, empty-region behavior, continued mutation rejection and independent inventory/raw tampering. That suite passed **286 tests**, including 52 focused repacker tests. The earlier 277-test count above belongs to PR #2 integration.

V7 adds [twelve house tests](../../work/test_house_repacker.py): all side forms, number/shift/width bounds, section-wide state and empty records, opaque-zero reset rules, truncation, malformed headers/indexes, exact target/own-street checks, continued mutation rejection and independent raw/span tampering. That milestone passed **298 tests**, including **64 focused repacker tests**; the later edit-contract suite raised the total to **309**, and the count study to **317**. Initial local execution exposed Python 3.9 annotation compatibility and a misplaced integration block; both were corrected before source runs.

V10 adds [nine locality tests](../../work/test_locality_repacker.py): shared dictionary identity/framing, address/count/region validation, reset anchors, unsupported flags/codes, literal/run and duplicate storage, opaque preservation, mutation rejection and raw/native/span tampering. All **326 Python tests pass**.

The separate [verifier](../../work/verify_member_repacker.py) imports no repacker code. It re-verifies the ISO manifest, rereads source members, compares output bytes/digests, checks framing against `Disc.inspect`, runs its separate raw vector/street/header walks and four existing native audits plus the combined native locality/anchor/tail audit, and validates complete nonoverlapping inventory coverage and byte totals. This verifies source preservation and accounting, not new routing semantics.

```sh
python3 -m unittest discover -s work -p 'test_*.py'
python3 work/member_repacker.py mbndvdca-entg1v19_valid.iso outputs/member-repacker-v16-replay
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/PayloadRepackerAudit.swift -o work/ntg-payload-repacker-audit
work/ntg-payload-repacker-audit mbndvdca-entg1v19_valid.iso outputs/member-repacker-v16-replay/report.json outputs/member-repacker-v16-replay/payload-swift.json
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/StreetRepackerAudit.swift -o work/ntg-street-repacker-audit
work/ntg-street-repacker-audit mbndvdca-entg1v19_valid.iso outputs/member-repacker-v16-replay/report.json outputs/member-repacker-v16-replay/street-swift.json
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/XACRepackerAudit.swift -o work/ntg-xac-repacker-audit
work/ntg-xac-repacker-audit mbndvdca-entg1v19_valid.iso outputs/member-repacker-v16-replay/report.json outputs/member-repacker-v16-replay/xac-swift.json
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/HouseRepackerAudit.swift -o work/ntg-house-repacker-audit
work/ntg-house-repacker-audit mbndvdca-entg1v19_valid.iso outputs/member-repacker-v16-replay/report.json outputs/member-repacker-v16-replay/house-swift.json
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/LocalityAnchorAudit.swift -o work/ntg-locality-anchor-v16-audit
work/ntg-locality-anchor-v16-audit mbndvdca-entg1v19_valid.iso work/locality-anchor-selection-v16.json outputs/member-repacker-v16-replay/locality-anchor-swift.json
python3 work/verify_member_repacker.py mbndvdca-entg1v19_valid.iso outputs/member-repacker-v16-replay --payload-audit outputs/member-repacker-v16-replay/payload-swift.json --name-audit outputs/member-repacker-v16-replay/street-swift.json --xac-audit outputs/member-repacker-v16-replay/xac-swift.json --house-audit outputs/member-repacker-v16-replay/house-swift.json --locality-audit outputs/member-repacker-v16-replay/locality-anchor-swift.json --tail-audit outputs/member-repacker-v16-replay/locality-anchor-swift.json
```

Use a new output directory for each run. The source ISO and frozen POI experiments remain unchanged. The merged Python reader adds house-number display and a rejected-record reference guard; the repacker still rejects mutations.

## Next bounded work

Integrate only the restricted anchor-key storage inverse into a separately declared standalone street serializer. Accept explicit anchor ordinals and derive eight-byte keys from admitted anchor text instead of supplied key bytes. Keep class codes, record order, dictionary and graph context explicit; refuse unsupported anchor text/schema/positions. Freeze fixed auditors/controls before source scoring, then independently validate keys and the complete generated section recipe with raw/native checks and informative source cases. Full vendor collation/search behavior and production member admission remain separate gates; POIs, locality punctuation retries, address-count and exact-cost sweeps remain parked. The [restricted key study](STREET-SEARCH-KEYS.md) records exact source coverage and contextual limits; the [current edit contract](STREET-EDIT-CURRENT.md) retains the metadata/container gates. See the [live plan](IMPLEMENTATION-PLAN.md).
