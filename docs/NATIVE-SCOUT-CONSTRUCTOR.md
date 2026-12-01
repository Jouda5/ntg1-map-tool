# Original scout constructor and registration — November 15, 2026

Complete original constructor 3704480 now generates nodes through allocation,
metadata, the [verified updater](NATIVE-SCOUT-NODE-UPDATER.md), sorted key-chain
registration and per-queue runtime category bookkeeping in both original
software builds. The checked profile uses a finite caller-owned pool and empty
frontiers. Active-frontier reclamation, age collection and whole-scout costs
remain open.

## Source-derived construction

Original allocator 3704336 consumes the signed free-count word and selected
free-list index, clears all 148 bytes with original memset, stores allocation
index +130, marks ownership and increments the allocation counter. Constructor
failure returns zero through its original epilogue before changing the export
or registering a node.

On success, the constructor computes original geometry and heading when the
public scalar is zero, then floors a still-zero scalar to one and sets the
original floor flag. A zero stored scalar on noncoincident points therefore
produces its actual geometry; it is not always replaced by one.

The constructor generates the first packed key, queue/owner bits, type bits,
caller index byte +18, count +17 and selected parent metadata. It passes its
private export's scalar and heading to complete updater 3698072. The updater's
entire 148-byte input is independently predicted and checked before that
original call, including transient inherited fields later overwritten by the
updater. Parent input supplies metadata; predecessor pointer +20 remains zero
at this stage. The constructor registers the result but does not enqueue it.

Original 3693432/3690176 inserts the node into the unsigned sorted key chain
selected by `packed_key & 0x7ff`. The independent model preserves duplicate
nodes, insertion locations, next pointers, both 12-byte cache entries, stale
cache fields and rotating lookup counter. Warm cache state comes from executing
the original lookup producer, not supplying a selected insertion pointer.
Original 3400672 increments the appropriate 16-bit runtime category counter.

## Declared controls and complete state

Each build passes 932 controls and 992 complete constructor calls. There are
980 successful allocations and 12 original null returns. The matrix covers all
26 fixture coarse roads, both endpoints and queues, seed/fresh modes, null and
authored parents, neutral/nonzero explicit configurations, allocator-slot
permutations, duplicate/colliding keys, previous generated parents and warm
lookup entries. Additional field probes exercise type-byte truncation, export
flags, zero stored quantities and counter wrapping. Tagged-entry probes change
the lookup's tag bits as an explicit input transition; they do not establish
the application's close-state producer. Zero keys remain excluded.

Both class-counter and hash-rotation wrap behavior pass. All 352 original warm
lookup calls and 516 original zero-quantity geometry calls per build pass.
Previous-parent controls carry model-generated node state into later calls;
native result bytes do not supply their predictions. Optional authored parent,
pool/free-list, registry/frontier initialization, configuration and anchor
storage remain explicit caller inputs.

Predictions cover every non-scratch pool, free-list, registry, cache, counter,
parent, export, configuration, anchor, ETA and section byte. Guards, exact
allocation/index stores, generated updater inputs and original return/callee
registers/SP/PR pass. Callee scratch is bounded below the caller frame but its
byte contents are not predicted. Native writes cannot escape the declared
owners. There are no allocator, geometry, arithmetic, lookup or result hooks.
All paired native memory, operands, branches, calls, registers, lookup and
loader records agree, apart from the top-level image ordinal. These are paired
authored controls, not vendor holdouts or application boot/device tests.

## Low-pool behavior and retained stop

The allocator calls original refill 3707368 when free count is at most nine.
Both builds execute 36 such calls and 72 original empty-frontier queries.
The checked cases include counts 0, 1, 5, 9 and 10, transitions into the low-pool
path and exhaustion after an earlier successful allocation. Existing small
free lists remain usable; no available index yields the original null return.
Queue switching/restoration, query markers/counters, unchanged empty frontier
storage and preserved existing registry state are independently predicted.

The allocation counter starts at seven and collection threshold at 1,000.
This deliberately describes the young, empty-frontier profile; active-frontier
reclamation and age collection are not exercised or promoted as complete.

V1 passed 872 controls before the first low-pool control stopped at original
configuration accessor 3411532, outside the admitted executable scope. Its
delegate 3410234 reads an owner object's word +4. V2 admits both actual helpers
and supplies the explicit caller-owned eight-byte configuration object and
runtime owner pointer with enum word zero. Neither helper nor its return value
is replaced. All 932 controls and model predictions stay unchanged. The initial
scope stop, its full partial execution and extension declaration remain saved.
Settings/owner construction remains a caller boundary.

## Original source and remaining implementation

Source audits check 2,066 instruction locations, 184 relative branches, 169
literals and 1,546,057 immutable ROM operand reads per build using 504 retained
REA captures, including three new focused captures. The audit binds computed
target sets to actual source-table reads in 276 per-operation edge bindings,
including the two low-pool query dispatch tables. Actual mutable data-cell
overlays are explicit; original code and immutable coefficient/direction tables
remain unchanged.

Next generate the candidate scalar/heading packet and short-transfer fields,
original predecessor/cost propagation in 3705912, separate node +60/+64 terms,
priority/frontier insertion and outer acceptance. These must compose into an
independently predicted complete scout before fresh competing-path, weight,
relocation, direction, turn and unreachable controls or shortcut repair.
Observed 12021/866, contracted-primary loss and frozen 819/853 remain unresolved.
Mixed-area routing, cost-preserving hierarchy, required entities/addresses,
integrated images, both viewers and licensed provider conversion remain
mandatory. No phase exit or full-goal completion is claimed.

Evidence includes the [declaration](../outputs/native-scout-constructor-2026-11-15/native-declaration-v2.json),
[independent verification](../outputs/native-scout-constructor-2026-11-15/native-verification-0-v2.json),
[source audit](../outputs/native-scout-constructor-2026-11-15/native-source-audit-0-v1.json),
[paired verification](../outputs/native-scout-constructor-2026-11-15/paired-verification-v1.json)
and the additive [manifest](../outputs/native-scout-constructor-2026-11-15/manifest.json).
