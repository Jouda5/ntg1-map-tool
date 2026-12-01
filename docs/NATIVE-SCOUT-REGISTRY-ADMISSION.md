# Original cost comparison and mixed-registry gates

November 17, 2026. Original comparator 3696080 and complete kind-2/kind-3 gates
3781600/3781812 now have prospective native evidence on both firmware builds.
The gates execute their original lookup, allocation, registration and cache
bodies without helper-result hooks. Their actual outer-caller composition and
existing-node update 3705176 remain unfinished.

## Complete original execution

Each build passes 655 controls / 2,115 original calls: 135 comparisons, 940
kind-2 gates and 1,040 kind-3 gates. All return normally with predicted results
and preserved callee registers, SP and PR. Full owned non-scratch state/guards,
all 8,146 ordered nonstack writes, 19,426 nested calls, allocator entry arguments,
five stack words and SP, and complete source-memory replay pass. Initial caller
stack words and actual state carry between calls without host changes.

The gates perform 266 nonempty allocations, 214 return-one/output-null cases
and 574 existing cost updates. Both complete native record sets and every
proof/source field agree after only top-level image ordinal and explicit
per-build record-path normalization. No native failure or rerun occurred.

The first 605 controls / 2,015 calls per build already passed V1. Review found
that kind-3 identity mismatch needed an independent discriminator. V2 preserves
every original specification, initial memory and record and adds 50 isolated
identity/filter/signed-threshold controls: only 100 missing calls execute per
build. Checking the retained calls is corroboration, not new execution or vendor
holdout evidence. No forward rule changed.

Source audits verify all 520 executed locations against 522 retained REA
captures. Two new source captures retain 16 instructions and 12 literal bytes;
some of those instructions belong to the unexecuted update lead. The larger
640-location source reservation is not claimed as entirely executed. Each build
has 1,649,460 checked immutable ROM reads: 1,571,807 instruction fetches and
77,653 operands. The 576 mutable overlay reads are accounted for separately.

## Established helper behavior

Comparator 3696080 returns one exactly when
`s32(u32(existing64 + existing60)) > s32(u32(current40 + current64 + current60 + transfer))`.
Equality returns zero. Its caller supplies transfer=candidate20+candidate36.
Existing own40 and initial44 are absent. Independent arithmetic and exact five
operand reads pass across signed/wrap boundaries and five equality cases. The
leaf writes no memory or stack. Its return is not assigned a universal
accept/reject meaning outside the actual caller branch.

Kind-2 gate 3781600 matches registered kind/side, stored key +20, signed-16
selector or -1 wildcard, and optional nonzero byte +41. When signed input cost
is at least the first qualifying old +24 cost, it calls the original allocator
with that old cost and the declared new deltas/metadata, writes the allocator
result to the output pointer and returns one. If the free pool is empty, it
still returns one and explicitly writes zero to that pointer. Return one is
therefore not a nonnull-allocation guarantee.

When input cost is smaller, the gate updates +24. A nonzero carried cost is
then copied to later qualifying records. A zero carried cost instead rechecks
each later old cost and can allocate after earlier updates. The controls retain
these partial mutations, zero/negative carry, repeated calls, cache invalidation,
counter wrap, dirty allocated-slot bytes and finite free-list effects. Output
memory is unchanged when the gate returns zero.

Kind-3 gate 3781812 matches stored identity +16, unsigned byte +20 against the
full 32-bit selector, optional nonzero byte +22 and signed input cost at least
stored +12. It has no -1 wildcard. Isolated controls vary identity while all
other conditions qualify, cross signed thresholds and independently test the
mode byte. Side-byte normalization, selector truncation differences, byte
128/255, mixed kinds, warm/cold chains and missing keys are covered by the
combined authored controls.

## Scope and next work

These are arithmetic and owned-registry machine probes, not compiler-generated
legal-road graphs or complete candidate admission. Nonzero keys, acyclic bounded
chains, consistent cache links, valid nonnegative free-list slots and disjoint
objects are explicit preconditions. Normal sides 0/1 and raw byte probes are
distinguished; raw fields do not admit map edits. Callee scratch is bounded to
256 bytes below SP and replayed, not independently byte-predicted. Long-chain
diagnostic bodies and invalid ownership/free-list states are not executed.

Continue from the [candidate-to-meeting checkpoint](NATIVE-SCOUT-CANDIDATE-MEETING.md)
into actual same-side lookup, comparator/predecessor branches, 3705176 updates,
descendant propagation, these gates and actual append/fresh choices. The separate
next update source study now covers the reparent/descendant/metadata functions
and identifies a conditional node +88 writer. It is static evidence only;
required transitive callees and ownership still need models and native checks.
Reuse fresh +88 zero under its already-validated constructor/link/append profile;
do not infer a universal no-writer rule for existing nodes.

Use the V2 controls, runner, verifier and audit with freezer V3. Before creating
any manifest, V3 corrected the unused V2 freezer's selection of the earlier V1
proof/source metadata and includes all declared input bindings. Both unused
freezer sources and the explicit reservation are retained. No native record,
control, cost model or semantic rule changed in this metadata correction.

Full 12021/866, frozen 819/853 and complete-context 295/300 interpretation remain
unresolved. Required compiler/admission/frame inputs, actual source/publisher
production, current publication, scheduling and reclamation remain open. Every
Phase 1–6 exit, licensed provider conversion and independently checked derived
image in both viewers remain mandatory. Keep all 1,059 stopped runtime-sum
failures closed absent concrete producer/serializer/compiler-input evidence;
this comparison and gate work does not reopen them. POIs and hardware acceptance
remain deferred.

Evidence: `outputs/native-scout-existing-admission-2026-11-17/` contains V1/V2
declarations, all original and supplemental native/proof/source records,
`admission-manifest-v2.json` and its verification. All earlier frozen sources,
outputs and original images remain unchanged.
