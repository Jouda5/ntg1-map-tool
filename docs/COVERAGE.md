# How much of the disc do we understand? — 2026-09-20, updated 2026-10-06

**October 7 release scope:** [V16/ED423 comparison](V16-RELEASE-COMPARISON.md) adds full manifest/directory admission and vector-block parity on VA01/MO00/FI2G only. Across both releases, all 58 sampled blocks / 88,857 coordinates agree. This adds no whole-disc geometry, ED423 projection, routing, edited-image or GUI validation. The executable packages are unchanged between releases.

**Latest finalized Phase 2 checkpoint (October 6, v158–v165):** [Local-record software consumer](SOFTWARE-LOCAL-RECORD-CONSUMER.md) establishes the caller endpoint selector, completes 674 conditional client instruction rows, confirms base-four decoding over all 65,536 words and matches widths for all 4,644 reused FI2G references. Wide-summary bit 8 is copied to internal flag 17; its meaning and generation remain unknown. **1,124 Python tests pass; all 4,700 final evidence bindings verify.** Next trace how actual callers use flag 17. Quantity generation, relationship generation and legal travel remain open; Phase 1/2 exits are incomplete.

**Previous Phase 2 checkpoint (October 6, v147–v157):** [Forward-descriptor attribute consumer](SOFTWARE-FORWARD-ATTRIBUTE-CLIENT.md) associates an actual indexed-block getter call and verifies a selector predicate on the two stored local-mode bits. It also establishes the unsigned four-way dispatch after attribute extensions. Selector origin, record-family meanings, generation and travel semantics remain unproved. The recorded full suite passes **1,098 tests at v155**; **seven focused tests at v157** and all **4,647 final evidence bindings** verify. Next associate the client entry/R14 selector origin and complete the three distinct dispatch branches. Phase 1/2 exits remain open.

**Previous Phase 2 checkpoint (October 6, v141–v146):** [Vector cached-data clients](SOFTWARE-VECTOR-DATA-CLIENTS.md) associates the vector getters and an actual returned-buffer +59 byte read with an independently checked 1–135 range. Its meaning and buffer origin remain unproved. An adjacent-output helper reads internal collection metadata; that path is stopped as a serialized-field lead. The recorded full suite passes **1,087 tests**; this review reran **36 focused tests** and verified all **4,587 final bindings**. No quantity/relationship generator or phase exit follows. Next establish an actual relationship/quantity field contract from direct cached-vector data access.

**Previous Phase 2 checkpoint (October 6, v134–v140):** [Dispatcher and cached-data clients](SOFTWARE-DISPATCH-AND-DATA.md) verifies actual dispatcher entry calls, name/skip-mask predicates and all **205 reachable instruction rows** under conditional callback returns. A selected Layer 1 getter has two actual clients; one invokes the verified big-endian reader on its returned pointer +24. Pointer section origin and relationship-command meanings remain unproved. All **4,557 final bindings** verify; **22 targeted tests pass**, with the last complete recorded suite **1,074 at v135**. Next associate the corresponding vector-data getter and its actual payload-byte consumers. Phase 1/2 exits remain open.

**Previous Phase 2 checkpoint (October 6, v126–v133):** [Section registry and callback leads](SOFTWARE-SECTION-CALLBACKS.md) completes the upstream literal account, stops a cache-only helper path, associates eight selected non-POI registry records and captures the Layer 1 callback. The callback handles internal cached data; serialized relationship-field consumers and the complete dynamic dispatcher remain unproved. All **4,515 final evidence bindings** verify. The last full recorded suite passed **1,062 tests at v127**; this phase-order review reran **36 focused contract tests**, all passing. No phase exit is added. Next verify the selected dispatcher loop and return-code table, then associate actual relationship/quantity byte consumers.

**Previous Phase 2 evidence (October 6, v122–v125):** [Vector entry and framing contracts](SOFTWARE-VECTOR-FRAMING.md) establishes an actual call to scanner entry 2,428,988, verifies its internal pointer/extent operands, checks all 32 reader output bits and 66,625 comparison cases, and validates **256 supported framing cases / 1,152 records** independently. The source-backed scanner returns the matching vector prefix size using 16-byte names, big-endian +16 lengths and +20 steps; native null/error/overrun behavior remains unproved. **1,053 tests pass; all 4,475 final bindings verify.** Next complete the upstream processing flow/pool account and verify its source-linked receiver call at 2,429,876 → 2,386,970 before tracing field reads. Actual relationship generation, FE and legal travel remain open; Phase 2 is incomplete.

