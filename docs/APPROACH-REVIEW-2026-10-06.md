# Approach viability review — October 6, 2026

**The firmware-consumer approach is worth continuing, but the current sequence of small research checkpoints does not yet demonstrate a path to a complete new-road encoder.** Recent results are real: decompression opened a new evidence source and the analysis reached actual map-record consumers. Most subsequent findings confirm storage and move the semantic question downstream. A restricted edit remains a credible earlier encoder milestone; a general road-network generator has substantial unresolved dependencies and no defensible completion estimate.

This review compares the uncommitted work against `b1c26cc`, the implementation plan, selected producers/tests, reports and the public writer. It is not a line-by-line audit of every research file, firmware execution or a new GUI/hardware test. Recommendations below do not replace the implementation queue or close a phase.

## What the uncommitted changes contain

Snapshot before adding this review:

| Measure | Observed state |
|---|---|
| Git paths | 647: 12 modified tracked paths and 635 untracked paths |
| Location | README, 58 paths under `docs/`, 588 under `work/` |
| Tracked diff | 888 added / 52 removed lines; all 12 modified files are Markdown |
| Untracked files | 272 Python, 48 Swift, one C, 265 JSON, 48 Markdown and one extensionless file |
| Production changes | No diff in `explorer/`, `webapp/` or `work/member_repacker.py` |
| Evidence overhead | Untracked JSON occupies 177.6 MB; 248 hash-bearing JSON files repeat 1,032,910 hash entries in total |
| Test modules | Top-level `work/test_*.py` modules grew from 76 in HEAD to 158 |

Generated outputs and decoded binaries are ignored by Git and excluded from these counts. The latest recorded full suite passes **1,124 tests**. This review checked **91 current hashes** covering app/writer files, recent research implementations, decoded software and latest outputs; all match the v165 ledger. The prior finalized checkpoint verified all 4,700 bindings. No full-suite rerun was needed for this documentation-only review.

The public writer still enforces the original size and SHA-256 in [member_repacker.py](../work/member_repacker.py): any changed member is rejected. The uncommitted work adds research capability and evidence, but no admitted edit, derived image or app feature.

## Results with lasting value

| Result | Value | What it does not establish |
|---|---|---|
| [Software decompression, v117](SOFTWARE-DECOMPRESSION.md) | Two implementations agree on all four decoded packages, totaling 11,191,392 bytes. This makes actual consumer code available and is a substantial new capability. | Device execution, runtime mapping or routing semantics |
| [Local-record consumer, v158–v165](SOFTWARE-LOCAL-RECORD-CONSUMER.md) | Establishes selected caller endpoint arguments, conditional control flow, numeric reads and record-width agreement for all 4,644 reused FI2G references. It connects the inferred map layout to code that consumes it. | Relationship generation, legal travel, complete callee behavior or a new graph |
| Base-four helper | Exhaustive loaded-word agreement directly corroborates the existing numeric decoder. | Inputs, units, arithmetic and exponent policy that generated the original costs |
| Summary bit 8 → internal flag 17 | Supplies an exact place to follow the unexplained bit into a downstream decision. | Its meaning or generation rule; renaming the bit adds no semantic result |
| [Group membership](GLOBAL-GROUP-ENTITIES.md) and [MIX tuples](MIX-ENTITY-GENERATION.md) | Scoped generation primitives exist over explicit tags/catalogs without copying all source positions. | Global eligibility/classification, complete MIX rows, FE execution or integrated editing |
| Rejected geometry, occupancy and attribute-only models | Prevents repeating hypotheses contradicted by the source. | Positive rules for missing fields; rejected-model counts are not encoder completion |

Firmware supplies an independent kind of evidence beyond map correlations. However, endpoint selection, numeric decoding and short/wide layout were already substantially understood by the readers. Their source corroboration increases confidence more than product capability. Downstream use of flag 17 is the principal new semantic lead in the latest checkpoint.

## Why completion is still uncertain

### The consumer may not contain the original generator

The navigation program reads a precompiled map. Its code can reveal which fields affect filtering, traversal, search or cost accumulation. It may provide enough constraints for a new generator on a limited subset. It need not contain the offline compiler's rules for selecting relationships, simplifying higher-level graphs, aggregating geometry or choosing stored exponents.

