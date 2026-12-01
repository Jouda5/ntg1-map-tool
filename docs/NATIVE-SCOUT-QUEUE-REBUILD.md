# Original queue rebuild, registry flag and node disposal

November 17, 2026. The complete original 3673732 queue-rebuild body, its
3692964 registry-bit lookup and 3705424 disposal wrapper now have paired
native evidence for the declared owned, terminating profile. This continues
the [meeting recorder checkpoint](NATIVE-SCOUT-MEETING-RECORDER.md). The two
rebuild calls made inside that recorder still need to be composed in their
actual caller context.

## Validated execution and reuse

Each build's final data set covers 711 controls / 5,087 original calls:
484 complete rebuilds, 4,376 post-rebuild pops, 48 standalone registry-bit
lookups and 179 standalone disposal wrappers. There are 133,842 exact ordered
nonstack/temporary-queue writes and 38,308 nested calls. Complete owned
non-scratch state and guards, the full 116-byte temporary queues, copy and
allocator entry snapshots/stack arguments, original returns, callee ABI and
full memory-access replay pass. Both builds' complete native records agree.

The controls comprise 208 generated graph fixtures, 48 lookup/cache controls,
96 all-bucket histories, 100 initial threshold probes, 135 disposal cases,
36 defer/requeue cases, six parent-level cases, two log-boundary probes and
80 supplementary threshold-field controls. Generated graph route nodes come
from the inherited constructor/link/short-cost models; those native matrices
are reused, not newly executed. Initial registry/policy records, queues,
configuration, auxiliary contents and qualifying ownership are caller inputs.
Raw fields, counters and capacity probes do not admit map edits or establish
legal travel.

V3 reuses 719 original calls per build: 256 completed V2 controls and the
normally returned rebuild in control 256. It executes 4,368 missing/new calls,
including that control's remaining pops, the unfinished original cases and
80 additional controls. The checker verifies every retained record against
the corrected independent model and verifies its original identity. No
native before-cost or helper result chooses a prediction. Restoring the
actual completed rebuild state only continues its remaining original pops;
the expected states are generated separately. Reuse is corroboration, not
fresh execution or a vendor holdout.

## Registry bit and pruning threshold

3692964 returns **bit 21 of word +8 of the first kind-0 registry record**.
It checks two cache entries before original cold lookup 3690176, which updates
rotation, the link pointer and the found/sentinel entry. Missing records use
the owned sentinel. This is a bit result, not a returned record pointer.
The compiled bit's producer and map semantics remain open.

The rebuild derives a key from node working word +24, with endpoint bit 12
of flags +80 and the polarity byte at 0xc6578b4. This is distinct from the
node's registered identity and first stored key. Before any reprioritization,
groups 7/8 compare signed old priority +36 against **signed node +88**; other
groups test the old priority's sign. The upper flag field, signed input group
and byte/mask exemption also control whether the bit lookup occurs. A zero
bit sends the node to disposal; it does not guarantee that protected/root
storage will be freed.

The initial model incorrectly read +56 for the special-group comparison.
At 3673874 and 3781358 the base is node +64, so displacement 0x18 means +88.
The first larger bucket case exposed this error. V3 corrects both rebuild and
route-to-placeholder conversion; all 631 original control specifications
remain unchanged. Eighty new cases vary +88 independently from +56, including
signed extremes. The old [source prose](../outputs/native-scout-queue-rebuild-2026-11-17/findings-v1.md)
and initial model remain preserved; the [correction](../outputs/native-scout-queue-rebuild-2026-11-17/findings-v2.md)
supersedes their +56 interpretation. Neither field's complete upstream
production is inferred from this consumer experiment.

## Queue contents and ownership changes

3673732 saves the active queue global, selects the input queue and initializes
a temporary queue through the established original 3672668. It drains all
24 source buckets, unlinks each node, clears its queued marker and zeroes
its queue-next pointer. Kept nodes run original priority 3701428 and insertion
3673100 into the temporary queue. Source waiting-list nodes have their waiting
marker cleared, then are reprioritized and inserted without the bucket
lookup decision. All original pop sequences are predicted afterward.

The source +104 side halfword is retained. The temporary +106/+107 bytes
come from the declared stack, replacing the destination's old padding.
Original 651408/665124 copies all 116 bytes using 29 predicted, ordered word
stores through its computed-jump loop. The caller then relocates the +108
internal pointer and restores the old active global. Original return r0 is
the destination queue address. Passive observations check the complete copy
payload before its original execution; no result hook supplies copied bytes.

