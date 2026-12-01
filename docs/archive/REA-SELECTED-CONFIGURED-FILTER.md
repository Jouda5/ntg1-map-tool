# Configured filters in selected-road consumption — November 3, 2026

The original selected-relationship path now consumes an originally initialized
nonempty filter collection, with its missing current-road scratch input filled
by original firmware. **All 262 declared cases / 524 paired-image runs pass**
the corrected independent complete-state model: 488 accept and 36 reject.
Another **96 paired wrapper controls / 192 runs** validate penalty arithmetic.
The initial model's omitted penalty stores and failed verification are retained.

This is a bounded source-consumer composition. It does not generate map fields,
recover vendor configuration defaults, execute the whole outer routing function,
or establish complete legal-travel semantics. No member or ISO was written.

## Missing caller input resolved

The earlier [empty-filter study](REA-SELECTED-RELATIONSHIP.md) never needed the
current-road operand passed to predicates. Static caller inspection showed that
this operand is a separate stack buffer, not the current object's stored copy.
Original prefix **3778942–3778982**, including **3778976 → 2166072**, fills a
68-byte current geometry record at stack +644. The filter receives its +12
subrecord. The zero quantity request leaves its quantity tail zero, unlike the
earlier current-object materialization with request 24.

The experiment explicitly enables ATTRIBUTE word 461 bit 6 and clears bit 12,
selecting the prefix's successful endpoint-0 branch. It stops at **3778984**.
The two relationship rows remain supplied by the prior original-reader study;
their endpoint bit is an explicit diagnostic input. Subsequent outer row
acquisition, full function entry and untested prefix branches are not claimed.
Twenty separate original-reader references check current, scratch and target
materialization. This is not a new independent packed-vector decoder.

Actual collection arguments and ownership now agree with the static caller:

| Item | Original caller location |
|---|---|
| Current predicate operand | Stack +656, inside the separate current geometry record |
| Target predicate operand | Target object +64 |
| Incoming mask | Current object +144 |
| Result mask | Target object +142 |
| Penalty output | Target object +144 |
| Direction | Original inversion flag passed through wrapper 3411352 |

## Configured decision and cost ownership

Original **3410748 → 3408196** creates/configures the collection before
selection. The [direct filter contract](REA-TRAVEL-FILTER-RUNTIME.md) supplies
the independent predicate/state model; no predicate, target or acceptance result
is hooked. External weights/settings remain explicit synthetic runtime inputs.
Prior cache/context/vector/locking/copy and registration/diagnostic service
boundaries remain declared.

Controls cover both source target rows, both target endpoints, inversion,
incoming masks 0/1, disabled filters, `m` modes 1/2/3, `f` mode 1 and all-filter
modes 1/2/3. An ATTRIBUTE bit-10 control changes the `m` predicate's result.
Other predicate fields remain source-derived; this study does not force all
predicates true by altering materialized outputs. Bypass, selector-3 and upper
category controls check when the collection is skipped. It is reached in 514
of the 524 runs.

The first model matched collection state and decisions but omitted two original
caller effects. Wrapper **3411390–3411414** writes:

`penalty = (quantity × first_accumulator + second_accumulator) mod 2^32`

Here quantity is the caller's row word +12 when nonzero; otherwise the wrapper
uses `u32(target_operand +44)`, the materialized scalar. On the supported
accepted class-7 path, **3778384–3778392** adds that penalty to target +20.
On filter rejection, the penalty and output mask have already been written,
but the accepted-object fields are not completed. These are observed runtime
cost operations, not a rule for generating stored path quantities.

The separately declared wrapper controls cover quantities 0, 1, 2 and
`0xffffffff`, fallback scalars 0, 7 and `0x80000001`, small/high weight pairs,
hit transitions and incoming masks. They distinguish zero fallback, both
accumulator contributions, multiplication/addition and wrapping. Rechecking
the exposed source cases with model v2 is corroboration, not held-out validation.

## Verification and preserved failure

The [initial verification](../../outputs/rea-selected-configured-filter-2026-11-02/v1/verification.json)
remains failed, with the original model and source snapshots intact. The
[correction declaration](../../outputs/rea-selected-configured-filter-2026-11-02/model-v2-declaration.json)
states the instruction-derived correction before the new arithmetic controls.

- [Corrected verification](../../outputs/rea-selected-configured-filter-2026-11-02/v1/verification-v2.json):
  all 524 runs agree on decisions, complete 512-byte target/filter objects,
  complete current object, constructor/global state, operand/mask ownership,
  original dispatch and side effects; both images' recorded results agree.
- [Wrapper verification](../../outputs/rea-selected-configured-filter-2026-11-02/wrapper-verification.json):
  all 192 synthetic runs pass complete filter state and penalty checks.
- [Input verification](../../outputs/rea-selected-configured-filter-2026-11-02/source-input-verification.json):
  all 524 runs match their declared source row, firmware image, current/target
  keys, endpoint and ATTRIBUTE-only control; all 20 reader references are used.
- [Instruction audit](../../outputs/rea-selected-configured-filter-2026-11-02/instruction-audit.json):
  3,179 executed locations, 540 branches and 283 literal ranges match retained
  REA/source evidence, including the original scratch producer and wrapper.
- [Report controls](../../outputs/rea-selected-configured-filter-2026-11-02/report-controls.log):
  all 16 checks pass, including detection of omitted penalty/final-cost stores,
  incorrect masks/operands, changed state/guards and the retained initial failure.

New scratch evidence IDs are
`ev_9a7682a9567daf184d755fa2e8b4f6477797da872377369861dacf82a66c7d7d`
and `ev_05f209d08912b409fd11a0c636de4c29f9a96e691f2c0512744b4142577a108d`.
The audit lists all reused records and their exact paths. Instruction identity,
branch/literal checks and harness execution do not prove full device behavior.

## Next dependency

The empty-filter/uninitialized-predicate and current-scratch boundaries are
resolved for this declared composition. Do not repeat these matrices. Next
trace who supplies initializer 3410748's settings pointer and who writes the
external weight pairs; trace each predicate's map-field provenance from original
reader/metadata stores. Distinguish runtime/user policy from compiler-assigned
road attributes. Require independent semantic/generation evidence before using
these observations to emit new travel rules. Quantity generation, hierarchy,
remaining name/address generation, general writer operations and provider
conversion remain open; POIs and hardware acceptance remain deferred.
