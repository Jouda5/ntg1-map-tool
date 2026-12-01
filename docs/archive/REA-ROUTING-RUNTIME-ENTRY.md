# Original runtime level population from compiled relationship ranks

October 23, 2026. A recovered original caller now populates the runtime entries queried by candidate selection. It reads ranks from already compiled class-7 records, updates two endpoint keys through the real allocator/setter and supplies the later original level getter and selector. This identifies a concrete producer for previously supplied populated entries.

The important boundary is unchanged: **this population path uses stored ranks; it does not independently select the compiler's interior path or relationship applicability**. The [source report](../../outputs/rea-routing-runtime-entry-2026-10-23/report.json) and [independent verification](../../outputs/rea-routing-runtime-entry-2026-10-23/independent-verification-v2.json) establish runtime bookkeeping in the declared domain. They do not complete Phase 2, assign travel permissions or admit an edited image.

## Executed original path

| Decoded-file offset | Observed operation |
|---:|---|
| 3,402,902–3,403,016 | Post-reader loop: class/rank filtering, endpoint-key construction, two-key update and threshold publication |
| 3,691,416 | Two-key wrapper; sign-extends its rank halfword and calls the setter twice |
| 3,691,340 | Obtains an entry; raises its signed level only when the input rank is greater |
| 3,690,348 | Finds/reuses an active entry or allocates/inserts a new 16-byte pool entry |
| 3,690,176 | Actual hash resolver and two-slot cache metadata |
| 616,376 | Actual16-byte default-record copy; no copy-result hook |
| 3,692,780 | Original level getter reads the live populated entry |
| 3,779,016 | Original candidate selector consumes that getter result |

The [implementation](../../work/rea_routing_runtime_entry.py) reuses the unchanged instruction engine and previous actual initializer/reset. A local observer records the actual instruction PC, including delay slots. No allocation pointer, level, copy result, insertion, setter return, policy or selection answer is provided by a hook. The first two default words and flag seed are declared zero fixture inputs; their full boot provenance is not recovered here.

The larger containing routine begins at 3,402,556. Its retained instructions initialize three threshold halfwords to 8 and include an actual local-reader call with complemented endpoint selection. This study starts its executable caller slice after successful reading; it does not execute that whole routine or its iterator/helper calls. Source compositions reuse the earlier successful endpoint 0 reader rows and the corresponding opposite current endpoint key. Separate entry-register contexts are explicit; whole-application call order is not established.

## Entry allocation and level rule

The hash has 2,048 bucket heads. The pool contains 1,024 slots of16 bytes at `0x0c6b36c0`; a runtime allocation counter chooses the next slot. New insertion executes the real 16-byte copy of the initialized default object, overwrites key/link fields, links the slot into the unsigned-key ordered chain and clears both cache keys. Inactive equal-key records can remain linked while a new active duplicate is inserted. Unused pool bytes and every bucket byte are checked independently.

For the admitted setter inputs **rank 0…7**, the initialized signed level is −1. An existing level is read from bits 24–27, sign-extended, and compared with the input. A greater rank replaces only that nibble and returns 1; an equal/lower rank leaves the level unchanged and returns 0. Other active flag bits survive. These are runtime fields, not the serialized wide-summary flags.

The capacity check permits counter 1023 to allocate the last slot and refuses a new allocation at counter 1024. Boundary controls explicitly supply a cold list plus that counter; earlier allocation histories are omitted. They establish this operation's counter/extent behavior, not a complete full-pool application state or general lifetime policy. Nonzero keys, mapped storage and supported rank inputs remain preconditions. Unknown diagnostics and unadmitted calls refuse in the harness.

## Two-key return and partial effects

The wrapper calls `set(first_key, rank)`, then `set(second_key, rank)`. Its return is the **second** result. It does not combine both returns or roll back the first update.

| Control | Original result |
|---|---|
| Same key twice at a new rank | First call updates; second returns 0 because the rank is now equal; wrapper returns 0 |
| First key already higher, second new | First call returns 0; second updates; wrapper returns 1 |
| Only the last pool slot remains, two new keys | First allocation/update remains; second allocation fails; wrapper returns 0 |
| Inactive equal-key record | A new active entry is allocated; the inactive record remains intact |

These are controlled runtime witnesses. They do not establish a firmware defect, valid whole-application invocation or a compiler rule. Caller invariants may exclude some states.

## Actual compiled-rank caller and source composition

The caller consumes the reader's physical sequence of 20-byte rows. For class 7 rows whose rank is **strictly less** than the supplied threshold, it constructs a target endpoint key by ORing the target with the complement of flags bit 15. It passes that key, the current endpoint key and the stored 3-bit rank to the original two-key wrapper. A zero wrapper return marks failure. It still computes the minimum processed rank, but publishes that threshold only if all required second-key updates return nonzero. Earlier mutations can survive failure.

The retained Monaco descriptor 956 rows have ranks 5 and 6, with vector-local targets 3668 and 2090. Their bytes/numerical fields are reused unchanged from the [completed actual reader report](../../outputs/rea-candidate-runtime-inputs-2026-10-21/report-final.json). The declared source current key is `0x9e0900f5` (packed block 40457, descriptor-relative offset 244, opposite endpoint 1). The resulting target endpoint keys use the observed complemented endpoint bit; they are distinct from physical member offsets and traffic-code identities.

| Declared source/diagnostic case | Caller result / threshold | Actual current level | Later original selection |
|---|---|---:|---|
| Original order, threshold 8 | Success; publish 5 | 6 | No row has a greater rank |
| Original order, threshold 6 | Success; publish 5 | 5 | Second row / rank 6 |
| Original order, threshold 5 | Success; retain 5; no eligible updates | −1 | First row / rank 5 |
| Reversed diagnostic order, threshold 8 | Failure; retain 8; partial entries remain | 6 | Not admitted after failed caller |
| Diagnostic alias of target/current key | Failure; retain 8; first update remains | 5 | Not admitted after failed caller |

