# Software section registry and callback leads — v126–v133

**Follow-up through v140:** [Dispatcher and cached-data clients](SOFTWARE-DISPATCH-AND-DATA.md) completes the conditional dispatcher checkpoint and reaches an actual data reader. Its vector/payload consumer task supersedes the dispatcher next-step statements below.

October 6, 2026. This follows the [scanner framing study](SOFTWARE-VECTOR-FRAMING.md). These investigations establish source associations and conditional local instruction/literal accounts. They do not establish a relationship-field generator, forward quantities, legal travel, firmware execution or a phase exit.

## Upstream processing and the stopped cache path

[V126](../../outputs/software-vector-receiver-v126/report.json) associates the call at **2,429,876 → 2,386,970**, with descriptor, cached-object, zero and scanned-prefix-size operands. Its 544-byte root scope omitted five referenced literal words at 2,430,180–2,430,196. The original local code gate did not reject missing literals. That output and its [ledger](../../work/software-vector-receiver-v126-evidence.json) remain retained as an incomplete pool account.

[V127](../../outputs/software-vector-pool-v127/report.json) adds explicit missing-literal refusal and extends the root to 568 bytes. Root and receiver pass the corrected conditional code/literal gate; the receiver has 186 reachable instruction rows. The next call at **2,430,114 → 2,385,726** passes the cached-object pointer in R4. The last full recorded suite passes **1,062 tests** at v127; its [ledger](../../work/software-vector-pool-v127-evidence.json) binds the code, tests and output.

[V128](../../outputs/software-processor-scope-v128/report.json) captures that 19-row helper. It resets an internal object's cursor from its buffer pointer and calls another cache helper. The preceding receiver adjusts internal cursor/remaining extent and cache/list bookkeeping. These offsets are internal structure offsets, not serialized map fields. This path was stopped as a graph-field lead; more cache-helper hops alone would not resolve Phase 2. Callee continuation edges remain conditional, without complete stack/return or runtime mapping proof.

## Selected non-POI registry records

[V129](../../outputs/software-request-callers-v129/report.json) finds one aligned pointer to vector request entry **2,429,636**, at **2,432,468**, with no direct BSR or PC-relative use of that pointer. It lies exactly 16 bytes after the `VEKTORBLOCK` name. This supplies a registry-record lead.

[V130's exact-name check](../../outputs/software-dispatch-rows-v130/report.log) refuses the earlier substring hit `ZE-NAMEN` at 2,432,620 because the complete name is `ZE-NAMEN-MMI`. No success report was produced; the [failure ledger](../../work/software-dispatch-rows-v130-evidence.json) is retained. Separately frozen [v131](../../outputs/software-dispatch-capture-v131/report.json) captures the complete 16-byte name and two big-endian words for eight predetermined non-POI records, with independent character/word agreement in both larger software variants.

| Complete name | Record coordinate | Candidate callback coordinate | Raw auxiliary word |
|---|---:|---:|---:|
| VEKTORBLOCK | 2,432,452 | 2,429,636 | `0000000E` |
| ZF-NAMEN | 2,432,476 | 2,430,234 | `00000040` |
| LAYER 1 VERWEISE | 2,432,500 | 2,430,888 | `00000020` |
| ZE-NAMEN | 2,432,596 | 2,430,620 | `00000080` |
| ZE-NAMEN-MMI | 2,432,620 | 2,430,704 | `00000080` |
| HAUSNUMMERN | 2,432,644 | 2,430,756 | `00000200` |
| ATTRIBUTE | 2,432,884 | 2,431,240 | `00800000` |
| FE_MIX_INFO | 2,433,004 | 2,432,084 | `00800000` |

The selected records lie on a 24-byte grid: name at +0, candidate callback word at +16 and auxiliary word at +20. The vector callback equals the previously associated request entry. This is a scoped record family, not a complete table inventory or established auxiliary-word meaning. Callback coordinates use the candidate contiguous image base `0C002000`; initial runtime mapping remains unproved. POI rows and protected map/reserve bodies were not inspected.

## SMART header record and Layer 1 callback

[V132](../../outputs/software-layer-dispatch-v132/report.log) refuses the predicted full name `LAYER XAC HEADER` before inspecting its references or the Layer 1 callback. The actual name is `SMART XAC HEADER`; the [failure ledger](../../work/software-layer-dispatch-v132-evidence.json) retains the stop.

The separately frozen [v133 selection](../../work/software-layer-dispatch-selection-v133.json) corrects only that declared name and reuses the unchanged [v132 producer](../../work/software_layer_dispatch_v132.py). Its [report](../../outputs/software-layer-dispatch-v133/report.json) and [final ledger](../../work/software-layer-dispatch-v133-evidence.json) agree in both larger variants; all **4,515 inherited/final bindings** were verified during this review.

- The selected SMART record is at **2,432,428**, with candidate callback **2,429,404** and auxiliary word zero. Its location is not proof of the entire registry's start.
- A literal at **2,434,484** points to this record; a PC-relative load at **2,434,202** loads it into R8. The retained local context contains a callback load from R8 +16 at 2,434,208 and `JSR @R1` at 2,434,214, with R4/R5 from R11/R10 and R6 from the stack pointer in the delay slot. Whole-loop entry, selected-row progression and dynamic dispatch remain unproved.
- Following the call, source checks return-code range and uses an inline table with `BRAF`. The bounded static tracer does not resolve that indirect jump. It must be accounted for explicitly before claiming a complete dispatcher contract.
- The Layer 1 callback at **2,430,888** has 71 reachable instruction rows and passes the conditional local code/literal gate. It selects an internal record with stride 376, accesses a cached object at +152, calls the common descriptor-prefix receiver at 2,386,970, writes a cache marker of 44 and calls the cursor-reset helper at 2,385,726. These are internal cache operations, not decoded Layer 1 map-field widths or semantics. The callback has no established serialized relationship-record read.

## Relevance to phase completion and next checkpoint

Phases 1 and 2 remain incomplete. Registry association provides a concrete way to seek the software routines that consume relationship and quantity fields, beyond correlation trials. No supported relationship applicability, ordering/multiplicity, controls, FE meaning or travel rule follows yet; there is no new Phase 1 quantity input.

The next bounded foundation checkpoint is to verify the selected non-POI dispatcher loop, lookup predicates, +16 callback operands and explicit return-code jump table. Then associate an actual consumer of cached vector/Layer 1 bytes before interpreting serialized fields. Stop a cache-only path when it supplies no field contract. Reassess Phase 1 if a new quantity input/aggregation relationship is found; retain all failed formula families and unscored reserves.

Production apps, the source ISO and the public unchanged-only writer were not changed. This review reran **36 existing quantity/geometry/path/applicability/repacker tests**, all passing. The 1,062-test suite count is recorded v127 evidence, not a full suite rerun for this planning review. No GUI, whole-disc semantic or hardware test was performed here.
