# Original route expansion on a generated road network

The generated network connects four junctions and two routes to the
same destination. The original expansion at 3778904 calls its own
quantity and local relationship readers. It applies the short turn
controls, computes each admitted movement's score, writes a 152-byte
route slot and advances the slot pointer through the original helper.
Both firmware versions return through the original enclosing epilogue.
[Authored graph and restriction declaration](../../outputs/generated-route-publication-2026-11-06/declaration-v1.json)

| Profile | Path followed through published keys | Published successor sets | Original returns across both images |
|---|---|---|---:|
| Base | A → P → G → T | P and D, then G, then T | 6 |
| A→P forbidden | A → D → H → T | D, then H, then T | 6 |
| Both fork movements forbidden | A | Empty | 2 |
| Asymmetric scoring | A → P | P and D | 2 |
| Opposite storage for P and G | A → P → G → T | P and D, then G, then T | 6 |

The original function publishes all eligible successors in physical
record order. The host chooses the first published key to drive the
next original expansion. At each step that key supplies the link and
arrival endpoint, including bits 0 on P and G in the opposite-storage
control. The asymmetric control publishes P first even when D has the
lower score. The enclosing application's frontier scheduling and
destination selection remain separate.
[Independent slot and path verification](../../outputs/generated-route-publication-2026-11-06/verification-v3.json)

At a coincident junction, the original gap helper supplies 5. The
checked score is the truncated average of the source and target
primary products at that gap plus the absolute wrapped heading
difference times the target's auxiliary coefficient. The remaining
publication adjustments are zero in the declared runtime profile.
The asymmetric A/P case uses primary products 335 and 620 and takes
477 from their average. It produces score 1,597 for P and 1,163 for
D. The reversal control preserves the physical paths and scores.
These are runtime score units. Offline stored quantities and costs
for broader geometry and configured profiles remain open.
[Score and orientation controls](../../outputs/generated-route-publication-2026-11-06/declaration-v3.json)

All 26 published slot bodies, next-slot initializations, current
objects, endpoint and scoring operands, guard returns and ABI states
match the independent model. The five standalone frame pairs agree
across the raw, Python and Swift readers. Each of the two restriction
edits changes just the two reciprocal control bytes. The audit checks
3,165 instruction locations against the paired firmware and retained
REA captures.
[Verification and instruction audit](../../outputs/generated-route-publication-2026-11-06/verification-v3.json)

The initialized current object supplies the dispatch and endpoint bits
and the one-link seed. The existing buffer, cache, lock and copy
services are explicit. The original local reader, selection, cost
helpers, slot writes and returns execute without result hooks. The
first trial exposed a DWORD runtime read with a halfword fixture
mapping. The corrected fixture uses the original access widths and
reuses the same generated frames. The first verifier reversed the
primary call order. Its correction's declaration also had a list
method error. The retained final verifier checks both products in
source-then-target order against the saved runs.
[Retained checkpoint](../../outputs/generated-route-publication-2026-11-06/manifest.json)
