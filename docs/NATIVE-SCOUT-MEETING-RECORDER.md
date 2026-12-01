# Original meeting recorder and full-table compaction

November 17, 2026. Original 3675254 now passes independent paired validation
for normal recording, original 3675036 full-table compaction and explicit
queue/diagnostic entry boundaries. It continues the
[full append checkpoint](NATIVE-SCOUT-NODE-APPEND.md). Qualified meeting pairs
and the complete scout's request/selection history remain to be generated.

## Executed controls and effects

Each firmware build passes 574 authored controls / 959 original recorder
calls: 913 normal returns, 18 negative-total diagnostic-entry stops, 11
full-table first-diagnostic-service stops, nine queue-rebuild entry stops
and eight invalid-level diagnostic-entry stops. All 24,177 ordered nonstack
stores, complete owned non-scratch state and guards, nested call arguments,
original normal returns/callee ABI and full source memory replay pass.
Generated state carries between repeated calls; no native cost, selected key
or before-node state supplies its prediction.

The controls comprise 312 graph-node histories, 56 level-penalty probes,
16 signed best-score probes, 64 cost-field discriminators, 45 mark-chain
histories, six prepopulated-table histories, 56 full-table controls, nine
queue boundaries, eight invalid-level controls and two alias/cycle controls.
Graph nodes are generated through the frozen constructor/append models;
those native matrices are reused rather than executed again. Physical
requests and a supplied meeting pair do not prove meeting qualification or
legal travel. Raw flags, cycles, counts and signed arithmetic probes are
machine states, not admitted map edits.

## Which costs the original recorder consumes

The local row cost is, with 32-bit wrapping:

`adjusted transfer + current[40] + opposite[44] + up penalty + down penalty`.

The total additionally adds both canonical nodes' words +60 and +64. Changes
to opposite accumulated +40 or current initial +44 alone do not change the
cost; changes to their consumed counterparts do. This joins the append
finding that own +40 grows while initial +44 stays fixed. It does not yet
predict a complete scout's selected nodes or full totals 12021/866.

Queue-side bit 10 of the current node chooses canonical first/second order.
The recorder retains the current key count and forces the opposite count to
one. Let `d = second byte[18] - first byte[18] + 1`. For positive d the first
penalty is `d * up`; for negative d the second is `(-d - 1) * down`.
Products wrap to 32 bits. Difference -1 therefore contributes no down
penalty. Zero products increment the halfword zero-penalty counter, including
when nonzero coefficients/differences wrap their products to zero.

Original 2250876 clears one local mask byte. The two level ranges read signed
halfwords through original 3708768, then original 2251032 sets bits 0–7.
Three adjacent stack bytes are left unchanged and copied into each 20-byte
table row. The checker predicts these bytes from declared stack input;
it does not assume zero padding. Exact original copy arguments and its five
reverse-ordered word stores are checked.

Ancestor marking starts at the current predecessor, then at the opposite
node. Null, nonzero tag byte or an existing mark stops each chain; writes
also terminate repeated/cyclic histories. The mark counter adds 1, 3, 10 or
40 for at most 3, 10, 29 or more new marks, with wrapping. Normal recording
also sets the two canonical nodes' mark/meeting bits when their tags allow.
The best total changes only when its signed old value is nonpositive or the
new signed total is strictly smaller; normal return is one either way.

## Full table and service boundaries

The original full-table compactor executes 80 passes and 435 row moves per
build. It compares signed row totals against wrapping `best + margin`, where
the initial margin is arithmetic `best >> 3`. Expensive tail rows decrement
the count; an expensive earlier row can be replaced by the retained tail.
The original 20-byte copy and every count/store/order effect are predicted.
After each scan the margin halves; scanning stops after at least 50 removals
or a nonpositive next margin. Controls reach seven passes and distinguish
signed thresholds, ties, tail deletions, front replacements and unchanged
full tables. Old slots beyond the new count remain unchanged unless copied
over by the original code.

A still-full table stops at original service 3393162 entry, before its
logging continuation. This is not an outer return or a validated capacity
refusal. Negative totals stop at 872332 entry after marking, row publication
and counter changes, before best-score handling. Invalid level selectors stop
inside 2251032 at 1999844 entry with exact diagnostic arguments and stack.
No diagnostic body or result hook is used.

If the priority gate is zero and either node has +84 bit 29, the recorder
first marks the gate and calls queue rebuild 3673732. Nine controls verify
the ancestor marks, gate write, original arguments and partial state at that
entry; the mark counter and recording have not run. Its body remains a
separate integration boundary. A nonzero gate allows the already-set cap
flags through normal recording. Callee scratch is bounded to 80 bytes and
fully replayed, but not independently byte-predicted.

The new [queue-rebuild source study](../outputs/native-scout-queue-rebuild-2026-11-17/findings-v1.md)
checks 171 paired locations / 16 branches / 20 literals and identifies actual
initialization, priority, insertion, lookup 3692964, disposal 3705424, waiting
drain, 116-byte copy-back and internal-pointer relocation. It is static only.
The lookup/disposal and complete rebuild must be validated and composed into
both meeting calls; a source capture is not execution.

## Evidence, correction and remaining work

V1 execution completed all controls, but its independent checker counted
instruction fetches at getter instruction 3708782 together with that
instruction's level-table operand. V2 separates the fetch and operand.
The original checker, declaration, both exact failures and the correction
declaration remain preserved. Models, controls and native records did not
change and no native rerun was needed. Use
`work/verify_native_scout_meeting_v2.py` and
`work/audit_native_scout_meeting_v2.py`; preserve V1.

Source audits check 614 paired locations, of which 493 execute, with the
retained 514 complete REA captures. No new recorder capture was necessary.
Each build has 1,192,867 verified immutable ROM reads: 1,124,878 instruction
fetches and 67,989 data operands, with no runtime overlays. The separate queue
study adds one new capture. Complete paired memory/access/register/branch/
call records and all proof/source fields agree; only image ordinals and
explicit paths are normalized. These authored controls are not vendor
holdouts. Caller-owned preexisting rows, levels/configuration, adjusted
transfer and qualified pair remain explicit inputs.

See the [declaration](../outputs/native-scout-meeting-recorder-2026-11-17/native-declaration-v1.json),
[V2 correction](../outputs/native-scout-meeting-recorder-2026-11-17/verification-correction-v2.json),
[verification](../outputs/native-scout-meeting-recorder-2026-11-17/native-verification-0-v2.json),
[paired comparison](../outputs/native-scout-meeting-recorder-2026-11-17/paired-verification-v2.json)
and [manifest](../outputs/native-scout-meeting-recorder-2026-11-17/manifest.json).
The parent append manifest has 38,793 bindings and SHA-256
`7b74a81e6dab4f395acb8b42e667527ffa9af4e3153f95e16e56bfaeb44c691d`.
Original ISO verification is inherited; no original ISO was reopened.

Next validate the shared lookup/disposal and full queue rebuild, early
candidate screen and mixed-registry gates, then compose actual admission,
source-view/publisher requests, append/fresh commits, scheduling and required
ownership/descendant effects. Predict the full scout before new route tests
or shortcut repair. Full 12021/866, frozen 819/853 and complete-context
295/300 interpretation remain unresolved. All Phase 1–6 exits and the
licensed provider/derived-image deliverables remain required; the full goal
is unfinished.
