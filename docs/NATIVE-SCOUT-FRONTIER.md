# Original scout frontier and candidate-slot publication

November 16, 2026. This checkpoint establishes bounded original frontier
operations and candidate-slot initialization in both firmware builds. It
continues the [short-transfer checkpoint](NATIVE-SCOUT-SHORT-TRANSFER.md).
It does not establish complete scout admission, scheduling, ownership,
reclamation, route costs or a phase exit.

## Verified operations

Each build passes 616 frontier histories / 9,010 original entry calls and 906
explicit caller transitions. An independent state model predicts every owned
non-scratch byte and return before execution. A separate source-store contract
predicts all 66,103 ordered nonstack stores and 4,974 nested original calls.
Every recorded read is checked against the source image or evolving mapped
memory; replaying the complete access stream reproduces all final memory.
Normal returns, saved registers, stack/return boundaries and guards pass.
Only the last 64 bytes of callee stack are unpredicted scratch.

The histories include:

- 208 graph-derived histories, with 804 generated nodes and at most five nodes
  per history. Inherited constructor, short-cost, parent-link and priority
  models generate the input pools; their completed native matrices are reused.
- 256 node classifications and 84 separate signed-halfword argument probes.
- 48 single-bucket and six all-bucket sequences with equal, increasing,
  decreasing and signed-extreme priorities, insertion in both orders, removal,
  priority changes, resort and draining. Both queue sides and all 24 valid
  buckets execute. There are 918 equal-priority head insertions.
- Six waiting-list histories, two interleaved-queue histories, two explicit
  wrapping-count probes, two live-reset probes and two corrupt self-cycle
  controls that take the original resort loop-error return.

Graph requests, endpoints, parent histories and queue membership are authored
inputs, not outputs of candidate selection or proof of legal travel. Neutral
geometry bases use the inherited generator; the nonneutral profile retains
the explicit bases 13/3 from the short-transfer contract. This does not generate
nonneutral geometry penalties. Signed extremes, invalid insertion-range
classifications, inconsistent counters and cyclic lists are machine probes,
not admitted map edits.

## Frontier representation and ordering

Each frontier occupies 116 bytes. Words +0 through +92 are 24 bucket heads;
+96 is the zero sentinel head. Word +100 is the waiting-list head, halfword
+104 is the queue side, +106 is preserved padding, word +108 points to the
first nonempty bucket-head slot or the sentinel, and +112 is a tracked count.
Node +32 is the frontier/waiting next pointer, distinct from parent-link +12.
Node +36 is the signed priority. Node +84 bit 20 marks queued membership and
bit 19 marks waiting membership.

Original 3672460 classifies the group from node +80 bits 19–22, category from
bits 29–31 and subbucket from bit 18. It increments the group when above seven
or when group seven has category at most two, then returns the signed-halfword
value `23 - 2*group - subbucket`. Original 3672526 performs the corresponding
arithmetic from signed-halfword arguments. Negative results are tested only
as standalone classifications. Normal insertion requires a bucket in 0–23,
a nonnull unqueued node and a matching queue side.

The first bucket is chosen by lowest head-slot address. Within a bucket,
3673100 inserts by ascending signed priority; a new equal value precedes
existing equals. This does not define one global numeric priority order
across different buckets. The special count includes group-one nodes whose
category is at most the signed-halfword threshold at `0x0c6516da`; count
changes wrap at 32 bits.

Original 3672668 clears heads, waiting head and count and sets the sentinel
pointer, returning 96. It preserves queue side and padding. Resetting a live
frontier does not clear the nodes' queued bits or free their storage. Original
3672702 peeks without writing. Pop 3672710 unlinks the first node, scans later
buckets when necessary and clears its queued bit/count contribution, while
preserving its old +32 value.

