# Original name-buffer pool setup

October 23, 2026, v47. This advances D1a beyond the supplied head/sentinel geometry used in [v46](REA-NAME-BUFFER-LIFETIME.md). It establishes the original pool-setup prefix and runtime partition lookup, while retaining the later initializer and whole-file acquisition boundaries.

The [paired runtime report](../../outputs/rea-name-pool-bootstrap-2026-10-23/runtime-trial/report.json) passes six declared profiles in both decoded firmware images: **12 initializer entries / 48 total original entries / 18,476 instructions**. [Independent verification](../../work/verify_name_pool_bootstrap.py) compares every byte of the mapped reserved prefix, including untouched padding, as well as lock depth, partition values, marker branches and complete borrow/release states. All **111 frozen inputs** remain unchanged. Retained REA evidence covers **560 executed offsets, 50 relative branches and 50 literals**.

## Recovered backing-extent contract

Original initializer **2,379,932** calls helper **2,379,736**, which invokes the original runtime partition accessor **2,005,160** with partition index **4**. That accessor reads a start/size pair from a runtime table; the helper computes the end as start + size. The table entry and its ready byte are declared runtime inputs here. Their original startup producer is not established.

The initializer publishes the partition start through global `0x0c45b7bc` and builds its internal descriptors in that partition. The original stores establish:

| Location relative to partition start | Verified state at the pool-ready stop |
|---|---|
| `+0x3900` | Head descriptor: base/cursor = partition start, used length = `0x7e34`, next = tail |
| `+0x3920` | Tail descriptor: base/cursor = partition end, length = 0, previous = head |
| `+0x3940`, `+0x3960` | Initialized provider-5/provider-6 descriptors |
| `+0x3980` | Empty provider-4 descriptor, identifier 4; this is the temporary descriptor addressed by the previously found name-loader parent |
| Remaining initialized descriptors | Seven provider-3, sixteen provider-32, provider-33/provider-34 and other provider-4 entries, with exact IDs/flags/padding checked |

Both sentinel state bytes become 3. The first **`0x7e34` bytes (32,308)** are therefore reserved by the actual head length. The initial available gap is:

`partition_size - 0x7e34`

The original allocator now independently returns `partition_start + 0x7e34` for the exercised first sufficient-gap allocation. Original unlink restores the head/tail interval and the gap accessor reports the original available amount. This replaces an assumed head cursor/length with actual initializer stores. The borrow probe uses a separately initialized empty descriptor; binding the real parent/file-loader operation to its internal `+0x3980` descriptor remains part of the whole-file composition.

## Initialization boundaries and controls

This execution stops at decoded **2,380,350**, immediately before the subsequent map-state initializer call. The original nested lock-entry fast path executes and increments its declared depth; cold-prefix cases stop while that lock remains held. The subsequent name/file-state initialization, unlock and completion-marker stores are not executed. This is a pool-setup block contract, not a completed application initialization or a normal caller-return claim.

The actual existing-state fast path does return through the original epilogue. It skips setup only when both marker words, the stored start and stored end agree with the current runtime partition. Its existing bytes and lock depth remain unchanged. A changed partition end takes the cold setup path. The two completion markers are caller inputs in those controls; this study does not claim to publish them.

Profiles include zero-filled and poisoned backing memory, two start addresses/extents, nested lock depths, valid prior markers, a changed end, exact reserved capacity and four bytes less than that capacity. Complete byte checks preserve descriptor padding rather than assuming the constructors clear all 32 bytes. The short-range controls produce gaps 0 and −4; the prefix is **not a capacity validator**, and no allocation is attempted on those intervals.

[Six operation tests](../../work/test_rea_name_pool_bootstrap.py) and [the report corruption controls](../../work/test_name_pool_bootstrap_report.py) cover these distinctions. Reports are retained in the [operation audit](../../outputs/rea-name-pool-bootstrap-2026-10-23/operation-audit.json), [runtime verification](../../outputs/rea-name-pool-bootstrap-2026-10-23/runtime-verification.json) and [control results](../../outputs/rea-name-pool-bootstrap-2026-10-23/report-controls.json). The [execution declaration](../../outputs/rea-name-pool-bootstrap-2026-10-23/execution-contract.json) preceded the paired matrix. A pre-matrix observer error on the short-range dump was corrected by limiting the dump to mapped bytes; [the notes](../../outputs/rea-name-pool-bootstrap-2026-10-23/discovery-notes.json) preserve that failure. Shared ISA code and prior studies are unchanged.

No desired range, sentinel, descriptor or allocation result is hooked. The new prefix models only its initialization logger. Runtime table readiness, partition contents, initial backing bytes and nested-lock state are inputs. These fixtures supply no new map/ISO or reserved-source validation claim.

## Next implementation work

Reuse this pool layout and v46's linked-view lifetime. Continue parent **2,155,292** → wrapper **2,425,772** → core **2,425,148** to establish whole-file acquisition, actual region production and use of the internal temporary descriptor. Resolve later initializer calls at **2,150,102** and **2,419,920**, plus runtime partition-table production, only as required by that operation; do not treat the unfinished initializer as completed boot.

Directory word+32 integrity, the 836-byte lookup-copy allocation, affected edit dependencies and changed-image validation remain required. Main new-road quantity/relationship generation and all phase exits remain incomplete.
