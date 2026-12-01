# Original NTG1 route request and meeting selection

Both decoded firmware builds now run the complete two-sided scheduler at
3397342 on the generated four-junction network. The original code reads the
two endpoint indices, builds both queues, schedules nodes, expands links,
records meetings and returns. A separate original call at 3676200 chooses
and cross-links the cheapest meeting from that same live state. The harness
invokes this selector after the scheduler returns. The production wrapper
calls it after its maintenance and status handling.
[Independent execution verification](../../outputs/generated-route-driver-2026-11-06/verification-v3.json)

## Endpoint and caller controls

The original request reads indices from +104 and +108 of the owner reached
through 0x0c609254. Original 2065492 resolves each record from the endpoint
registry at 0xc459654 using offset 0x9a4 and stride 80. The original copier
moves all 80 bytes into the request frame. The start reader preserves the
record's low endpoint bit and the destination reader inverts it. With the
original queue allocator 3672596, both seeds use their actual side-specific
mode halfword at queue +104. Swapping the request indices swaps the two
seeds and preserves both full source rows.

At 3393528, class 8 fails the initial class limit, class 1 passes the first
test and fails the later equality test, and class 4 enters the full
3677500 prologue, derives mode 4 and returns to original dequeue at 3393634.
The empty control also returns. The paired controls preserve the original
stack and callee-saved registers and drain both queues.

The running request pops A through 3399624 and passes the same original
node into 3677500 at 3400228. In both builds the base first expansion
publishes P and D, the one-turn edit publishes D, and the closed fork
publishes zero. Starting at A's degree-one endpoint also publishes zero
at first. Original transfer 3684968 → 3678936 then retries from the other
endpoint and publishes P and D. All four cases return to 3400232 with
the inner call's stack and registers restored.
[Request and fork controls](../../outputs/generated-route-driver-2026-11-06/request-declaration-v28.json)

## Search results and turn legality

With both endpoint records set to their junction sides, each original
scheduler run makes 15 pops, executes 11 expansions and drains both queues.
The initial reverse-side expansion from T publishes G and H. The
independent reader follows the +20 predecessor pointer on both sides of
every original meeting and tests the resulting route against the authored
one-way arcs and forbidden turns.

| Graph | Meeting rows | Legal rows | Original selected path | Legal |
| --- | ---: | ---: | --- | --- |
| Base | 16 | 16 | A→P→G→T | Yes |
| A→P forbidden | 15 | 8 | A→P→G→T | No |
| A→P and A→D forbidden | 14 | 0 | A→P→G→T | No |

All three selected rows score 20,242. The original selector returns the
first minimum from the 20-byte meeting table and updates the forward node's
+12 pointer to the reverse node. An independent calculation checks the
winner and exact pool changes. The base run's meeting table contains both
legal paths. The edited table also contains legal A→D→H→T alternatives,
which lose to the forbidden A→P path in this profile.

The prohibited routes enter the queue before meeting selection. In the
closed first call, the expansion publishes nothing, then original
3682706 → 3676940 adds both nearby geometry entries. The original
allocator and linker give those P and D nodes an A predecessor, so both
appear as first-cycle candidates. They carry separate costs of 1,120 and
1,260 in this profile. This explains how an empty legal expansion can
produce a later illegal selected chain. Production location preparation and
settings still need to be recovered before attributing the behavior to the
head unit's normal configuration.
[Full request and selector controls](../../outputs/generated-route-driver-2026-11-06/request-declaration-v40.json)

## Scope and retained evidence

The harness supplies the two registry records, authored packed link keys,
wrapper state, cache backing, distance-reference rows, and runtime settings
and budgets. Original cache routines fill their own key words. The 256-node
pool avoids the original reclaim watermark seen in the 16-node pilot.
The fixture uses the original side-specific allocator, endpoint copier,
cache lookup and allocation, both seed constructors, search loop, original
meeting publication and final selector. Generated block lookup, context
access and locks retain their declared fixture boundaries. The earlier
class-1 prediction, four-byte copier failure, missing cache keys,
destination queue mode rejection, stack-map overlap, endpoint retry and
incomplete runs are retained. REA coverage includes 11,615 executed
locations, 11 additional static locations and 12 observed computed transfers.

Next execute original route preparation at 3394138 → 3694540 and
3394144 → 3695300, then the wrapper's 3694540 and 3707658 calls at
3395130 and 3395136. Trace which original location records and flags
enable nearby geometry entries. Compare a true source-to-destination
request and closure on the same graph with those prepared inputs.
Full route presentation, provider conversion and derived image verification
remain open.
[Request checkpoint](../../outputs/generated-route-driver-2026-11-06/manifest.json)
