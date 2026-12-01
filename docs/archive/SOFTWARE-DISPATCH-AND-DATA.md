# Software dispatcher and cached-data clients — v134–v140

October 6, 2026. This continues [the section registry/callback study](SOFTWARE-SECTION-CALLBACKS.md). The dispatcher now has two actual entry-call associations, independently checked lookup/mask predicates and a complete **conditional** local branch/literal account. A selected Layer 1 cache getter has actual callers, including a client that invokes the verified big-endian reader on its returned pointer +24. These are software-source contracts, not relationship generation or validated travel semantics.

## V134: callback operands and explicit return-code branches

The [frozen selection](../../work/software-section-dispatch-selection-v134.json), [producer/tests](../../work/software_section_dispatch_v134.py), [report](../../outputs/software-section-dispatch-v134/report.json) and [ledger](../../work/software-section-dispatch-v134-evidence.json) retain both larger software variants and the earlier failed captures. The complete recorded suite passes **1,068 tests** at this checkpoint.

At **2,434,214**, the source calls the word at registry R8 +16. Independent symbolic/raw operand checks agree:

| Operand | Source expression at this call |
|---|---|
| Target | `memory32(incoming R8, +16)` |
| R4 | Incoming R11 |
| R5 | Incoming R10 |
| R6 | Incoming R15; copied in the call delay slot |

Source copies the callback result into R2, rejects unsigned values above three, then uses four inline signed byte offsets with `BRAF`. The complete table is **`44 2A 42 06`** at 2,434,236. The explicit table checker independently verifies all four cases and the NOP delay slot; the older static tracer does not silently supply these edges.

| Unsigned callback result | Destination |
|---:|---:|
| 0 | 2,434,302 |
| 1 | 2,434,276 |
| 2 | 2,434,300 |
| 3 | 2,434,240 |
| 4 through `FFFFFFFF` | 2,434,302 through the guard branch |

