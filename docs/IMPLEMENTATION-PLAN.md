# Decoder-to-encoder implementation plan

Created September 13, 2026 from [the current-state review](CURRENT-STATE.md). This file is the persistent handoff between prompts. Checkboxes mean completed evidence-backed deliverables, not an estimate of percentage decoded. Source ISOs and recovery maps remain read-only.

## Current focus

**Strategy revised September 17, 2026.** The [approach review](APPROACH-REVIEW.md) parks the open-ended cost/precision search. Phase 1 remains incomplete; it no longer blocks independent decoding or structural writer work. Analysis 0.28 disproves half-cell quantization as a complete repair of the fixed 0.25 kernel. Constructed coordinates are diagnostic witnesses, not recovered inputs.

**Current result, September 23: analysis 0.32 resolves the retained POI key discrepancy; both readers already display street names and POI entities.** The contributor's full street grammar, POI records/positions/categories, cuisines and global POIs are implemented in Swift as well as Python; see [reader parity](READER-PARITY.md). Local [0.31](POI-TEXT-KEYS.md) remains the scoped display/search evidence. New [0.32](POI-PUNCTUATION.md) adds opening-parenthesis deletion and ampersand/slash spacing, resolving `ELTEN (AS)`: 40,629 records and all 2,554 anchors independently reproduce. Reserved prefixes directly validate ampersand spacing, but contain no contributing parentheses or slashes. Closing parentheses and display byte D8 remain unresolved. Short/global POI road references, opaque flags, complete code-page/collation rules and reversible generation remain open. The old 4B/4C reports are historical experiment results, not current viewer limitations.

**Next execution task, following the user's unresolved-decoding direction:** reserve new tables before a bounded search-prefix coverage study for closing parentheses, opening parentheses in another context, and slashes. All 33 tables in 0.32 are now discovery/regression; do not enlarge its completed trial. Current opening-parenthesis observations all follow a space, and no contributing closing parenthesis has been observed. End with discriminating source keys or a documented stop. Keep Unicode display mapping (including D8) separate from search weights and report character-specific reserved coverage.

**Independent work available:** Phase 5A's restricted no-change member repacker, reconstructing known fields and explicitly preserving opaque spans with a dependency inventory; remaining short/global POI road associations; Phase 2 local semantics. The repacker must reject unsupported moves/mutations, and a whole-buffer copy does not satisfy its gate. Exact-cost research remains parked. The bounded global ZF-LTMAP/ZF-TOKEN check in 0.31 did not establish a character-to-key table.

## Execution order and decision gates

| Track | Status | Deliverable that advances it |
|---|---|---|
| 4A–4C — Names | Full read/display integration; 0.32 scoped punctuation rules and coverage limits | Resolve remaining collation, metadata and reference gaps; establish writer rules |
| 5A — Repacker | Ready independently | Known fields regenerated, opaque spans listed, whole member compared; unknown relocation dependencies rejected |
| 2 — Local semantics | Ready for a bounded source study | Incidence ordering/FE escape or one control-field rule; explicit counterexamples and applicability |
| 1 — Exact cost generation | Parked pending new evidence | An independently associated input or quantity, or executable evidence that discriminates the surviving models |
| 3 — Hierarchy | Partial; generation unresolved | Independent path/relationship semantics and a rule for both block lists |
| 6 — Provider import | Deferred | A supported target contract and controlled generated-map validation |

For the next bounded analysis session, declare the observation, hypothesis, negative control, validation reservation and deliverable first. End with a decoded rule, a newly identified source relationship, or a documented stop. Do not automatically extend a branch because its fit improved or more target-conditioned witnesses were found. Check this table after each task; a bare “continue” follows Current focus.

Cost work may reopen for a single source-association audit of the three FI2G failures and five neighboring controls in [0.28](COORDINATE-CELL-LIMITS.md), or for a new independent evidence source. If that audit adds no observable input/aggregation relationship, keep the branch parked. New coefficient/heading sweeps, enlarged cells and additional witness collections are not the next task. The [work index](../work/README.md) records retired and retained algorithms.

## Phase 1 — Exact geometry and local quantities

Status: incomplete and evidence-gated. The completed experiments below are retained milestones, not pending reruns.