**Previous Phase 2 evidence (October 6, v119–v121):** [Vector-label caller association](SOFTWARE-VECTOR-CALLER.md) independently checks all twelve PC-relative label-pointer uses, exact vector-call arguments and two source-associated leaf return scopes. The comparison helper has **32 rows / 30 states**; the subsequent reader has **19 rows / 17 states**. Caller instructions pass the address after a sixteen-byte label to a big-endian reader and advance by its value plus 20. **1,031 tests pass; all 4,447 final bindings verify.** Next verify the actual caller entry, helper data contracts and supported framing paths, then follow section dispatch to local relationship consumers. This does not resolve applicability, ordering/multiplicity, controls, FE or legal travel; Phase 2 remains incomplete.

**Previous Phase 2 evidence (October 6, v117/v118):** [Associated decompression](SOFTWARE-DECOMPRESSION.md) succeeds on all four software bodies with complete independent Python/C output and counter agreement. All decoded size words match their complete outputs; unused input and wrappers/trailers remain preserved. [Consumer leads](SOFTWARE-MAP-CONSUMER-LEADS.md) finds 34 fixed non-POI label occurrences and 12 exact aligned pointer occurrences across the larger pair. **1,021 tests pass; all 4,428 final bindings verify.** Next establish a verified instruction/function association for the vector-label pointer before tracing map-field consumers. Initial runtime/MMU state, quantities, relationship generation and travel semantics remain unproven. Phase 2 remains incomplete.

**Previous Phase 2 evidence (October 5, v114–v116):** [Loader inputs and candidate unpacking function](SOFTWARE-LOADER-INPUTS.md) retains the failed v114 ADD model; corrected v115 independently verifies a local zero store to candidate MMUCR and all four wrapper calls' R4/R5/R6 inputs. V116 verifies **256 rows / 1,395 states** of associated function 1332, with preserved caller returns and no unresolved stops. **1,008 tests pass; all 4,384 final bindings verify.** Decoded source supplies an NRV2D byte-refill candidate, not a validated codec. Next derive exact format/bounds and independently decode all four bodies before seeking map-field consumers. Initial runtime/MMU state, quantity/relationship generation and travel semantics remain unproven.

**Previous Phase 2 evidence (October 5, v113):** [Symbolic return contracts](SOFTWARE-RETURN-CONTRACTS.md) support the saved-register returns in three loader helpers. PR tracking also exposes modified-address returns at the original entry, where the previous call-stack trace continued without address proof. Every current package and independent symbolic state/transition agrees. **991 tests pass; all 4,365 final bindings verify.** V112 is finalized with 4,357 verified bindings, retaining its failed gate. Next establish loader load/caller addresses and MMU/mapping conditions before extending the complete trace or deriving compression/map consumers. No quantity, relationship generator, travel semantics or phase exit follows.

**Previous Phase 2 evidence (October 5, v110):** [Complete software capture](SOFTWARE-PACKAGE-FRAMING.md) independently verifies all **5,778,356 bytes / four software packages** and every paired difference. The common **3,184-byte loader** is identical; the declared E5X walk stops at **E5V** in all four, retaining all tails and four unidentified trailing bytes. **965 tests pass; all 4,340 final bindings verify.** Next separately validate the E5V wrapper and candidate loader ISA through literal/control-flow associations before deriving compression or unpacking. No map consumer, generator, travel semantics or phase exit is established.

**Previous Phase 2 evidence (October 5, v108/v109):** [Consumer-source inventory](CONSUMER-SOURCE-INVENTORY.md) independently verifies all **5,955 FLDB directory members** and **69,632 prefix bytes / 17 non-map packages**. Four software packages expose loader/build identifiers and header-size equality, supplying a concrete consumer-source lead without a map-field contract. Retain the v108 filename-case stop; separately frozen v109 passes complete native/production/raw agreement. **959 tests pass; all 4,324 final bindings verify.** Next capture the complete four software members and establish their framing/compression before seeking map consumers. Phase 1 quantities and Phase 2 generation/travel semantics remain open.

**Previous Phase 2 result (October 5, v107):** [Joint name-presence/order trial](MODE-JOINT-OCCUPANCY.md) executes all eight frozen candidates on **34,093 FI2G edges**. **All eight fail**; Python, Swift and an independent raw reconstruction agree on every prediction and mismatch. The recorded full suite passes **951 tests**, and all **4,303 final bindings** verify. The finite family is stopped. Next seek an independently linked source relationship or producer/consumer contract before another mode formula; keep Phase 1 evidence-gated and both foundation exits open.

