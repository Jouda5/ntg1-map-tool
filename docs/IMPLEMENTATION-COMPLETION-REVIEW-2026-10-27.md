# Implementation completion review — October 27, 2026

The active objective remains a reproducible, independently checked **small new
non-POI map for NTG1**, through Phases 1–6 of the
[implementation plan](IMPLEMENTATION-PLAN.md). The completed restricted rename
is a useful end-to-end software milestone, but does not generate a road network.
No whole phase is newly declared complete by this review. POIs remain Phase 7,
parked; hardware acceptance and actual device routing remain deferred under the
existing scope decision.

## What changed since the plan

The [latest handoff](LATEST-IMPLEMENTATION-STATE.md) contains newer operational
evidence than the original plan. Preserve the original plan because its exact
bytes are historical checkpoint inputs; use this review to reconcile status.

| Older plan statement or task | Current evidence | Remaining limit |
|---|---|---|
| No admitted changed member or derived image | A fixed Vatican street-name extension has been emitted into an ISO, with full source/output comparison, nine manifest hashes, actual firmware sector reads, and Swift/Python parity. [Image handoff](REA-RESTRICTED-RENAME-IMAGE.md) | Admission applies only to the exact restricted operation. It does not admit new roads, arbitrary name edits, container growth or general relocation. |
| Lower read/allocation/integrity dependencies block the rename | The required bounded path and dependencies are incorporated into the emitted-image checkpoint. | Reuse them; investigate additional lifecycle/allocation behavior only when a proposed operation requires it. Full boot and unrestricted cache replacement are not established. |
| Derived-image viewer validation pending | The actual native and browser viewers now pass for that image. Browser ISO switching exposed a cache defect; the fix passes eight regression tests and actual UI checks. [Viewer handoff](REA-VIEWER-UI-ACCEPTANCE.md) | This is desktop software acceptance for the rename, not hardware or generated-network acceptance. |
| Rejected/zero address records unresolved | Two retained Monaco zero records are native backward aliases. Indexed lookup, number membership, group iteration and candidate selection have executable evidence and bounded additive APIs. [Lookup](REA-HOUSE-NUMBER-CONSUMER.md), [matching](REA-HOUSE-NUMBER-MATCHING.md), [groups](REA-HOUSE-GROUP-LOOKUP.md) | These examples do not resolve every zero record or numeric profile. Position/destination selection, count generation, locality/postcode links and address export remain open. |
| Runtime consumers are the next foundation investigation | Bounded quantity, policy, runtime population and selected-relationship consumers are established. | They consume compiled data. They do not supply the independent compiler inputs needed for forward generation. |

## Remaining phase exits

| Phase | Work still required | Completion evidence |
|---|---|---|
| **1 — Quantities** | Independent geometry/quantity inputs and forward arithmetic; changed-value packing, reverse behavior and exponent boundaries. | An independently implemented rule predicts untouched supported fixtures, with every exception accounted for and malformed/changed-value checks. Runtime edge-scalar sums retain 1,059 broader length failures; do not promote them to a universal stored-path generator. |
| **2 — Relationships and travel** | Applicability, path/rank selection, remaining controls/bit 8, incidence ordering and `FE` escapes where required, record order/multiplicity, branching, access/one-way/turn semantics. | Generate relationships for controlled new graphs and independently verify supported legal travel and dependent summaries. Existing source-supplied relationships are insufficient. |
| **3 — Road hierarchy** | Class-01 overinclusion, class-10 generation, continuation and 197 retained ambiguous paths; coarse graphs, partitions, duplicates, boundaries and quantity aggregation. | Regenerate the supported hierarchy from detailed data without source block lists selecting the answer. Requires relevant Phase 1/2 rules. MMI name hierarchy is a separate structure. |
| **4 — Names/localities/addresses** | Entity metadata, area IDs, required tags/trailers/MMI, character/language/sort/dictionary/search generation; address reference/position, required sides/counts and locality/postcode relationships; associations after graph relocation. | Reconstruct the declared supported entities and search indexes from semantic inputs without opaque text copying, and verify changed IDs/locations and address behavior. Bound unsupported language/address profiles explicitly. |
| **5 — Writer and software acceptance** | Generalize only admitted operations; track all affected address spaces/counts/duplicates/integrity; consistent empty-POI fixtures; add/remove/relocate graph and name fixtures; containers/disc layout/manifest and required whole-disc parser checks. | Reproducible unchanged reconstruction plus independently checked controlled edits and derived-image readback in both viewers, with explicit supported/refused operations. The fixed rename closes its own dependencies and viewer checks only. |
| **6 — Provider import** | Source-neutral model and explicit non-POI subset; one small source fixture containing geometry, names, permissions and supported addresses; conversion and route comparisons. | Reproducible new-map conversion through the supported generator/writer, with independently checked contents/legal routes and documented unsupported features. |
| **7 — POIs** | Later POI semantic generation, associations, indexes and validation. | Remains parked under the existing scope; not part of the active Phases 1–6 completion target. Empty-POI consistency still belongs to Phase 5. |

