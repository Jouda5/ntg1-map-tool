# Path constraints and independent samples — analysis 0.11

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

## Outcome

The strict verified-image audit now checks **4,421 higher-level path starts in 19 tiles**. All match the detailed graph's native coordinates exactly. The eight new tiles are CZ01, DE00, FR01, NL01, SP01, FI01, SW01 and IT01. All requested new tiles provided usable level-3 pairs; the historical UK00/AT00 omissions remain explicitly reported.

This pass adds two tools: a fixed-rule comparison using previously unseen tiles, and an exact graph-walk constraint solver. It does not introduce a heuristic into the app decoder or claim complete path-bytecode execution.

## Fresh tiles reject a universal heuristic

The rules below were fixed before reading results from the eight new tiles. Counts are matches to the next explicit anchor; intermediate road choices are not thereby proven.

| Candidate continuation rule | Original 384 segments | Fresh 402 segments |
|---|---:|---:|
| Geographic bearing | 347 | 373 |
| Minimize attribute bits 0–2, then bearing | 371 | 388 |
| Minimize bits 0–2, then bits 8–12, then bearing | 373 | 387 |
| Shared street-name ID, then bearing | 331 | 370 |
| Shared name, then bits 0–2, then bearing | 347 | 380 |
| Bits 0–2, then shared name, then bearing | 371 | 388 |
| Intersecting shared-attribute list values, then bearing | 370 | 385 |
| Same shared-record address, then bearing | 363 | 387 |
| Shared name, then identical expanded attributes, then bearing | 344 | 384 |

The extra attribute preference that improved the original sample slightly worsens the fresh sample. No tested rule is a decoder contract. The list comparison strips the already-decoded bit-14 continuation marker; it does not assume the values are road identifiers. Name IDs are compared only within the same member. An empty list/name set never counts as continuity.

NL00's small failure is particularly clear: incoming descriptor 40520 has name ID **1669**; the competing descriptor 40668 also has **1669**. The two-hop continuation required to reach the next anchor, descriptors 40664 and 40652, has name ID **3699** instead. Following the same street name would select the competing branch. All four records have local mode zero, so this example does not require inventing a missing local shape to explain it. See [REFERENCE-COMMANDS.md](REFERENCE-COMMANDS.md) for its exact bytes and coordinates.

## Exact constraints instead of inferred preferences

For each pair of adjacent absolute commands within a stored path, the solver:

1. Resolves and traverses the first explicitly addressed edge in its stored orientation.
2. Uses its opcode N as a **candidate count of additional links**.
3. Counts every N-link walk ending at the next absolute command's source, excluding immediate reuse of the incoming edge.
4. Reports no walk, exactly one, multiple, or budget exhaustion.

It uses no names, attribute ranking, bearings, cost function or shortest-route preference to choose a walk. A breadth-first distance bound prunes impossible states, but does not select a shortest path. Parallel edges remain distinct; longer cycles and repeated nodes are allowed. Memoization keys include node, incoming edge and remaining count. Counts saturate at two because the question is uniqueness, not the total number of alternatives. A per-segment budget of 100,000 states prevents unbounded work; exhaustion is reported separately and never treated as uniqueness.

For **all 786 adjacent-absolute segments**, with opcodes 0–63:

| Result | Segments |
|---|---:|
| Unique under the stated assumptions | **658** |
| Multiple compatible walks | **128** |
| No compatible walk | **0** |
| Search budget exhausted | **0** |

The initial bounded run through opcode 12 found 485 unique and six ambiguous segments, with 295 longer segments excluded. The full run resolves the coverage limitation, not the 128 ambiguous cases.

These results support the additional-link-count hypothesis. They do **not** prove the exclusion of immediate backtracking is a vendor rule, establish legal travel directions, execute compact commands, or prove a unique full path across every higher-level link. Segments separated by compact commands are outside this solver's scope. A sequence includes the initial explicit edge plus N additional edges; its exported descriptor list therefore has N+1 entries.

## Reproduce

From the project root:

```sh
sh explorer/test-reference-context.sh
```

This compiles the expanded fixture exporter, performs normal strict manifest verification, checks all anchor invariants, exports contextual fields, compares the fixed rules by cohort, runs solver unit tests, and performs the full 0–63 constraint scan. An optional first argument selects another fully verified ISO. The old analysis-0.10 defaults and outputs remain available through `test-reference-commands.sh`.

Individual steps after fixture export:

```sh
python3 work/reference_context_probe.py
python3 work/test_reference_path_constraints.py
python3 work/reference_path_constraints.py --max-hops 63
```

The solver tests cover unique chains, wrong lengths, diamond ambiguity, parallel edges, immediate backtracking, retained longer cycles, zero additional links, and budget exhaustion. Source ISO and map files are only read; generated reports may be replaced.

## Outputs and next targets

- `outputs/reference-context-fixtures-v11.json`: source member addresses, raw reference commands, original/fresh cohort labels, graph points, descriptor addresses, payload words, numeric street-name IDs and local/shared attribute context. This is derived analysis data, not a standalone replacement map database.
- `outputs/reference-context-validation-v11.json`: fixed rules, separate sample/cohort totals and exact failed command locations.
- `outputs/reference-path-constraints-v11-h63.json`: every segment's uniqueness classification; unique segments include ordered member-relative descriptor bytes and node coordinates.
- `outputs/reference-path-constraints-v11-h63.geojson`: the 658 conditional unique walks, explicitly labeled as hypotheses, with the empirical ED722 geographic conversion. Lines join graph nodes; curved shapes and legal routing are not represented.

The next useful work is to compare transition attributes along the uniquely constrained paths and test explicit turn/continuation hypotheses against the 128 ambiguous segments. Compact commands still require their own execution grammar. Path cost aggregation should wait until complete command execution is established; summing these conditional segments alone would conceal the unresolved parts of each hierarchy path.

## Analysis 0.12 follow-up

[REFERENCE-BLOCK-LISTS.md](REFERENCE-BLOCK-LISTS.md) resolves the compact suffix grouping and block-ordinal encoding across the verified disc, decodes the corresponding XAC partition bounds, and extends constrained reconstruction to whole absolute-reference groups. Compact block addresses are resolved; their engine role is still unknown.