All five cases pass in both original images: ten source caller entries, ten actual getter calls and six admitted selector entries. Original policy producers from [v43](REA-ROUTING-POLICY-ORIGIN.md) supply policy A/B zero in the selector composition. Current level is read from the live table; no desired-level input or result hook replaces it. Reordered/aliased rows are explicitly diagnostic RAM variants; no source member is modified. Failed caller output is never admitted as a successful selection fixture.

## What this removes, and where the branch stops

The earlier [initialization study](REA-CANDIDATE-RUNTIME-INPUTS.md) supplied populated runtime entries explicitly. This study replaces that boundary for one actual writer/caller path: compiled rank → original pair/setter/insertion → live entry → actual getter → original selection. The recovered level input is an outcome of processing compiled relationships, so it cannot serve as their independent generation input.

Keep the [A1 compiler/path dependency](REA-RESEARCH-PLAN.md#first-reviewable-tasks) open: Monaco node 946 still has alternatives 886/950/1668, with no independently established applicability/path rule selecting the stored relationships. Rank/bit 8/order/multiplicity generation and supported travel semantics remain required. Other runtime-entry writers, threshold inputs and application lifecycle are not characterized by this one path.

**Stop this bounded level/policy family here.** Reuse completed default initialization, hash resolution, policy producers and population rather than rerunning their matrices. The [next concrete lead](../../outputs/rea-routing-runtime-entry-2026-10-23/dependency-decision.json) is actual selected-row use at 3,777,740, called at 3,779,490. Its literal/callsite is retained, but its behavior is not executed here. Follow it only for a discriminating path/applicability or travel input; retain the offline-compiler boundary if it merely forwards stored answers. Stored-quantity work still requires a concrete new producer/input lead. The independent rename request/buffer/allocation/image gates remain open.

## Verification and limitations

The [declaration](../../outputs/rea-routing-runtime-entry-2026-10-23/declaration.json) precedes discovery, and the [execution contract](../../outputs/rea-routing-runtime-entry-2026-10-23/execution-contract.json) freezes 84 inputs before the complete matrix. All remain unchanged. Fourteen paired runtime sequences cover unsigned hash collisions, insertion order, equal/lower/higher levels, two-key returns, inactive duplicates, preserved flag bits and counter boundaries. There are 24 fixtures with actual initialization, ten source caller entries and six selector entries; full counts/212,308 original instruction steps are retained in the report.

The [independent verifier](../../work/verify_routing_runtime_entry_v2.py) imports no producer, selector model or instruction engine. It reconstructs every event's complete 16,384-byte pool, 8,192-byte bucket array, all node/link fields, allocation count and both complete cache records/round counter. It separately checks predeclared inputs, caller arguments/thresholds, actual getter/selection outcomes and explicit unsupported claims.

All 569 executed offsets have retained REA bytes; 66 used literal reads and 74 relative branches match independent raw decoding and the paired image. [Branch review](../../outputs/rea-routing-runtime-entry-2026-10-23/parent-branch-review.json) observes both outcomes for 16 of 20 new executed conditional rows. The remaining outcomes are the omitted empty/nonclass source-list branches, unadmitted long-chain diagnostics and insertion's mode 1 cleanup; the actual level setter passes mode 0.

Ten operation tests, two rank-zero/threshold boundary controls and eight complete-report tests pass; 28 corrupted reports/unsupported claims refuse. Rank0 is distinguished from default−1 and from setter return0; threshold0 excludes rank0 while threshold1 admits it. A full 32-record memory control processes the last row without truncation. The original standalone verifier passed all raw-state/source checks, then failed because its copied evidence checker lacked the local MCP unwrap helper. The [correction](../../outputs/rea-routing-runtime-entry-2026-10-23/verification-wrapper-correction.json) adds that helper in v2; v1/logs and the original execution report remain unchanged. No original matrix rerun is used to repair verification.

New REA Evidence: allocation/insertion `ev_6ff70edc735cb7148cb4120a5852c2f46dec8b1cc2618f1a530c72e982e6e66f`; setters `ev_6cf85641a75d7e640acee49db6ddfe1a447afc274eff9f3757fbad610fb124a8`; caller entry `ev_6461fca3d7bf2376de7039a06da2ef14542a443d88a36de450c52089759442ae`; caller tail `ev_cafce31dc4e77644ebf8a50fa64786d731c11f37ed76592b5f44daab5ae8eeb0`; default copy `ev_1db763aff764a53d5ad604d50b55dacce0d9f5285746430783506b1c5ab06839`. Complete raw records and prior captures are bound by the [study manifest](../../outputs/rea-routing-runtime-entry-2026-10-23/manifest.json).

No new source-reader matrix, ISO, protected reserve or POI body is processed. No changed member/image is written, and production mutation guards are unchanged. Phases 1–5 remain incomplete; Phase 6 is gated, Phase 7 parked and hardware acceptance deferred.

```sh
PYTHONPATH=work python3 -m unittest work/test_rea_routing_runtime_entry.py work/test_runtime_entry_rank_zero.py work/test_routing_runtime_entry_report.py -v
PYTHONPATH=work python3 work/verify_routing_runtime_entry_v2.py outputs/rea-routing-runtime-entry-2026-10-23/execution-contract.json outputs/rea-routing-runtime-entry-2026-10-23/report.json /tmp/runtime-entry-verification-new.json
```

Use an unused verification path. The completed original matrix does not need repeating to inspect this checkpoint.
