# Original route frontier on a generated network

Both NTG1 firmware builds execute the original expansion call at 3679202,
process its slots through the original caller, allocate and link frontier
nodes, and return from the original dequeue routine. The bounded caller
starts at 3679084 and stops at 3687112. The harness then calls 3672710 on
that same queue until its original empty return.

Across 18 runs, the firmware allocates 32 nodes and makes 50 complete
dequeue returns, including 18 empty returns. An independent check covers
the exact inherited 152-byte expansion slots, both 116-byte queue
snapshots, all 148 bytes of every live and popped node, and dequeue stack
and register preservation. REA and the paired images agree across 7,313
executed locations, eight additional static locations, and the observed
computed dispatches.
[Independent verification](../../outputs/generated-route-frontier-2026-11-06/verification-v2.json)

| Profile | Expansion successors | Geometry slots appended by caller | Dequeue order |
| --- | --- | --- | --- |
| Base, zero distance weight | P, D | D, P | D, P |
| A→P forbidden | D | D, P | P, D |
| Both movements forbidden | None | D, P | P, D |
| Asymmetric expansion costs | P, D | D, P | D, P |
| Reference at either endpoint, weight zero | P, D | D, P | D, P |
| Reference at P, weight one | P, D | D, P | P, D |
| Reference at D, weight one | P, D | D, P | D, P |
| Mode 4, empty node lookup | P, D | D, P | None |

The zero-mode caller allocates one node per key. The original link
routine keeps each candidate's expansion or geometry seed cost at +64.
The score routine at 3701428 produces the separate priority at +36.
In the checked class-1 bucket, insertion at 3673100 orders lower scores
first and puts a new equal score before an existing one. The base
expansion costs 1,735 and 1,875 give equal priorities of 12,135,781
with the declared zero weights. With weight one at 0x0c647cac, the
distance pairs 0 and 65, or 65 and 0, give priorities 12,103,304 and
12,103,369 in the corresponding order. These controls use identical
map bytes and authored coordinates. The earlier zero-weight prediction
that the reference at P would reverse the queue was rejected.
[Run controls](../../outputs/generated-route-frontier-2026-11-06/declaration-v6.json)

With both turns forbidden, the expansion publishes zero slots and the
caller still adds and queues two slots from its geometry path. The
initial expansion prefix and the two later slots are verified separately.
The normal geometry path calls 3676940 twice. The asymmetric profile
calls it once and leaves a zero marker at +136 of the second added slot.
Priority and queue membership establish scheduling on the supplied
state. Legal movement still requires the expansion or a complete
request with verified endpoint provenance.

The harness supplies the initialized current object, stack locals,
empty lookup state, pool storage, routing mode, two distance references
and their weights. The original prologue at 3677550 establishes the
stack as the slot arena. The execution retains the inherited fixture
services for generated frames, caches, copying, locks and diagnostics.
The runs use original expansion, geometry, allocation, scoring, queue
insertion and dequeue instructions. The initializer-entry and stack
corrections, incomplete mapped-input attempts, wrong mode-4 allocation
prediction, cumulative instruction-limit error, asymmetric counter
width and first verifier's geometry-call count are retained.

Both images contain outer calls at 3393628 and 3400228 to 3677500.
The first caller invokes original dequeue at 3393634 after that call.
The next route checkpoint can start at this enclosing sequence and
account for request entry, the start and destination geometry records,
subsequent popped nodes, destination selection and reconstruction.
The small provider conversion and derived image are pending.
[Checkpoint manifest](../../outputs/generated-route-frontier-2026-11-06/manifest.json)
