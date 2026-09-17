# Current state and next work

Persistent execution checklist: [Implementation plan](IMPLEMENTATION-PLAN.md).

Latest follow-up: [analysis 0.28](COORDINATE-CELL-LIMITS.md) independently checks all 19,194 retained physical failures. Three raw FI2G paths exclude both-axis continuous half-cell uncertainty under the current kernel, so coordinate quantization alone cannot finish the formula. Their opposite-sign cost discrepancies also reject a blanket nonnegative correction. A separate solver verifies 1,002 constructed shared-X witnesses on reused controls; they do not recover vendor inputs.

Previous follow-up: [analysis 0.27](GEOMETRY-PRECISION-DIAGNOSTICS.md) checks SP3A arithmetic, companion geometry and disjoint summary supports. The [0.26 block-scale generator](VECTOR-METRICS.md) remains a validated writer dependency. The review below remains a historical synthesis through 0.18; use the implementation plan for current execution status.

Documentation review: September 13, 2026. Covers all 19 existing Markdown files (README and 18 documents under `docs/`). Latest documented analysis at review: **0.18**. Subsequent Phase 1 progress is tracked in [LOCAL-PRECISION.md](LOCAL-PRECISION.md) (0.19), [GEOMETRY-INPUTS.md](GEOMETRY-INPUTS.md) (0.20), [JUNCTION-COSTS.md](JUNCTION-COSTS.md) (0.21) and [SIDE-LINK-MINIMUM.md](SIDE-LINK-MINIMUM.md) (0.22). This is a synthesis of recorded evidence, not a new full-disc audit.

## Overall assessment

The project has a native map explorer, a substantial structural decoder and tested inverse operations for individual fields and records. It does **not** yet have a complete semantic decoder, a full database encoder, or evidence that newly generated maps work in the navigation unit. Exact reconstruction that preserves unknown bytes is useful structural validation; it does not explain how to generate those bytes for new roads.

The active analysis source is `mbndvdca-entg1v19.iso`, admitted through all nine vendor MD5 checks. The earlier `ntg1.iso` recovery images and map revisions are historical sources. Their omitted blocks and coverage counts must not be mixed with the verified-image audits.

## What is established, and what remains

| Area | Current evidence | Remaining encoder requirement |
|---|---|---|
| Containers and addresses | ISO/FLDB/section framing; node records, coordinate fields, smart directories, several relocation primitives | Full allocation and relocation pipeline; unidentified directory/header words and integrity dependencies |
| Geographic display | Automatic ED722 alignment and OSM background; fixed transform checked against 339 filtered correspondence candidates in six regions | Intermediate road curves, original precision/tangents, quantization, broader geographic and datum validation |
| Graph and attributes | Reciprocal links, boundary-peer structure, shared attribute inheritance, dictionary/escape grammar | Semantic attributes, optional scalar and node metadata, permissions, turn restrictions and complete boundary behavior |
| Local relationships | Targets, record widths, ordered endpoint groups, reciprocal tags and five source-linked summary bits | Rules determining which relationships to create; remaining control/summary fields and branching behavior |
| Local quantities | Strong metre-scaled length evidence; approximate length-plus-angle cost model | Exact distance/heading arithmetic, directional differences, rounding and exponent selection for new values |
| Hierarchy | All 491,182 reference paths structurally framed; compact block lists decoded; all 5,810 XAC partition headers checked | Coarse graph construction, list generation, continuation semantics and higher-level quantity aggregation |
| Names and search | Dictionary fragments, search anchors, numeric street-name associations | Complete text/control grammar, sorting/index generation, multilingual variants and full entity references |
| POIs and addresses | Named sections and some table framing | Positions, categories, house numbers/interpolation, locality/postcode relationships and complete records |
| Writer | Exact inverse primitives and limited in-memory changes | Complete member/disc repacking, cross-structure mutation checks, semantic generation and hardware validation |

