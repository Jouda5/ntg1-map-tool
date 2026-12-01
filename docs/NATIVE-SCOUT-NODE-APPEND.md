# Original full node append and admission-source findings

Finished November 17, 2026, after starting November 16. Original
3684420..3684758 now composes key replacement/append, metadata stores and copy,
the complete node updater, own-cost accumulation, limit marking and the
optional extra adjustment in both firmware builds. Generated state carries
between calls; no observed before-cost or selected result supplies predictions.
This continues the [fresh-candidate commit](NATIVE-SCOUT-CANDIDATE-COMMIT.md).

## Full append caller

Each build passes 592 controls / 1,116 original caller fragments, plus two
original ETA loads. There are 312 authored physical-walk histories, 112 key
history/rank/metadata probes and 168 signed threshold/extra-cost probes.
The original code performs 972 key pushes and 144 replacements, reaches eight
stored keys, takes 24 limit-marker stores and applies 112 extra adjustments.
Sixty-four calls have distinct stored-source and working public views.

Every owned non-scratch node/pool, registry, cache, counters, queue,
configuration, anchor, ETA, source section, candidate and caller-frame byte
matches independent predictions. Exact caller stores, copy/updater arguments,
signed halfword heading, original stack arguments, return boundaries and
updater callee ABI pass. Passive observations at updater entry/return check
the complete intermediate node before and after it. All recorded reads/writes
replay to the final mapped memory. Callee scratch is bounded and replayed,
but not independently byte-predicted.

The key decision is generated from the signed-halfword rank, target key,
caller hint and previous match. A nonzero previous match together with a new
match replaces the last key; otherwise the source increments the byte count
and pushes the target key. The valid caller domain here is count 1–7 and the
result can be 8. The eight words occupy node +96 through +124, before heading
+128. The earlier count 1–3 matrix was a bounded experiment, not a capacity
proof. The caller writes its new match word at SP+7348.

Before the updater, the caller sets node +84 bit 30 from candidate +8 bit 0,
copies candidate halfword +142 to node +144, replaces +84 bits 27–28 from
candidate +132 low two bits and copies four bytes from candidate +128 to
node +92 through original 651408/665124. The actual 3698072 call then consumes
candidate scalar +0, signed heading +4 and the public key pointer at +64,
with stack arguments seed zero / append one.

After that updater returns, the caller adds candidate +36 and +20 to node +40
and candidate +40 and +24 to node +56, with 32-bit wrapping. It preserves
initial node +44 and incoming/accumulated +60/+64/+68/+72, alongside the
node's original identity and priority +36. These distinctions matter for
later meeting costs; the words are not interchangeable path sums.

If node +84 bit 30 is set and the signed updated +56 exceeds 9,999,999, the
source sets bit 29. It does not clear an existing marker on the other paths.
This test occurs before the optional extra: nonzero candidate halfword +140
sets node +80 bit 7 and adds the configured extra word to +56. The controls
distinguish below/equal/above the threshold, signed extremes, wrapping and
crossing the threshold only after the extra.

All 698 zero-public-scalar calls preserve the complete candidate public export;
the caller's scalar-one/last-heading arguments remain distinct from that
unnormalized view. This agrees with the earlier construction-versus-append
contract and does not settle the retained 295/300 path-level interpretation.

The graph requests, already materialized source/working/target views, initial
generated node/registry/empty queues, private cache/epoch and metadata are
declared caller inputs. Neutral geometry bases use generated current flags
and level; nonneutral bases 13/3 remain supplied. Stored key history supplies
the source view, while current cursor/endpoint supply the working view.
Key and threshold probes are machine states, not admitted map edits. The
body tests do not establish that the surrounding admission screen selects
these inputs; unused candidate/frame admission fields remain outside this
contract. The fragment stops before 3684758 continuation, not at an outer
function return. Queue scheduling and complete scout costs remain unfinished.

## Separate static findings: admission and meeting costs

