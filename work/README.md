# Work algorithms: status and reuse

Reviewed September 17, 2026. The [implementation plan](../docs/IMPLEMENTATION-PLAN.md) is the execution queue; the [approach review](../docs/APPROACH-REVIEW.md) explains the decisions. This directory is an experiment archive and a source-fixture toolkit, not one complete decoder or encoder.

## Active boundary

September 26, through [0.40](../docs/POI-LOCALITY-MEMBERSHIP.md): explicit name-indexed MMI parent links resolve scoped FBB locality membership. Self/direct-parent inclusion predicts all 1,010 leaves, including 173 reserved; 2,901 MMI bytes reconstruct independently. FBB prefix selection and sibling ordering are next. One-hop/ancestry and 16/17/18-bit target splits remain equivalent; root selection, metadata, global city semantics and full search behavior stay open. Frozen 0.29–0.39 algorithms/evidence remain unchanged. Production search is unchanged; prefix collation and cost/geometry sweeps remain parked. The restricted repacker is independent work.

## FBB locality membership (0.40)

- [poi-locality-selection-v40.json](poi-locality-selection-v40.json), [poi-locality-freeze-v40.json](poi-locality-freeze-v40.json), [poi-locality-evidence-v40.json](poi-locality-evidence-v40.json): AU0N discovery, Vatican/Monaco regression, IT6X header-based reservation; all eleven source edges and 52 equality-failing leaf resolutions.
- [poi_locality_probe.py](poi_locality_probe.py): name-indexed MMI decoder/inverse; direct-parent membership and six alternative models. Reuses frozen v39 FBB storage rather than changing its retained failure report.
- [POILocalityAudit.swift](POILocalityAudit.swift), [verify_poi_localities.py](verify_poi_localities.py): independent source names/MMI rows, exact byte reconstruction and all model predictions. Reuses [POIFBBAudit.swift](POIFBBAudit.swift) for separate physical FBB/source POI checks.
- [test_poi_locality_probe.py](test_poi_locality_probe.py): nine new tests; all 217 Python tests and both independent Swift source audits pass.

All 44 historical AU0N failures and eight reserved equality failures resolve with self or one explicit parent edge. All 204 trees pass coverage/group checks within supplied root IDs. Broader ancestry, full packed-field width, root generation, metadata and complete search behavior remain unproven. Production readers/viewers are unchanged by 0.40.

## POI FBB search-tree storage (0.39)

- [poi-fbb-selection-v39.json](poi-fbb-selection-v39.json), [poi-fbb-freeze-v39.json](poi-fbb-freeze-v39.json), [poi-fbb-evidence-v39.json](poi-fbb-evidence-v39.json): Vatican/Monaco discovery, AU0N header-based reservation, frozen rule, all 44 failed leaves and source examples. Reuses [export_poi_zero.py](export_poi_zero.py) for verified fixture export.
- [poi_fbb_probe.py](poi_fbb_probe.py): strict FBB envelope and prefix-tree decoder/inverse, category/locality grouping hypothesis, relative-base/length/anchor controls. Bit 5 and longer integer forms remain unsupported.
- [POIFBBAudit.swift](POIFBBAudit.swift), [verify_poi_fbb.py](verify_poi_fbb.py): independent physical node scan, graph traversal, raw source reconstruction, exact text starts and calculation of every retained semantic failure.
- [test_poi_fbb_probe.py](test_poi_fbb_probe.py): ten focused tests; all 208 Python tests and the independent Swift source audit pass.

All 134 trees / 1,329 nodes consume exactly, but exact city-ID equality is not a general membership rule: 632 discovery leaves and 161 reserved leaves match, 44 reserved leaves do not. Eight extra category/locality combinations remain unresolved. All 837 numeric anchor targets are in range; no complete search-result/stop rule or trie-generation algorithm is promoted. Production readers are unchanged by 0.39.

## Global POI city fields (0.38)