**Previous Phase 2 evidence (October 5, v86–v88):** [Complete same-text variants and flag trials](MIX-NAME-VARIANTS.md) captures **263 records / 56 members / 16 reused MIX rows**, with native/production/raw agreement. Per-member classification inputs are incomplete; combining variants across each row still yields conflicting flags for identical trailer values. Neither trial admits flag generation; reserved predictions remain unscored. The recorded v88 suite passed **856 tests**, with **4,117 final evidence bindings**. V89 role/count files are prepared but have no frozen selection or validated source result. No phase exit follows.

**Previous Phase 2 handoff (October 5, v82–v85):** [MIX metadata and tuple generation](MIX-ENTITY-GENERATION.md) independently compares all 56 matched records and 114 tag-window records. V84 generates every tuple on eight discovery/eight reserved rows from explicit text/class keys and complete supplied fine-member catalogs, with no expected IDs/membership/order passed to the generator. **846 tests pass; 4,093 final bindings verify.** This does not prove global catalog eligibility, scalar/count/flag meanings or travel semantics. V85 rejects all nine bit-7 controls, retaining SAN MARCELLO PISTOIESE/ZOLA PREDOSA failures; reserved flag predictions stay unscored. That queued capture is now completed by v86; v87/v88 retain failed classification trials.

**Previous Phase 2 handoff (October 5, v80/v81):** [MIX name-record association](MIX-NAME-IDENTITY.md) supports masked tile ID + fine-member zero-based ZE-NAMEN record ID on **eight discovery + eight reserved rows / 56 tuple occurrences**. Each row has one common raw text and catalog class; all fifteen competing models fail complete sets. Native/production/raw agree on all normalized records across **112 members / 168 tables / 269,151 records**. **836 tests pass; 4,059 final bindings verified.** External entity types, optional tag/trailer relationships, MIX scalar/flags/count, FE execution and travel generation remain unresolved. Next separately capture matched-record tag/trailer values and widths before scoring a scalar/reference model.

**Previous Phase 2 handoff (October 5, v76–v79):** [Member/node context and source-section words](MIX-MEMBER-NODE-CONTEXT.md) validates XAC +140/+144/+148 as mirrors of ZF-NAMEN/ZE-NAMEN/HAUSNUMMERN framed +36, absent section zero, on **56 discovery + eight reserved members**. All native/producer/raw fields and controls agree; explicit u32 words reproduce all 192 values. **831 tests pass; 4,040 final bindings verified.** V77 geometric-node counter models stop; v78 retains complete layout/metadata context. House count meaning, MIX identities, FE execution and travel generation remain unresolved. Next a separately declared MIX name/locality-record ID association trial.

**Previous Phase 2 handoff (October 5, v74/v75):** [MIX node/FE association trials](MIX-NODE-ASSOCIATIONS.md) reject all 24 common-point address models on eight discovery rows, with complete independent checks of 56 members / 1,008,059 nodes and 56 global control blocks / 73,624 nodes. Withheld v74 associations stay untested. All eight FE scalar/row local-association models have zero source/neighbor hits. **822 tests pass; 3,993 final bindings verified.** These bounded stops establish no reference/travel rule or phase exit. Next literal member-header/non-POI section/index context in the same discovery members, before another entity/order hypothesis.

**Previous Phase 2 handoff (October 5, v71–v73):** [Global relation tables](GLOBAL-RELATION-TABLES.md) captures all FE_MIX_INFO/VIA-LISTE bytes and validates the complete 56,608-byte VIA inverse across 943 records. The MIX candidate consumes its section but produces 10,758 rows against the proposed count of 7,349, so it fails. V73 independently matched candidate rows have 10,758 unique ordered scalar values; all 22,843 tuple first words have bit 15 set, with lower values 13–2,904. These are descriptive source leads, not reference meanings. The recorded full suite has **813 passing tests**. Phase 1 quantities and Phase 2 travel/generation exits remain unresolved. Next test an explicitly declared tile/node source association, with competing address-space controls.

**Previous Phase 2 handoff (October 5, v68–v70):** [Global group/entity associations](GLOBAL-GROUP-ENTITIES.md) identifies all 2,905 tile IDs and validates member +78/+80 tags on all 5,810 headers. Sixteen GR/thirty-eight LD lists now regenerate from those tags and supplied LD metadata; all 18,288 section bytes match. **805 tests pass**. V69 finds no source/neighbor association for any of 26 FE tile/group candidates; that finite local-association family stops. Tag selection, LD unknown metadata, FE execution and travel semantics remain unresolved. Next separately capture literal FE_MIX_INFO/VIA-LISTE source context before interpreting references or routing.

