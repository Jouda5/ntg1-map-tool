# Decoder-to-encoder implementation plan

Created September 13, 2026 from [the current-state review](CURRENT-STATE.md). This file is the persistent handoff between prompts. Checkboxes mean completed evidence-backed deliverables, not an estimate of percentage decoded. Source ISOs and recovery maps remain read-only.

## Current focus

**Phase 1 is active.** Analysis [0.28](COORDINATE-CELL-LIMITS.md) checks all 19,194 retained physical failures: X-only half-cell precision is excluded for 55 fresh-cohort and one regression path. Allowing both axes still excludes three source-checked FI2G paths. Their required angular totals are 410, 142 and 225, outside the complete relaxed ranges at their stored lengths (maximum 360, maximum 140, minimum 241 respectively). Thus quantization alone cannot complete the frozen 0.25 rule; a universal additional nonnegative penalty also fails the opposite-sign residuals. **Next:** inspect geometry/heading inputs and quantity aggregation using FI2G 234462 ↔ 234578 and the no-tiny-segment control 239700 ↔ 240928, together with five structurally associated neighboring summaries listed in the new report. All 1,000 selected short relaxed-X survivors admit shared-vertex witnesses, but these are constructed compatibility results, not recovered coordinates. General junctions, mixed coefficients and exponent selection remain open.

## Phase 1 — Exact geometry and local quantities

- [x] 1A. Freeze source provenance, all retained cost/length failures and reciprocal context. Audit correction: all independently forced reciprocal pairs have equal costs; the 98 asymmetric examples lack independently forced reverse paths.
- [x] 1B. Test whether symmetric geometry and final quantization can explain reciprocal differences; compare fixed per-edge/per-path distance and angle rounding controls.
- [x] 1C initial inspection. Export and check raw scalar/node context for selected failures and controls; retain unsupported geometry and metadata hypotheses. See analysis 0.20.
- [ ] 1C follow-up. Complete junction-context and geometry/arithmetic interpretation. Analysis 0.26 resolves a header scale field. Analyses 0.27–0.28 establish that neither single-axis precision nor both-axis unit-cell uncertainty completes the current kernel. Three raw FI2G cases now isolate arithmetic, geometry-input or quantity-aggregation differences beyond that model. Independent input recovery remains open. Raw ordering and metadata inspection does not yet establish the junction algorithm.
- [ ] 1D. Validate a complete quantity rule on untouched tiles with an independent implementation. Analyses 0.21, 0.23 and 0.25 independently audit fixed partial candidates on separate fresh cohorts; their failures prevent promotion.
- [ ] 1E. Complete quantity inverse rules with changed-value and malformed-input tests.
- [x] 1E partial field milestone (0.22): decode and regenerate the side-link minimum in first-word mask `0x0007`, preserving other bits; validate on 47 fresh members. This does not complete cost encoding.
- [x] 1E conditional arithmetic milestone (0.24): decode integer angular residual intervals and floor-pack costs from supplied integer length/angular inputs and a specified exponent for the side-free, uniform-coefficient, zero-length-exponent subset. All 122,054 fresh records match; geometry-to-integer generation is not solved.
- [x] 1C/1D partial experiment (0.25): separate integer vector, norm and heading stages; freeze the native-unit candidate, audit 47 new members, independently verify all 135,948 fresh/regression predictions, and retain every failure. Joint witnesses for ten short physical controls resnap to checked source coordinates. This does not complete either phase gate.
- [x] 1C header-field milestone (0.26): decode/export the unsigned Q15 scale at vector payload +2 and generate it from block Y bounds, with midpoint flooring before cosine. All 59,886 words and 119,772 bytes reconstruct independently. This is a header dependency for a future writer, not an established routing-cost coefficient selector.
- [x] 1C diagnostic milestone (0.27): retain expanded arithmetic controls and exact SP3A heading certificates; inspect all vector bounds for nearby companion vertices; independently audit disjoint supports of all 67,974 retained physical summaries; construct X-only witnesses and prove continuous Y-only exclusions. These constrain the missing input/arithmetic problem without completing 1C/1D.
- [x] 1C precision-limit milestone (0.28): independently screen all retained failures, certify three FI2G both-axis exclusions against raw source, construct and independently verify 1,002 shared-X witnesses, and retain opposite-sign cost certificates. This is reused-cohort hypothesis testing, not an exact rule or a completed fresh-validation gate.

**Exit:** reproduce stored quantities with specified geometry, arithmetic and packing, including reverse records and exponent boundaries; account for every exception in scope. A high tolerance score alone does not pass. If source precision is absent, document that evidence and the resulting encoder limitation.

## Phase 2 — Local relationships and routing fields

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

- [ ] Complete text/control decompression on small tables, with exact counts and anchor resolution.
- [ ] Decode language variants, sorting, dictionaries and search-key construction.
- [ ] Decode entity positions/categories, localities/postcodes and house-number/interpolation records.
- [ ] Add verified labels and entities to the viewer; support reversible text and association changes.

**Exit:** enumerate and reconstruct supported entities and search indexes without opaque text copying.

## Phase 5 — Integrated writer and validation

- [ ] Implement an opaque-preserving no-change member repacker (can start before semantic phases finish).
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

After each analysis, update Current focus, completed checkboxes, the session log and the exact next experiment. Link durable code and evidence notes; keep large derived reports under `outputs/`. Preserve rejected hypotheses and separate discovery, regression and untouched validation cohorts. Do not mark a whole phase complete when only one experiment is finished.

## Session log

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
