# Whole-file name loading through the original core

October 23, 2026, v48. This replaces the caller-supplied ZE/MMI window from [v46](REA-NAME-BUFFER-LIFETIME.md) with whole-file ingestion through original core **2,425,148**, using the actual internal temporary descriptor created by [v47 pool setup](REA-NAME-POOL-BOOTSTRAP.md). The application filesystem's stat and block-read helpers remain explicitly modeled services. This is not native filesystem acquisition, full initialization or image admission.

All three saved Vatican members pass in both decoded firmware images: **six whole-file core entries, 30 top-level calls, six post-cleanup target-name probes and six pool-prefix runs / 114,828 instructions**. The [independent verifier](../../work/verify_name_file_loader.py) predicts complete request/descriptor states, the entire 65,536-byte backing interval, the entire 2,905-row collection, file/frame hashes and the target text from raw bytes. All **166 frozen execution inputs** remain unchanged. Retained REA evidence covers **2,252 executed offsets, 255 relative branches and 203 literals**.

## Implemented operation

The [execution contract](../../outputs/rea-name-file-loader-2026-10-23/execution-contract.json) pins the original, baseline and edited whole-member layouts. The runtime profile supplies the already established root/collection fields and runtime partition table; it runs the original pool-setup prefix. The source view is the actual descriptor at partition start + **`0x3980`**, with its original provider/identifier bytes. It is not the separately supplied descriptor used by the earlier pool probe.

The original request constructor receives physical namespace **2904**, level 1, group 0 and mask `0x80`. The file core receives that request as its callback context, the actual section wrapper at **2,155,272**, a filename and the internal empty view. No selected-region start or end is passed to it.

| Stage | Original behavior in the exercised profile |
|---|---|
| File metadata | Calls application helper **2,415,638**; the modeled service supplies opaque metadata and the logical file length |
| Allocation | Computes `ceil(file_length/2048)*2048 + 16`, then calls original pool allocation; each source case reserves 12,304 bytes |
| Alignment | Original routine **2,424,562** consumes 12 bytes so the data cursor becomes 16-byte aligned, at partition start + `0x7e40` |
| File delivery | Calls application helper **2,413,876** for six blocks: 12,288 requested bytes, with logical delivery of 11,540 / 12,124 / 12,136 bytes |
| Logical bound | Original trim routine **2,389,712** sets the live view length to the reported logical file size |
| Dispatch | The real wrapper/dispatcher walks the complete member, publishes ZE/MMI, and consumes unselected frames through EOF |
| Cleanup | Original **2,434,516** removes the temporary view; the published ZE/MMI descriptors remain linked and readable |
| Readback | Actual getters and the original text routine resolve record 1 after cleanup, including the edited spelling |

The original and baseline target is `CENTRO DEL BOSCO, VIALE`; the edited target is `CENTRO DEL BOSCO, VIALE EXTENSION`. The independent text check parses the serialized dictionary, prefix and stream controls for the target. It does not obtain the expected text from the firmware result or producer.

The full backing-byte prediction includes the reserved metadata, alignment gap, exactly delivered file bytes and untouched beyond-EOF bytes. The full collection prediction distinguishes the MMI link to the temporary view after loading from its link to the tail after cleanup. Mask-disjoint POI, vector and locality callbacks are not executed; opaque member bytes are preserved without new semantic processing.

## Filesystem and runtime boundaries

The modeled stat service at **2,415,638** returns a fixed opaque 20-byte metadata token and `len(retained_member)`. The modeled read service at **2,413,876** checks the actual filename/metadata/channel/block arguments and writes only logical retained bytes into the original allocation. It leaves bytes beyond EOF untouched. These are **application helper boundaries**, not OS syscall leaves. Native metadata field meanings, short-read behavior and driver/coordinator completion are not established by this fixture.

The traced lower acquisition path includes **2,565,064 → 2,918,956**, stat wrapper **2,919,864**, provider selection **2,564,236**, provider stat **2,557,780**, and the queued read path **2,934,520 → 2,555,604 → 3,296,232**. Their captures are retained discovery leads; the whole-file matrix does not execute them as a native filesystem contract. The previously tested FLDB open/read/close contract is not silently substituted for these different interfaces.

No file-buffer allocator, descriptor mutation, selected-frame pointer, callback return or getter result is supplied by a hook. The text probe reuses v42's declared runtime owner/cache/context/option services, including its cache allocation. The unfinished initialization prefix still stops before later map/file initialization, unlock and completion-marker publication. The original outer factory/name-loader parent and warm replacement are outside this execution profile.

[Six operation tests](../../work/test_rea_name_file_loader.py) exercise full-file ingestion, the real internal descriptor, opaque-frame skipping, post-cleanup text lookup, a disjoint mask and failure cases. Read-error controls include bytes copied before failure. Stat-failure behavior is conditional on the modeled returning diagnostic service; native error/abort behavior is not established. [The report controls](../../work/test_name_file_loader_report.py) challenge complete state and hashes, stat/read contracts, text, code coverage and unsupported acceptance claims.

The first independent verifier incorrectly compared the post-core collection with the post-cleanup hash; the semantic model already distinguished their links. A second stop exposed an older direct-Evidence transport shape. [The state-hash correction](../../outputs/rea-name-file-loader-2026-10-23/verification-notes.json) and [legacy-Evidence correction](../../outputs/rea-name-file-loader-2026-10-23/verification-legacy-evidence.json) are preserved. Neither changed the frozen producer, execution contract, source report or semantic state model; no source execution was repeated.

Results: [source report](../../outputs/rea-name-file-loader-2026-10-23/source-trial/report.json), [independent verification](../../outputs/rea-name-file-loader-2026-10-23/source-verification.json), [operation audit](../../outputs/rea-name-file-loader-2026-10-23/operation-audit.json), [corruption controls](../../outputs/rea-name-file-loader-2026-10-23/report-controls.json).

## Next implementation work

Reuse the completed whole-file core and internal-descriptor result. Replace the application filesystem boundary by following its actual stat/provider and queued-read contracts, and compose the outer parent **2,155,292** / wrapper **2,425,772** where required. Resolve remaining initialization/lifecycle inputs with that concrete operation. Do not repeat the supplied-window or whole-file source matrices without a new failure or input.

Directory word+32, the 836-byte lookup-copy source allocation and remaining affected edit dependencies still gate a changed member/container/image. Both-viewer validation follows admission. Main independent new-road relationship/quantity generation remains required; no phase exit or export guard changes.