The viewer currently draws links between graph nodes. It cannot yet display all original map contents, complete labels, curves or legal routes. The geographic transform is an empirical ED722 interpretation, not a decoded vendor CRS declaration.

## Latest formula: useful progress, not an exact writer

[Analysis 0.18](LOCAL-COST-FORMULA.md) predicts the second local quantity using attribute-selected primary-table coefficients times interior chord lengths, plus auxiliary-weighted absolute heading changes. Boundary transitions contribute angles; boundary link lengths are excluded.

The fixed model passes `max(64 candidate units, 5% of stored quantity)` on **159,495 / 159,711** evaluated directional records. All **216** discrepancies are retained. Another **62,161** references stop at branches and are excluded. Only **10,876** predictions fall in the source-exponent flooring interval: tolerance agreement is far from exact regeneration. Reciprocal quantities can differ, but analysis 0.19 finds all asymmetric discovery cases have an unresolved reverse-start branch; identical vendor paths are not established. Mixed auxiliary-factor selection, physical units and exact arithmetic remain unknown.

The third quantity matches metre-scaled path chords on **160,903 / 160,911** paths in a different audit; its eight failures are four short reciprocal pairs. These cohorts are separate samples, not additive whole-disc coverage.

## Recommended next work, in priority order

1. **Resolve exact geometry and quantity inputs using the retained residuals.** Freeze a small source-addressed set of identical-path reciprocal pairs, the eight length failures and cost outliers. Compare raw optional scalars, node metadata, boundary headings and possible intermediate shape data. Test distance/angle precision, per-edge versus aggregate arithmetic, and directional terms separately. Validate on untouched tiles. Success means reproducing stored quantities with a specified arithmetic/packing rule, or clearly identifying the missing input; increasing a tolerance is not success. This is the recommended next decoding task.
2. **Decode relationship applicability and remaining routing fields.** Use endpoint-matched records that differ in controls or summaries, including the 1,167 rejected summary-bit-8 cases. Establish what each field changes before treating stored orientation as travel permission. A generator must decide which records exist as well as encode their addresses.
3. **Derive hierarchy construction and both block-list rules.** Local references reach all eight previously unexplained class-01 blocks, but simple inclusion rules create extra blocks elsewhere. Resolve those counterexamples and class-10 selection on fresh tiles. The 4,063 baseline paths and 161 additional domain-constrained candidates remain conditional; 197 sample paths still have multiple walks. Then test higher-level suffix aggregation against independently established paths.
4. **Complete names, POIs and address/search decoding as a separate workstream.** Start with small Monaco/Vatican name tables and demand exact record boundaries, declared counts, anchor resolution and reversible text encoding. Expand to entity positions and associations. This work is necessary for the user's full-content viewer and cannot be replaced by progress on costs.
5. **Integrate a lossless repacker and controlled mutation harness.** A no-change, opaque-preserving member repacker can start before all semantics are known. Follow with derived fixtures that move/add/remove nodes, links and names while checking every dependent offset, count, dictionary, duplicate block, hierarchy and checksum. Keep unsupported edits explicit. Byte identity for unchanged data is the baseline; semantic regeneration and vehicle compatibility are later gates.
6. **Import provider data only after the target contract is sufficient.** Define a source-neutral model for geometry, names, access, restrictions and addresses, then use one tiny source fixture. A broad map conversion is premature while required target fields cannot be generated.

Run a verified-source whole-disc structural audit of the newer local parsers before promoting them to encoder requirements. Existing local audits are strong independent samples, not complete coverage. No need to rerun old recovery scans simply to reproduce already resolved failures.

## Reading order and document map

Older version sections retain useful evidence and rejected hypotheses. Their “next” paragraphs describe the state at that version; use the priorities above for current planning.