No percentage is assigned: completed research counts do not measure how close
the unresolved generation rules are to being solved. Consumer execution, exact
source reconstruction, and successful generation are different claims.

## Execution sequence and next deliverables

1. **Keep Phase 1/2 foundations as the critical path.** Review concrete producer,
   serializer, compiler-input or configured-travel evidence when it supplies a
   discriminating new input. Do not repeat completed runtime matrices or restart
   coefficient/heading/precision fits. The [quantity handoff](REA-QUANTITY-ORIGIN.md)
   and [selected-relationship handoff](REA-SELECTED-RELATIONSHIP.md) explicitly
   retain the failure and missing-input boundaries. A documented absence of a
   new lead is not foundation completion.
2. **Advance the ready C2 address-reference dependency.** Establish provenance
   of the per-section runtime vector base at collection row +354 / context +28.
   Freeze paired synthetic controls for first-reference wrapper 3327658 and
   decoder 3326754, including absolute/relative references, wrap/masking,
   missing vectors and chain handling. Independently check complete declared
   outputs/state and original calls. Then use the already exposed Vatican and
   Monaco cases as reused corroboration, not held-out data, and compose wrapper
   2166072 with the established vector reader 2165822. The current
   [static findings](../outputs/rea-house-reference-2026-10-27/static-findings.json)
   are leads, not a completed runtime experiment. Do not infer a runtime base
   solely from sequential vector IDs or treat the prior initialized zero as an
   actual source base. Trace address-position/result ownership after this step.
3. **Close supported Phase 4 generation dependencies.** Resolve required address
   counts/sides/locality relationships and generated name/search metadata;
   implement bounded serializers and relocation checks backed by independent
   evidence. The alias-expanded count hypothesis remains rejected (Monaco
   913 versus stored 940); do not tune it to the answer. Integrate additive
   address APIs into production viewers only with explicit parity and scope
   checks; existing standalone APIs are not already integrated export support.
4. **Build the supported hierarchy after the foundations pass.** Exercise
   controlled detailed graphs, boundaries, coarse duplicates and aggregation.
5. **Integrate graph mutations and image writing.** Start with the smallest
   admitted add/remove/relocate examples and consistent empty-POI structures.
   Reuse the rename's proven integrity/IO contracts. Validate every new affected
   dependency and independently reopen each resulting image in both viewers.
6. **Convert one small provider fixture.** Use appropriately licensed input and
   the declared supported model. Compare geometry, entities, addresses and legal
   routes independently before expanding geographic or feature coverage.

Steps 1 and 2/3 are independent work tracks, not a requirement for parallel
agents. New-road delivery follows **1 + 2 → 3**, with required **4**, then
**5 → 6** in the original phase numbering. The ready address task is not a
substitute for the missing foundations.

For each bounded investigation, declare inputs, hypothesis, negative controls,
validation reservation and deliverable before scoring. Preserve failed models
and frozen evidence. Finish with a supported rule, a newly associated input,
or a documented stopping condition. Report a harness boundary separately from
firmware rejection. Update the mutable latest handoff after meaningful results.

## Goal registration

Requested goal: complete the active Phases 1–6 exits above, delivering the small
non-POI provider conversion and software-validated image, while preserving the
deferred hardware and parked POI scope. Completion requires the actual phase
exits; it cannot be inferred from successful research checkpoints.

On October 27, the goal service reported the previous implementation goal as
`usageLimited` and unfinished. An explicit `create_goal` attempt with this
completion scope was rejected: “cannot create a new goal because this thread
has an unfinished goal; complete the existing goal first”. The old objective
has not been achieved, so it was not falsely marked complete. The available
goal tools cannot reset/resume its usage-limited status or replace an unfinished
goal. **The requested replacement goal is prepared but not registered**;
the existing goal must first be released through the app's goal controls.
This service limitation does not change any implementation finding above.

## Review provenance

This is a document/evidence comparison, not a new firmware experiment or a fresh
test run. The current UI checkpoint reports 2,577 normal bindings, all 2,517
parent bindings unchanged, and zero verification errors; those saved results
were read, not rerun for this planning change.

- Original plan SHA-256: `2a8373a82fe80e7151e13ba011cf818b1a1df72dfe7537fa227d271971361f5b`.
- Latest handoff before this review's pointer update:
  `5a1d4dc00c5c30bd252f80c37b06824eaf691d010b1465c2d0b8baad673b4e23`.
- Current checkpoint manifest SHA-256:
  `14a0e5f9d3458679790bb1a5ef902ee7c62c17a8f987623753bf576d2263a2ab`.

The original plan, historical checkpoint inputs, source/derived ISOs and
implementation code are unchanged by this review.