- [x] 1A. Freeze source provenance, all retained cost/length failures and reciprocal context. Audit correction: all independently forced reciprocal pairs have equal costs; the 98 asymmetric examples lack independently forced reverse paths.
- [x] 1B. Test whether symmetric geometry and final quantization can explain reciprocal differences; compare fixed per-edge/per-path distance and angle rounding controls.
- [x] 1C initial inspection. Export and check raw scalar/node context for selected failures and controls; retain unsupported geometry and metadata hypotheses. See analysis 0.20.
- [ ] 1C follow-up, parked. Establish geometry/arithmetic or quantity semantics from a new independent input. Analyses 0.26–0.28 resolve the header scale and reject complete scale/half-cell repairs of the frozen kernel. More fitted coordinates cannot complete this item. Raw ordering/metadata inspection still does not establish the junction algorithm.
- [ ] 1D. Validate a complete quantity rule on untouched tiles with an independent implementation. Analyses 0.21, 0.23 and 0.25 independently audit fixed partial candidates on separate fresh cohorts; their failures prevent promotion.
- [ ] 1E. Complete quantity inverse rules with changed-value and malformed-input tests.
- [x] 1E partial field milestone (0.22): decode and regenerate the side-link minimum in first-word mask `0x0007`, preserving other bits; validate on 47 fresh members. This does not complete cost encoding.
- [x] 1E conditional arithmetic milestone (0.24): decode integer angular residual intervals and floor-pack costs from supplied integer length/angular inputs and a specified exponent for the side-free, uniform-coefficient, zero-length-exponent subset. All 122,054 fresh records match; geometry-to-integer generation is not solved.
- [x] 1C/1D partial experiment (0.25): separate integer vector, norm and heading stages; freeze the native-unit candidate, audit 47 new members, independently verify all 135,948 fresh/regression predictions, and retain every failure. Joint witnesses for ten short physical controls resnap to checked source coordinates. This does not complete either phase gate.
- [x] 1C header-field milestone (0.26): decode/export the unsigned Q15 scale at vector payload +2 and generate it from block Y bounds, with midpoint flooring before cosine. All 59,886 words and 119,772 bytes reconstruct independently. This is a header dependency for a future writer, not an established routing-cost coefficient selector.
- [x] 1C diagnostic milestone (0.27): retain expanded arithmetic controls and exact SP3A heading certificates; inspect all vector bounds for nearby companion vertices; independently audit disjoint supports of all 67,974 retained physical summaries; construct X-only witnesses and prove continuous Y-only exclusions. These constrain the missing input/arithmetic problem without completing 1C/1D.
- [x] 1C precision-limit milestone (0.28): independently screen all retained failures, certify three FI2G both-axis exclusions against raw source, construct and independently verify 1,002 shared-X witnesses, and retain opposite-sign cost certificates. This is reused-cohort hypothesis testing, not an exact rule or a completed fresh-validation gate.

**Exit for source-faithful cost reconstruction:** reproduce stored quantities with specified inputs, arithmetic and packing, including reverse records and exponent boundaries; account for every exception in scope. A high tolerance score alone does not pass. If an independently supported alternative cost generator is proposed, validate its semantics and device behavior under Phase 5 instead of claiming vendor reproduction. Missing original precision is a possible limitation, not an established fact. Neither route is a prerequisite for reading names or rebuilding unchanged structures.

## Phase 2 — Local relationships and routing fields

This can advance independently of exact costs. Keep storage rules separate from travel-permission meanings.

- [ ] Resolve incidence-pair ordering and the three retained `FE` metadata escapes before promoting `node_incidence_probe.py` beyond its current storage subset.
- [ ] Decode remaining short controls and summary bits, starting with endpoint-matched differences and the 1,167 bit-8 counterexamples.
- [ ] Establish applicability, record ordering/multiplicity and branching behavior.
- [ ] Separate stored orientation from access, one-way and turn semantics; validate on independent fixtures.
- [ ] Generate relationships for controlled new graph examples and test all dependent summaries.

**Exit:** explain which relationships must exist and how to generate their fields, with validated travel semantics for the supported subset.

## Phase 3 — Hierarchy generation

- [ ] Resolve class-01 overinclusion counterexamples and class-10 generation.
- [ ] Resolve continuation rules and test the remaining 197 ambiguous sample paths.
- [ ] Derive coarse graphs, partitions, cross-level duplicates and boundary dependencies.
- [ ] Validate higher-level quantity aggregation from independently established detailed paths.

**Exit:** regenerate a supported hierarchy from detailed data, rather than using source block lists to choose an answer.

## Phase 4 — Names, POIs and addresses

