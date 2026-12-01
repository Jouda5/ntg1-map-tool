# Generated detailed graph readback

Two authored graphs in native integer coordinates now produce complete
standalone detailed `VEKTORBLOCK` and `ATTRIBUTE` frames. The encoder
derives the bounds, scale, compact coordinates, node backlinks, reciprocal
incidences and dictionary indexes. It takes explicit road category and
direction from each input link. Both original firmware images consume the
new frames through the detailed quantity reader.
[Graph encoder](../../webapp/ntg/detailed_vector_writer.py)
[Authored fixture and scope](../../outputs/generated-detailed-graph-2026-11-06/declaration-v1.json)

| Graph | Nodes | Physical links | Attribute words | Original quantity calls | Original guard calls |
|---|---:|---:|---:|---:|---:|
| Base | 8 | 8 | 6 | 64 | 28 |
| Edited | 7 | 7 | 5 | 56 | 20 |

Counts include both firmware images. The edit moves the junction, splits a
link, removes three links, adds two links and reverses the allowed direction
on another. Every surviving forward descriptor relocates. The two parallel
links remain separate physical records in both graphs. A raw checker walks
backlinks from the end of each frame and checks every byte against the
authored graph. The Python web reader and Swift native reader independently
agree on all coordinates, incidences and expanded attributes.
[Independent verification](../../outputs/generated-detailed-graph-2026-11-06/independent-verification-v2.json)

The original reader at 2165822 handles both endpoints with request masks 0
and 24 for every link. The checks cover both materialized points, the full
68-byte result, heading reversal and the runtime scalar and ETA arithmetic
with synthetic coefficients. For the selected target guard, a separate
graph-adjacency step supplies a diagnostic class 7 row for each neighbor.
The original wrapper requests 24 and reads the generated target link.
The full materialized operand and 512-byte target object agree. The
guard results agree with departures allowed by the authored directions
for the normal and inverted controls. The edited `arrives` link changes
from refused to accepted in the normal direction. The two parallel links
have distinct target keys and distinct guard results in the inverted
control. All 1,707 reached instruction locations, 156 relative targets and
136 literal loads match the paired images and 78 retained REA captures.
[Code audit](../../outputs/generated-detailed-graph-2026-11-06/code-audit-v1.json)

The controlled domain is one compact northern detailed group, straight
edges, direct dictionary entries and no relationship tails. The harness
supplies two class 7 headers, a fixed rank, the selected target and the
documented runtime services. The readback exercises standalone frames
through decoder entry points. General relationship applicability, path
selection, stored summary quantities, access and turn restrictions,
hierarchy, provider import, disc packing and viewer image validation remain
open. The check establishes one-way behavior for the selected target
operation in the declared configuration.
[Historical phase exits](IMPLEMENTATION-PLAN.md)

The checkpoint retains the Swift adapter compile failure and its correction
to the existing error type. It also retains the verifier's Python 3.8
startup failure and its initial guard ledger error. The corrected verifier
uses Python 3.12, the separate accept/refuse caller stops and the marker
key's endpoint XOR rule. The fixture, emitted frames and original results
were retained throughout. Fourteen geometry and side-rank regression tests
pass.
[Checkpoint manifest](../../outputs/generated-detailed-graph-2026-11-06/manifest.json)

To reproduce the firmware stage, use a fresh folder and the repository's
existing decoded software pair. For example, run from the repository root.

```sh
PYTHONPATH=work python3.12 - <<'PY'
from pathlib import Path
import run_generated_detailed_graph as trial

trial.ROOT = Path("outputs/new-generated-detailed-graph-trial")
trial.declare()
trial.run()
PY
```

Compile `work/GeneratedVectorReadbackV2.swift` with `Core.swift`,
`Geometry.swift`, `Attributes.swift`, `Names.swift` and `Costs.swift`
from `explorer/Sources` using `swiftc -parse-as-library -swift-version 5 -O`.
Pass each generated frame pair to that reader. The retained independent
verification can be checked in memory using the checker and its evidence
bindings. Use new output paths for any rerun.