Removal 3672864 clears the queued marker before searching the computed bucket.
It handles head and interior membership; a marked but absent node returns zero
without changing heads or the special count. The histories include 16 such
absent removals. Head removal returns the frontier address; interior removal
returns the previous node. Waiting removal 3673416 clears the waiting bit and
unlinks a declared member, preserving its +32 and incoming r0. Neither operation
establishes a missing-member diagnostic service's behavior.

Resort 3673540 repairs adjacent signed-priority inversions by unlinking and
calling the original insert operation. Each nonempty bucket resets its
halfword traversal counter. More than 1,000 iterations writes error 17 at
`0x0c647c70` and takes the original early epilogue. Both self-cycle controls
return after iteration 1,001. A preexisting error value 17 does not stop normal
processing; it is not a loop condition. Normal resort returns 24. The return
register on the error path retains the source's intermediate value.

## Candidate-slot publisher

Original 3676436 has a separate 294-control / 466-operation matrix per build.
There are 405 normal returns, 37 signed-count diagnostic-entry stops and 24
invalid-mode diagnostic-entry stops. All 11,880 stores, complete mapped memory
including the exact saved-return stack word, guards, partial initialization
and callee ABI are predicted. Twenty-five signed/unsigned counter wraps and
16 generated short-packet preservation cases pass. All 95 publisher
instructions execute across this matrix.

Mode zero resets the current pointer from its base and clears the count. Mode
one advances by 152 bytes and increments a halfword count. The partial
initializer writes 26 fields, preserves other bytes and returns 148. Advancing
preserves the previous populated packet. Slots 0–40 are caller-owned in these
controls; the matrix does not establish a general capacity guarantee.

A signed count above 39 calls diagnostic 872332; invalid mode calls 1966614.
These are diagnostic-entry stops, not refusals or original returns. If the
service returns, source can fall through into initialization. Neither
diagnostic body is executed or replaced. The standard isolated-call saved
return address differs from the short-prefix caller's actual return address;
their continuous call context remains to compose.

## Evidence and next work

Together the disjoint matrices have 910 controls / 9,476 original operations
per build: 9,415 normal returns and 61 diagnostic-entry stops. Full paired
memory, register, access, branch and call records agree; only image ordinals
and explicit record paths are normalized. These are authored controls, not
vendor holdouts. No result hooks are used.

Paired source audits cover 561 distinct locations, of which 527 execute, with
62 relative branches and 62 literals across 512 retained REA captures. One
new focused capture fills source gaps; it is shared by both components.
The original discovery mistakenly included 3672794 as a separate entry; it
is the pop return delay slot followed by literal data and is excluded as a
standalone function. Both discovery and correction are retained. REA Evidence
`ev_413a54f46131ae303416318089a8b9d92b53f7e21d4010d1fdac902dd9d87540`
supplies the focused gap capture. Audits verify 1,226,405 ROM reads per build:
1,133,228 instruction fetches and 93,177 data-operand reads.

The [combined proof](../outputs/native-scout-frontier-2026-11-16/combined-verification-v1.json),
[frontier paired comparison](../outputs/native-scout-frontier-2026-11-16/paired-verification-v1.json),
[publisher paired comparison](../outputs/native-scout-frontier-2026-11-16/publication-v1/paired-verification-v1.json)
and [manifest](../outputs/native-scout-frontier-2026-11-16/manifest.json) retain
the complete models, declarations, source evidence, records and verification.
The parent is the 35,127-binding short-transfer manifest, SHA-256
`b6bb4bceb5fe4d0e72a2e8937f22416ae258a5a9e27d23b2c78f480edc75e2b2`.
Original ISO verification is inherited; no original ISO was reopened.

Next compose the actual source getter, publisher call context, candidate
admission, selection and scheduler, including required existing-node,
descendant and ownership/reclamation behavior. Generate all requests,
stored-key history and before-costs in a forward whole-scout model before
fresh route tests. Full costs 12021/866, frozen 819/853 and the retained
295/300 complete-context interpretation remain unresolved. All remaining
Phase 1–6 exits, hierarchy, entities/addresses, integrated images, both
viewers and the licensed provider conversion remain mandatory.
