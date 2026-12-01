# Complete original scout node updater — November 15, 2026

Original updater 3698072 now has prospective predictions for all 148 node bytes,
the private export, other mapped non-scratch memory and its normal return/ABI
in both original software builds. This composes the
[key protocol](NATIVE-SCOUT-PATH-KEY-GENERATION.md) and
[weighted-scalar arithmetic](NATIVE-SCOUT-WEIGHTED-SCALAR.md) with primary costs,
distance terms, flags and seed priority. Constructor allocation and complete
candidate/scout generation remain open.

## Complete function behavior

The updater receives node, public-tail view, scalar and heading as separate
arguments, plus seed and append modes on the stack. It initializes a working
copy of exactly node +40..+59, updates current key +24 and flags +80/+84, then
takes the seed or normal path. Direction lookup and type dispatch use checked
immutable tables, including the four targets at 3698854.

Seed mode writes primary bases +40/+44 using signed fee halving, computes
original point norms into +48/+52, sets +56 according to queue direction and
updates heading +128. Original 3701428 then computes priority +36, including
its alternate coefficient group and configured bonuses. That helper writes
+36; it does not generate the separate +60/+64 terms.

Normal mode combines primary helper 3696114 and weighted-scalar helper 3697176,
updates the scalar accumulator at +140 and heading +128, and copies the
20-byte work area back. A fresh node recomputes +48/+52 and sets +44 from its
updated primary value. An append preserves the prior +44/+48/+52 values.
Type 2 and types 3/4 have distinct configured additions on the fresh path.
Every other node byte, including +60/+64, is checked against its expected
preserved or generated value.

Primary cost uses a signed-positive cached quantity when present; otherwise
it reads the original ETA coefficient using the view's attribute tuple and
scalar. Its configured blend and category, direction and attribute additions
are included. The immutable coefficient 75 remains in original ROM; no
arithmetic, geometry, copy, table or result helper is hooked.

## Scalar and heading arguments are independent

The public scalar and heading are not interchangeable with the separate
caller arguments. Primary helper 3696114 reads the view's scalar. The updater
uses its scalar argument for weighted-scalar arithmetic and accumulation, and
its heading argument for node +128.

Retained full-scout call 2 appends a zero-length A/P connector: the consumed
view scalar remains zero, while the caller passes scalar one and heading one.
The canonical zero-link export heading is zero. The original updater need not
read that heading field; the separate heading argument is authoritative.

The first 688-control composition applied a constructor-style scalar floor
before every update. It passed its declared procedure but did not represent
the original append caller. V3 keeps constructor-style flooring for seed/fresh
controls, leaves append views unnormalized and passes separate scalar/heading
arguments. The candidate producer supplying those arguments remains an open
outer boundary. Earlier models, passing compositions, failed corroboration
reader and exact input counterexample remain preserved.

## Prospective controls and verification

Both builds pass 736 fixed controls: 624 graph-export controls, 64 raw-field
probes and 48 independent scalar/heading argument probes. The graph controls
use all 26 coarse roads, both endpoints and node queue directions, seed/fresh/
append modes and neutral/nonzero explicit configurations. Raw probes exercise
category, flow, selector, mode, attribute flags, signed cache authority, type
dispatch and distinct global versus node queue inputs. Argument probes include
signed/overflow machine values; they do not admit those values as legal map
quantities or arbitrary raw fields as supported map edits.

Each build executes 245 seed, 246 fresh and 245 append calls. All 20 computed
type dispatches, 147 capped accumulations and 249 ETA operand reads match their
predictions. Every complete private node/export and all other mapped bytes
outside callee scratch match. Native writes are confined to the node and
declared scratch below the caller stack. Node/export guards, caller argument
storage, runtime settings, anchors, loaded ETA words and section bytes stay
correct. Callee scratch is bounded but its byte contents are not predicted.
Return r0, callee registers, SP and PR are checked through the actual original
epilogue, rather than a fragment stop.

All paired native reports, memory, operands, branches, calls, registers and
loader records agree, apart from the explicit top-level image ordinal. B uses
the unchanged model after full A verification. These are authored controls,
not vendor holdouts. This is a CPU/RAM kernel following graph export generation
and original ETA loading; application startup, settings/anchor production and
full constructor allocation are not established by it.

Source audits check 1,108 locations, 99 relative branches, 105 literals and
591,087 immutable ROM operand reads per build using 501 retained REA captures.
Two focused new captures cover missing primary, seed-priority and type-dispatch
source plus the immutable direction table. All branches use independently
decoded raw targets, not the known inaccurate far-BRA display text.

## Preserved category-6 correction

V1 passed all 624 graph controls and 48 raw probes before raw control 672
exposed a missing category-6 rule. Original 3698506 branches to the assignment
of one after its delay slot initializes zero. Category 6 forces node +80 bit 14
and therefore includes its seed fee. The source-defined 23 fee in that probe
changes the halved seed bases and flag. V2 corrects that predicate; the primary
helper's separate category-7 exclusion remains distinct. All earlier files and
the exact native counterexample are retained. A mechanical V3 filename error
was corrected before declaration or native execution and is recorded separately.

## Complete-scout corroboration and remaining work

The model reproduces every byte for all 35 updater calls per retained complete
coarse scout: 26 constructor calls and nine appends. The consumed public-view
fields are generated from the graph. Before-node bytes, runtime, anchors and
scalar/heading arguments are observed inputs. Before-node costs can contain
results of earlier native calls or outer producers; this does not independently
generate those inputs. No current updater output supplies its own prediction.
The two complete-scout records agree. This is reused corroboration, not a
whole-scout or complete route-cost oracle.

Next generate complete constructor 3704480, including allocation, parent
metadata, index/type fields and registration. Establish the candidate scalar
and heading producers, separate +60/+64 and short-transfer terms and outer
acceptance before fresh complete-scout cost/legality controls. Observed
12021/866, the contracted-primary counterexample and frozen 819/853 remain
unpredicted. Mixed-area routing, cost-preserving hierarchy, required entities/
addresses, integrated images, both viewers and licensed provider conversion
remain required. No phase exit or full implementation completion is claimed.

Evidence includes [V3 declaration](../outputs/native-scout-node-updater-2026-11-15/native-declaration-v3.json),
[independent verification](../outputs/native-scout-node-updater-2026-11-15/native-verification-0-v3.json),
[paired verification](../outputs/native-scout-node-updater-2026-11-15/paired-verification-v1.json),
[complete-scout corroboration](../outputs/native-scout-node-updater-2026-11-15/full-scout-corroboration-v2.json)
and the additive [manifest](../outputs/native-scout-node-updater-2026-11-15/manifest.json).
