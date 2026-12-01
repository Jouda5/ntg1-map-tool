# Native FLDB member CRC and the fixed rename

October27,2026. **The retained Vatican directory word+32 is now reproduced exactly by the original firmware's memory-block CRC calculation.** The original body verifies successfully; both saved changed bodies reject the old word, accept regenerated values, and reject a deliberate one-byte corruption. This closes the CRC-generation dependency for the exact saved rename, with allocation and image admission still separate.

The reusable implementation is [fldb_member_crc.py](../../work/fldb_member_crc.py). [The dependency builder](../../work/rename_crc_dependency.py) generates reviewable candidate length/CRC row changes from retained metadata and bodies. It does not emit a container or image or change the existing writer guards.

## Consumer association and observed execution

Native converter3290418 takes little-endian directory word+32 into runtime index-entry+8. Getter3288896 returns it through adapter info2546022 and metadata API2920312. Six synthetic mounts, with values0,`0x01020304` and`0xffffffff`, execute24 metadata calls across all optional length/word-output combinations in both images. An independent verifier checks complete output buffers and unchanged device/registry/provider/configuration/queue/application state. The getter executes only for a nonnull word-output pointer. Its code audit passes5,866 PCs /488 relative branches /595 literals against181 retained captures.

Retained original code connects that output to the outer file-loading helper:2427274 requests it through forwarder2418768, then passes it to2427892. After a full-file read at offset zero, the latter invokes2384762 with the word. The setter stores it at buffer object+20; the firmware diagnostic names this operation `memblk_set_crc`. This enclosing-call association is static; the new execution trials run the metadata API and the original memory CRC operations separately. They do not claim execution of the complete outer loader/allocation path.

The firmware also names operations `memblk_calc_crc` and `memblk_verify_crc`. Original entries2385126 and2385304 obtain data/length from the buffer object and invoke helper51552. Nine paired synthetic profiles /18 cases /54 calls establish complete32-byte object effects, unchanged payloads, exact word-read footprints, status modes, empty input, rounded lengths and primary/fallback/null data-pointer handling.

The enabled verifier returns−2 on mismatch and−1 for the tested uncalculated modes. State3 bypasses calculation/verification; calculation also leaves an already-calculated state0 unchanged. Therefore these results do not claim that every head-unit read enables CRC checking.

## Calculation and storage rule

Start with an unsigned32-bit value zero. Round the requested byte length up to four and read big-endian32-bit words. For each word, double the previous value modulo2³², XOR`0x04C11DB7` if its previous high bit was set, then add199 and the input word modulo2³². Directory storage is the resulting32-bit value in **little-endian** order.

This is the firmware's named CRC operation; it is not identified as a standard CRC variant. The constant alone was not used to fit an algorithm. The calculation, length rounding, source association and verification behavior come from original instructions. The implementation requires explicit actual padding bytes for unaligned inputs; it never assumes padding is zero.

## Exact retained source and changed-body results

The original association is row253 of `kN172EUx13_2.db_XAC`, member `ED722_VA01_1.xac`, offset133,187,584 and length11,540. Its stored bytes are`78 76 6a 27`. The source comparison was declared before scoring, after the synthetic controls passed. Both original firmware images calculate **`0x276A7678`** from the exact saved body and return zero from the enabled verifier with that stored word. No parameter, prefix, length, byte-order or polynomial sweep followed the result.

The subsequent changed-body matrix reused those original witnesses without replaying them:

| Saved member | Bytes | Calculated value | Serialized row+32 bytes |
|---|---:|---|---|
| Original |11,540|`0x276A7678`|`78 76 6a 27`|
| Baseline re-encoding |12,124|`0x16AAFFEB`|`eb ff aa 16`|
| Edited |12,136|`0xC83FD2F6`|`f6 d2 3f c8`|

Each changed member returns−2 with the old CRC and zero with its original-instruction calculation. Flipping byte100 afterward returns−2 in all four paired changed cases. The independent source verifier reconstructs the complete members separately, checks the source-directory association, every object/payload/read-range result and the original helper invocation. The source study records22 original CRC calls; with controls,76 calls /727,424 instructions cover101 PCs /15 relative branches /six literals. The retained-code audit passes against186 captures.

Eight production-code tests pass against native golden values and refusal cases. Six report-corruption tests reject false metadata outputs, a missing getter, altered object bytes, falsely accepted corruption, missing payload-word observations and changed source identity. The initial control harness used absolute instruction ranges where the unchanged shared machine expects relative ranges; all18 initial controls stopped at their entry. That failed trial, declaration, review and hash-matching original harness snapshot remain preserved. The correction preceded source scoring.

## Generated candidate and remaining delivery work

[The candidate ledger](../../outputs/rea-member-crc-2026-10-27/fixed-rename-row-candidates.json) updates only little-endian length at row+4 and CRC at row+32. Member offsets, filenames and other row bytes remain exact. Directory row253 starts at ISO offset16,659,892; its CRC field is at16,659,924. These are addresses in retained metadata, not permission to overwrite the source.

All three saved lengths require six2,048-byte read sectors, agreeing with the already frozen [native whole-file read study](REA-NATIVE-MOUNT.md). This useful footprint fact is not, by itself, proof of disc allocation ownership. The ledger keeps allocation, container export and image export admission false.

Next establish the required source extent/allocation rule for this exact last-member growth and complete remaining container/header/manifest dependencies, then write a separate derived image and perform both-viewer and unchanged-span validation. Preserve and reuse the completed name/search/MMI/relocation/native-read/CRC results instead of repeating them. General new-road generation and all broader phase exits remain open.

No source ISO, reserve, POI or new member body was opened. Only the already retained Vatican body and saved ZE replacements were used. The larger retained Monaco member was not scored by this bounded CRC fixture; serialized-field association for other file families is not claimed. The source/native matrices, shared instruction engine and five current handoff documents remain unchanged. Use this report and its checkpoint for continuation.