- [poi-city-selection-v38.json](poi-city-selection-v38.json), [poi-city-freeze-v38.json](poi-city-freeze-v38.json), [poi-city-evidence-v38.json](poi-city-evidence-v38.json): France/Luxembourg discovery, Portugal reservation, frozen candidate, raw examples and source hashes. Reuses the verified [export_poi_zero.py](export_poi_zero.py) exporter.
- [export_poi_city_directory.py](export_poi_city_directory.py): explicit tile directory and 5,810 XAC/name headers without global POI record interpretation.
- [poi_city_probe.py](poi_city_probe.py): raw city spans, distinct tile/vector controls and fixed name diagnostics. No text-selected association or sentinel conversion.
- [POICityAudit.swift](POICityAudit.swift), [verify_poi_cities.py](verify_poi_cities.py): independent directory/source checks, 7,578 reconstructed bytes, full selected reader parity and 24,589 unchanged local POIs.
- [test_poi_city_probe.py](test_poi_city_probe.py), [test_poi_city_reader.py](test_poi_city_reader.py): nine new tests; all 198 Python tests, both Swift suites and native build pass.

Both readers export optional raw `cityReferenceExtra`. The legacy global `cityNameID` meaning remains unverified; local name-ID semantics are unchanged. All 299 reserved records retain the discovery pattern; the study stops at documented ambiguity. Current compatibility checks exclude the added field from prior snapshots; older full-object verifiers retain historical schemas.

## POI extension framing and references (0.37)

- [poi-extension-selection-v37.json](poi-extension-selection-v37.json), [poi-extension-freeze-v37.json](poi-extension-freeze-v37.json), [poi-extension-evidence-v37.json](poi-extension-evidence-v37.json): six reused discovery members, AU00/Spain reservation, pre-trial freeze, source examples and hashes. Reuses [export_poi_zero.py](export_poi_zero.py) for verified raw export without reserved record decoding.
- [poi_extension_probe.py](poi_extension_probe.py): reference count, low/high width nibbles, exact field inverse, source descriptor targets and count/fixed-width/order controls. Unknown layouts stay explicit.
- [POIExtensionAudit.swift](POIExtensionAudit.swift) and [verify_poi_extensions.py](verify_poi_extensions.py): independent raw-source, directory, 2,271,189 descriptor-field and integrated-reader checks; all 215,641 extension bytes reconstruct.
- [POIExtensionCoverage.swift](POIExtensionCoverage.swift): separate whole-disc structural check, 37,678 extensions / 629,466 references, no opaque cases. This does not enlarge target validation.
- [test_poi_extension_probe.py](test_poi_extension_probe.py), [test_poi_extension_reader.py](test_poi_extension_reader.py): fifteen new tests; all 189 Python tests, both Swift suites and native build pass.

Both readers export optional `referenceExtension`, preserving raw bytes and reference order. Unsupported inner layouts return opaque data and no partial references. Older snapshot schemas stay frozen; current compatibility checks exclude only the added field. Access/order/new-POI choice, extension highlighting and cross-member navigation remain separate work.

## Zero POI references and raw extra byte (0.36)

- [poi-zero-selection-v36.json](poi-zero-selection-v36.json), [poi-zero-freeze-v36.json](poi-zero-freeze-v36.json), [poi-zero-evidence-v36.json](poi-zero-evidence-v36.json): six reused discovery members, FR65 reservation, pre-trial freeze and 194 source-addressed examples.
- [export_poi_zero.py](export_poi_zero.py): verified-source export without reserved record decoding; all nine vendor MD5 payloads checked.
- [poi_zero_probe.py](poi_zero_probe.py): frozen local/global framing, marker/extension controls, and exact-position/name/category/area context without reference inheritance.
- [POIZeroAudit.swift](POIZeroAudit.swift) and [verify_poi_zero.py](verify_poi_zero.py): independent source fields, extra-byte inverse, ZE-NAMEN area IDs, context calculations and reader parity. All 26,816 reused records retain prior fields; integrated local graph targets remain unchanged.
- [test_poi_zero_probe.py](test_poi_zero_probe.py) and [test_poi_zero_reader.py](test_poi_zero_reader.py): nine new tests; 174 Python tests, both Swift suites and native app build pass.

Both readers export optional `recordExtra` without assigning extra-bit or fallback semantics. Current compatibility verification excludes only this newly added field from historical snapshots; frozen earlier full-object verifiers/reports keep their original schema. The zero-pair branch stops here pending explicit entity/device evidence, rather than expanding coincident-name searches.

## Global POI reference addresses (0.35)