The checkpoint retains three new source studies and their unvalidated models.
They are static provenance, not additional native matrices.

The [append-gate study](../outputs/native-scout-append-gates-2026-11-16/findings-v1.md)
checks 613 paired locations / 79 branches / 108 literals. Single-candidate
append needs index, type, frame/global and key-count predicates, then deeper
meeting/existing-record checks. Raw key count zero passes the machine screen
but remains outside the valid key-array domain; counts 8–255 fail. A special
transfer can take priority over that count check. Rollback can copy a prior
152-byte slot, decrement the count and reset the current pointer. The pure
early-screen model predicts no deeper helper return.

The [registry-gate source](../outputs/native-scout-existing-candidate-gates-2026-11-16/source-audit-static-v2.json)
checks 519 paired locations. Helpers 3781600/3781812 inspect separate kind-2/
kind-3 registry records; the former can allocate a partially initialized
44-byte record. Its return one can accompany an empty-pool output pointer
zero. Traversal and carry behavior can update several records and is not
a simple minimum-cost lookup. The source-derived model is saved; original
native validation and integration remain pending.

The [meeting study](../outputs/native-scout-meeting-cost-2026-11-16/source-audit-static-v1.json)
checks 614 paired locations. Original 3675254 forms its local row cost from
adjusted transfer + current node +40 + opposite node +44 + level penalties,
then adds both nodes' +60/+64 for the total. It reads opposite +44 rather
than the append-accumulated +40. It retains the current key count and forces
the opposite count to one when canonicalizing the two queue sides.
The caller can subtract candidate +28 and conditionally add +32 when the
opposite node's +132 is zero, before adding candidate +36/+20.

The meeting recorder also marks ancestors, updates counters/table/best score,
and can rebuild queues or compact a full table. Its bit-mask initializer
clears one byte; three caller-owned padding bytes are copied into each
20-byte row. The [normal-space draft model](../outputs/native-scout-meeting-cost-2026-11-16/normal-model-status-v1.json)
retains the source-derived sum, row effects, level penalties and signed best
comparison. It is not native-validated. Queue rebuilding and full-table
compaction are explicit open branches. Full totals 12021/866 remain
unpredicted; this is a concrete missing producer/consumer connection, not
a fitted surcharge or a reason to reopen stopped offline-quantity fits.

## Evidence and next work

The append audit covers 830 paired locations, all executed, with 61 relative
branches and 75 literals across 514 retained REA captures. One new focused
capture fills 18 instructions and 12 literal bytes, Evidence
`ev_72d4d460c6603d3e9e9b8afebc065d000343d007fec9f291540f05e1e5ff2b0d`.
Each build has 838,904 verified immutable ROM reads: 771,034 instruction
fetches and 67,870 operands. The audit separately checks/excludes 698 mutable
runtime-overlay reads. Complete paired memory, access, register, branch,
call and passive intermediate records agree; only image ordinals and
explicit record paths are normalized. These are authored controls, not
vendor holdouts. No result or service hooks are used.

See the [declaration](../outputs/native-scout-node-append-2026-11-16/native-declaration-v1.json),
[independent verification](../outputs/native-scout-node-append-2026-11-16/native-verification-0-v1.json),
[paired comparison](../outputs/native-scout-node-append-2026-11-16/paired-verification-v1.json)
and [manifest](../outputs/native-scout-node-append-2026-11-16/manifest.json).
The parent has 37,563 bindings and SHA-256
`5db3efa447da3fa97b25fc1b1edee563de8be34791f7184a44cca02134bcde2e`.
Original ISO verification is inherited; no original ISO was reopened.

Next validate the early screen, mixed registry gates and meeting recorder
prospectively through original code, then compose their generated inputs
with append/fresh commits and the actual source-view/publisher/scheduler
paths. Predict the full scout before fresh route tests or shortcut repair.
All Phase 1–6 exits, hierarchy, entities/addresses, integrated images, both
viewers and the licensed provider conversion remain mandatory. The full
implementation goal remains active.
