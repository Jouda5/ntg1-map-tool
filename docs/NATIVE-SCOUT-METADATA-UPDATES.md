# Original threshold, class and association updates

November 17, 2026. Original 3403128 and 3404640 now execute against independent
forward predictions on both firmware builds. This validates the conditional
node +88 writer and finite association protocol needed by reparenting. The full
3705176 update, 3705912 relink and 3703388 descendant composition remain open.

Each build passes 889 controls / 3,762 original calls: 1,152 threshold/class
updates, 626 association calls and 1,984 final queue pops. All return normally
with predicted values and preserved callee registers, SP and PR. Full owned
non-scratch state/guards/caller stack, 8,465 ordered nonstack writes, 1,644
nested calls and complete source-memory replay pass. Repeated calls and queue
drains carry actual state without host changes. Both complete native sets and
all proof/source fields agree after only top-level image ordinal and explicit
record-path normalization. No native failure or rerun occurred.

There are 576 threshold/class fixtures and 313 association fixtures. Original
execution produces 268 net node88 changes, 160 queue reinsertions and 36 current-
reopen writes. The association calls insert 73 records, find 491 existing
records and return one 46 times with an unmatched full table. The table and its
count are unchanged in those full cases, although the earlier flag15 update
still occurs. There is no allocation or copy helper in this matrix.

Source audits verify all 665 executed locations from 523 retained REA captures,
with no new capture for this matrix. The larger 3,646-location reservation also
retains unexecuted updater/descendant/earlier lookup source. Each build has
959,359 checked immutable ROM reads: 862,713 instruction fetches and 96,646
operands. There are no mutable ROM-overlay reads in these executions.

## Threshold/class behavior

3403128 distinguishes a signed-16 positive level argument from its threshold
argument: a positive level bypasses the supplied limit. Otherwise a positive
signed-32 limit is used directly; nonpositive limit/level inputs derive state
from the predecessor's class, signed priority36/threshold88 and word136. Parent
groups7/8 can propagate88 when signed priority36 is below signed88. Signed
boundaries, equality, full-width argument truncation and repeated calls are
explicitly controlled. Upstream argument and predecessor-input generation are
not thereby closed.

The routine can promote runtime class to5 or7, remove queued/waiting membership,
recompute priority and reinsert, or mark current for reopening. Existing class7
and the class5 level-only path have distinct preservation behavior. Class7
promotion first clears88. The later signed-maximum store3403506 can raise88 and
clear word136; otherwise word136 can increase. Nonpositive signed word134 is
normalized to zero. Exact source order, including class/priority/queue changes
before the final metadata stores, is checked. Original return136 is an offset
value, not an admission boolean.

These native results qualify a concrete later88 producer under declared inputs.
The constructor's fresh zero88 and its bounded fresh-link/append preservation
contracts remain valid. Existing-node and metadata paths must use their actual
producer; neither a universal zero rule nor fitted thresholds are established.
Runtime class promotion is not a map hierarchy/class generator.

## Association protocol

3404640 first checks its signed global gates and the existing node's predecessor
tag. It copies flag15 from subject to existing, except index200 clears that
flag and permits a null subject. The first matching table key at record+4
retains its subject/index/metadata and can increase only signed threshold+8.
New records contain subject, existing, threshold, signed-16 index and unsigned
low16 metadata, and mark nonnull subject/existing flag17.

The owned table has 100 distinct-key slots. Count99 can insert the last row;
count100 can return one without inserting. Return one is therefore not proof
of a newly published association. Controls cover new and existing entries,
early failures, flag copying/clearing, null subject/index200, signed threshold
ordering, metadata truncation and repeated calls. Counts outside the owned
0..100 table profile are not admitted or interpreted as original refusals.

## Scope and next composition

The fixtures are authored route/queue/metadata/table probes. Parent class,
priority,88/136, configuration, current publication and caller inputs remain
explicit boundaries. Raw current-with-membership cases test a source guard;
they do not establish the enclosing held-current invariant. Distinct owned
association keys and mapped route/auxiliary/configuration bytes are preserved.
These controls are not compiler-produced legal road graphs or vendor holdouts.
Callee scratch is bounded to256 bytes belowSP and replayed, not independently
byte-predicted. Caller stack inputs are initialized once and remain intact.

Compose these functions into actual reparenting and typed descendant updates,
reusing the [comparison and registry-gate checkpoint](NATIVE-SCOUT-REGISTRY-ADMISSION.md).
The expanded next source study identifies child-membership3701928 and the
619-instruction route-from-auxiliary routine3701966. The latter includes a
free-pool reserve gate and original public-view acquisition, so its outputs
must not be supplied as stubs. Original frontier resort3673540 has inherited
standalone evidence but still needs its effects in the new caller frame.

Close required old-parent detachment/replacement/disposal, descendant ownership,
original source/view/publisher production and actual append/fresh choices before
new full-cost route tests or shortcut repair. Full12021/866,819/853 and complete-
context295/300 interpretation remain unresolved. Every remaining Phase1–6 exit,
licensed provider conversion and independently checked derived image in both
viewers remain mandatory. The1,059 stopped runtime-sum fits remain closed; these
runtime state producers do not supply a quantity serializer/compiler-input rule.
POIs and hardware acceptance remain deferred.

Evidence: `outputs/native-scout-metadata-2026-11-17/` contains the prospective
declaration, native/proof/source/pair records, `manifest-v1.json` and its
verification. All preceding frozen evidence and original images are preserved.
