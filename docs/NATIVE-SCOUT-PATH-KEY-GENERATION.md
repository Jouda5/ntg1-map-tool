# Forward native scout path-key generation — November 15, 2026

The original queue/first-key/count/cursor/hint and append/replace protocol now
passes graph-derived controls in both original software builds. This advances
the [static source leads](NATIVE-SCOUT-PATH-KEY-LEADS.md) and
[geometry-penalty generator](NATIVE-GEOMETRY-PENALTY-GENERATION.md).
It does not generate outer candidate acceptance or complete node/route costs.

## Declared graph composition

Each build passes 169 controls: 117 forward graph-walk controls and 52 opposite
endpoint probes. The base walks are every maximal walk of at most three distinct
forward-stored roads, beginning at each of the 26 coarse roads in each queue
direction. They come from physical incidence, without selected route outputs
or supplied path lists. Equal-category three-road walks add inclusion-mask and
rank controls. Opposite-endpoint probes test the packed travel bit without
claiming legal reverse travel.

Each build executes 388 complete original neighborhood calls and 1,333 key
fragments. The graph independently generates neighborhoods, initial/current
keys, queue/endpoint flags, replacement hints, count/key-array changes and
history. Nonzero initial flag bits distinguish preservation from assignment.
The original code produces 171 appends and 48 replacements; 126 update match
flags are true. All 52 opposite-endpoint initializations produce travel bit zero.

Candidate +16 is a graph-derived accepted-candidate input. Inclusion mask is an
explicit controlled caller input. Their complete outer producer is still open.
Host setup does not modify stored keys, counts or history between steps. Full
physical walks remain separate from shortened stored-key lists. General
capacity/admission and arbitrary path lengths are not established.

## Correct source rule and preserved failure

The initial static interpretation reversed the category comparison. The first
native run reached control 0, step 1 with current category 3 and first compacted
neighbor category 2. The original wrote only the initial zero hint and exited;
model V1 incorrectly continued to an equal-category neighbor. The failed model,
declaration and exact counterexample remain unchanged.

Source 3679970 is `CMP/HS r0,r1`, with neighbor category in r1 and current
category in r0. Its false branch exits when the neighbor is lower. The later
loop uses the same order. Correct model V2 excludes the current key and retains
a hint only for exactly one equal-category neighbor with no lower-category
neighbor. Greater categories are ignored. The controls were unchanged.

The rank gate is `0x0c609628`. Rank different from `ffff` forces the match flag
to one; rank `ffff` compares the candidate packed key with the hint. A prior
nonzero history and new match replace the last key. Otherwise the original
increments count byte +17 and appends at +96. History becomes the new match.
Fresh rank controls use `ffff` and zero.

## Verification and scope

Independent verification checks every captured node, candidate, 8,192-byte
caller frame, guarded geometry output, cache/context, runtime cell and other
native state. All 2,787 fragment writes per build match exact instruction,
address, width, value and order. All 219 rank operand reads use the declared
word address/value. The only neighborhood writes outside its owned output,
private context/cache and original scratch stack are 388 balanced original
lock pairs per build. Callee scratch byte contents remain outside prospective
prediction. Original source-pool immutability is checked during these operations.

Key fragments stop at five explicit source boundaries with SP and PR checked;
they are not full function returns. The public neighborhood reader has its
normal complete return/ABI. Inherited context-getter, startup and runtime
boundaries remain explicit. Snapshot-only bulk reads equal the original byte
reader at initial/final state in both builds. No key or neighborhood result
is hooked. A verifier correction identified before execution excludes opcode
fetches from rank operand reads; earlier readers remain preserved.

All 3,615 paired native/input/prediction/result report files agree byte for byte,
apart from top-level image ordinals in initialization/completion. B uses the
unchanged model after complete A verification. These are authored paired
controls, not a vendor holdout. Source audits check 11,910 locations, 1,144
relative branches and 1,101 literal references across 497 retained REA captures,
with no new capture for this key flow.

## Complete-scout corroboration and remaining work

Graph-generated hints match all 29 actual hint calls per retained complete
coarse scout. From observed outer requests, allocation addresses and accepted
candidate keys, the protocol predicts all 26 constructor key initializations,
nine updates including three replacements, and all 20 final key arrays after
storage reuse. This includes arrays outside the selected route. Observed
geometry or key outputs do not supply generation values. It is reused outer
input corroboration, not independent whole-scout generation or proof of every
unselected route's legality.

Next compose complete constructor/updater behavior, primary and accumulated
costs, distance/heuristic terms, short transfers and outer candidate acceptance.
The [weighted-scalar helper](NATIVE-SCOUT-WEIGHTED-SCALAR.md) closes one arithmetic
contribution, not that whole composition. Observed 12021/866, the contracted-cost
counterexample and frozen 819/853 failure remain unpredicted. Mixed-area routing,
cost-preserving hierarchy, required entities/addresses, derived images, both
viewers and licensed provider conversion remain mandatory. No phase exit or
full-goal completion is claimed. All native/verification jobs are terminal.

Evidence includes [independent verification](../outputs/native-scout-path-key-generation-2026-11-15/native-verification-0-v3.json),
[full-scout corroboration](../outputs/native-scout-path-key-generation-2026-11-15/full-scout-corroboration-v1.json),
[paired reports](../outputs/native-scout-path-key-generation-2026-11-15/native-paired-verification-v1.json)
and the additive [combined manifest](../outputs/native-scout-path-key-generation-2026-11-15/native-generation-v1/manifest.json).
