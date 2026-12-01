# FLDB directory loading and the remaining word/integrity boundary

October 21, 2026. The complete original header/directory loading path now agrees with an independent model on **all nine retained containers / 5,955 directory rows**, in both software images: **18 original loader entries / 5,416,344 instructions**. Seven focused tests pass. Additional REA coverage remains incomplete for five instructions because automatic approval review could not execute two requested reads after an account usage limit. The completed original-code/model replay and that evidence gap are recorded separately.

The [implementation](../../work/rea_fldb_directory.py) runs header entry **1,257,136**, directory loader **1,256,780**, actual byte-order helper and the established filename/copy/length/memset operations. Virtual file services expose only the retained header and directory segments; heap allocation/free and diagnostics are explicit runtime boundaries. No archive member, source ISO, protected reserve or POI body was opened.

## Serialized fields and runtime effects

The source header's seven little-endian u32 fields at +0/+4/+8/+12/+16/+24/+28 are converted in place to big-endian runtime words. Magic at +20 stays `FLDB`. The initialized object stores this 32-byte header at object+104. Directory offset, row count and stride come from header +0/+12/+16. Every retained source has stride 36.

The actual directory loader allocates `count*stride` bytes for the table and `count*4` for a separate filename index, seeks to the declared table offset and reads the full raw table. For each row it converts only the first two u32 words—member offset and length—to runtime byte order. It computes the exact case-sensitive filename hash from row+8 and writes that value into the separate index. Name storage and all remaining row bytes stay unchanged.

**Raw row word +32 is copied into the loaded table unchanged and is not semantically read by these admitted parsing/index instructions.** All 5,955 words are checked independently in both complete outputs. This locates its boundary but does not establish its meaning or independence from later member/integrity checks. The previous hypothesis that it equals the filename hash remains rejected; no new checksum candidates were fitted.

The [source report](../../outputs/rea-fldb-directory-2026-10-21/report-initial.json) retains complete normalized buffers, generated filename indexes, IO/heap events and per-case instruction read footprints. The [separate raw verifier](../../work/verify_rea_fldb_directory.py) independently checks every source/output row, byte order, unchanged name/trailing bytes, complete scope and retained evidence limits. It does not import the loader or its model.

## Error behavior and validation limits

The [focused tests](../../outputs/rea-fldb-directory-2026-10-21/controls-initial.log) vary names, offset/length and word +32, exercise wrong magic, open/seek/read/heap failures, and reject incomplete or unterminated fixture inputs. Changed word +32 stays unchanged in the loaded buffer and leaves the name index unaffected. Changing filename case changes the case-sensitive index; changed offset/length changes only the converted numeric fields.

The outer header routine **ignores the internal directory-loader return value**. With a directory seek/read/allocation failure it can return zero and increment its generation while no live directory exists. Error cleanup frees allocations and clears the directory pointer, but the index-pointer cell can retain a freed address. The [eight original failure witnesses](../../outputs/rea-fldb-directory-2026-10-21/failure-witnesses.json) record those returns, pointers and heap lifetime explicitly. Therefore a header return of zero alone is insufficient to admit a generated container or to assume initialized lookup state.

These are initialized virtual IO/heap contracts, not complete OS/file-cache lifecycle or physical allocation behavior. Host-side fixture bounds are stronger than firmware checks and must not be described as firmware validation. Full member lookup, its fixed copy extent, subsequent file reads, word +32 use, free-space policy, manifests and changed-image readback remain separate requirements. The production writer's original-size/SHA guard stays unchanged.

## Exact evidence gap and next action

All available REA rows are byte-checked and their structured relative branches independently checked. Both complete firmware identities and every executed paired instruction are verified. Original-execution coverage still lacks REA rows at **1,257,412 / 1,257,414 / 1,257,416 / 1,257,418 / 1,257,420** in the byte-order helper. The two nonexecuted requests are preserved as error artifacts. No alternate Rizin route was used to bypass approval review, and complete REA coverage is not claimed.

After the review service is available, resolve those five rows and update the evidence in a new report. The substantive next consumer question is how full lookup/file reading uses the preserved last directory word. A routine that merely preserves it cannot authorize changing member contents while retaining it. No phase exit, checksum rule, archive writer or device acceptance follows from this result.