- [global-poi-selection-v35.json](global-poi-selection-v35.json), [global-poi-freeze-v35.json](global-poi-freeze-v35.json) and [global-poi-evidence-v35.json](global-poi-evidence-v35.json): selection before inspection, pre-trial freeze and compact source-addressed evidence.
- [export_global_poi.py](export_global_poi.py): nine-manifest verified export and whole-disc global vector-ID catalogue, retaining identical physical copies and rejecting conflicting IDs.
- [global_poi_probe.py](global_poi_probe.py): bounded raw record walk, candidate and legacy splits, source-width inverse and exact parsed forward-descriptor targets.
- [GlobalPOIAudit.swift](GlobalPOIAudit.swift), [verify_global_poi.py](verify_global_poi.py) and [global_poi_controls.py](global_poi_controls.py): independent source/directory/descriptor verification, tile/local-ordinal controls and whole-disc reader parity.
- [test_global_poi_probe.py](test_global_poi_probe.py) and updated [test_poi_road_reader.py](test_poi_road_reader.py): leading zeros, short offsets, address-space separation, optional fields and malformed references. All 165 work tests and both Swift suites pass; native app builds.

All 25,330 selected reference bytes reconstruct; four zeros remain unresolved. Global `linkPrefix` is an ID, not a local ordinal; cross-member viewer navigation is separate. The 15,383-POI whole-disc parity check is implementation coverage, not a larger target-validation cohort.

## Short local POI road references (0.34)

- [poi-road-selection-v34.json](poi-road-selection-v34.json): AU05 discovery, AU1A/DE4L reservation and Monaco regression, selected before reference interpretation.
- [export_poi_roads.py](export_poi_roads.py): verified-source member/graph export without parsing reserved POIs; all 13 fixture files reproduce byte-for-byte.
- [poi_road_probe.py](poi_road_probe.py): bounded raw record walk, exact source-width reconstruction, explicit zero pairs, descriptor targets and negative controls.
- [poi-road-freeze-v34.json](poi-road-freeze-v34.json) and [poi-road-evidence-v34.json](poi-road-evidence-v34.json): pre-reservation freeze, all 193 short records and eight full controls, source addresses and report hashes.
- [POIRoadAudit.swift](POIRoadAudit.swift) and [verify_poi_roads.py](verify_poi_roads.py): independent source/Swift geometry verification and integrated Python/Swift POI comparison; whole-disc structural check recorded separately from four-tile target validation.
- [test_poi_road_probe.py](test_poi_road_probe.py) and [test_poi_road_reader.py](test_poi_road_reader.py): eleven tests for correct field splitting, source widths, bounds, zeros and global scope. All 157 work tests and the Swift suites pass; native app rebuild passes.

Both production readers are fixed. The then-pending global split is corrected by 0.35 above. Local zero/zero references retain raw fields and have no resolved road target.

## POI prefix coverage (0.33)

- [name-selection-v33.json](name-selection-v33.json): header-only selection of twelve discovery/twelve reserved tables, excluding the 33 previous tables; declared stop after one trial.
- [poi_prefix_coverage.py](poi_prefix_coverage.py): eight policy comparisons, exact original-byte punctuation contexts and explicit suffix versus contributing-prefix coverage. `predict(raw, 'closing_delete')` runs the selected candidate; default `v32` preserves the baseline.
- [poi-prefix-freeze-v33.json](poi-prefix-freeze-v33.json): selected candidate, terminal-only rival and hashes frozen before reserved decoding.
- [poi-prefix-evidence-v33.json](poi-prefix-evidence-v33.json): compact source-addressed examples, coverage and report hashes; full results remain in `outputs/`.
- [verify_poi_prefix_coverage.py](verify_poi_prefix_coverage.py): independent policy/coverage implementation over frozen independent raw-source verification, importing no candidate code.
- [test_poi_prefix_coverage.py](test_poi_prefix_coverage.py): eight tests including terminal-only ambiguity, output-prefix limits and unknown-byte coverage. All 146 work tests pass.

All 57 tables are reused data. Stop punctuation cohort expansion until a new independently identified informative source exists; do not promote the terminal examples into an interior-parenthesis rule. The subsequent short local reference study is recorded in 0.34 above.

## POI punctuation experiment (0.32)

