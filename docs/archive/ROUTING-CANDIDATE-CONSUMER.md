# Routing candidate selection — October 7, 2026

**One complete, bounded selection operation now has a behavioral contract.** Stored wide-summary bit 8 can exclude a candidate and all later candidates at the same rank. This supplies a concrete ordering constraint and identifies required runtime inputs. It does not yet tell a map generator when to set the bit, establish legal travel, or complete Phase 2.

## Source and scope

The [local-record study](SOFTWARE-LOCAL-RECORD-CONSUMER.md) associates the stored summary with internal flag 17. After the successful reader call at file offset 3,779,002, this study executes the caller operation from 3,779,016 through selected-rank publication at 3,779,460, stopping at 3,779,462 or the fallback at 3,779,704. It includes the eligibility helper at 3,778,548 and cached-level helper at 3,692,780. Inline literal pools are excluded from executable ranges. Runtime addresses equal file offsets plus `0x0c002000`.

Selected code and literal pools are identical in the paired decoded XB1D/XBD images. The [release comparison](V16-RELEASE-COMPARISON.md) separately establishes that V16 and V19 contain identical software packages. This is execution of original instruction bytes in a bounded software harness, with explicit callee fixtures; it is not head-unit execution or a proof of the whole enclosing routine.

## Observed operation

Input is the reader's ordered buffer of at most 32 records. Each record has flags and a target identity; only internal class 7 participates. Its rank is flags bits 18–20, originating in the summary's low three bits. Internal flag 17 originates in stored summary bit 8. Names such as “rank” and “policy” describe observed operations, not recovered vendor meanings.

1. Fall back if the current object's signed count is at most two or the global mode equals ten.
2. Establish a lower rank from the runtime threshold, alternate threshold and current class. Optional runtime settings bump zero to one or raise the lower bound to the current class.
3. When policy A is enabled and that lower bound is at most two, require flag 17 and impose a minimum rank of three. Otherwise the flag is not required.
4. If a forced target exists, mask it with `0xffff7ffe` and choose the first matching class-7 record in physical order. This path bypasses the rank threshold, flag gate and eligibility helper. An absent match falls back without retrying ranked selection.
5. Otherwise consider ranks in ascending order above the initial threshold. **Only the first physical class-7 record at each rank is tested.** A clear required flag or failed eligibility skips the entire rank, including any later tied records.
6. On success publish the selected rank and retain the selected row pointer/index. Exhaustion falls back and preserves the previous published rank. Each rejection advances the rank, so the admitted ranked loop terminates after at most eight rank attempts.

### Controlled witness

With policy A enabled, lower bound zero and current level zero:

| Physical index | Rank | Stored bit 8 | Result |
|---|---:|---:|---|
| 0 | 3 | Clear | Rejected; skips rank 3 |
| 1 | 3 | Set | Never tested |
| 2 | 4 | Set | Selected |

Setting bit 8 on row 0 selects row 0 instead. Moving row 1 ahead of row 0 also selects rank 3. Disabling policy A admits row 0 despite its clear bit. A forced target can select row 0 even when the cached level would reject it. These witnesses need no external lookup/check hooks because the level is cached and policy B is disabled.

## Eligibility and missing inputs

The local helper requires current level to be strictly below candidate rank. Current endpoint selection comes from current-object flag bits 10/12; the level helper searches two cache entries, then uses an explicit resolver boundary on a miss. The returned level is the signed nibble in object-word bits 24–27.

With policy A enabled, context flag 19 must be set and the low-three-bit context subtype must be zero or one. With policy B disabled this is sufficient. With policy B enabled the helper copies four current-object bytes, performs a target lookup, rejects lookup return `-1`, and accepts only final-check return zero.

Four external boundaries are supplied by fixtures: cache resolver, four-byte copy, target lookup and final check. Target-lookup context state and return values are explicit inputs. The fixture assumes stable policy globals and the declared memory/callee effects; it does not recover all possible effects of those external routines. The core flag/order witnesses avoid these boundaries entirely.

The executable model admits thresholds 0–7, signed cached levels −8–7, nonnegative signed policy/count inputs and valid mapped objects. This is a supported domain, not a claim that every conceivable machine state has been characterized.

**Generation consequence:** preserving only a multiset of relationships is insufficient. Equal-rank physical order can change selection. A future generator must establish applicability, rank, bit 8 and ordering from independent inputs, or explicitly refuse generation. The observed consumer does not authorize interpreting bit 8 as universal permission, one-way access, or turn legality. It supplies an executable decision and a missing-input contract rather than a forward field formula.

## Verification

- **102,448** model/original-instruction comparisons: exhaustive two-record combinations, rank triples, helper policies, threshold setup, boundary cases and 4,096 seeded cases of up to 32 records.
- **131,072** executions of the actual summary-transfer instructions: every 16-bit summary and both source groups.
- Every instruction in the selected caller operation and cached-level helper executes. Across the operation and two helpers, **364 of 369** instruction rows execute; the five omitted rows are the non-class-7 diagnostic path, unreachable under the caller's class filter. Both outcomes execute for **37 conditional instructions**; the remaining class check takes its required class-7 branch.
- Four in-memory instruction mutations are detected: wrong flag bit, inverted gate, changed tie handling and same-rank retry/nontermination.
- All **18 focused unit tests** pass. The previous full-suite result of 1,124 is historical; no new full-suite total is claimed.

The [integer instruction engine](../../work/sh_consumer_machine.py) decodes original opcodes without importing the behavioral model or previous disassembler. The [behavioral model and harness](../../work/routing_candidate_consumer.py) use a grouped-rank implementation for comparison with the firmware's repeated scans. Delay-slot, signed-load/compare/shift and register semantics have focused tests; the [Renesas instruction manual](https://www.renesas.com/en/document/mas/sh-4a-software-manual) is the primary ISA reference. Model agreement is bounded by the supported instruction set and explicit runtime contracts.

Evidence: [frozen selection](../../outputs/routing-field-consumer/behavior-selection.json), [behavior report](../../outputs/routing-field-consumer/behavior-report.json), [coverage review](../../outputs/routing-field-consumer/coverage-review.json), [small provenance manifest](../../work/routing-candidate-consumer-evidence.json).

Reproduce without overwriting evidence:

```sh
PYTHONPATH=work:webapp python3 -m unittest work.test_sh_consumer_machine work.test_routing_candidate_consumer
PYTHONPATH=work:webapp python3 work/audit_routing_candidate_consumer.py outputs/routing-field-consumer/behavior-selection.json NEW_REPORT.json
```

## Next deliverable

**October21 REA follow-up:** [Complete enclosing compatibility](REA-ROUTING-PRODUCER.md#complete-enclosing-compatibility-operation) now executes both actual serialized producers, caches, identity/alias fast exits and errors. Its4,534 declared original calls pass with the initialized context/cache contract. The original candidate harness above remains frozen with its explicit return boundary; composing the new implementation requires justified target/context and cache inputs. No universal field, relationship-generation or travel rule follows.

Declare V16/V19 relationship fixtures before inspecting target outcomes, resolve each release's own ATTRIBUTE dictionary, and preserve physical record order. Replay the established contract over reconstructed reader outputs with explicit runtime scenarios. Use those fixtures to identify a supported generation input contract for a minimal straight connection, branch and reversed endpoint; refuse unknown cases. Fixture replay alone will not prove generation.

No new real-map semantic scoring, production app change, modified map member, or derived image was produced by this behavioral study. POIs remain parked and hardware acceptance remains deferred.
