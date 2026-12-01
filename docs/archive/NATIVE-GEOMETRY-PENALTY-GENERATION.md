# Forward original geometry-penalty generation — November 15, 2026

The geometry-penalty stage now has independently generated caller flags,
neighborhoods, native incidence metadata, clear decisions and candidate cost
updates for the declared compact-coarse profile. This advances the
[route-neighborhood generator](NATIVE-ROUTE-GEOMETRY-INPUTS.md); complete candidate
construction, route totals and cost-preserving contraction remain open.

Both original builds pass 156 controlled contexts and 312 penalty candidates
each. All 1,720 paired operation/input report files agree after removing only
the top-level image ordinals in initialization/completion. Build B used the
unchanged model after A passed; it is paired authored corroboration, not a
vendor holdout. The generated contexts cover 26 coarse roads,
both queue sides and three current-node inputs: bit `0x800` clear with values
2 and 5 in node word +132, and that bit set with word +132 equal to 5.
Candidate indices are enumerated test inputs. Their outer routing eligibility
is not established by these tests.

## Original flag and geometry inputs

Original 3679090..3679178 initializes the declared candidate fields and writes
the flag at caller frame +7304. The flag is one when the current node's +80
word has bit `0x800`, or when reverse search is active and its signed +132 word is
at most four. Otherwise it is zero. The original code produces the value;
the runner does not supply its result.

The input dictionary names that word `level`; this study assigns it no
hierarchy-level meaning.

That actual flag selects output options `1 - flag` for the original public
neighborhood reader 2375848, with neighbor-type filter 7 and the declared
private context. The independent graph generator predicts the complete
guarded output and private cache state. Current-road exclusion and physical
last-row compaction are inherited from the preceding checkpoint. The full
scout uses its export-based wrapper; this controlled composition supplies the
checked public-reader buffer to the original penalty arm and does not claim
complete execution of the surrounding scout.

## Penalty, native metadata and exact updates

Original 3682306..3682840 checks whether another neighbor, distinct from current
and target, has category no larger than `max(current category, target category)`.
With no such competitor, it bypasses the penalty arm. Otherwise it indexes the
immutable penalty table using the current category during forward search and
the target category during reverse search. The neutral scale/override settings
are explicit inputs. All eight table words match both firmware images; the
tested categories are 1, 2 and 3.

Forward search lazily executes original 2379386 when metadata has not yet been
queried. The generated graph predicts the physical key array at frame +7052,
direction bytes at +7100 and incidence count at +7224. The compact node form
has no ordinary pair records, so the original pair count at +7228 becomes zero;
unused pair/label bytes retain their declared initial values. These incidence
keys are distinct from the still-unresolved scout node's path-key array at +96.

The original caller then runs 3676940 for forward search or 3677212 for reverse
search. Both receive generated neighbor fields and the original caller flag;
their exact return values and cost-clear effects are checked. The unchanged
source rule adds the retained charge to candidate +20 and its integer eighth
to +24. Initial values 13 and 3 distinguish addition from replacement.

Each build checks 78 retained penalties, 132 cleared penalties and 102
category bypasses, plus 52 lazy native metadata queries. All 210 actual table
reads use the predicted category, address and value. Predicate return registers
agree with the model. The only writes outside the owned caller/callee stack
and candidate are the 52 balanced original lock increments/decrements used by
metadata lookup. No source-pool mutation is allowed.

Each build executes 468 original flag fragments, 156 complete neighborhood
calls and 312 original penalty fragments. Source audits check 12,398 paired
original locations, 1,205 relative branch targets and 1,136 literal references
using 497 retained captures, with no new REA capture.

## State scope and integration evidence

Predictions cover every captured candidate/node byte, the entire 8,192-byte
caller frame, full guarded geometry output, context/cache, runtime bindings and
all other captured native state. Source pool, ATTRIBUTE and ETA remain unchanged.
Callee scratch below the caller frame is bounded by write ownership but its
byte contents are not prospectively modeled. The original flag and penalty
fragments stop at declared PCs with the caller stack pointer restored. These
are fragment boundaries, not full function returns or a full candidate ABI.
The public neighborhood operation has its original normal return and ABI.

The inherited application-context getter supplies caller-owned private storage.
The original vector, cache, metadata, predicate, arithmetic, copy and result
operations are not hooked. Existing initialization, loading and runtime-service
boundaries remain explicit. Snapshot-only bulk reads agree with the original
byte reader at initial and final state.

Separately, the flag rule matches all 29 actual producer stores per original
build in the retained complete coarse scout. From those observed outer node
fields and candidate indices, graph-generated neighborhoods reproduce every
cost-consumed neighbor key, word and orientation in all eight first-predicate
and eleven second-predicate calls. The clear decisions and forward retained
charges agree. No observed geometry buffer supplies generation values. This
is reused integration corroboration with observed outer request inputs, not
independent whole-scout or route-total generation.

## Preserved corrections

The pre-execution declaration initially required compact coordinate bits
exactly `0x4000`. The actual compact forms also include `0x0000`; the corrected
precondition tests the original extended-form high bit. No native execution
or cost prediction was changed by that correction.

The first native composition passed twelve complete contexts before a cold
direct read followed by an empty neighborhood exposed an untouched endpoint
latch. The shared direct cache builder does not initialize record intervals
36..52 or 90..124. Neighborhood model V3 preserves those bytes before later
neighbor writes; no penalty rule changed. All 416 retained neighborhood
operations still pass the stricter extended model without native reexecution.
The original model, completed contexts and exact counterexample remain frozen.

Two integration readers also remain preserved: one initially used current-node
key view +88 instead of the restored-pointer +24 read; the next included outer
driver queue changes in the preceding expansion's interval. Corrected V3 limits
its queue check to the actual flag/cost caller PCs. Neither correction changes
a native control or a prospective penalty value.

## Remaining implementation work

Generate the outer candidate eligibility, full node/packet/path-key inputs,
primary and accumulated costs, and the short-transfer contribution at candidate
+36. Integrate the original complete candidate/scout flow before new competing
paths, changed weights, relocation, direction and asymmetric-turn controls and
before emitting replacement shortcut costs. Observed 12021 and 866 and the
frozen 819/853 failure remain unpredicted; no surcharge or new route oracle is
adopted from these results.

Mixed-area routing, class/partition/hierarchy generation, remaining
entity/address fields, integrated derived images, both viewer-image checks and
licensed provider conversion remain required. No phase exit is claimed. The
full implementation goal remains active; original ISOs are not reopened.

Evidence is retained under `outputs/native-route-geometry-cost-2026-11-15`,
including [verification](../../outputs/native-route-geometry-cost-2026-11-15/verification-0-v2.json),
[generated caller corroboration](../../outputs/native-route-geometry-cost-2026-11-15/generated-coarse-caller-corroboration-v3.json),
[operand and ownership checks](../../outputs/native-route-geometry-cost-2026-11-15/operand-write-boundary-verification-v1.json),
the [manifest](../../outputs/native-route-geometry-cost-2026-11-15/manifest.json) and
[manifest verification](../../outputs/native-route-geometry-cost-2026-11-15/manifest-verification.json).