- [name-selection-v32.json](name-selection-v32.json): header-only selection of eight discovery and eight reserved DE/AU tables before content inspection; all previous tables are regression.
- [poi_punctuation_probe.py](poi_punctuation_probe.py): separate search-key primitive and seven executable candidate/negative-control comparisons; preserves original byte positions, unknown bytes and per-prefix coverage. No display changes or complete collation claim.
- [poi-punctuation-freeze-v32.json](poi-punctuation-freeze-v32.json): candidate, dependency, fixture and discovery/regression hashes frozen before the reserved trial.
- [poi-punctuation-evidence-v32.json](poi-punctuation-evidence-v32.json): compact source-addressed examples, coverage counts, result hashes and the unresolved D8 display field.
- [verify_poi_punctuation.py](verify_poi_punctuation.py): independent ISO/whole-stream record, field, key, trace and cohort verifier; no candidate imports.
- [test_poi_punctuation_probe.py](test_poi_punctuation_probe.py): eight focused tests, including controls showing why closing-parenthesis treatment remains ambiguous.

The bounded trial is complete. All 33 tables are reused data. The follow-up prefix study is recorded in 0.33 above; `ELTEN (AS)` itself still supplies no closing-parenthesis evidence. This milestone's full work suite passed 138 tests.

## POI display/search experiment (0.31)

- [NameKeyFixtureExport.swift](NameKeyFixtureExport.swift) and [name-selection-v31.json](name-selection-v31.json): verified-source export of seven discovery/seven reserved tables selected from header counts.
- [poi_text_probe.py](poi_text_probe.py): scoped display and key layer over frozen v30 byte decoding. No general code-page or entity-ID claim; preserve explicit mismatches.
- [poi-text-freeze-v31.json](poi-text-freeze-v31.json) and [poi-display-evidence-v31.json](poi-display-evidence-v31.json): immutable candidate/cohort hashes and independent spelling support for four characters.
- [verify_poi_text.py](verify_poi_text.py): independent whole-stream/source/text/key verification without candidate imports; reproduces the retained failure as well as matches.
- [test_poi_text_probe.py](test_poi_text_probe.py): eleven tests for weights versus display, truncation order, unknown bytes and the frozen parenthesis counterexample.
- [NameSourceTables.swift](NameSourceTables.swift): bounded source-only global ZF-LTMAP/ZF-TOKEN export. It did not establish a character map; keep the negative result scoped.

All v31 reserved members are now regression/discovery for future work. Do not tune their rule and call them fresh validation. The opening-parenthesis question was advanced by 0.32 above; a closing parenthesis beyond an eight-byte key still supplies no evidence for its mapping.

## POI metadata experiment (0.30)

- [NameReservationExport.swift](NameReservationExport.swift): verified-source header inventory and deterministic AU0N reservation; new outputs only.
- [name-selection-v30.json](name-selection-v30.json) and [poi-metadata-freeze-v30.json](poi-metadata-freeze-v30.json): hypotheses, negative controls, prior-use limits and frozen algorithm/evidence hashes.
- [poi_metadata_probe.py](poi_metadata_probe.py): byte-preserving POI bitmap/prefix candidate; reuses v29 framing without editing it. All 686 records enumerate exactly, with one explicit unresolved search key. Not a general character decoder or entity mapper.
- [verify_poi_metadata.py](verify_poi_metadata.py): independent source/whole-stream verifier, importing neither candidate parser.
- [test_poi_metadata_probe.py](test_poi_metadata_probe.py): eleven synthetic tests, including repeat-name boundaries, field masks and failure source addresses.

AU0N is now discovery/regression data. Its historical `P1` versus `P<E1>` discrepancy is resolved in v31 without editing the frozen v30 parser. The user subsequently chose unresolved decoding over the formerly scheduled Phase 5A task; consult Current focus in the plan.

## New names experiment (0.29)

- [NameFixtureExport.swift](NameFixtureExport.swift): verified-source, read-only export of four raw Vatican/Monaco name sections and existing street associations; refuses output overwrite.
- [name-selection-v29.json](name-selection-v29.json) and [name-grammar-freeze-v29.json](name-grammar-freeze-v29.json): selection, historical-use limits, reservation and frozen algorithm/evidence hashes. Keep the frozen files unchanged.
- [name_stream_probe.py](name_stream_probe.py): bounded ASCII POI candidate; source-offset token events, dictionary slots, metadata and explicit unresolved suffixes. Seven Vatican records pass; Monaco `5F 00` metadata is unsupported. Not a production street decoder.
- [verify_name_stream.py](verify_name_stream.py): separate whole-stream expansion and ISO reread; checks the frozen Vatican result without importing the candidate.
- [test_name_stream_probe.py](test_name_stream_probe.py): twelve focused synthetic/source checks. Source-dependent cases skip when the exported fixture is absent.