Successful firmware analysis therefore does not guarantee byte-identical reproduction of vendor quantities. Keep two acceptance goals explicit: source-faithful reconstruction where the forward rule is established, and a separately validated compatible generator if enough consumer semantics become known. The second remains a proposal, not a demonstrated capability.

### Validation is strongest below the semantic layer

The v163/v165 producers guard exact instruction words and literals, then compare mathematical translations with algebraic or bit-permutation expectations. These are useful consistency checks. They do not execute the original routine; both interpretations can share a mistaken instruction or field assumption. Some unit tests import producer constants, limiting their independence.

Likewise, 674 accounted instruction rows establish conditional local control-flow coverage, not complete runtime behavior. The 524,288 summary cases are bit-transfer cases, not independent map relationships or routing decisions. Hash agreement establishes provenance, not correctness. These limits are mostly documented correctly, but headline test/binding totals poorly measure distance to an encoder.

A stronger next layer would run a complete associated function in an instruction-level harness, or compare a complete translated consumer against a separate behavioral implementation, with explicit memory/callee assumptions. Mutation fixtures should exercise branches, output rows and downstream decisions. Shared implementations must not be presented as independent validators.

### Research packaging is becoming expensive

Repeated cumulative ledgers, version-specific probes and duplicated checkpoint histories make changes harder to review and reuse. Preserving failed trials is useful; another complete ledger and handoff for each small instruction association has diminishing value. V160 historical replay requiring an archived fixture restored at its original path illustrates this maintenance cost.

Future work should group related observations into complete function or field contracts, reuse a common analysis library, and give each checkpoint one canonical report. A base manifest plus per-study additions could preserve provenance without copying every earlier binding. Historical artifacts should remain intact; this review does not recommend deleting evidence merely to reduce file counts.

## Recommended completion targets

1. **Keep the firmware route and require a behavioral result.** Follow flag 17 through its actual caller until a decision is identified and reproduced on controlled inputs. State what changes when the flag changes, what other fields participate, and which Phase 2 requirement this resolves. If it only propagates into another unresolved subsystem, record the boundary and reassess that lead rather than treating transfer alone as semantic progress.
2. **Build a reusable local-consumer model.** Cover complete inputs/outputs for the associated routine: endpoint selectors, short/wide records, target references and unsupported cases. Reading source records is an intermediate deliverable. The next gate is generating a supported relationship on a controlled graph without supplying the desired relationship list as input.
3. **Measure progress by admitted operations and closed semantic dependencies.** Report newly supported behavior, blocking fields and independent behavioral validation. Keep test/hash counts in the evidence report. A complete function can be an engineering milestone; a phase requires its documented exit.
4. **Retain a smaller route to a partial encoder.** Complete the MMI/search/container dependencies for one restricted street edit preserving the road graph. Its concrete result would be an edited member, then a derived image opened in both viewers with the expected changed name and consistent references. The [Phase 5 gates](PHASE-5-STATUS.md) still apply. A rename does not require every new-road quantity or hierarchy rule; the existing in-memory edit work makes it a credible candidate, not an already safe export operation.
5. **Keep new-road generation explicit.** It still requires quantities, local relationship applicability/order/controls, hierarchy and integrated image generation. Source replication may be limited by unavailable compiler inputs. Hardware stays deferred as requested. Viewer validation establishes software readback and expected displayed content; actual NTG1 routing acceptance remains for later.

## Viability judgment

- **More reliable decoding and field understanding:** the current route is productive and justified by concrete source associations.
- **A partial encoder with a narrowly defined edit:** a credible route exists through earlier name/edit primitives and remaining integration dependencies. The latest firmware studies have not delivered that operation.
- **General new-road/provider import:** possible in principle, but the evidence does not establish that all essential rules are recoverable or support a probability/date estimate. The same small-checkpoint cadence without behavioral or generation milestones is not a sufficient delivery strategy.

Keep the new evidence source and change the unit of progress: complete consumer behavior, then a supported generated operation. The investigation has earned a focused continuation; it has not established that more of the same will inevitably finish the encoder.
