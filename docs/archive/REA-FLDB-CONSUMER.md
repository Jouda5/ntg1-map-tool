# FLDB header and filename consumers

October21,2026. The original header-magic routine and filename-hash routine are now executable contracts. The proposed identification of directory word+32 as that filename hash **fails all four initial source cases** and is stopped. The unknown word, allocation policy and integrity dependencies remain open; no changed-container admission follows.

This investigates [R6](REA-RESEARCH-PLAN.md#r6--container-integrity-and-optional-section-acceptance) using the existing decoded software and retained complete FLDB headers/directories from [v109](CONSUMER-SOURCE-INVENTORY.md). No ISO, member body, protected reserve or POI body was opened. The [declaration](../../outputs/rea-fldb-consumer-2026-10-21/declaration.json) records the exploratory string/literal observations and the exact field question.

## Established routines

| Decoded offset | Original behavior | Scope |
|---:|---|---|
| 1,255,988 | Compare the four bytes at input+20 with `FLDB`; return0 or−1 | This routine alone validates only magic. It does not read count, directory stride, lengths or word+32. |
| 1,256,184 | Copy a NUL-terminated filename into104-byte zeroed stack scratch and compute a wrapping word recurrence | Exact byte case is preserved; the callee at651,968 is a string copy. There is no lowercasing step. |
| 1,256,316 | Compute the query hash, compare it with a separate runtime index, then compare the name before copying a result | Static field/call association only here; full directory loading and runtime index provenance remain unexecuted. |

The independent hash model pads the supplied name through its NUL to a multiple of four bytes. Starting at zero, for each big-endian u32 word it shifts the accumulator left once, conditionally XORs `0x04c11db7` if the previous high bit was set, then adds199 and the word, with u32 wrapping. Empty text therefore returns199. This routine is not established as a content checksum or the directory's preserved word.

The [corrected complete audit](../../outputs/rea-fldb-consumer-2026-10-21/report-v2.json) passes108 synthetic filename cases in both original images, covering empty text, case differences and every length1…103. Actual memset, string-copy and length functions execute with no hooks. It also checks all nine retained source header magics, eight changed-header controls, embedded-NUL/overlength refusals and the first four directory-word comparisons. Original stores stay within stack scratch; input and saved registers/stack/PR are preserved.

Changed magic bytes fail, while changes to count/stride/other header words pass this small magic routine. That deliberately limits its acceptance claim: the full loader can impose further conditions.

## Failed directory-word identity and next boundary

For the four exposed software-package rows, the exact original hash agrees with the independent model and disagrees with every stored little-endian word+32. The [initial failure record](../../outputs/rea-fldb-consumer-2026-10-21/initial-word-hypothesis-failure.json) is retained. No case-folding, alternate seed, polynomial or enlarged source sweep is fitted to those failures. Complete-directory scoring of this identity hypothesis is stopped.

The next useful field question is the actual loader/use of the raw row's word+32 and the separate runtime hash index. A computed query hash and a nearby global value do not establish that association. File-service callbacks, byte-order conversion and directory normalization must be traced before treating this code as an allocation or integrity contract.

The first execution attempt refused before completing its first filename because the static code walker omitted computed fill-entry destinations. The [separately frozen correction](../../outputs/rea-fldb-consumer-2026-10-21/execution-declaration-v2.json) reuses the earlier verified fill-helper span666,020…666,152. The original engine and hash model are unchanged. Its note/comment calls the transfer “BRAF”; the actual instruction at666,080 is an indirect `JMP`. The fixture adds its already validated target instructions, without changing that instruction's semantics. Both the failed log and corrected result remain preserved.

```sh
PYTHONPATH=work python3 work/rea_fldb_filename_hash_v2.py NEW_REPORT.json
```

Use a new output path. Physical directory-word meaning, archive allocation, manifests, changed-image readback and hardware behavior remain separate gates.
