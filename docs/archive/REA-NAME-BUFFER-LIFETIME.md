# Name request construction and borrowed-buffer lifetime

October 23, 2026, v46. This implements a bounded part of D1a in the [REA action plan](REA-ACTION-PLAN.md): original request construction, allocation from an initialized pool, selected-region publication, temporary-view cleanup and subsequent pool reuse. Whole-file acquisition, pool bootstrap and changed-image admission remain open.

The [source report](../../outputs/rea-name-buffer-lifetime-2026-10-23/source-trial/report.json) passes all three saved Vatican layouts in both decoded firmware images: **six sequences / 84 original entries / 18,474 instructions**. The [independent verifier](../../work/verify_name_buffer_lifetime.py) reproduces every before/after request and descriptor word, return, allocation gap and selected-body hash. All **106 frozen execution inputs** remain unchanged. Retained REA captures cover all **855 executed offsets, 101 relative branches and 64 literals** in these source sequences.

## What the original instructions establish

The actual request constructor is decoded offset **2,433,676**. It clears 24 bytes, writes the input fields and invokes the original runtime predicate; no desired request or pointer result is hooked.

| Request field | Original producer in this declared profile |
|---|---|
| +0, u16 | Signed-low-16 section argument |
| +2, u16 | Signed-low-16 level argument from the caller's stack |
| +4, u16 | Signed-low-16 group argument |
| +8, u32 | Original helper 2,428,740; false here through the real empty-membership predicate at 2,253,696 |
| +12, u32 | Caller mask, `0x80` in source sequences |
| +16, pointer | For section in range and level 1–4: collection + `376*section + 0x15a + 6*level` |
| +20, pointer | For group 0–127: root + `0x60c + 96*group` |

The six-byte location at request+16 replaces the opaque fixture value from [v42](REA-NAME-MEMBER-LOADER.md). Its complete record meaning is not established here. Invalid section/level/group inputs can leave their pointers zero while construction returns zero; null output returns −1. The active-section true path remains outside the admitted profile.

The original pool allocator at **2,387,650** walks descriptor gaps and calls the original borrower at **2,388,320**. For the exercised sufficient-gap cases, it creates a temporary descriptor between existing nodes. The gap accessor at **2,379,884** computes:

`next.cursor - (current.cursor + align4(current.length))`

The pool head, end sentinel, backing extent and initial free interval are explicit runtime inputs. This establishes allocation within that initialized interval, not where the application originally obtained it.

The direct caller at **2,434,588** constructs its own stack request, consumes the supplied prefix and dispatches the remaining ZE/MMI region. The caller-supplied end is the saved region boundary. Unlike v42, the source descriptor is produced by the original allocator and has both neighbors. Publication therefore produces this list:

```text
After publication:       HEAD → ZE → MMI → temporary view → TAIL
After caller cleanup:    HEAD → ZE → MMI → TAIL
After both views leave:  HEAD → TAIL
```

Post-dispatch cleanup at **2,434,516** consumes any positive remainder, updates state and invokes **2,390,064**. Zero remaining length skips consumption; it still reaches state update and unlink. The unlink clears the temporary view's base, cursor and neighbor links, reconnects its neighbors, and preserves length/other fields. It does not erase the backing bytes or establish an OS free operation. Missing neighbors return −1 through the original diagnostic path without unlinking the view.

The published ZE/MMI nodes remain in the pool list after that temporary view is removed. Original getters still return their exact frame addresses. Subsequent original allocation can use the prefix gap or the gap following MMI, while the linked frames remain excluded. Releasing the published views reconnects the list and makes those intervals available again. This is the demonstrated lifetime mechanism for the initialized-pool profile.

## Verification and limits

[Nine operation tests](../../work/test_rea_name_buffer_lifetime.py) cover request boundaries/null output, actual allocation/gaps, missing-neighbor refusal, cleanup with zero remainder, a disjoint mask and both borrower release orders across synthetic/source coverage. The source trial uses the actual physical namespace 2904, source-root count 2905 and original/baseline/edited layouts. It reuses the completed v42 text/storage results; it does not repeat the full name-search trial. Member bytes remain unchanged throughout these executions.

The [report corruption controls](../../work/test_name_buffer_lifetime_report.py) challenge full descriptor/request states, results, original call provenance, input extents, getter/body identities, counts, instruction/literal/branch coverage and unsupported acceptance claims. The [execution contract](../../outputs/rea-name-buffer-lifetime-2026-10-23/execution-contract.json), [operation audit](../../outputs/rea-name-buffer-lifetime-2026-10-23/operation-audit.json), [source verification](../../outputs/rea-name-buffer-lifetime-2026-10-23/source-verification.json) and [control report](../../outputs/rea-name-buffer-lifetime-2026-10-23/report-controls.json) retain the evidence.

Discovery corrections are preserved separately in [the notes](../../outputs/rea-name-buffer-lifetime-2026-10-23/discovery-notes.json). The initial synthetic constructor stopped at an undeclared computed-jump memset body; its captured unrolled instructions were admitted before source scoring, without changing the shared ISA engine. An early cleanup inference was corrected before scoring. The capture named `pool-release` is an earlier discovery label for cursor-relocation routine 2,389,840; it is not a free contract.

Only the previously declared critical-service leaves and diagnostic logger are modeled. Unknown calls or memory still stop execution. No allocation, request result, descriptor update, getter result or unlink result is supplied by a hook. This does not establish warm replacement, the active-section true path, full pool/application lifecycle, directory word+32 integrity, the 836-byte lookup-copy source allocation, whole-file acceptance or a derived image.

## Next implementation work

Follow the original name-loader parent at **2,155,292**, wrapper **2,425,772** and file-loader core **2,425,148** to replace the remaining caller-supplied region/acquisition boundary. Follow pool initialization from **2,379,932** only far enough to establish the backing extent and sentinel setup required by this operation. Those are discovery leads, not completed contracts. Reuse the completed request/publication/unlink family; do not repeat its source matrix without a new failure or input.

Then resolve the rename's remaining allocation/integrity dependencies under D1b before admitting a changed member or image. All new-road relationship/quantity generation gates remain mandatory; no phase exit changes.
