# Generated direct turn controls

A source-neutral junction fixture now produces detailed class 2 records
from directed road links and declared forbidden turns. The compiler
enumerates distinct incoming and outgoing links at the declared
junction in physical input order. It checks whether the incoming link
permits arrival and the outgoing link permits departure. The opposite
movement supplies the inverted permission. The resulting two-bit
control selects the verified short fallback table entry.
[Turn compiler](../../work/generated_direct_turns.py)
[Declared junction and restrictions](../../outputs/generated-direct-turns-2026-11-06/declaration-v1.json)

Both firmware images read the generated relationship tails and run
the actual fallback. With the first set of restrictions the normal
search accepts F and the inverted search accepts R. Changing the
restrictions makes the normal search accept R. The edit changes exactly
four directed control bytes. The same frame sizes, geometry and
descriptor offsets are preserved. Separate controls exercise all four
normal/inverted allowance combinations and refusal at the source and
target of a one-way movement.

| Scope | Physical records | Original local reader calls | Original acceptances | Original refusals |
|---|---:|---:|---:|---:|
| Base | 42 | 14 | 16 | 12 |
| Restriction edit | 42 | 14 | 4 | 2 |

The counts include both firmware images for calls and outcomes. An
independent directed-arc model predicts every packed field and
selection. The raw checker, Python reader and Swift reader agree on
the physical relationships and reciprocal endpoints. The original
accepted cases run the neutral cost helper and return through the
caller's acceptance branch with the predicted 512-byte target object.
Denied movements exhaust the fallback without a target materialization.
All 2,424 reached instruction locations match the paired decoded images
and retained REA captures.
[Independent verification](../../outputs/generated-direct-turns-2026-11-06/verification-v1.json)

The fixture covers one explicit same-vector junction and distinct
physical links. It supplies a class 2 profile with neutral runtime
cost and an initialized current object. The host transfers original
local rows into the original selector frame. Applicability for
general vendor relationships, the subsequent route publication,
nonneutral costs and a licensed provider-derived image remain open.
The next integration gate is a continuous generated route across
more than one junction, including original publication after the
accepted short target and a forbidden transition that changes the
route. The Phase 1–6 goal remains active.
[Checkpoint manifest](../../outputs/generated-direct-turns-2026-11-06/manifest.json)
