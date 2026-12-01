# Original configured travel filters — November 2, 2026

Original initialization, configuration, all nine predicates and nonempty
collection evaluation now execute in the bounded SH harness. **All 1,010
declared cases pass on both original firmware images (2,020 runs)** against
an independent complete-state model. This closes the unmapped-predicate boundary
of the earlier direct collection investigation. Composition with the selected
road consumer and upstream configuration/map-field provenance remain open.

The [static origin study](REA-TRAVEL-FILTER-ORIGIN.md) supplies entry points and
virtual tables. The [declaration](../../outputs/rea-travel-filter-runtime-2026-11-02/declaration.json),
exact cases and source hashes were saved before execution. Both firmware images
are reused evidence; these are synthetic controls, not new geographic holdouts.
No member, image, production map writer or viewer was changed.

## Executed contract

Original **3410748** constructs nine predicate objects, publishes the collection
pointer, then calls **3408196** with the supplied settings. Original constructors,
shared base constructor 3412516, virtual label methods and predicate methods all
execute unchanged. The two service hooks only record registration (646640) and
diagnostic (1999844) calls and return zero. Neither service's broader lifecycle
behavior is established. External weight pairs are explicitly supplied synthetic
u32 values; they are not recovered vendor defaults.

The settings contract is now checked byte-for-byte, including active descriptor
order, callback addresses, supplied weight pairs, counts and mode:

| Order | Literal label | Settings byte offset | Selected modes |
|---:|---|---:|---|
| 0 | `m` | 7 | 1, 2, 3 |
| 1 | `f` | 8 | 1, 2, 3 |
| 2 | `ct` | 11 | 1, 2, 3 |
| 3 | `tu` | 10 | 1, 2, 3 |
| 4 | `to` | 9 | 1, 2, 3 |
| 5 | `sc` | 12 | 1, 2, 3 |
| 6 | `up` | 13 | 1, 2, 3 |
| 7 | `bc` | 14 | 1, 2, 3 |
| 8 | `td` | 15 | Included with descriptor mode 1 unless byte is 5 |

For the first eight slots, tested settings 0, 4, 5 and 255 omit the slot.
Collection +4 becomes 1 when one of those eight has mode 1, otherwise 2 when
one has mode 2, otherwise 0. The final `td` slot does not influence that summary.
Configuration sets collection kind +0 to zero. It resets count and accumulated
hit flags, and overwrites active descriptors. Repeated initialization skips
constructors and preserves inactive descriptor storage beyond the new count;
the full retained bytes match the independent model. No general boot execution
or arbitrary runtime reconfiguration sequence is claimed.

## Predicate and collection behavior

The [static predicate table](REA-TRAVEL-FILTER-ORIGIN.md#concrete-predicates)
matches direct execution. Every selected and nonselected bit position is tested
for the simple bit predicates. `bc` compares bytes including signed-boundary
values. `sc` consumes the low two bits of target +26:

- 0 returns false and 1 returns true.
- 2 matches current +54 against 1 for zero direction, against 0 otherwise.
- 3 matches current +54 against 0 for zero direction, against 1 otherwise.

Direction uses the low signed 16 bits; tests include 0, 1, -1 and 65536.
`td` writes byte 1 to global `0x0c646810` only when target +20 bit 28 is set.
Its neighboring bytes and the false-path sentinel remain intact. Labels remain
literal abbreviations; their expanded real-world meanings are not asserted.

Original **3410274** evaluates every active predicate through its actual virtual
table. It clears the two u32 accumulators (+268 and +272). Kind 2 returns zero
without dispatch, preserving the output-mask sentinel and prior hit flags.
For other tested kinds (0 and 1):

- The output mask contains this evaluation's hits. Collection +276 ORs them into
  its prior mask; the input mask remains unchanged.
- The first accumulator adds each hit's first supplied weight, wrapping at 32 bits.
- Mode 1 adds the second weight whenever the input/current hit state differs.
  A newly true mode-1 predicate marks rejection.
- Modes 2/3 add the second weight for newly true hits with zero direction, or
  newly false hits with nonzero direction.
- Return is 1 for a marked rejection only when collection kind is 0. Kind 1
  still evaluates and records state but returns zero.

This describes predicate collection behavior. A result is not, by itself,
proof that a particular road traversal is legally permitted or forbidden.

## Validation and retained evidence

The matrix contains **72 initialization cases, 320 direct-predicate cases and
618 collection cases**. It covers cold/repeated setup, each declared settings
value, mixed modes, direction and incoming-hit transitions, all tested kinds,
multi-filter ordering, prior masks, accumulator wrap and side effects.

Each run checks preserved arguments and external weight bytes, callee-saved
registers/stack, complete 352-byte object/collection storage with guards, the
80-byte global publication/initialization region, result and mask bytes,
registration/constructor counts, returned label pointers and original dispatch.
Both images' complete recorded results agree. The independent model imports no
CPU or disassembler module. All 12 retained-report corruption/baseline checks
pass, including modified outputs, accumulators, guards, virtual dispatch and
constructor/global state.

The instruction audit covers **1,386 executed locations, 294 branches and 146
literal ranges**. It matches original bytes, branch/literal addresses and
paired images against retained REA records. The extra base-constructor record
is `ev_41f35d46d22fd6aedf382d1db25c55b4c4753b4f18cf8841142152fcca7e13e2`;
the audit lists all reused Evidence IDs. It does not independently reimplement
every instruction's semantics or remove the declared service boundaries.

Files: [execution/model verification](../../outputs/rea-travel-filter-runtime-2026-11-02/v1/verification.json),
[instruction audit](../../outputs/rea-travel-filter-runtime-2026-11-02/instruction-audit.json),
[report controls](../../outputs/rea-travel-filter-runtime-2026-11-02/report-controls.log).

## Remaining dependency

Next compose the initialized nonempty collection with the original selected
relationship path, preserving its materialized current/target fields and masks.
Use declared source-field controls and independently compare full caller state;
Monaco/Vatican remain reused corroboration. Then trace origins of settings and
external weights, and assign map fields from independent evidence before claiming
travel generation. The direct predicate test objects are not emitted graph data.
Quantity generation, hierarchy, remaining name/address semantics, general writer
mutations and provider conversion still require their original phase exits.