**Previous Phase 2 handoff (October 5, v63–v67):** [Global group storage](GLOBAL-GROUP-STORAGE.md) validates the complete shared 5,940-byte region and reconstructs all 18,288 FE/L3 section bytes from physical fields, with sixteen GR and thirty-eight LD records. Failed v64/v66 models remain frozen; GR entity meanings, LD payloads and the align-four/fixed-two padding ambiguity remain explicit. **795 tests pass** with independent native/producer/raw checks. Next establish source identities against the tile directory before FE operand lookup. No travel rule, changed-member export or phase completion follows.

**Previous Phase 2 handoff (October 5, v61/v62):** [Numeric component trial](CLASS-COMPONENT-ASSOCIATION.md) rejects all six models; direct nonzero upper-byte existence retains 23 failures, all-match retains 51. **778 tests pass**; CZ00/PO00 reserves stay unopened. The subsequent [global group capture](GLOBAL-GROUP-CONTEXT.md) independently checks complete FE/L3 section bytes, two current source headers and all three retained FE node records. Mixed-width locator/region and cross-section identity are the next separately frozen questions. No group/operand meaning, summary generator, travel semantics or phase completion is promoted.

**Previous Phase 2 result (October 5, v54):** [Locality/rule-text namespace audit](SHARED-LIST-LOCALITY-IDENTITY.md) resolves all 1,091 selected shared-list entries into complete ZF-NAMEN records, including road numbers, destinations and TMC-compatible class-4 codes. Native/Python/raw agree on all 21,450 records / fifteen tables / 315 selected links; **756 tests pass**. This is candidate source context, not a proven universal namespace or summary/travel rule. Next audit class-4 internal/external code context against bit 8; Phase 2 remains incomplete.

**Previous Phase 2 result (October 5, v53):** [Literal street-name identity audit](SHARED-LIST-NAME-IDENTITY.md) rejects shared-list values as their links' ZE-NAMEN IDs. Across all 104 matched conflicts / 315 distinct links, none has an own-name ID intersection; 226 links have no names, although every list value fits the table bounds. Complete native/Python/raw inventories agree on 93,010 names / 590,426 associations. **753 tests pass**; all fifteen current source hashes and fresh nine-payload native admission agree. No field rule or travel meaning is promoted. Next audit the explicit ZF-NAMEN locality/rule-text namespace; Phase 2 remains incomplete.

**Previous Phase 2 result (October 5, v52):** [Complete numeric pair/list input audit](LOCAL-PAIR-INPUT-DOMAINS.md) retains all 290,520 wide records in 65 reused members: 209,884 physical forced paths and 80,636 branching records. All original 56,924 forced paths, current source/native graph forcing and 1,259,304 canonical signatures agree. Pair-only full-path inputs retain ten conflicts / 104 records; numeric pair values are not a complete bit-8 input. List-aware signatures remain uncontradicted without a rule. All 104 matched contexts are retained; 1,998 repeated list values exceed the global ATTRIBUTE index range. **747 tests**, five native refusals and **3,715 final bindings** pass. Next shared-list source identity against existing non-POI street associations; Phase 2 remains incomplete.

**Previous Phase 2 result (October 4, v51):** [Paired junction context](LOCAL-WIDE-JUNCTION-CONTEXT.md) retains all 2,106 near/far pairs, 15,133 turn appearances, 21,503 nodes and 19,462 edges across 63 current raw/native-checked members. Ordinary exit-pair metadata does not explain clearing; added-turn angle ranges overlap. Independent normalized input domains retain two boundary-word/mode/seed conflicts in five cases; actual pair values `(0, 256)` versus `(0, 128)` distinguish those cases. Pair-only conditional signatures have no conflicts in this corpus, without a generated rule or semantics. **740 tests**, five native refusals and **3,437 final bindings** pass. Next complete forced-corpus numeric pair-value audit; Phase 2 remains incomplete.

**Previous Phase 2 result (October 4, v50):** [Physical wide transit roles](LOCAL-WIDE-TRANSIT-ROLES.md) checks all 2,132 independently forced cases plus 2,128 derived reverse cases, keeping provenance separate. All 4,268 raw/native role rows agree; source-facing-only and terminal-only universal rules fail. All 2,106 qualifying near/far pairs have identical control words; bit 8 clears in 36 pairs, including 31 with identical three boundary attributes. **734 tests**, five native refusals and **3,349 final bindings** pass. No target/control generator, travel semantics or phase completion is promoted.