| Document | Role and currency |
|---|---|
| [README](../README.md) | App operation and chronological feature history; later source-admission policy overrides earlier damaged-image workflows |
| [ENCODER-READINESS](ENCODER-READINESS.md) | Cross-layer requirements and chronological evidence through 0.18 |
| [FORMAT-NOTES](FORMAT-NOTES.md) | Foundational layouts, coordinate/node rules and empirical geography; early to-do lists are historical |
| [OSM-ALIGNMENT-PLAN](OSM-ALIGNMENT-PLAN.md) | Completed alignment plan; manual-anchor tasks are no longer pending |
| [PAYLOAD-REFERENCES](PAYLOAD-REFERENCES.md) | Backward address rule; inheritance questions are answered structurally by 0.7 |
| [SHARED-ATTRIBUTES](SHARED-ATTRIBUTES.md) | Shared/local field split; formerly opaque detailed tails are expanded by 0.14–0.18 |
| [COST-SUFFIXES](COST-SUFFIXES.md) | Table storage and exponent-preserving packing; higher-level aggregation still open |
| [HIERARCHY-REFERENCES](HIERARCHY-REFERENCES.md) | Indexes and absolute anchors; compact storage decoded later in 0.12 |
| [REFERENCE-COMMANDS](REFERENCE-COMMANDS.md) | Count hypothesis and rejected continuation heuristics, not a production path decoder |
| [REFERENCE-PATH-CONSTRAINTS](REFERENCE-PATH-CONSTRAINTS.md) | Independent segment constraints; whole-path results follow in 0.12 |
| [REFERENCE-BLOCK-LISTS](REFERENCE-BLOCK-LISTS.md) | Current compact storage grammar and baseline whole-path constraints |
| [VECTOR-PARTITIONS](VECTOR-PARTITIONS.md) | All-member boundaries, empty regions and qualified path-domain results |
| [LOCAL-LINK-REFERENCES](LOCAL-LINK-REFERENCES.md) | Local address grammar and hierarchy dependency counterexamples |
| [LOCAL-ENDPOINT-GROUPS](LOCAL-ENDPOINT-GROUPS.md) | Endpoint grouping and reciprocity, not legal-turn semantics |
| [LOCAL-PATH-SUMMARIES](LOCAL-PATH-SUMMARIES.md) | Forced walks, length evidence and retained length failures |
| [LOCAL-SUMMARY-ATTRIBUTES](LOCAL-SUMMARY-ATTRIBUTES.md) | Five-bit inverse and rejected bit-8 rule; its simple cost failures precede 0.18 |
| [LOCAL-COST-FORMULA](LOCAL-COST-FORMULA.md) | Latest formula, validation scope, exactness limits and residual fixtures |
| [full-disc v0.4](validation/full-disc.md) | Historical damaged-source audit; its count mismatches are not current outstanding parser failures |
| [full-disc v0.5](validation/full-disc-v05.md) | Historical link-framing audit, predating the final extended-coordinate correction |

## Documentation and workflow caveats

- Early claims that geographic placement or shared inheritance are wholly unknown are superseded. Compact hierarchy bytes are now decoded block lists; their engine role remains unknown.
- Older statements that local modes and all three summary values are opaque are superseded by 0.15–0.18. Exact cost generation remains unresolved.
- The old software/voice manifest mismatch belongs to the recovery source; the active image passes all nine vendor checks.
- OSM reference data has been downloaded for alignment and background viewing; no provider data has been encoded into a replacement navigation database.
- The app bundle is built at `outputs/NTG1 Explorer.app`. Startup tries the last successful ISO first, then legacy `ntg1.iso` paths. It does not currently discover `mbndvdca-entg1v19.iso` by that filename automatically: select it once in the toolbar. A fresh-install default update is a small usability task, separate from decoding.
- Older reproduction commands can still default to the rejected recovery image. Check each script's accepted arguments and use the verified source before spending time on a long audit.

This review changes documentation only. It does not re-run the recorded audits or change source images, decoder behavior or the app.
