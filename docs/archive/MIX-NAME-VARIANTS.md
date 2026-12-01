# Complete MIX name variants and classification trials — v86–v88

Finalized research evidence, October 5, 2026. Current execution order is in [the plan](IMPLEMENTATION-PLAN.md#current-focus). These investigations extend [v82–v85](MIX-ENTITY-GENERATION.md); none completes a phase or permits member export.

## V86 — complete same-text input inventory

Select every ZE-NAMEN record whose raw text equals a matched v81 primary, without filtering by class, tag, B5, trailer, MIX flags or scalar. Raw and native normalized catalogs independently select **263 records across 56 tuple-member groups, 56 distinct fine members and 16 reused MIX rows**.

Fresh native and independent Python/raw source admissions verify the nine expected vendor MD5 payloads. Complete member hashes match the pinned catalogs. Selected record IDs, raw text, class, prefix length, word, stream/source offsets, compressed bytes, B5, optional u16 tag and optional trailer value/width/raw bytes agree. Reuse of the source cohorts is disclosed; these are complete selected variants, not untouched semantic validation.

The retained SAN MARCELLO PISTOIESE failure supplies a new input: IT3T record 4729 has class `0x040A` and trailer value 3, while primary record 4730 has class `0x0408` and no trailer. The other three referenced members have no same-text class-10 trailer record. This motivates separate per-member and sparse row-level trials; missing classifications are never substituted with zero.

Evidence: [v86 selection](../../work/mix-name-variants-selection-v86.json), [capture and inventory verifier](../../work/mix_name_variants_v86.py), [final ledger](../../work/mix-name-variants-v86-evidence.json). The finalized ledger has **4,101 bindings**.

## V87 — require a classification in every member

Declare three input scopes before evaluation:

1. Class low byte 10, any high byte.
2. Class low byte 10, same high byte as the primary.
3. Every trailer-bearing same-text record, regardless of class.

Each scope requires one distinct trailer value in every tuple member and then the same value across members. Learn an explicit categorical value-to-full-u8 MIX flag table from the eight discovery rows. Preserve absent/ambiguous inputs and conflicting outputs; unknown values refuse. No fitted arithmetic or mask rule is claimed.

**All three scopes fail all eight discovery inputs:** some members lack a classification. No complete map exists and no flag generation is admitted. Reserved predictions remain unscored. The independent verifier separately decodes raw trailer integers and reconstructs profiles/mappings/predictions from the pinned native/production/raw inventory.

Five tests cover absent versus zero, unknown inputs, conflicting outputs, class-high-byte filtering/ambiguity, width/schema checks and export refusal. The recorded full suite passed **851 tests**.

Evidence: [selection](../../work/mix-variant-flag-selection-v87.json), [model](../../work/mix_variant_flag_v87.py), [independent verifier](../../work/verify_mix_variant_flag_v87.py), [tests](../../work/test_mix_variant_flag_v87.py), [final ledger](../../work/mix-variant-flag-v87-evidence.json), **4,109 bindings**.

## V88 — allow sparse member classifications

Retain the same three scopes, but require one distinct classification across the union of all tuple-member variants. Individual members may lack contributors; all contributing record IDs and empty members remain in the report. Contributor location does not prove geographic ownership.

All three scopes produce the same conflicting discovery mapping:

| Trailer value | Observed full MIX flags |
|---|---|
| 3 | `0x7A`, `0xAA` |
| 5 | `0x1A`, `0x9A` |
| 6 | `0x1A`, `0x4A` |
| 7 | `0x1A` only in the selected discovery rows |

**Trailer classification alone is insufficient.** No complete discovery rule exists. Every prediction under a conflicting map refuses; reserved predictions remain unscored. Keep v85, v87 and v88 failed families unchanged. The independent implementation verifies sparse inputs, contributing records, mapping conflicts and predictions against pinned source metadata.

Five more tests cover sparse contributors, consistent duplicates/conflicts, absent versus zero, class filtering/unknown frozen-map values and continued export refusal. The recorded full suite passed **856 tests in 7.776 seconds**.

Evidence: [selection](../../work/mix-variant-union-selection-v88.json), [model](../../work/mix_variant_union_v88.py), [independent verifier](../../work/verify_mix_variant_union_v88.py), [tests](../../work/test_mix_variant_union_v88.py), [final ledger](../../work/mix-variant-union-v88-evidence.json), **4,117 bindings**.

## Completion and next decision

These trials finish the previously queued variant capture and reject two proposed input domains. Global eligibility, MIX flags/scalar/count meanings, FE execution, relationship applicability/order/multiplicity and supported travel semantics remain unresolved. Phase 1 forward quantities remain unresolved too. No app, production writer, source image or exported map changed.

Prepared v89 role/count Swift/Python files and binary have **no frozen selection, source score or finalized evidence**. They must not be counted as an established relationship or generator. The all-phase review now prioritizes the remaining [Phase 1 source-association evidence checkpoint](COORDINATE-CELL-LIMITS.md#exact-next-experiment) before another MIX trial. Its existing raw-node/header inventory is already complete; the remaining question concerns independently associated full neighboring paths or another input/aggregation level.

The planning recheck reran **36 focused existing contract tests**, which all passed. It checked the v86–v88-specific bound code/selections/output/log hashes; it did not rerun the 856-test suite, rescore source bodies, test app UIs or validate hardware. POIs and protected class-reserve bodies remain parked.

## Subsequent foundation checkpoint

[V90/v91](FI2G-FOUNDATION-CONTEXT.md) completes the full eight-path FI2G audit without a new quantity input. Phase 1 remains evidence-gated. [V92/v93](LOCAL-MODE-OCCUPANCY.md) then tests Phase 2 mode generation and excludes degree-only inputs; the live plan now selects complete mode-independent chain/context work. Earlier next-task text is historical.
