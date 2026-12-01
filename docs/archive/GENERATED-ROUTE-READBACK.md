# Original route capacity and geometry readback

November 7, 2026. Both firmware builds publish the four-key plain B→T
route with four slots. The connector version needs five. With four
slots, the original guard at 2226766 sees count four, refuses the fifth
write and returns error 47 through the original saved-context restore.
The caller stores 47 and publishes `KDV-WAYBUF-OVERFLOW`. The route
object stays in building state with four keys and epoch one. The strict
reader rejects that object before touching the key buffer.
[Independent verification](../../outputs/generated-route-readback-2026-11-07/verification-v2.json)

| Matched B→T control | Capacity | Stored keys | Original result | Reader loads per build |
| --- | ---: | ---: | --- | ---: |
| Plain split | 4 | 4 | OK | 13 |
| Co-located connector | 4 | 4 | KDV-WAYBUF-OVERFLOW | 0 |
| Co-located connector | 5 | 5 | OK | 16 |

The first excluded word and the final buffer guard remain intact in
all cases. The original downstream reader also preserves the complete
route, key buffer and registry.

## Indexed geometry and remaining route

Original 2220456 initializes the handle from the live route object.
Strict seek 2220732 and packed-key read 2221924 validate the handle
and ready state through 2221596. Detail fetch 2223264 reaches the
original indexed geometry load at 2225958 and 2166032. The verifier
checks all 68 bytes of each returned detailed record against raw-frame
coordinates, Swift readback and the independent geometry arithmetic.
The connector keeps its directed physical key. Its two endpoints are
both `(1015800, 5559991)` and its distance is zero.

The seek at the end and the seek beyond the end both land on the
route count. Key reads return zero and detail fetches clear the local
aggregates without accessing the key buffer. A stale handle returns
−12 on seek and fetch and zero on key read. Restoring the handle epoch
lets the original reader walk its cached position backward to B and
return the exact original B geometry. The building-state refusal
returns −14 on seek and fetch and zero on key read.

The handle carries separate per-road, inclusive and post-road
remaining accumulators. For the zero-length connector, the inclusive
and post-road accumulators each keep four keys, distance 176, scaled
distance 30,584 and turn accumulator 6,228. The current slot still
reports one key. The verifier's first model predicted unconditional
count subtraction. Original 2229486–2229490 bypasses it when the
current length is zero, and the corrected model predicts the exact
remaining count on both routes.

## Scope

The caller runs to its original positive join at 2817428 or error
continuation at 2817488. The harness invokes each original reader on
that same route object. It supplies buffer capacity, handle storage,
the stale epoch change and quiet diagnostic configuration. The original
overflow guard, error restoration and diagnostic selection execute.
The early trial retaining the inherited diagnostic trap and missing
the reader aggregate helper is preserved.

Six final reports cover three paired controls and 15,397 paired code
locations. The display and guidance consumers remain open. A static
downstream lead at 2910734 calls strict seek at 2910774, detail fetch
at 2910844 and packed-key read at 2910880. This checkpoint covers
generated standalone frames and the firmware route object. Provider
conversion and derived-image readback remain open.