October 4 Phase 2 v49: [Complete target applicability audit](LOCAL-TARGET-APPLICABILITY.md) rejects four topology/occupancy closures on all 318,498 source slots / 482,157 records. Every cross-mode0-component target is wide; 2,132 independent full-graph paths show nonzero-mode interiors, corroborated by current raw mode words. **727 tests pass.** This adds a physical association and exclusions, with no reader-share change, routing meaning, admitted edit or phase completion.

October 4 Phase 2 v48: [Ordinary pair/path trial](LOCAL-SHORT-PAIR-GENERATION.md) rejects twelve predeclared models on 144,809 supported groups; 44,585 unambiguous groups remain far from exact. Metadata/incidence-aware input conflicts and twelve raw/native expanded contexts preserve missing-input evidence. **719 tests pass.** This adds source corroboration and exclusions; reader-share coverage, travel semantics and export admission are unchanged.

October 4 Phase 2 v47: [Short-field/node-pair audit](LOCAL-SHORT-NODE-PAIRS.md) checks the complete reused short inventory, rejects four attribute-bit-9 models on 29,642 unique paths and corroborates an ordinary node-pair direction association in eight physical-path conflict cases. **711 tests pass.** This identifies supplied context; reader-share coverage, complete control/permission generation and export remain unchanged.

October 4 Phase 2 v46: [Branched path context](LOCAL-SHORT-PATH-CONTEXT.md) corroborates twelve directed contexts / thirty simple mode-0 paths and rejects all sixteen tested field/filter/multiplicity models. This adds source context and exclusions, not legal-routing semantics, reader-share coverage or an admitted map edit. All 703 tests pass.

October 4 Phase 2 v44/v45: all 33 simple extension models fail retained discovery; complete short-record checks retain 191,637 records and five bidirectional one/two groups, with no universal tested reversal rule. This is scoped source/relationship evidence, not completed routing semantics or additional reader-share coverage. See [extension stop](LOCAL-EXTENSION-RELATIONS.md) and [short multiplicity](LOCAL-SHORT-MULTIPLICITY.md).

October 4 Phase 2 v43 source audit: native/raw inventories agree on 65 reused members, 2,276,316 nodes, 2,484,845 links and 290,520 wider records; all 56,924 retained forced paths and 1,167 historical bit-8 failures reproduce. This is corroboration and input-domain exclusion, not additional decoded semantics, fresh rule validation or new-map generation. See [LOCAL-SUMMARY-BIT8.md](LOCAL-SUMMARY-BIT8.md).

A byte-level stocktake of the NTG1 image (the study's source filename was
`mbndvdca-entg1v19.iso`, 4,670,652,416 bytes): how much of it is decoded to real content, how much only parses
structurally, and how much has never been touched. Numbers come from counting
members and named sections with the decoders in `webapp/ntg/`, not from estimates
of effort. The percentage allocation below is the September 23 stocktake; the
September 28 review used the local `mbndvdca-entg1v19_valid.iso` for app checks
but did not recompute these shares. Later scoped MMI decoding and the
unchanged-member repacker do not turn these reader shares into encoder progress.

## 1. Headline

Of the **whole ISO**:

| | Share | What it means |
|---|---|---|
| Understood as content | **~30%** | names, house numbers, POIs, coordinates and road topology can be read out |
| Parsed, not understood | **~18%** | records split byte-exactly, field meanings unknown |
| Untouched | **~52%** | almost entirely two large blobs: `.gdb` (30%) and `.LIT` (17%) |

Of the **map database only** (tiles + `.poi` + `.b`/`.v` + `.xah` = 2.42 GB, i.e.
excluding those two blobs, raster and voice):

| | Share |
|---|---|
| Understood as content | **~58%** |
| Parsed, not understood | **~35%** (mostly road-link attribute payloads) |
| Untouched | **~8%** (spelling tables, place names) |

"Understood" means the bytes can be turned back into their real-world content.
It does not mean every flag is explained: the road attribute bits (road class,
speed, lanes, one-way) remain empirical correlations against OpenStreetMap, not
confirmed vendor fields.

These percentages measure **reader coverage**, not the ability to generate new map
bytes. The [implementation plan](IMPLEMENTATION-PLAN.md) tracks the remaining
name/search, address, header and routing dependencies for the non-POI encoder.

October 3 storage update: standalone [locality](LOCALITY-SECTION-GENERATION.md) and [street](STREET-TRAILING-REGION.md) serializers generate supported physical storage from text/explicit metadata/row values. V23 corrects the copied trailing locator identified in v22; 577 reused source names / 3,872 road links and synthetic boundaries pass independent raw/native checks, with **439 tests passing**. Row meaning/selection, member edits, integrity/relocation and search/device behavior remain gated. These results do not change the historical reader percentages above.