- [x] 4A. Freeze a small-table fixture with raw compressed bytes, 250 dictionary tokens, anchor offsets, declared counts and name-ID associations; reserve another table before grammar selection. Analysis 0.29 exports Vatican/Monaco name sections and existing street associations; the session's Monaco compressed-content reservation and historical-use limitations are recorded.
- [x] 4B reader milestone. Decode street and POI text with exact counts and stream boundaries, and resolve street anchors and full local POI road references. PR #1 provides the grammar; Swift parity adds independent implementation checks. Unknown metadata semantics and short/global road references remain explicit.
- 4B partial (0.29): exact candidate enumeration of seven Vatican POIs / 30 fields / 74 bytes, including the literal-run escape. One anchor resolves; external POI entity-ID mapping and street controls remain unknown. The frozen reserved Monaco trial rejects metadata `5F 00` at record zero.
- 4B storage milestone (0.30): field bitmap, previous-name byte prefixes and 22 whole-name reuse cases explain all 579 Monaco records. Frozen validation consumes all 100 reserved AU0N records; together with Vatican regression, 686 records / 3,810 logical fields / 13,494 bytes and 45 anchor boundaries independently agree. One Austrian key, character encoding, bit-7 meaning and external entity IDs remain unresolved, so 4B/4C stay incomplete.
- 4B/4C partial text milestone (0.31): separate display mappings for four observed bytes from digit/letter search weights; resolve AU0N's `P1` key. All 2,458 records and 162 anchor offsets independently reproduce; 161 keys match including 59/60 in seven reserved tables. Retain the DE7Z parenthesis failure. Independent spelling evidence supports four Unicode mappings only; external entity IDs and full character/punctuation rules remain open, so neither phase is complete.
- [x] 4B/4C scoped punctuation milestone (0.32): resolve `ELTEN (AS)` with opening-parenthesis deletion; distinguish ampersand/slash spacing from deletion and whitespace collapse. Independently verify 40,629 records / 2,554 exact keys, including 1,225 reserved keys. Reserved character coverage supports ampersand spacing only among the new mappings; closing parentheses, other contexts, D8 display and complete collation remain open. This does not complete Phase 4.
- [ ] 4C. Independently check actual decoded text and the reserved table, then integrate verified labels. A self-consistent encoder/decoder round trip alone does not validate text.
- 4C reader integration (September 22): names and POIs now display in both apps using the contributor's format evidence and existing independent checks. Full character/semantic validation remains open; cross-language parity is implementation verification, not new vendor evidence.
- [ ] Decode language variants, sorting, dictionaries and search-key construction.
- [x] Decode POI positions/categories and stored address fields, including cuisines and global entities.
- [x] Add decoded street labels and POI entities to both viewers; keep inferred/unconfirmed interpretations labeled.
- [ ] Decode house-number interpolation and remaining locality/postcode relationships; support reversible text/search/association changes.

**Exit:** enumerate and reconstruct supported entities and search indexes without opaque text copying.

## Phase 5 — Integrated writer and validation

- [ ] 5A. Implement a no-change member repacker before full semantics are known. Regenerate known structures from parsed fields; preserve separately recorded opaque spans; compare every output byte against one verified small source member. Copying the entire input buffer is not the milestone.
- [ ] 5A dependency gate. Enumerate the chosen member's internal addresses, counts, padding and integrity fields. Classify each proposed edit by affected dependencies; reject moves/changes crossing unresolved dependencies. A source-preserving repack does not authorize new roads.
- [ ] Track every address space, count, dictionary, duplicate and integrity dependency.
- [ ] Test derived fixtures that add/remove/relocate nodes, links and names; reject unsupported mutations.
- [ ] Rebuild containers, disc layout and manifest; complete verified-source whole-disc structural checks of newer parsers.
- [ ] Evaluate a derived image on suitable test hardware after software validation.

**Exit:** reproducible unchanged reconstruction plus consistent controlled edits; hardware acceptance and routing behavior recorded separately.

## Phase 6 — Provider import

- [ ] Define a source-neutral map model and explicitly supported target subset.
- [ ] Convert one small source-map fixture with geometry, names, permissions and addresses.
- [ ] Compare generated contents and legal routes; expand only after prior gates pass.

**Exit:** a reproducible small new-map conversion, with known unsupported features and independently checked behavior.

## Handoff rules