The original v29 next question (Monaco bits `08` and `40`) is addressed by v30 above. Preserve these v29 files and their historical failure unchanged. Their then-missing viewer/POI integration is superseded by PR #1 and the Swift port; these frozen scripts remain research fixtures.

Retired means removed from the active research queue, not that every helper in the file is mathematically wrong. Existing imports and source/report SHA-256 bindings require those files to stay byte-unchanged. For example, `integer_cost_probe.py` imports quantity unpacking from `junction_pair_probe.py`, and precision certificates share mathematical helpers with older experiments. Do not delete a rejected driver together with its still-used support code.

Four superseded recovery parsers were moved together, byte-unchanged, to [archive/recovery-era](archive/recovery-era/README.md). No current work module imports them. Their old coordinate wrapping and loose descriptor search must not be reused as the current parser.

## Reproduction rules

- Use verified source admission for new exports. Check a script's arguments and output paths before running it; many drivers overwrite their versioned reports.
- Preserve source/selection hashes and discovery versus regression labels. Historical “fresh” is not fresh after subsequent model exploration.
- Cost residual reconstruction, forward geometry prediction, tolerance matches, relaxed feasibility and recovered inputs are distinct measures. A source-conditioned witness is not original precision.
- No wildcard execution of the shell audit scripts. `test-attributes.sh`, `test-boundaries.sh`, `test-coordinates.sh`, `test-disc.sh`, `test-payloads.sh` and `test-smart-index.sh` hard-code the former root recovery paths. The `ProjectionAudit`, `QuantityAudit`, `ReferenceAnchorAudit`, `ReferenceAudit` and `SuffixProbe` entry points do too. Their old reports remain historical; adapt source arguments/output identities deliberately if a new audit is needed.
- `python3 -m unittest discover -s work -p 'test_*.py'` checks the supported top-level test modules. It passed 96 tests during this review; `sh explorer/test.sh` also passed. These are implementation checks, not whole-disc or hardware certification.

## Python inventory

All 96 remaining top-level Python files are listed below. The four archived files bring the reviewed total to 100. “Evidence utility” does not promise a current default source, complete parser, or decoded semantic rule.