October 4 dependency update: [v24](STREET-ROW-DEPENDENCIES.md) rejects ten direct metadata/dictionary rules for trailing-row generation on 591 names / 74 rows, with **452 tests passing** and independent raw/native source agreement. A dense name-word high-byte/row-count relationship is recorded for a separate ordinal/catalog audit. This changes neither historical reader percentages nor unchanged-member writer coverage; edits remain gated.

October 4 catalog update: [v25](STREET-CLASS-CATALOG.md) derives high-byte ordinals and first-use catalogs from explicit per-record class codes. Five source tables / 631 names / 109 catalog rows and synthetic boundaries pass independent raw/native checks; **466 tests pass**. Code meanings and member edit/search/container gates remain open. Standalone generated storage does not increase historical reader percentages or v16 whole-member coverage.

October 4 current edit update: [v26](STREET-EDIT-CURRENT.md) validates one renamed street in memory with current generated catalog/layout, unchanged 143 road links/two house references/48 MMI rows and exact downstream section movement. **482 tests pass**; native/raw and report-tamper controls pass. Search/metadata/container/ISO/device gates still block export. No production whole-member regeneration or reader coverage increase.

October 4 restricted key update: [v27](STREET-SEARCH-KEYS.md) reconstructs all 30 admitted anchor keys from the declared uppercase/space/comma subset, including 12 reserved keys with informative comma cases. Native/raw agrees on 416 admitted records and 340 ordered adjacent pairs; **498 tests pass**. Other characters, complete search behavior and map export stay gated. No production regenerated-byte or reader coverage change.

October 4 key-integration update: [v28](STREET-KEY-GENERATION.md) derives scoped street anchor keys from text/explicit ordinals. Complete Vatican baseline/edit and nineteen synthetic sections pass native/raw; whole Monaco/FR5D refuse unsupported anchors. **516 tests pass** and sixteen controls refuse. Standalone ledgers gain eight generated bytes per derived anchor (24 per Vatican section); production whole-member coverage and historical reader percentages remain unchanged. No member export or app changes.

October 4 count update: [v29](STREET-RECORD-COUNT.md) derives framed +60 from record count, matching four selected tables / 844 records including two header-reserved tables / 510 records. **536 tests pass**, native/raw and twelve controls agree. Complete generated sections retain v28 bytes while promoting four bytes per section to generated; historical reader percentages and production whole-member coverage remain unchanged. Apps/ISO unchanged, member export refused.

October 4 non-POI class update: [v38](STREET-MMI-CLASS-ELIGIBILITY.md) validates all 2,288 discovery + 527 reserved leaf anchors after class/hierarchy selection resolves prior failures. Four variants remain equivalent at anchor granularity; exact eligibility/depth/search generation are unproven. **674 tests** and native/raw checks pass. No new reader/writer byte coverage or member export follows. Phase 5 software viewer validation continues; hardware is explicitly deferred.

Previous October 4 non-POI hierarchy update: [v37](STREET-MMI-SCAN.md) resolves all 73 prior failures and passes complete discovery, but three group-10 failures stop the frozen candidates on the fixed reserve. All 365 reserved group-11 leaves agree. **663 tests** and native/raw checks pass. No new reader/writer byte coverage or member export follows; production remains unchanged. Both reserve bodies are now exposed.

Previous October 4 non-POI lookup update: [v36](STREET-MMI-LOOKUP.md) tests forty fixed root/group/earliest-anchor models on the eight reused cases. None is complete; retain 73 failures in the 1,740/1,813 tag-chain/class-partition diagnostic, and leave both reserves unopened. **644 tests**, native/raw synthetic checks and report refusals pass. This discovery stop does not increase reader/writer coverage, establish lookup execution or admit member export.

October 4 non-POI anchor update: [v35](STREET-MMI-ANCHORS.md) independently resolves 116 anchors and all 1,813 leaf prefix-range relationships across eight sampled cases, with two header reserves and **624 tests** plus native/raw/refusal controls. Exact lookup/root/group meanings remain open; 65 restricted-text checks remain unknown. This research result does not recount whole-disc reader shares, increase production writer coverage or enable edited-member export.

October 4 non-POI FBB update: [v34](STREET-MMI-FBB.md) independently reconstructs 198 trees / 4,615 body bytes across six sampled cases, with two header reservations and informative extended branches and **608 tests** plus native/raw/refusal controls. Numeric leaf bounds pass; anchor/name/text interpretation remains open. This scoped storage result does not recount whole-disc reader shares or increase production writer coverage; edited-member export remains refused.

