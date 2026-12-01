# Remaining NTG1 implementation goal — November 8, 2026

Complete the Mercedes-Benz NTG1 non-POI implementation plan, Phases 1–6.
Deliver a reproducible conversion of a small appropriately licensed provider
map and a derived image independently verified for geometry, entities,
supported addresses, legal routes, integrity and readback in both native and
browser viewers. Phase 7 POIs and physical head-unit acceptance remain deferred.
No token budget was requested.

This refreshes the [November 2 goal](IMPLEMENTATION-GOAL-2026-11-02.md) and the
[November 7 prepared replacement](IMPLEMENTATION-GOAL-2026-11-07.md) from the
latest completed work. The [implementation plan](IMPLEMENTATION-PLAN.md)
retains the phase exits; the [latest handoff](LATEST-IMPLEMENTATION-STATE.md)
identifies current evidence. No complete phase exit is newly satisfied.

## Completed checkpoint and dependencies to reuse

Start from the [corridor cache-compaction checkpoint](REA-CORRIDOR-COMPACTION.md):
`outputs/rea-corridor-block-work-2026-11-07/manifest.json`, SHA-256
`f6354177509a298e08a6a58e00245ed678f28145999a3d6d389b5bfd7e445601`.
Its verification records 9,844 bindings, preserving all 9,758 parent bindings.
Nine paired controls execute original corridor collection followed by original
compaction on the same live memory. Original predicates, overlapping memmove,
pointer relocation, ownership, shrink and cleanup agree with independent
full-state predictions. Eight paired original getter queries separately read
restored saved post-compaction state. They do not establish uninterrupted
physical loading. The combined code audit covers 1,419 paired locations.

Reuse the completed absolute path encoder and indexed `LAYER 1 VERWEISE`
serializer, their original extraction-to-expansion checks and the corrected
compact block codec. Absolute/class-01 commands collect value 1; class 10
collects 2; controlled class 11 collects 3. Compaction uses these values within
supplied byte windows. This establishes consumer behavior, not independent
class membership or cutoff generation. The compact escape at a delta of 63
is implemented; do not reschedule it as missing work.

The fixed path-continuation rule matches all 5,207 runs across 4,421 saved
paths, including the former 197 ambiguous paths, without compact block lists
selecting roads. This is a whole-sample model check; original execution
separately checks two predetermined source paths. The 35 class-01 selected-end
overinclusions remain unresolved. Hierarchy traversal can oppose legal travel
permissions, so stored paths require separate legal-route validation.

Also reuse bounded detailed graph/relationship/turn generation, original route
preparation, whole-wrapper retry, publication, capacity refusal and geometry
readback; restricted-rename image validation; address readers, positions and
viewer integrations; supported name/search/locality/postcode, collation, XAH
startup/query and native/queued/member IO/integrity contracts. Preserve their
declared service, profile and lifecycle boundaries. Co-located connectors retain
their additional route-slot and turn effects. These results do not establish
general provider-map generation.

## Immediate implementation and acceptance

1. Execute the actual vector-loading path at 2467320 → 2151798 with original
   default context/readiness and filename construction. Follow the range
   accumulator at 2151162, partial-file reader 2426260 and publication dispatcher
   2434588, using the established native/queued/member read pipeline. Static
   call provenance is a lead until the complete selected execution is checked.
2. Predeclare generated source windows, runtime metadata, controls and full-state
   predictions before execution. Check actual filenames, source ranges/bytes,
   queue completion, publication, pointers, ownership, ABI, diagnostics and
   cleanup in both builds. Include cold/warm and relevant refusal/relocation
   controls; retain all stops and corrections. Supply lifecycle/kernel/medium
   services explicitly and avoid hooks that supply application success or the
   selected loading result. Keep authored counts/cutoffs distinct from generated
   metadata until their producers are established.
3. Use that composition to close required loading and metadata dependencies,
   then derive class 01/class 10 membership, coarse roads/partitions, boundaries,
   cross-level duplicates and aggregation from detailed inputs. Retain the 35
   overinclusions. Do not use source compact block lists to choose answers.
   Validate supported quantity aggregation on independently specified paths.

## Remaining phase exits

| Phase | Remaining result |
| --- | --- |
| 1 — quantities | Independent forward inputs/arithmetic, changed-value packing, reverse records and exponent boundaries. Reopen stopped fits only with concrete producer, serializer or compiler-input evidence. The 1,059 broader runtime-sum failures still exclude a universal rule. |
| 2 — relationships and travel | Generate supported applicability, path/rank, order/multiplicity, branching, incidence bit 8/FE and access/one-way/turn fields. Extend bounded generation with independent legal-route checks through original retries; preserve unsupported movement/profile refusals. |
| 3 — hierarchy | Generate class membership, coarse graph/partitions, boundaries, duplicates and supported aggregation. Reuse completed authored path/index writing and continuation checks. Complete metadata and loading dependencies; supplied block lists must not select generated answers. |
| 4 — entities and addresses | Generate required area IDs, tags/trailers/MMI, supported language/character/sort/profile/supplementary/excess/integrity structures, provider counts/memberships, address counts/sides and locality/postcode associations after relocation. Populated postcode header +36 remains a supplied gate until its producer is established. |
| 5 — integrated writer | Independently verify node/link/name additions, removals and relocation, affected address spaces/counts/duplicates/integrity, consistent empty-POI structures, containers/disc layout/manifests, reproducible unchanged reconstruction and edited-image readback in both viewers. |
| 6 — provider conversion | Complete the supported source-neutral model, convert a small appropriately licensed fixture, and independently compare geometry, entities, supported addresses and legal routes to its source and final image. Document exclusions. |

Phase 1/2 foundations remain mandatory for new roads. Independent Phase 4
dependencies can proceed without bypassing them. Integrate coordinate-based
endpoint discovery, connector ownership/associations and downstream presentation
effects before provider acceptance. Preserve the unconditional locality reset
at 3278544 and the zero-key builder-cycle exclusion.

## Evidence and completion

Preserve original ISOs and every frozen or declared source/output, including
untracked files. Add versions, retain failures and corrections, and predeclare
controls and validation reservations. Reused cases provide corroboration.
Distinguish static provenance, original execution, consumers, generators,
supplied services, harness stops, original returns and software/device
acceptance. Update the mutable latest handoff after meaningful findings.

Mark the goal complete only when every active phase exit and the actual
provider/image deliverable are independently verified. Finishing this checkpoint
or an individual encoder does not complete the implementation goal.

## Registration status

After the user again reported clearing the goal, `get_goal` still returned
the November 5 selected-locality implementation objective with status `active`.
A request to create the replacement above was rejected: “cannot create a new
goal because this thread has an unfinished goal; complete the existing goal
first”. The existing goal remains active and unchanged. This document is the
prepared replacement, not a successfully registered goal. The incomplete
implementation objective was not marked complete to bypass that restriction.

The refresh independently rechecks the compaction checkpoint's manifest hash,
all 9,844 normal bindings and preservation of all 9,758 parent bindings.
Separate large-image verification remains inherited. The
[checkpoint recheck](../outputs/implementation-goal-refresh-2026-11-08/checkpoint-recheck.json)
records the result and registration rejection. No firmware behavior, writer
implementation or phase-exit status changed in this planning refresh.