| Script | Status | Existing purpose |
|---|---|---|
| [arithmetic_extension_probe.py](arithmetic_extension_probe.py) | Retired experiment | Bounded v27 native-unit arithmetic controls on retained physical cases. |
| [axis_precision_probe.py](axis_precision_probe.py) | Conditional support | Axis-specific v27 precision witnesses and necessary vector enclosures. |
| [coefficient_constraints.py](coefficient_constraints.py) | Conditional support | Exact X-scale breakpoints for the v25 integer geometry hypothesis. |
| [coefficient_context_probe.py](coefficient_context_probe.py) | Retired experiment | Combine coefficient constraints with verified physical block membership. |
| [coefficient_probe.py](coefficient_probe.py) | Retired experiment | v26 reused-cohort coefficient constraints, retaining reciprocal identities. |
| [companion_precision_probe.py](companion_precision_probe.py) | Retired experiment | Independently verify a bounded SP3A companion-coordinate source search. |
| [fi2g_context_probe.py](fi2g_context_probe.py) | Evidence utility | Source-addressed context for the three v28 FI2G precision obstructions. |
| [fixed_scale_probe.py](fixed_scale_probe.py) | Retired experiment | Second v25 discovery screen: fixed scale precision, never per-record fitting. |
| [geometry_input_probe.py](geometry_input_probe.py) | Evidence utility | Source-addressed geometry inventory and fixed-metric length controls, v0.20. |
| [header_metric_probe.py](header_metric_probe.py) | Evidence utility | v26 read-only inventory of the newly identified vector-header scale word. |
| [heading_arithmetic_probe.py](heading_arithmetic_probe.py) | Retired experiment | v23 fixed geometry arithmetic controls, never fitted vertex positions. |
| [heading_lookup_probe.py](heading_lookup_probe.py) | Retired experiment | Bounded, source-only octant slope-lookup arithmetic controls for v27. |
| [integer_cost_probe.py](integer_cost_probe.py) | Conditional support | Exact arithmetic residuals; these are not geometry-decoded turn angles. |
| [integer_geometry_kernels.py](integer_geometry_kernels.py) | Conditional support | Fixed v25 arithmetic controls. No constants or coordinates fitted to costs. |
| [integer_geometry_probe.py](integer_geometry_probe.py) | Retired experiment | v25 stored-coordinate integer kernel screen on existing audited cohorts. |
| [joint_geometry_probe.py](joint_geometry_probe.py) | Retired experiment | Bound and witness experiments kept separate from arithmetic-rule discovery. |
| [joint_integer_geometry.py](joint_integer_geometry.py) | Conditional support | Finite-grid joint witnesses only; absence never rejects continuous cells. |
| [junction_cases_probe.py](junction_cases_probe.py) | Evidence utility | v22 source-addressed DE1W and FR9N analysis; no source writes. |
| [junction_context_probe.py](junction_context_probe.py) | Evidence utility | v0.22: side-minimum field discovery and retained junction-cost controls. |
| [junction_cost_probe.py](junction_cost_probe.py) | Retired experiment | v0.21: fixed junction-factor hypothesis, preserving topology-selected paths. |
| [junction_pair_probe.py](junction_pair_probe.py) | Parked candidate | v23 discovery: fixed pair-category candidate, without new path selection. |
| [local_control_probe.py](local_control_probe.py) | Parked candidate | Local-reference reciprocity and mode/control correlations; no routing semantics. |
| [local_cost_formula.py](local_cost_formula.py) | Conditional support | Fixed candidate: attribute-selected linear cost plus table angular penalty. |
| [local_endpoint_probe.py](local_endpoint_probe.py) | Evidence utility | Test endpoint tags and ordering against reciprocal records and graph nodes. |
| [local_fields_probe.py](local_fields_probe.py) | Parked candidate | Compare opaque local fields with reciprocal records; retain counterexamples. |
| [local_formula_probe.py](local_formula_probe.py) | Retired experiment | Study homogeneous-attribute forced paths; one/two-edge cases are absent. |
| [local_link_dependencies.py](local_link_dependencies.py) | Parked candidate | Probe whether local link references account for extra reference-domain blocks. |
| [local_path_probe.py](local_path_probe.py) | Evidence utility | Test wide local references against endpoint walks; lengths remain hypotheses. |
| [local_precision_probe.py](local_precision_probe.py) | Retired experiment | Analysis 0.19: fixed rounding controls and independently checked reciprocal paths. |
| [local_quantity_models.py](local_quantity_models.py) | Retired experiment | Rejected/competing quantity layouts against path cost hypotheses. |
| [local_summary_direction.py](local_summary_direction.py) | Parked candidate | Historical inspection/report helper. |
| [local_summary_fields.py](local_summary_fields.py) | Evidence utility | Compare packed path summary bits and quantity models with independent walks. |
| [local_summary_probe.py](local_summary_probe.py) | Evidence utility | Build reproducible topology-forced local summary fixtures, retaining raw attributes. |
| [local_tail_probe.py](local_tail_probe.py) | Evidence utility | Exploratory local-tail record framing and address checks on verified fixtures. |
| [local_turn_models.py](local_turn_models.py) | Retired experiment | Test fixed table-weighted angular costs; no fitted coefficients. |
| [local_turn_probe.py](local_turn_probe.py) | Evidence utility | Add independently measured junction angles to fixed local-summary paths. |
| [metric_counterexamples.py](metric_counterexamples.py) | Evidence utility | Raw-source certificates for small v26 scale/rounding counterexamples. |
| [native_precision_probe.py](native_precision_probe.py) | Retired experiment | Can one fixed candidate match both integers before nearest-cell storage? |
| [node_incidence_probe.py](node_incidence_probe.py) | Parked candidate | Candidate node metadata storage: ordered pairs of incident-link ordinals. |
| [norm_angle_probe.py](norm_angle_probe.py) | Retired experiment | Test source-only turn angles formed with separately rounded vector norms. |
| [precision_counterexamples_v28.py](precision_counterexamples_v28.py) | Evidence utility | Source-checked v28 axis counterexamples; no writes to recovery inputs. |
| [precision_ordering_probe.py](precision_ordering_probe.py) | Retired experiment | v24 raw junction context and shared-vertex precision rejection tests. |
| [projection_compare.py](projection_compare.py) | Evidence utility | Historical inspection/report helper. |
| [quantity_observability_probe.py](quantity_observability_probe.py) | Retired experiment | v27 audit of independent additive information in retained local summaries. |
| [reference_block_context.py](reference_block_context.py) | Parked candidate | Test block-list hypotheses against independently constrained paths. |
| [reference_block_probe.py](reference_block_probe.py) | Parked candidate | Exploratory comparisons; does not assign engine semantics to block lists. |
| [reference_command_probe.py](reference_command_probe.py) | Evidence utility | Compare falsifiable hierarchy-command hypotheses; never export inferred routes as decoded roads. |
| [reference_context_probe.py](reference_context_probe.py) | Retired experiment | Fixed continuation hypotheses evaluated separately on old and fresh tiles. |
| [reference_full_paths.py](reference_full_paths.py) | Conditional support | Constrain complete absolute-run groups; preserve compact suffix groups separately. |
| [reference_path_constraints.py](reference_path_constraints.py) | Conditional support | Exact bounded walk constraints under the unproven absolute-opcode count hypothesis. |
| [reference_rank_probe.py](reference_rank_probe.py) | Retired experiment | Exploratory attribute ranking; this sweep does not establish routing semantics. |
| [rounded_length_bounds.py](rounded_length_bounds.py) | Conditional support | Necessary bounds for rounded edge-length sums with shared vertex cells. |
| [select_integer_geometry.py](select_integer_geometry.py) | Frozen selection | Freeze a new cohort after discovery; preserve existing frozen selections. |
| [select_junction_pairs.py](select_junction_pairs.py) | Frozen selection | Freeze v23 selection before numerical evaluation; verified catalog names only. |
| [select_precision_ordering.py](select_precision_ordering.py) | Frozen selection | Retain all v23 ordering/equal-reciprocal controls and short paths for v24. |
| [shared_vertex_bounds.py](shared_vertex_bounds.py) | Conditional support | Certified-style bounds for one shared coordinate per path vertex. |
| [shared_x_precision.py](shared_x_precision.py) | Retired experiment | Continuous shared-vertex X cells for the *assumed* v25 geometry kernel. |
| [suffix_analysis.py](suffix_analysis.py) | Parked candidate | Compare raw suffix values with geometry and cost-table values; select no interpretation. |
| [summarize_validation.py](summarize_validation.py) | Evidence utility | Summarize the native decoder's full-disc audit without reading or modifying inputs. |
| [test_arithmetic_extension_probe.py](test_arithmetic_extension_probe.py) | Verification | Focused checks for the v27 bounded arithmetic rejection certificates. |
| [test_axis_precision_probe.py](test_axis_precision_probe.py) | Verification | Independent boundary checks for the axis-specific precision certificates. |
| [test_coefficient_constraints.py](test_coefficient_constraints.py) | Verification | Historical inspection/report helper. |
| [test_geometry_input_probe.py](test_geometry_input_probe.py) | Verification | Historical inspection/report helper. |
| [test_integer_cost_probe.py](test_integer_cost_probe.py) | Verification | Historical inspection/report helper. |
| [test_integer_geometry_kernels.py](test_integer_geometry_kernels.py) | Verification | Historical inspection/report helper. |
| [test_junction_pair_analysis.py](test_junction_pair_analysis.py) | Verification | Historical inspection/report helper. |
| [test_local_precision_probe.py](test_local_precision_probe.py) | Verification | Historical inspection/report helper. |
| [test_node_incidence_probe.py](test_node_incidence_probe.py) | Verification | Historical inspection/report helper. |
| [test_precision_counterexamples_v28.py](test_precision_counterexamples_v28.py) | Verification | Checks the added common unit-cell-origin control and source certificates. |
| [test_precision_ordering.py](test_precision_ordering.py) | Verification | Historical inspection/report helper. |
| [test_quantity_observability.py](test_quantity_observability.py) | Verification | Historical inspection/report helper. |
| [test_reference_block_context.py](test_reference_block_context.py) | Verification | Historical inspection/report helper. |
| [test_reference_groups.py](test_reference_groups.py) | Verification | Historical inspection/report helper. |
| [test_reference_path_constraints.py](test_reference_path_constraints.py) | Verification | Historical inspection/report helper. |
| [test_shared_vertex_bounds.py](test_shared_vertex_bounds.py) | Verification | Historical inspection/report helper. |
| [test_shared_x_precision.py](test_shared_x_precision.py) | Verification | Independent small-chain enumeration and exact boundary tests for v28. |
| [test_x_precision_screen.py](test_x_precision_screen.py) | Verification | Historical inspection/report helper. |
| [test_xy_precision_screen.py](test_xy_precision_screen.py) | Verification | Historical inspection/report helper. |
| [validate_projection.py](validate_projection.py) | Evidence utility | Compare fixed ED722 angular coordinates with independent OSM road graphs. |
| [verify_arithmetic_extension.py](verify_arithmetic_extension.py) | Verification | Independent SP3A certificates and complete stored-prediction score checks. |
| [verify_heading_arithmetic.py](verify_heading_arithmetic.py) | Verification | Check v23 coverage and the FR9N bound using direct vector angle arithmetic. |
| [verify_heading_lookup.py](verify_heading_lookup.py) | Verification | Independent reconstruction of the finite v27 slope LUT control report. |
| [verify_integer_geometry.py](verify_integer_geometry.py) | Verification | Independent Python verification of the frozen Swift candidate and witnesses. |
| [verify_junction_costs.py](verify_junction_costs.py) | Verification | Independent checks of v21 audit arithmetic, selection and retained cases. |
| [verify_junction_pairs.py](verify_junction_pairs.py) | Verification | Independent v23 arithmetic, provenance and retained-exception checks. |
| [verify_precision_ordering.py](verify_precision_ordering.py) | Verification | v24 independent byte, numerical-certificate and cohort checks. |
| [verify_quantity_observability.py](verify_quantity_observability.py) | Verification | Independent support/rank verification; does not import the generating audit. |
| [verify_reference_block_context.py](verify_reference_block_context.py) | Verification | Reconnect domain candidates without running the constrained-walk solver. |
| [verify_reference_full_paths.py](verify_reference_full_paths.py) | Verification | Independently reconnect every exported complete candidate from descriptor addresses. |
| [verify_shared_x_precision.py](verify_shared_x_precision.py) | Verification | Read completed v28 report and verify witnesses by a separate data path. |
| [verify_side_minimum.py](verify_side_minimum.py) | Verification | Independent report and source-fixture checks for analysis 0.22. |
| [verify_vector_metrics.py](verify_vector_metrics.py) | Verification | Independent header-byte and exhaustive coefficient-interval checks, v26. |
| [verify_x_precision_screen.py](verify_x_precision_screen.py) | Verification | Independent v28 X-only necessary-condition verifier. |
| [verify_xy_precision_screen.py](verify_xy_precision_screen.py) | Verification | Independent XY half-cell relaxation check on v28 X-only rejections. |
| [x_precision_screen.py](x_precision_screen.py) | Retired experiment | Necessary X-only closed-half-cell screen of frozen v25 mismatch paths. |
| [xy_precision_screen.py](xy_precision_screen.py) | Retired experiment | Necessary two-axis half-cell relaxation for the 56 X-only rejections. |

