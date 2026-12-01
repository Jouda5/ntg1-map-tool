# Original application queued read — October 26, 2026

V51 replaces v49's modeled application block-read helper at **2,413,876** with original request, job, provider and completion code. The frozen run passes **32 paired runtime sequences, six whole-file loads and 30 worker prefixes**: 364 recorded original calls/prefixes and **409,546 instructions**. Independent verification agrees on the complete queue objects, application context/semaphore, runtime output/guards, source pool/collection bytes and target text after cleanup.

The original, baseline and edited members all load correctly in both firmware images. The application read hook is removed. The registered lower byte driver and catalog services remain modeled, along with the declared kernel/runtime services. This closes the admitted application-read boundary; native extent/catalog decoding, registration provenance, complete lifecycle, allocation/integrity and changed-image admission remain open.

## Original instruction path

The actual application helper converts a block index and count into bytes using **2048**, then submits through coordinator **2,934,520 → wrapper 2,555,604 → request 3,296,232**. Original stat/provider metadata remains the v49-generated reference, not a supplied query result.

The coordinator obtains manager **2,554,552**, which runs original constructor **2,554,612** on its cold path. Its controller constructor **3,295,204** builds eight 64-byte file-job slots, an alternate slot and synchronization state. Mode construction and the original setter run too. Mode **6**, whose retained label is `standard_navcd`, is an explicit runtime input; the hardware producer of that readiness state is not reconstructed.

Original request fill **3,536,664** stores the channel, complete 20-byte provider reference, byte offset, destination, requested count and callback/context. It marks the slot pending, selects the file backend and increments the outstanding count. The application wrapper supplies its original completion callback **2,567,984** and semaphore context.

The worker follows **2,554,790 → selector 3,295,994 → file job 3,536,804**. Its read goes through generic provider forwarding **2,556,506**, the actual provider method **2,558,592**, original reference translation **2,556,844**, and the registered lower driver's method at **+44**. The lower reference is `[driver, generation, identity, 0, 0]`; the fixture supplies only this leaf's byte-source behavior. It does not supply a job or application result.

The actual worker stores the resulting state/error, invokes original callback dispatcher **3,294,864** and decrements the outstanding count through **3,295,924**. Original polling **2,934,800 → 2,555,740 → 3,296,944** returns the job state and writes its separate result word. The actual application completion branch consumes those values.

## Admitted effects and controls

| Case | Original behavior in the declared profile |
|---|---|
| Ordinary request | Pending state 1; worker success produces state 4 and result 0. |
| Lower error −19 | Worker produces state 5 and result −19, preserving unwritten destination bytes. |
| Stale provider generation | Original translation returns −101 before any lower byte-driver call; worker records state 5/result −101. |
| Busy slot | A second submission returns −1 and preserves the pending queue object. |
| Not-ready mode 0 | Submission returns −101 without enqueueing a job. |
| Null metadata/destination | Submission returns −21 but **still increments the outstanding count**; the slot is not filled. This partial failure is retained. |
| Zero application block count | Returns 0 before queue/semaphore work. |
| EOF/cross-EOF/partial delivery | The modeled lower driver provides the declared bytes and status; original job/provider/poll code propagates that status. This does not establish native filesystem EOF policy. |
| Channels 0, 1 and 7 | Original slot arithmetic/selection and independent complete object predictions agree. Other device/alternate-worker profiles remain outside this matrix. |

Sixteen runtime profiles exercise these effects in both images. The complete **16,400-byte** destination/guards are checked, including every unchanged byte. Synthetic bytes are `abcdefghijkl`; no reserved source body is used to select a rule.

The three whole members are rebuilt in memory from the previously retained source and saved ZE variants. Actual whole-file allocation, provider/stat, queued read, trimming, publication, cleanup and getter/text paths run unchanged. Independent raw frame/text parsing and pool/collection models verify complete backing bytes and both ZE/MMI pointers. The edited target remains readable after temporary-view cleanup. No changed member, container or ISO is exported.

## Explicit scheduling and runtime boundary

The harness uses a second CPU register/stack context sharing the declared memory. Before the original application poll, it runs the actual worker through **2,554,988**, immediately after a real job/callback/count decrement, then pauses it. This is an explicit cooperative scheduling boundary. It is neither the worker's return nor a hardware scheduling observation. Pending/busy states are tested separately; arbitrary interleavings and deferred completion/wait paths are not claimed.

Stable mutex/critical-section primitives, exit registration, monotonic clock and semaphore identity/signaling are declared services. The original code creates/stores its semaphore and queue fields. Existing process registration, application/cancel inputs and absence of an active navigation-database context are explicit runtime inputs. Required outer initialization, warm replacement, alternate job execution and full worker termination still need their own evidence where the operation depends on them.

## Verification and retained history

[The execution contract](../../outputs/rea-queued-read-2026-10-24/execution-contract.json) freezes **251 inputs** and **127 retained REA captures** before the source matrix. The study began October 24 and completed this checkpoint October 26; the artifact directory retains its original date.

[Independent verification](../../outputs/rea-queued-read-2026-10-24/independent-verification.json) checks all declared runtime/source cases, **4,596 executed PCs, 434 relative branches and 444 literals** against retained bytes in both decoded images. [The independent model](../../work/queued_read_model.py) and [verifier](../../work/verify_queued_read.py) import neither the execution harness nor the SH engine. Existing independently expressed pool, provider and raw-text models are reused.

Ten [operation tests](../../work/test_rea_queued_read.py) pass. Six [report tests](../../work/test_queued_read_report.py) refuse **31 deliberate corruptions**, including queue state, lower byte-source/reference, partial failure, worker boundary, source backing/collection/text and overclaimed admission changes. [The operation audit](../../outputs/rea-queued-read-2026-10-24/operation-audit.json) checks frozen input/import boundaries; the shared instruction engine is unchanged.

Pre-matrix failures remain retained: [first request prototype](../../outputs/rea-queued-read-2026-10-24/prototype-attempt-1.json) stopped at an omitted, already captured mode getter; [first application prototype](../../outputs/rea-queued-read-2026-10-24/application-prototype-1.json) identified the missing application preflight-state routine. Both executable ranges were then admitted explicitly. [The negative-control failure](../../outputs/rea-queued-read-2026-10-24/negative-preflight-effects.json) disproved the initial unchanged-queue expectation for null arguments; original test/model snapshots are preserved. The canonical execution and independent verification subsequently passed without a source rerun or post-matrix rule change.

[The canonical report](../../outputs/rea-queued-read-2026-10-24/source-trial/report.json) includes each original record, worker prefix, source byte result and complete state prediction target. Complete REA results, scope extensions, static listings and successful/failed preflights remain alongside it. Source ISOs, reserve/POI exposure and earlier frozen studies are unchanged; no checksum scoring occurred.

## Next implementation work

Follow the actual producer of the registered lower driver and its +44 byte-read method. Establish its native metadata/catalog/extent mapping and the registration/lifecycle inputs required by this controlled operation; do not invent an adapter between this interface and the separate FLDB member object. Reuse v49/v51 application/provider behavior and [v50 FLDB control](REA-FLDB-MEMBER-CONTROL.md) rather than repeating them.

Then close the exact rename's remaining source-copy allocation, affected length/integrity and image/both-viewer gates. New-road relationship/travel and quantity generation, road hierarchy, required names/addresses and provider import remain mandatory parts of the implementation plan. No phase exit or general encoder admission follows from this bounded read contract.