After each task, update Current focus, completed checkboxes and the session log. Link durable code/evidence and keep large derived reports under `outputs/`. Preserve rejected hypotheses and separate discovery, regression and untouched validation cohorts. Report forward predictions separately from source-conditioned reconstruction, tolerance matches and witness existence. Report physical/directional counts and excluded cases. A verifier pass is a calculation check, not a newly decoded vendor rule. Do not mark a whole phase complete when only one experiment is finished.

Historical experiment documents retain their then-current “next” sections for provenance; those sections do not schedule work. Use Current focus above. Old recovery-default scripts need explicit source/argument review before a new audit; never replace a historical report with results from a different source under the same identity.

## Session log

- September 23, 2026, analysis 0.32: followed the remaining decoder work into the scheduled punctuation study. Reserved eight DE/AU tables before discovery; reverified all nine source-manifest payloads. Frozen opening-parenthesis deletion plus ampersand/slash spacing predicts all 1,167 discovery, 162 regression and 1,225 reserved keys. Independent ISO/whole-stream verification covers 40,629 records, 240,548 fields and 1,020,870 compressed bytes. Reserved prefixes directly exercise four ampersands, no parentheses/slashes; closing-parenthesis treatment remains unidentified. Retained one unknown D8 display field. Eight new tests and all 138 Python tests pass; historical v29–v31 verifiers still pass unchanged. No production app/source-image changes. See [POI-PUNCTUATION.md](POI-PUNCTUATION.md).

- September 22, 2026, integration: merged `backup/local-0.31` into PR-merged `master`; preserved frozen 0.29–0.31 evidence and ported the Python reader/viewer additions into Swift. Whole-disc Swift text/POI decoding passes (10,958,419 street names; 3,040,978 local POIs). Ten-tile cross-language comparison passes on 14,230 names, 14,492 local POIs and 199,130 roads, plus all 15,383 global POIs. The original Swift suite, new reader synthetic tests, 130 Python tests and frozen source verifiers pass; the native bundle builds. Current documentation and both apps' stale research text were reconciled. Final platform selection remains open; see [reader parity](READER-PARITY.md).

- September 13, 2026: plan created; Phase 1 started from the retained analysis 0.16–0.18 fixtures. Baseline and priorities are in [CURRENT-STATE.md](CURRENT-STATE.md).

