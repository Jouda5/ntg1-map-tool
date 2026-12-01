# Candidate scalar, heading and original append handoff — November 15, 2026

Candidate scalar/heading production now composes with original public-view
materialization and the actual append callsite in both original software
builds. All 768 controls pass per build. Independently generated arguments
also match all 35 updater calls in each retained complete scout. This closes
these input producers, not complete candidate eligibility, short transfers,
scout scheduling, route costs or the provider/image implementation goal.

## Source-derived argument production

At original 3681084, the caller reads the selected 56-byte neighborhood row's
scalar at +44 and heading at +52. It sign-extends the heading into a 32-bit
caller-frame word at SP+7244. When the scalar is zero, original 3681104 changes
the caller scalar register to one, takes the heading from current node +128
and sets the original floor marker. Otherwise it preserves the nonzero scalar,
row heading and prior floor marker.

Original 3682080 publishes that scalar to candidate +0. Original 3682900 reads
the low halfword at SP+7246 and publishes the heading to candidate +4. Signed
heading extension therefore affects the full frame/call register while the
stored heading remains the original 16-bit value.

Complete original 2378160 builds the 68-byte public view. For a nonnegative
neighbor index it copies the geometry header's point at +16 followed by the
selected 56-byte row. Index -1 copies the complete current header. The original
checks null geometry/output pointers, signed 16-bit index truncation, index
below -1 and signed 16-bit count before copying. Rejection returns -1 and
leaves the output unchanged. Every one of its 45 instructions executes in the
declared controls, including all rejection and current-header paths.

The public export starts at candidate +52; its packed key is at candidate +64.
The actual original callsite 3684640..3684666 reads candidate +0/+4, passes
the key pointer +64 and invokes complete updater 3698072 with seed=0/append=1.
The public scalar remains zero for a zero-length connector while the caller
scalar is one. Primary arithmetic consumes that public scalar; weighted and
accumulation arithmetic consumes the separate caller scalar. The callsite's
node input is read from a pointer slot, not directly from the register naming
that slot.

## Prospective composition and complete state

Each original build passes 768 controls and 5,376 original operations, including
944 complete append calls and 1,600 complete public-view getter calls. The
matrix contains:

- 416 graph contexts covering 26 roads, both endpoints, current-road inclusion
  options 0/1, both queues and two explicit configurations; all 832 generated
  neighbor rows and 416 current headers are consumed;
- 64 zero-scalar and 48 nonzero scalar/heading probes, covering signed high
  halfwords/words, inherited headings and preserved/set floor markers;
- 240 null/index/count controls, with 222 original rejected getter returns.

There are 560 zero-scalar fallbacks, 384 nonzero caller scalars and 392 signed
heading argument cases per build. The model predicts all 148 updated node
bytes, the complete public/candidate/geometry/frame bytes, guards, configuration,
anchors, ETA and section storage and every other mapped non-scratch byte.
Exact source argument reads/writes, original getter returns, nested updater
return values, saved registers and stack/return boundaries pass. The caller's
two append arguments on its stack are checked explicitly. Native writes cannot
escape declared owners. Callee scratch is bounded but not byte-predicted.
No result or service hooks are used.

The [declaration](../outputs/native-scout-candidate-arguments-2026-11-15/native-declaration-v2.json)
binds models, controls and verification before execution. Neighborhood buffers
come from the previously verified graph/cache producer, and current nodes from
the verified constructor model. Those original neighborhood/constructor matrices
are reused, not reexecuted or presented as fresh evidence. Private cache/epoch
inputs, configuration/anchors and original ETA section remain explicit caller
inputs. Raw signed-field cases are machine-behavior probes, not admitted map edits.
Unproduced candidate fields remain explicit caller-owned sentinels.

Four original caller fragments have declared stops; none is a complete outer
caller return. The public-view helper and nested updater do return normally.
Full key-array updates, candidate admission and the outer scheduler are not
replaced or claimed complete. All native operation, memory, access, register,
branch and call reports agree between builds, apart from top-level image
ordinals and explicit per-build paths. Original ETA loader reports also agree.

V1 reached the first append and stopped reading an unmapped key-derived address:
the harness supplied the node itself where original 3684650 dereferences a
node-pointer slot. V2 adds the explicit caller-owned slot and supplies its
address. Models and all 768 controls are unchanged. The failed declaration,
sources, complete partial execution and input correction remain preserved;
no original instruction or return is replaced.

Source audits verify 749 paired locations, 56 relative branches, 59 literals
and 667,616 immutable ROM operand reads per build across 507 retained REA
captures. One new capture fills seven missing instructions in the public-view
helper's current-header path. No original ISO was reopened.

## Retained whole-scout corroboration

From authored graph road/endpoint requests, the model predicts every constructor
scalar/heading, including zero geometry followed by the original floor. For
appends it generates scalar/heading from the graph and carries only its own
last generated heading for each node address. Allocation reuse resets that
heading through the next generated constructor input. It never reads native
before-node headings or costs to produce a prediction.

All 26 constructor and nine append argument pairs agree with all 35 actual
updater calls per retained complete scout in both builds. Outer road/endpoint
requests and allocation addresses remain observed inputs. This is reused
corroboration, not a new native experiment or independent whole-scout selection
and cost generation. It establishes why the observed zero connector can pass
scalar one and an inherited heading while retaining its public scalar zero.

## Remaining cost and implementation work

Next generate candidate +36 short transfers through the concrete lead
3697528 -> 3780306 and its subsequent adjustments, then original 3687014's
node +64 = candidate +20 +36 publication. Reuse the completed geometry-penalty
candidate +20, fresh parent-link +60/+68 and priority contracts. Close required
frontier insertion/selection, existing-node and descendant behavior and full
scout composition before fresh competing-path, weight, relocation, direction,
turn and unreachable route controls or shortcut repair.

Reconcile complete constructor/append contexts before interpreting retained
295/300 isolated per-export sums as path-level contraction loss. Full totals
12021/866 and the frozen 819/853 failure remain unpredicted. No surcharge,
cached-quantity repair, phase exit, complete route objective or full-goal
completion is claimed. Mixed-area hierarchy, required entities/addresses,
integrated images, both viewers and the licensed provider conversion remain
mandatory.

Evidence: [independent verification](../outputs/native-scout-candidate-arguments-2026-11-15/native-verification-0-v2.json),
[source audit](../outputs/native-scout-candidate-arguments-2026-11-15/native-source-audit-0-v2.json),
[paired verification](../outputs/native-scout-candidate-arguments-2026-11-15/paired-verification-v2.json),
[whole-scout argument corroboration](../outputs/native-scout-candidate-arguments-2026-11-15/full-scout-argument-corroboration-v1.json),
[node-slot correction](../outputs/native-scout-candidate-arguments-2026-11-15/node-slot-extension-v1.json)
and [manifest](../outputs/native-scout-candidate-arguments-2026-11-15/manifest.json).
