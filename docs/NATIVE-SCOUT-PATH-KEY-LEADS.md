# Native scout path-key source leads — November 15, 2026

The next concrete source path is initialization of a scout node's stored keys,
generation of a replacement hint and the original append/replace update.
This finishes a static investigation following the
[verified geometry-penalty checkpoint](NATIVE-GEOMETRY-PENALTY-GENERATION.md).
Fresh graph-derived execution and complete node/cost generation remain pending.

The [paired static audit](../outputs/native-scout-path-key-generation-2026-11-15/static-source-audit-v1.json)
checks 189 instruction locations, 19 relative branches and 19 literal
references against both original software images. It reuses 497 retained REA
captures, with no new capture or native execution. The source at
3684484..3684528 is a literal pool, excluded from instruction coverage.
The audit verifies source identity and decoding; the rules below are source
interpretations awaiting controlled native composition.

## Initialization and current key

Original 3704586..3704610 sets node +80 bit 10 from the queue-side byte at
`0x0c6578b4`, preserving the other bits. Original 3704610..3704650 writes
the first packed key at node +96 and copies it to node +0. The canonical key
comes from public export +12. Its travel bit follows export endpoint +66:
endpoint one for queue zero, endpoint zero for the other queue. This statement
uses the declared endpoint domain zero/one.

Original 3705040..3705046 initializes count byte +17 to one. Original
3698120..3698148 copies the current canonical key to node +24 and updates
node +80 bit 12 from the export endpoint. These are bounded fragments inside
larger functions, not complete node constructors or original function returns.

## Replacement hint and key update

Original 3679904..3680082 initializes caller frame +7344 to zero and scans
the neighborhood. It excludes the current key and compares categories masked
by seven. A hint survives when exactly one other neighbor has equal category
and none has a greater category. Lower categories do not disqualify it.
The hint packs that neighbor's canonical key with its orientation: orientation
one for queue zero, orientation zero for the other queue. This is a key-replacement
hint; its existence alone does not establish candidate eligibility or legal travel.

Original 3684420..3684566 reads the rank word at `0x0c609628`, distinct from
the loader quiet-status word at `0x0c609080`. Its match condition is:

`rank != 0xffff OR candidate packed key == frame[7344]`.

The delayed branch at 3684426 reaches the assignment of one at 3684442 when
rank differs from `ffff`. The intervening assignment of zero is the delay slot.
A non-`ffff` rank therefore forces a match. This direction must be represented
correctly in the future controls; it does not disable replacement.

If frame +7348 was nonzero and the new match is true, the original code
replaces the last stored key at node `96 + 4 * (count - 1)`, preserving the
count. Otherwise it increments count byte +17 and appends at
`96 + 4 * old_count`. Frame +7348 then becomes the new match flag.
Upstream capacity/admission and ownership must be established before extending
this bounded rule to arbitrary key-list lengths.

The shortened stored key list must remain separate from the complete physical
walk used to check legal routes and costs. Do not revive the failed one-road
predecessor or degree-two consumer models, deduplicate overlaps or merge
coincident nodes to obtain an expected route.

## Required next evidence

Predeclare graph-derived walks and distinguish both queue sides, category
comparisons, endpoint/orientation, current-road inclusion, rank `ffff` versus
non-`ffff`, and previous-history zero/nonzero. Execute the original fragments
with graph-generated neighborhoods in both builds. Predict affected node,
candidate, frame, cache and runtime state, source reads/writes and boundaries.
Keep supplied accepted-candidate inputs explicit until their outer producer
is independently established. The existing full-scout captures can provide
corroboration with observed outer inputs, not a fresh whole-scout oracle.

Then follow complete constructor 3704480 and updater 3698072 into primary,
accumulated and heuristic costs and candidate +36 short transfers. Observed
12021/866, the contracted-primary counterexample and frozen 819/853 failure
remain unresolved. No phase exit, complete route-cost generator or new-map
image is established here. The
[refreshed implementation goal](IMPLEMENTATION-GOAL-2026-11-15-V2.md)
retains all remaining Phase 1–6 requirements.
