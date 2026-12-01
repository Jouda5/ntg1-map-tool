# Generated turn restrictions in node pairs

November 7, 2026. Both original firmware builds now select legal routes
through the generated forward-only network when the writer emits both
the short turn records and the matching ordinary node pairs. The test
also establishes a zero-meeting scheduler return when both fork turns
are prohibited. [Previous route preparation](GENERATED-ROUTE-PREPARATION.md)

## Physical fields and original reader

For a forbidden arrival→departure, the bounded writer stores the
departure's physical incidence ordinal in the high nibble and the
arrival's ordinal in the low nibble. It uses the extended compact node
coordinate form and adds an FF terminator when the count is odd. The
writer updates node backlinks, both ends of each physical link, every
local reference and frame padding. The original positions and short
permissions are checked independently by the raw scanner and the
Python and Swift frame readers.

The first geometry reader follows 3679518 → 2378132 → 2377864 →
2373724. For each ordinary pair, it compares the two nibbles to the
current physical incidence. In the tested flag profile, a match in the
low nibble causes 2375204 to clear bit 31 in the high-nibble candidate.
A match in the high nibble causes 2375290 to clear bit 15 in the
low-nibble candidate. The returned geometry records retain both changes.
The respective forward and reverse admission branches read those bits
before the later 3676940 cost predicate. The paired traces capture the
vector byte reads, original field writes, complete slots and live queued
predecessors. The later reader still passes the nonempty pair bytes to
the cost predicate for candidates that reach it.

## Replay results

| Profile | Serialized pairs | First turn-aware slots | First geometry commits | Legal meetings | Selection |
|---|---|---|---|---:|---|
| Forbid A→P, opposite encoding | 01 | D | P, D | 8 of 15 | A→P→G→T, forbidden |
| Forbid A→P | 10 | D | D | 8 of 8 | A→D→H→T |
| Forbid A→P and A→D | 10 20 | Empty | Empty | 0 of 0 | Scheduler returned with no meeting |
| Shuffled incidences, forbid A→D | 01 | P | P | 8 of 8 | A→P→G→T |
| Interior junction, forbid P→G | 10 | P, D | P, D | 8 of 8 | A→D→H→T |
| Close both turns, P category 7, empty pairs | Empty | Empty | D | 0 of 7 | A→D→H→T, forbidden |
| Close both turns, P link marked closed, empty pairs | Empty | Empty | P, D | Six partial meetings | Stopped on settings read |

The two holdouts change physical incidence order and restriction
placement. Both use the semantic writer, which derives both serialized
representations from an authored movement. In the interior case,
the trace shows the P→G geometry bit change at the later junction
and the corresponding G→P change on the other search side.

The zero-meeting closure returns after one pop with the forward queue
empty and the destination seed still queued. The prior harness called
the selector with the empty table and stopped on its read at 3676214.
The verified closure stops at the scheduler's original return. The
enclosing application no-route path remains open. The closed-link
attribute independently fails to prevent the first P commit and
later reaches a read of `0xc64641c` in the delay slot at 3696728.
That settings object's source and the full link-access profile remain open.

## Verification scope

Seven paired controls produce 14 reports. Seven standalone frames
agree across the independent readers. The audit checks 12,415 paired
firmware code locations. Retained results include the new helper
admission stop, the initial cost-only prediction, the empty selector
fault and the queue-state verifier correction. The writer supports
one restricted junction and forward-only stored links in this profile.
Provider conversion, derived-image viewer acceptance and the other
implementation phase exits remain open.
[Independent report](../../outputs/generated-route-node-pairs-2026-11-06/verification-v2.json)