- September 13, 2026, analysis 0.19: completed 1A/1B. All 27,809 independently forced reciprocal pairs have equal cost/length words; all 98 asymmetric examples branch at the reverse start. Tested 32 fixed rounding controls; best source-exponent floor-interval score is 9,532/56,924, insufficient for an exact writer. Scalar values on 9,071 distinct interior links span 0–29 and do not directly encode metre length. Four focused tests passed. Next experiment and source fixtures: [LOCAL-PRECISION.md](LOCAL-PRECISION.md#exact-next-experiment). No untouched validation yet.

- September 13, 2026, analysis 0.20: initial 1C inventory checked against the verified ISO. No metadata occurs on selected failure/asymmetry path or boundary nodes. Three of four length-failure pairs are shorter than their node chords, excluding added curves alone in the same metric. FR65 and FR01 costs exceed conservative nearest-native-cell bounds under the existing formula. A separate packed incidence-pair candidate reconstructs 8,182/8,184 targeted and 7,134/7,135 fresh metadata nodes; three FE escapes and vendor ordering/semantics remain unresolved. Eight focused tests passed. Next: FR65 additional cost/geometry inputs; [GEOMETRY-INPUTS.md](GEOMETRY-INPUTS.md#next-experiment).

- September 14, 2026, analysis 0.21: rejected a blanket destination-junction maximum. A later-descriptor/summary-cap candidate reduces FR65 error to −48.28 and FR01 to −29.91; fresh audit reduces tolerance failures from 204 to 178 over 153,978 paths. Two DE1W asymmetries remain unselected, and only 10,299 fresh costs meet the source-exponent floor interval. Independent Swift audit and Python verification passed with all failures retained. Next: DE1W four-incidence context, then FR9N reciprocal residual; [JUNCTION-COSTS.md](JUNCTION-COSTS.md#exact-next-task).

- September 14, 2026, analysis 0.22: raw DE1W junctions reveal `min(side attribute & 7) - 1`, with 7 for no side links. All 56,924 discovery and 174,515 fresh/regression paths match, including 159,895 fresh and all reciprocal field checks; zero failures/unsupported values. Added analysis decoder/inverse and independent verification. FR9N has 24 one-word interior payloads, no node metadata, and identical reversed forced geometry; precision bounds remain inconclusive. The v21 raw-code cap is not a justified direct minimum-value lookup. Next work: [SIDE-LINK-MINIMUM.md](SIDE-LINK-MINIMUM.md#next-work).

- September 14, 2026, analysis 0.23: pair-category averaging before auxiliary lookup selects 207/207 fresh/regression asymmetries, including both DE1W exceptions; 36 equal-reciprocal records still change. Fresh tolerance passes improve to 160,974/161,287, but only 10,867 meet the source-exponent floor interval. Independent source audit and Python verification pass. Eighteen geometry/arithmetic controls reproduce all 147 discovery baseline failures; none gives an exact cost interval on 18 fresh short controls. FR9N's maximum under any uniform heading grid of at least 256 directions plus <1 metre per-edge upward length rounding is 52,051.62, below its nearest interval's 52,152 lower bound. Eight Python tests and Swift self-tests pass. Next: raw ordering/group context and independent coordinate-precision evidence; [JUNCTION-PAIR-ARITHMETIC.md](JUNCTION-PAIR-ARITHMETIC.md#exact-next-work).

- September 15, 2026, analysis 0.24: inspected 92 raw cases from 33 existing members; checked 224 incident relationships and independently re-read 547 node records. All 92 have a unique simple boundary-excluding path, including 72 reverse-greedy branch cases. Shared half-cell bounds reject FR9N's final floor/nearest length model and all three final rounding policies for NL10 534978; NL10 still fails with one-unit cells. Integer cost residual discovery matches 48,656/48,656; independent 48-fresh-member audit matches 122,054/122,054, with 118,946 unique angular residuals and all ambiguous ranges retained. Added conditional interval decoder and preserved-exponent packer; all 131,952 fresh/regression cost words reconstruct. Twelve Python tests and Swift self-tests pass. Next: derive integer length/angular inputs from geometry; [INTEGER-COST-AND-PRECISION.md](INTEGER-COST-AND-PRECISION.md#exact-next-experiment).

- September 15, 2026, analysis 0.25: screened 3,888 labelled arithmetic controls and 192 adaptive fixed-scale controls. The selected native-unit ratio `125/81`, integer vectors, nearest edge lengths and integer absolute headings jointly reproduce 37,532 / 48,656 discovery and 89,660 / 126,050 fresh records. NL10 and eight other short physical controls match on stored vertices; FR9N remains a direct failure. All ten have joint witnesses within ±0.49 native units that resnap to their source coordinates. Independent Python verification matches all 135,948 Swift predictions, rechecks 143 raw node records and retains all 38,388 fresh/regression failures. Eight focused Python tests and Swift self-tests pass. Next: independently recover integer-vector inputs/precision, using the retained failures and source context; [INTEGER-GEOMETRY.md](INTEGER-GEOMETRY.md#exact-next-experiment).

- September 15, 2026, analysis 0.26: regenerated the Q15 horizontal-scale field on all 59,886 vector blocks across 5,810 XAC members, including 76 cases requiring midpoint flooring before cosine. Explorer exports now carry block metrics. Exhaustive rational constraints cover all 67,974 reused physical paths: 554 cannot attain length, and 4,039 more cannot attain the angular target with any shared coefficient in [0,2). Same-block scope retains 3,198 joint failures and 890 independently checked disjoint feasible pairs. Twelve raw directional cases recheck 64 node records; two SP3A three-link paths yield exact length/angle obstruction certificates. Seven Python tests, Swift inverse tests, whole-disc header checks, existing decoder tests and the rebuilt app pass. Next: SP3A rounding/aggregation and independent geometry inputs; [VECTOR-METRICS.md](VECTOR-METRICS.md#exact-next-work).

- September 16, 2026, analysis 0.27: 2,112 native arithmetic combinations, 300 stored-orientation controls, 1,008 slope-lookup controls and 324 rounded-norm controls fail to solve both SP3A cases. A strict source search checks 66,800 vector headers and independently decodes 10,956 nodes in 12 overlapping blocks; only the original twelve target vertices occur within ±2 units. Independent reciprocal/support checks find 67,974 disjoint physical summaries, preventing overlapping-total recovery in this subset. Under the frozen candidate, X-only ±0.49 witnesses reproduce both SP3A targets; exact rational enclosures reject all continuous Y-only positions within ±0.5 (angular parity excludes 102; length18 requires A≥189, excluding183). Fifteen focused tests and independent arithmetic/source/support checks pass. Next: necessary X-only enclosures on retained fresh failures; [GEOMETRY-PRECISION-DIAGNOSTICS.md](GEOMETRY-PRECISION-DIAGNOSTICS.md#exact-next-experiment).

- September 16, 2026, analysis 0.28: full X-only continuous-cell screen evaluates all 19,194 retained physical failures with zero unsupported cases; 55 fresh-cohort and one regression path are excluded. A separately verified two-axis screen excludes three FI2G paths even with floor/nearest/ceiling cell-origin controls. Raw checks cover 45 nodes and 12 directions; FI2G interior payloads are one-word, metadata is absent, and one failure has no tiny segment. Shared-vertex continuous X solving constructs 1,002 verified witnesses (1,000 reused short cases plus two SP3A controls); DE3X remains excluded and has a Y-only cost witness. Opposite raw-cost residual signs reject a universal extra positive penalty. Twenty-two focused tests, full independent X/XY verification, witness verification and strict source checks pass. Next: FI2G heading/quantity stages with local source-associated controls; [COORDINATE-CELL-LIMITS.md](COORDINATE-CELL-LIMITS.md#exact-next-experiment).

- September 17, 2026, approach review: reviewed documentation, algorithm roles, source dependencies and v24/v25/v27 totals. Confirmed 96 Python tests and the Swift synthetic suite pass. Archived four superseded recovery-era parsers without changing their bytes. Retired unsupported complete hypotheses from active work, preserved report/import dependencies, and replaced the serial Phase 1 queue with names first, a restricted repacker next, and evidence-gated cost research. No new quantity rule or hardware compatibility claim. See [APPROACH-REVIEW.md](APPROACH-REVIEW.md).

- September 18, 2026, analysis 0.29: started the revised names track. Reverified all nine source-manifest files and exported four Vatican/Monaco name fixtures with raw sections, hashes, dictionaries, anchors, metadata and street-ID associations. Selected Vatican POIs by declared size. A frozen ASCII token/literal/field-bitmap candidate consumes 74/74 bytes as seven records / 30 fields; an independent whole-stream verifier re-reads the ISO and reproduces the result. Selected visible text has independent official/OSM support. Twelve focused tests pass. The reserved Monaco POI trial rejects first-record metadata `5F 00`; its full 11,279-byte unresolved stream and responsible metadata addresses are retained. Street controls and external POI entity IDs remain open; no viewer labels or cost search were added. Phase 4A complete, 4B/4C incomplete. Next: source-linked study of metadata bits `08` and `40`, with a new table reserved before revising the grammar. See [NAME-STREAMS.md](NAME-STREAMS.md).

- September 18, 2026, analysis 0.30: reverified nine source-manifest files, inventoried 2,812 POI headers and reserved AU0N by declared count before grammar selection. Monaco discovery resolves additional text fields for metadata bits `08`/`40`, second-byte name-prefix lengths and terminator-inclusive whole-name reuse. A frozen candidate consumes every byte of all 579 Monaco, seven Vatican and 100 reserved AU0N records. Separate whole-stream source verification reproduces 686 records, 3,810 logical fields, 13,494 compressed bytes and 45 anchor offsets; 44 keys match. Retained AU0N ordinal-48 digit/key mismatch (`31` versus `E1`), 37 non-ASCII fields, opaque bit-7 text and unknown external POI IDs. Eleven new tests and all 119 Python tests pass. No source, viewer or cost-algorithm change. Next: restricted no-change member repacker (5A), with names follow-up scoped separately. See [POI-METADATA.md](POI-METADATA.md).

- September 18–22, 2026, analysis 0.31: followed the user's direction to continue unresolved names. Reserved seven tables by header counts before inspecting seven discovery tables; all nine manifest payloads reverified. Established scoped digit and letter search weights separately from four independently supported display-byte mappings. Frozen reserved trial consumes 917 records and matches 59/60 keys; all cohorts total 2,458 records, 13,702 fields, 51,704 bytes and 161/162 keys, independently verified from the ISO. Original AU0N `P1` failure is resolved; DE7Z `ELTEN (AS)` remains a retained parenthesis counterexample. Global ZF-LTMAP/ZF-TOKEN inspection did not establish a character-map algorithm. Eleven new tests and all 130 Python tests pass; historical frozen checks still pass. No production viewer/source edits. Next: bounded punctuation/key discrimination with a new reservation; POI entity association remains separate. See [POI-TEXT-KEYS.md](POI-TEXT-KEYS.md).