October 4 non-POI MMI update: [v32/v33](STREET-MMI-INVENTORY.md) accounts for four sampled sections / 838 names / 10,024 bytes. An absent-table framing counterexample is retained and a separate correction passes reserved validation. **598 tests** and native/raw/refusal controls pass; search bodies/metadata meanings remain unknown. This research inventory does not recount whole-disc reader shares or increase production writer coverage, and member export still refuses.

October 4 member audit update: [v31](STREET-EDIT-DICTIONARY.md) combines the current street encoder with in-memory member dependency checks and separately isolates dictionary replacement. **575 tests**, six structural and eleven report refusals pass; known road/house/MMI relationships and opaque spans remain unchanged. No production coverage gain, reader-share recount, edited-member export or device validation. Unknown dictionary/text metadata consumers remain blockers.

October 4 dictionary update: [v30](STREET-DICTIONARY-GENERATION.md) generates an empty dictionary for the alternative literal-only street recipe, with independent opcode-aware/full-section proof on 22 sections / 33,523 names. **556 tests pass** and fourteen controls refuse. Standalone ledgers gain 2,500 generated bytes per section; this is constructed storage and does not establish dictionary independence for opaque/other consumers. Historical reader percentages and production whole-member coverage remain unchanged; apps/ISO unchanged and export refused.

## 2. The disc by file type

5,955 members, 4,663,785,575 bytes (the remaining ~6.9 MB is ISO9660 filesystem
overhead).

| Part | Files | Bytes | Share | Status |
|---|---:|---:|---:|---|
| Map tiles `.xac` | 5,810 | 2,373,615,560 | 50.8% | see §3 |
| `ED722_15_v32a.gdb` | 1 | 1,406,602,584 | 30.1% | **untouched**; `DEADBEEF` magic, entropy 7.3–7.4 bits/byte (compressed or image-like) |
| `ED722a.LIT` | 1 | 797,370,947 | 17.1% | **untouched** apart from a few KB of label tables (§4); header `Lit`, then "Europa NavTeq Q2/201x"; entropy ~7 |
| `ED722.ras` | 1 | 35,462,336 | 0.8% | untouched raster (`DB RASTERINFOS`), low entropy |
| Higher-level network `.b` | 33 | 14,614,908 | 0.3% | structure parsed (`VEKTORBLOCK`, `ZF-NAMEN`), path commands unknown |
| Voice `.sm5` | 11 | 10,431,008 | 0.2% | audio, not a target |
| Level references `.v` | 32 | 6,162,136 | 0.1% | index + command stream parsed, command semantics unknown |
| TMC location tables `.tlt` | 11 | 5,088,492 | 0.1% | untouched |
| Place names `.ort` | 16 | 5,001,024 | 0.1% | untouched (`ORTSNAMEN`) |
| `.xbd` / `.xb1d` | 4 | 5,778,356 | 0.1% | untouched |
| Global POIs `.poi` | 16 | 2,229,776 | 0.05% | **decoded** (see POI-DECODING.md §5.3) |
| Global header `.xah` | 1 | 1,077,088 | 0.02% | partly decoded: attribute dictionary, cost tables, tile neighbours, structure tables |
| `.gp4`, `.gp7`, `.plz` | 18 | 351,360 | 0.01% | untouched |

## 3. Inside the map tiles (2.37 GB)

Section totals across all 5,810 tiles (size + 20-byte framing header):

