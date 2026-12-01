# Forward native route-neighborhood inputs — November 15, 2026

The original public neighborhood reader now agrees with independently generated
geometry buffers and complete captured call state for all 208 declared requests
in each firmware build. This supplies a concrete input generator for the route
cost investigation; it does not establish a complete candidate or route-cost
model, shortcut repair, hierarchy generator or finished map image.

The [preceding level-priority checkpoint](NATIVE-LEVEL-ACQUISITION-PRIORITY.md)
remains unchanged. Evidence is retained under
`outputs/native-route-geometry-inputs-2026-11-15`, particularly the
[paired verification](../../outputs/native-route-geometry-inputs-2026-11-15/paired-verification-v1.json),
[build-A state verification](../../outputs/native-route-geometry-inputs-2026-11-15/neighborhood-verification-0-v4.json)
and [source audit](../../outputs/native-route-geometry-inputs-2026-11-15/source-audit-0-v1.json).

## Generated inputs and actual caller protocol

The generator takes the authored coarse graph, physical node identities,
independently checked descriptor layout, stored quantities, prior private cache
state and established integer heading contract. It does not read observed
neighborhood buffers or use selected routes to choose neighbors. Incidence is
ordered by physical descriptors; coincident but distinct directed-port nodes
remain separate.

Original 2375848 receives the packed key, endpoint, caller-owned output address
and neighbor-type filter. This profile uses the original caller's filter 7.
Caller stack word 0 supplies the separate output/quantity options; stack word 1
is the optional context, with zero selecting the inherited default-context
getter. Confusing those two option groups changes which operation is requested.

The generated schedule covers every one of the 26 coarse roads, both endpoints
and output options 0, 1, 24 and 25: 208 public calls per build. Options 1/25
exclude the current physical road; options 24/25 request heading/quantity work.
The returned 744-byte capacity contains:

| Region | Layout |
| --- | --- |
| Current geometry | Complete 68-byte public export |
| Count and padding | Count at +68; preserved two-byte padding at +70 |
| Neighbor slots | Up to twelve 56-byte public-export tails starting at +72 |

Each neighbor tail includes its physical key, far endpoint, ATTRIBUTE word,
flags, quantities, heading and orientation. The guarded allocation is 760 bytes.
All bytes are checked, including unused slots, padding and both guards.
Physical reverse decoding is not permission to travel backwards on a one-way
road; these buffers retain directional attributes and endpoint orientation.

## Original null slots and ordering

Excluding a road does not simply produce a stable filtered array. Original
2374816 writes a zero key in the excluded physical slot. Original
2375350..2375448 scans validity using `key & 0x7ffe`, decreases the physical
count past invalid trailing rows and copies the last valid 56-byte row into
each earlier hole. Original 2375506 publishes the resulting count.

This can reorder neighbors. It also leaves the old trailing bytes in place.
The independent generator models physical row creation, null stubs and this
last-row compaction before publishing the final logical neighbor list. A
single-neighbor endpoint with current-road exclusion exposes the zero stub;
larger junctions discriminate compaction from stable filtering.

## Verification and retained corrections

Both builds complete 208 public calls, producing 416 checked logical neighbor
rows and 624 actual current/neighbor materializations each. Independent
predictions match every captured call-state field: full guarded output,
one-slot context/cache, counters, latches, source pool, native ownership,
ATTRIBUTE, ETA, configuration and other retained state. The exact original
lookup order, normal returns, saved registers, stack pointer and lack of
unexpected diagnostics or I/O pass. Every complete public operation report
agrees between the original builds without canonicalization.

The inherited two lifecycle calls, eleven initialization stages and actual
coarse loading execute before the public requests. Existing initialization and
loading checks are reused; complete application startup is not independently
modeled. The inherited context getter supplies the caller-owned private context.
Vector, dictionary, cache, arithmetic, copy and neighborhood results are not
hooked. The authored fixture is reused discovery evidence; build B is paired
corroboration after the model passed A, not an untouched vendor holdout.

The source audit checks 12,142 paired original locations, 1,179 relative branch
targets and 1,109 literal references using 497 retained REA captures. No new
capture was needed. Snapshot-only contiguous reads improve collection speed;
initial and final complete snapshots are checked against the original byte
reader in both builds. Original instruction reads and their observations stay
unchanged.

All earlier sources and reports remain preserved:

- V1 left the optional caller stack unspecified and stopped at an invalid
  context read before producing the first buffer.
- V2 supplied the default context but confused neighbor-type filtering with
  output options. Its partial pilot was intentionally interrupted after that
  source error was identified; it is not accepted validation.
- V3 corrected the caller protocol and passed five full predictions. Its sixth
  request exposed the missing zero-slot/compaction rule. That failed model and
  exact counterexample remain unchanged.
- V4 uses the source-derived compaction model and passes the full declared
  schedule in both builds. Earlier prose saying 200 requests was a count typo;
  the explicit 26-by-2-by-4 schedule and verifiers always require 208.

## Next implementation dependency

Use these generated inputs to establish original geometry penalty applicability,
both cost-clear predicates, candidate key arrays and primary/transfer fields
from actual caller inputs. Then predeclare competing-path, changed-weight,
relocation, direction and asymmetric-turn route controls before claiming an
objective or emitting cost-preserving shortcuts. Observed route totals 12021
and 866 and the frozen 819/853 failure remain unpredicted.

Original eviction/mixed-area routing, class/partition/hierarchy generation,
remaining entity/address fields, integrated images, both viewer-image checks
and licensed provider conversion remain required. No phase exit is claimed.
The full implementation goal remains active. Original ISOs were not reopened;
the [manifest](../../outputs/native-route-geometry-inputs-2026-11-15/manifest.json)
and [verification](../../outputs/native-route-geometry-inputs-2026-11-15/manifest-verification.json)
record the additive freeze and actual binding count.