`BRAF` adds its register displacement to the instruction PC plus four and executes its delay slot. This interpretation follows the [Renesas SH-4A software manual, §10.1.8](https://www.renesas.com/en/document/mas/sh-4a-software-manual); it does not prove a precise CPU model or initial runtime mapping. Tests cover negative byte offsets, both PC alignments, malformed guards/slots, incomplete tables, odd/outside targets and independent-result tampering.

These are destination labels, not assigned error/status meanings. Subsequent source can keep searching, clear the registry pointer, notify through another pointer or invoke fallback code depending on the result. Those callees remain conditional.

## V135: name lookup and a source-proved skip mask

[Selection](../../work/software-dispatch-lookup-selection-v135.json), [producer/tests](../../work/software_dispatch_lookup_v135.py), [report](../../outputs/software-dispatch-lookup-v135/report.json), [ledger](../../work/software-dispatch-lookup-v135-evidence.json). **1,074 tests** pass in the last complete recorded suite.

The lookup at **2,434,308** compares the current section pointer in R12 against the registry name in R8, passing **16** to the already associated comparison helper at 652,412. A nonzero comparison result advances the registry pointer by **24**. The loaded registry end coordinate is **2,433,676**; no intervening rows were enumerated.

On a name match, source loads the record's auxiliary word from +20. Two branches establish:

```text
invoke matched callback: (auxiliary_word & caller_R14) == 0
use fallback path:       (auxiliary_word & caller_R14) != 0
```

The first delayed branch tests whether the auxiliary word is zero before its delay-slot `TST` updates the condition flag. The second branch uses that updated flag. The two conditions reduce to the predicate above for all unsigned words; 164 discriminating cases cover zero, all bits, each independent bit and disjoint masks. The exact instruction/branch/literal operands have a separate raw reconstruction.

This establishes a **skip-mask role in the dispatcher**, without assigning individual bits to map-feature meanings, legal permissions or serialized graph controls. Name comparison and callback returns remain conditional on the previously scoped helper contracts.

## V136/v137: actual entry calls and request provenance

[V136 selection](../../work/software-dispatch-entry-selection-v136.json), [report](../../outputs/software-dispatch-entry-v136/report.json), [ledger](../../work/software-dispatch-entry-v136-evidence.json) reuse the unchanged complete reverse-entry scanner. Exactly two aligned entry-pointer words are found, with PC-relative uses at 2,155,272 and 2,434,650, and no direct BSR candidates.

[V137 selection](../../work/software-dispatch-scope-selection-v137.json), [producer/tests](../../work/software_dispatch_scope_v137.py), [report](../../outputs/software-dispatch-scope-v137/report.json), [ledger](../../work/software-dispatch-scope-v137-evidence.json) check the actual calls at **2,155,276** and **2,434,656** to entry **2,434,016**. Their delay slots supply R6 = 1 and R6 = 0 respectively. At the second call, R4 is the current stack pointer and R5 comes from R9. At the first, R4/R5 remain its incoming values.

The source prolog and nonnull branches associate:

| Dispatcher value | Source expression |
|---|---|
| Request pointer, preserved in R11 | Incoming R4 |
| Descriptor pointer, preserved in R10 | Incoming R5 |
| Flag in R13 | Signed low byte of incoming R6 |
| Skip mask in R14 | 32-bit internal request word at incoming R4 +12 |
| Current data pointer | Internal descriptor word at incoming R5 +4 |
| Remaining extent | Internal descriptor word at incoming R5 +8 |

The descriptor/request offsets are internal structures, not map-header field addresses. A nonzero R13 participates in early return paths; complete flag/API meanings remain unassigned.

All **205 reachable instruction rows** in each larger variant pass the conditional local branch/literal gate. The explicit four status edges connect the formerly unresolved `BRAF`; no unknown instructions, invalid delay slots, missing literal ranges, outside branches, code/data overlaps or other unresolved register jumps remain in this scope. Callee continuation edges are conditional. This is not complete PR/stack, callback execution, termination, memory-safety or runtime return proof. Six new regressions and **18 targeted tests** verify the new account; no complete suite was rerun at v137.

## V138/v139: reach the Layer 1 data-pointer getter

[V138 selection](../../work/software-cache-references-selection-v138.json), [producer](../../work/software_cache_references_v138.py), [report](../../outputs/software-cache-references-v138/report.json), [ledger](../../work/software-cache-references-v138-evidence.json) inventory the exact shared pointer word **205,887,180** used by the Layer 1 callback. Both variants have **73 aligned words / 108 PC-relative source uses**, with complete independent enumeration. The pointed-to memory is not read. Neighboring collection fields and unrelated routines remain untyped; this inventory is not a new queue for them.

The selected getter begins at **2,394,272**. Its source uses the same collection pointer and 376-byte stride as the Layer 1 callback, checks an internal word at +180, and returns the 32-bit value at element +152 in the RTS delay slot. Failure paths return zero. The +180 word is the cached object's +28 word used by the callback; it is not assigned a serialized map-field meaning.

[V139 selection](../../work/software-cache-getter-selection-v139.json), [producer](../../work/software_cache_getter_v139.py), [report](../../outputs/software-cache-getter-v139/report.json), [ledger](../../work/software-cache-getter-v139-evidence.json) validate all **31 reachable instruction rows** and the complete literal pool. Reverse entry references find two exact pointer words at 2,133,040 and 2,190,056, used at 2,132,938 and 2,189,928. No direct BSR candidate appears.

## V140: actual getter clients read beyond cache bookkeeping

[Selection](../../work/software-layer-data-selection-v140.json), [producer/tests](../../work/software_layer_data_v140.py), [report](../../outputs/software-layer-data-v140/report.json), [ledger](../../work/software-layer-data-v140-evidence.json). All **4,557 final/inherited bindings** verify. Four new regressions and **22 targeted tests** pass; the last complete recorded suite remains **1,074 at v135**.

Two actual calls invoke the getter:

- **2,132,942:** R4/R5 are signed 16-bit internal values read through the current stack pointer/R8, including the R4 read in the delay slot.
- **2,189,932:** R4/R5 come from incoming R10/R12 in the bounded call window.

The first client stores the getter result in R9 and checks it for zero. At **2,132,958**, it invokes the previously verified big-endian reader at **2,394,862**, with R4 = R9 +24 supplied by the delay-slot addition. This is an explicit returned-buffer data read, beyond generic cache bookkeeping.

Further captured source reads buffer +28, +36, +40 and +44. It adds returned values from +28/+40 to the buffer pointer before saving them to an output structure. Several output stores execute in reader-call delay slots and therefore save the preceding call's result. Those later reads are captured, not yet independently admitted as a complete client contract.

The existing [native reference parser](../../explorer/Sources/References.swift) uses corresponding framed offsets for index count/index offset/command count/stream offset/stream size. This is a concrete comparison lead, not proof that the getter returns the framed section origin or that all client/command semantics agree. No new source-map bodies or semantic reserves were opened to score that association.

## Foundation relevance and next work

Phases 1/2 remain incomplete. These results close the dispatcher checkpoint and reach an actual data reader, while relationship applicability, ordering/multiplicity, short/wide controls, FE meanings, legal travel and new-graph generation remain open. No new quantity generator or Phase 1 reopening input follows. Layer 1 header storage alone would also not complete Phase 3 road hierarchy generation.

For Phase 2, follow the corresponding **vector-data** getter rather than extending Layer 1 header reconstruction alone. The already exposed v138 source at **2,394,104** returns collection element +88 after checking marker **35** and an internal word. The source-associated vector request uses the same +88 object and marker 35 in v127. Next verify that getter's bounded entry/literal account and actual external caller, then inspect the caller's vector/payload byte reads. An admitted field consumer, not another cache-only callee, is required before reopening local relationship-generation formulas.

Keep the Layer 1 section-origin/header association as a secondary path/aggregation lead. Production readers, apps, the public unchanged-only writer and source ISO are unchanged. No GUI, whole-disc semantic or hardware test was run in this continuation. POIs and protected map/reserve bodies remain outside the research scope.
