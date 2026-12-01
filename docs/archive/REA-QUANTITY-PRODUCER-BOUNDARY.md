# Runtime route accumulation and the stored-quantity boundary

October 21, 2026. The complete caller at decoded-file offset **2,226,750** writes a runtime route entry and updates its runtime summary through the actual initializer and merge. It supplies no stored-map quantity serializer. The [128-case audit](../../outputs/rea-quantity-producer-boundary-2026-10-21/report.json) passes **256 original entry executions / 116,224 instructions** across both original images, with all **488 executed instruction offsets** covered by byte-checked REA captures. Phase 1 forward generation remains unresolved.

This implements the bounded producer question in [batch B](REA-RESEARCH-PLAN.md#next-execution-batches). It reuses the established [summary and turn arithmetic](REA-TURN-COST-CONSUMER.md), while executing the additional original caller without success-path hooks. No map, ISO, protected reserve or POI source was opened. This is a discovery contract, not unseen-map prediction.

## Complete operation

R4 points to a wrapper whose first word selects the initialized route object. R5 supplies a packed entry word; R6 supplies a 64-byte runtime quantity object. These objects, the current route and its entry-array allocation are explicit caller inputs. The operation does not derive a graph path, select permissions or load the quantity object from serialized vectors.

| Route-relative field | Actual use |
|---|---|
| +16…+59 | Existing 44-byte summary |
| +34 | Signed16 entry count; also summary counter +18 |
| +60 | Signed32 capacity compared with that count |
| +64 | Pointer to the u32 entry array |

On the admitted nonnegative count/capacity domain, the original routine writes R5 to `entries[count]`, initializes a temporary summary from R6 at original entry **2,228,144**, and merges it into route+16 with append flag zero at **2,228,624**. It returns zero and restores saved registers, PR and stack.

The count increment is an important alias: initializer counter+18 is one, and merging adds it to the existing counter. Because this counter is route+34, the merge increments the route entry count. There is no separate increment instruction in the outer caller. Repeated original calls select successive slots through this actual update. The initial declaration's unchanged-count hypothesis was rejected while composing the known callee, before matrix scoring; the [corrected declaration](../../outputs/rea-quantity-producer-boundary-2026-10-21/execution-declaration-v2.json) retains that history and freezes the implementation. Its explanatory note calls the matrix “256-case”; the actual declared Cartesian product is **128 cases / 256 paired-image entries**.

Every successful store is checked against the runtime stack, selected entry slot and complete summary model. Complete before/after arrays additionally verify unchanged neighboring entries, capacity, pointers, input quantity object and ETA data. Scalar/primary/turn accumulation, category selection and wrapping use the earlier independently expressed arithmetic model. Changing the packed entry's low selector bit changes the recorded word without changing a separately supplied identical quantity object's summary.

These writes retain expanded u32/u16 runtime summary fields. They do not write vector payloads, local summary words, a base-four exponent or any section/container framing. This identifies the missing connection precisely for this caller: **runtime route summary → compiler-selected stored local/coarse quantities** is still unestablished. It is not a whole-program proof that no compiler or serializer exists elsewhere.

## Validation and stopping decision

The [six focused controls](../../outputs/rea-quantity-producer-boundary-2026-10-21/controls-initial.log) pass in both images: the count alias and unchanged neighboring slots; four repeated calls using the actual increment; capacity diagnostics before output mutation; refusal of an unmapped array; separate scalar/entry-selector inputs; and detection of a deliberately changed append-to-prepend instruction. The diagnostic routine itself is outside the admitted execution ranges and refuses; it is not replaced with a fabricated successful return.

The audit also retains every aligned raw BSR, absolute literal and PC-relative load candidate for the established initializer, merge, primary and turn entries. Matching bytes are candidate references until their code/literal context is verified. The complete additional caller is established by local control flow, original execution and byte evidence; the remaining inventory is not claimed as whole-program call coverage.

Stop this caller branch at the demonstrated runtime-only boundary. Continue quantity-generation work only from a concrete stored-word producer/serializer association or a new independent compiler input. The [1,059 broader path failures](REA-PATH-QUANTITY-VALIDATION.md) remain retained, and rounding/precision/heading fitting stays stopped. No physical-unit, legal-travel, writer-admission, phase-exit or device-acceptance claim follows.

```sh
PYTHONPATH=work python3 -m unittest work/rea_quantity_route_accumulation_tests.py -v
PYTHONPATH=work python3 work/rea_quantity_route_accumulation.py NEW_REPORT.json
```

Use a new output path; preserve the original and corrected declarations, captures and completed reports.