Status interpretation:

- **Evidence utility:** retained source/context extraction, inspection or historical report helper; check its admitted source and scope before reuse.
- **Conditional support:** reusable arithmetic/constraint/baseline implementation with explicit assumptions. No inference of vendor behavior from a successful solve.
- **Parked candidate:** contains unresolved semantic leads or counterexamples to complete rules. Reopen only as a bounded source study under the plan.
- **Retired experiment:** retained to reproduce completed hypothesis tests. Its former search is no longer the next task.
- **Frozen selection:** historical cohort construction and reservation records; do not rewrite to create apparent fresh validation.
- **Verification:** independent report checks or focused tests. Retain with the algorithm/report they check.

## Other files

`CompanionPrecisionAudit.swift` is a frozen source-only companion search supporting v27. Its checked scope found no alternate nearby target vertices; do not repeat it on the same data as a new lead.

`*-selection-*.json` and `geometry-input-*.json` files retain frozen source/case selections. Cached OSM JSON remains reference evidence for geography, not an encoding input. Reports belong in `outputs/` with their original provenance. `ntg-*`, `swift-cache/`, `__pycache__/` and icon directories are generated/cache artifacts, not additional decoding milestones. They have no evidentiary value on their own and can be rebuilt; this review did not perform cache cleanup.