3705424 repeatedly calls 3705456, using mode one for a returned parent. It
can retain a protected/root node, defer it by reclassifying/requeueing, or
unregister and convert/free it. The validated data set has 1,807 disposed
route nodes and 1,807 conversion attempts, including 747 empty auxiliary-pool
results. All route/auxiliary free-list writes and cache/registry effects pass.
The native empty-pool return is zero; it is not replaced by a chosen record.

A disposed node's own child list is required here to contain owned 44-byte
kind-2 placeholders when original 3706774 clears it. Original 3781032 frees
302 such records in the data set, including newly created placeholders,
and can publish 24-byte kind-3 registry records before returning their slots.
The log-capacity probes distinguish indices 8,999 and 9,000. They are machine
states, not evidence that all preceding log records or a whole application
lifetime were generated.

Original 3781244 can allocate a replacement kind-2 record from a route's
first stored key, index/flags, incoming cost words and metadata. Original
3706510 replaces the child in its parent's list; the zero-allocation path
uses 3706396 to unlink it and mark its old tag. Parent continuation is blocked
by current/marked/queued parents or remaining active route children. Thus
148-byte active route siblings and 44-byte placeholders are not freed
interchangeably. The outer scheduler must establish these ownership
conditions; this contract does not prove that generation or lifecycle.

GC/mode/flag branches can instead remove a queued/waiting node, change its
group and reinsert it. These standalone paths are checked in valid owned
queues. No source cycle/refusal rule is invented: acyclic registry/parent/
waiting chains and terminating rebuild histories are explicit caller
preconditions. Diagnostics stop at original service entries, and none was
needed by these successful controls. Diagnostic bodies are not hooked or
executed. Callee scratch is bounded/replayed but not independently
byte-predicted, except for all 116 temporary queue bytes.

## Preserved failures and source evidence

V1 omitted the original copy routine's shared return 665684/665686. Both
first partial runs remain retained. V2 adds that already captured and paired
tail; it completed 256 controls before the +88 model failure. The normally
returned rebuild in that failed control remains unchanged and now matches
the corrected prediction. No earlier failure or source was overwritten.
Use `work/run_native_scout_queue_rebuild_v3.py`,
`work/verify_native_scout_queue_rebuild_v3.py` and
`work/audit_native_scout_queue_rebuild_v3.py`, with
`work/native_scout_queue_rebuild_model_v2.py` and
`work/native_scout_rebuild_controls_v2.py`. Preserve preceding versions.

Source audits check 1,691 paired locations / 1,448 executed locations across
518 retained complete REA captures. Three new dependency captures add
86 missing instructions and 72 literal bytes; the earlier rebuild study's
capture is reused. Each build has 2,978,411 verified immutable ROM reads:
2,757,749 instruction fetches and 220,662 data operands. Another 5,889 mutable
overlay reads are counted separately. Static-only locations are not execution.
All paired native/proof/source fields agree; only image ordinals and explicit
record paths are normalized.

See the [V3 declaration](../outputs/native-scout-queue-rebuild-2026-11-17/native-declaration-v3.json),
[V3 verification](../outputs/native-scout-queue-rebuild-2026-11-17/native-verification-0-v3.json),
[paired comparison](../outputs/native-scout-queue-rebuild-2026-11-17/paired-verification-v3.json)
and [manifest](../outputs/native-scout-queue-rebuild-2026-11-17/manifest.json).
The parent has 39,970 bindings and SHA-256
`fe0e84b230445fbda7544e8625f2e3f42aeeaf13a7308c71364b6c558232b636`.
Original ISO verification is inherited; no original ISO was reopened.

Next compose both real rebuild calls inside the meeting recorder, close the
required +88/registry-bit producers and early/mixed-registry candidate gates,
then generate actual source-view/publisher requests, append/fresh decisions,
selection/scheduling and required ownership/descendant effects. Predict the
complete scout before new route tests or shortcut repair. Full 12021/866,
frozen 819/853 and complete-context 295/300 interpretation remain unresolved.
All Phase 1–6 exits and the licensed provider/derived-image deliverables remain
required. The full implementation goal is active and unfinished.