| Section | Sections | Bytes | Share of ISO | Status |
|---|---:|---:|---:|---|
| `VEKTORBLOCK` (road geometry) | 59,886 | 1,595,023,268 | 34.2% | structure fully parsed; content partly understood (below) |
| `ZE-NAMEN` (street names + link associations) | 2,843 | 256,021,380 | 5.5% | text and link associations readable; metadata/search generation open ([NAME-COMPRESSION.md](NAME-COMPRESSION.md)) |
| `HAUSNUMMERN` (house numbers) | 2,779 | 186,785,124 | 4.0% | **decoded** ([HOUSE-NUMBERS.md](HOUSE-NUMBERS.md)) — 99.7% of records byte-exact |
| `LOCAL POIS` | 2,812 | 167,548,168 | 3.6% | records readable; some metadata/generation open ([POI-DECODING.md](POI-DECODING.md)) |
| `ZE-NAMEN-MMI` (spelling / relationship tables) | 2,843 | 118,981,020 | 2.5% | mostly undecoded; a scoped name-indexed parent-link table was reconstructed in [POI-LOCALITY-MEMBERSHIP.md](POI-LOCALITY-MEMBERSHIP.md) |
| `LAYER 1 VERWEISE` | 2,861 | 26,738,032 | 0.6% | structure parsed, commands unknown ([HIERARCHY-REFERENCES.md](HIERARCHY-REFERENCES.md)) |
| `ZF-NAMEN` (locality and rule text) | 5,810 | 21,568,336 | 0.5% | [sampled structure/text inverse](LOCALITY-NAMES.md): v10: 47 records in three sections; [key trial](LOCALITY-ANCHOR-KEYS.md) adds EE00 text checks (255 records), with 19/20 selected keys matching; [delimiter trial](LOCALITY-PUNCTUATION.md) adds CZ11 text checks (500 records) and 52/52 matching keys without informative reserved delimiters; [tail study](LOCALITY-TAIL.md) adds DM01/FRDL text checks (21/23 records) and 11 exact four-byte code inverses across four sections; [text-derived tail generation](LOCALITY-TAIL-ORDER.md) adds AU1R (27 records / 20 rows), matching 31 rows / 112 records across five sections in the canonical unique-code subset; keys/class meanings, general duplicate/malformed behavior and source text/order generation remain unresolved; whole-disc coverage not remeasured |
| `RASTERINFOS` | 2,905 | 1,466,252 | 0.03% | not decoded |
| `XAC HEADER` | 5,810 | 1,254,960 | 0.03% | extents, tile ID and vector partitions readable; other fields/dependencies open |

### `VEKTORBLOCK` internals

Measured on six tiles (Belgrade, Monaco, DE0I, FR0X, UK00, IT00; 2.3 MB of
vector blocks), so treat as ±10% rather than exact:

| Part | Share of `VEKTORBLOCK` | Status |
|---|---:|---|
| Node coordinate records | ~30% | understood (real positions; ED722 projection) |
| Link attribute / payload words | ~31% | parses byte-exactly; meanings mostly unknown (see [SHARED-ATTRIBUTES.md](SHARED-ATTRIBUTES.md)) |
| Record framing, link endpoints, padding | ~39% | topology understood; framing exact, some fields opaque |

Counting coordinates plus roughly half the framing as "understood" puts about
half of `VEKTORBLOCK` in the understood column, which is how §1 is derived.

## 4. What was read out of `ED722a.LIT`

Only a small, uncompressed table area near the start of the member (about
315–450 KB in), which holds per-language string lists in a common entry format
(`u16 ID, u16 length, label`):

- POI category names (52 entries; 51 used on the disc)
- Restaurant cuisines (58 entries, all used)
- Shop types, sports facilities, nightlife and business types
- Hotel star ratings, price levels, accepted cards
- POI attribute names (cuisine, 24-hour opening, fuel type, rest-area type …)

Everything else in the 797 MB file is unexamined. Hotel star/price/review data is
**not** on this disc: the labels exist, but no POI uses them.

## 5. Where the remaining value is

1. **Road attribute payloads, ~0.5 GB** — they already parse; what's missing is
   the meaning of the bits (road class, direction, restrictions). Requires
   OpenStreetMap correlation of the kind in `webapp/analysis/`.
2. **`ZE-NAMEN-MMI` (119 MB) and `ZF-NAMEN` (22 MB)** — spelling and place-name
   tables; sampled ZF structure/text now reconstructs, but keys/class meanings and general text/order generation remain open; sampled tail code inverse and canonical unique-code membership/count/order generation are supported. The [v16 anchor study](LOCALITY-ANCHOR-POSITIONS.md) also generates ordinal/count/size and stream pointers on 168 records / 15 anchors; keys remain preserved and exact-multiple terminal behavior is not source-validated. The [v17 standalone serializer](LOCALITY-SECTION-GENERATION.md) generates locality compression/layout from text and explicit metadata on 476 synthetic/source records, with independent raw/native readback; search/device correctness and real-member edits remain unvalidated. These historical byte totals are unchanged.
3. **`.gdb` (1.41 GB) and `.LIT` (797 MB)** — the two big blobs. Compressed or
   media-like, so a different kind of work from the record formats above.

## 6. Reproducing these numbers

- File-type totals: iterate `Disc.members` and sum `size` per `Item.kind`.
- Section totals: `Disc.inspect(member).sections`, summing `size + 20` per name.
- `VEKTORBLOCK` split: `GeometryDecoder.decode` per tile; node bytes ≈
  `len(points) × 5` (4- and 6-byte coordinate records), attribute bytes =
  `sum(len(edge.attributeWords) × 2)`, remainder = the rest of the section bytes.
- Entropy probes: 64 KB samples at 10/50/90% of a member.
