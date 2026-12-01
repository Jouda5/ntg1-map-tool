# Original FLDB member open, read and close

October 21, 2026. The [completed matrix](../../outputs/rea-fldb-member-io-2026-10-21/report.json) executes19 source/control scenarios in both original images: **38 opens,32 reads and30 closes /100 original calls /564,640 instructions**. Actual lookup/hash/comparison/copy feed open, followed by read and close in the same initialized runtime. An [independent verifier](../../outputs/rea-fldb-member-io-2026-10-21/independent-verification.json) reconstructs source tables and expected IO effects without importing the adapter/model. Six focused report controls pass.

This extends the [lookup/copy study](REA-FLDB-MEMBER-LOOKUP.md). It establishes the admitted original file-driver behavior and narrows directory-word use; integrity, allocation policy, full system lifecycle and edited-image acceptance remain open.

## Source and runtime boundaries

The [declaration](../../outputs/rea-fldb-member-io-2026-10-21/declaration.json) binds unchanged software, prior loader/lookup outputs, both retained Monaco/Vatican members and the new source captures before the declared matrix. The original instruction machine is unchanged. The [adapter](../../work/rea_fldb_member_io.py) supplies a976-byte runtime device template, container state, heap allocation/free, locks, diagnostics, errno and OS seek/read services. It does not replace lookup, filename hashing/comparison, copy, member initialization, generation checks, count arithmetic or returned member bytes.

Monaco uses row1031 in `kN172EUx13_1.db_XAC`: member base384,849,920, length81,544. The complete retained table provides65,124 bytes from that row, sufficient for the actual836-byte copy. Its unchanged retained member supplies source reads. The test explicitly supplies read-position preconditions; it does not execute a driver seek/ioctl operation to obtain those positions.

Vatican uses row253 in `kN172EUx13_2.db_XAC`: base133,187,584, length11,540, with only108 retained table bytes from that row. Original open reaches the836-byte copy and the fixture stops on an unmapped read. **This is unavailable fixture memory, not a firmware error return or proof that the head unit cannot open Vatican.** No allocator slack or adjacent table allocation is invented. Similarly, the source crossing-member read stops when it requests unretained archive bytes. These account for four incomplete executions across both images.

## Actual open and close

Original entries are open **1,254,916**, read **1,254,576** and close **1,254,532**. The root/path predicate **1,255,344**, lookup and actual string/copy callees all execute. Only the declared ordinary member-name branch is scored; root-directory and other driver/ioctl operations remain separate.

| Runtime field | Original initialization/use |
|---|---|
| Member+116 /+120 | Copied directory offset / length |
| Member+952 | Container pointer, initially supplied in the device template |
| Member+956 | Initialized0; not a read-position input in this operation |
| Member+960 | Base offset copied from the selected row's first word |
| Member+964 | Read position, initialized0 and subsequently updated |
| Member+968 | Container generation snapshot |
| Member+972 | Initialized0xffffffff |
| Container+100 /+144 | Current generation / reference count |
| Container+148 /+152 /+156 | Archive descriptor / two declared locks |

Open allocates976 bytes, copies the initialized template, performs actual lookup/copy into member+116, then initializes base/position/generation and increments the container reference count. Successful closes decrement that count and return0. The captured close does **not** free the member allocation; deallocation by its enclosing runtime remains a separate lifecycle question.

Missing filenames execute cleanup: return−1, free the allocated member, set errno2 and leave the reference count unchanged. Allocation failure returns NULL0 before lookup. A stale generation at read returns−1/errno9 before locks or OS IO.

The member's directory word+32 would be at member+148. **Container+148 is a different object's archive descriptor.** The admitted member-read field offsets are exactly120,952,960,964 and968. Do not confuse the descriptor load through the container pointer with interpretation of the copied member word.

## Read requests and cursor arithmetic

For the declared nonnegative cursor/count domain, read first checks the generation and acquires both locks. If position is at or beyond the member length, it returns0 without seeking/reading. Otherwise it seeks the archive descriptor to `member_base + position`.

The routine computes `accounted_count = min(requested_count, member_length − position)`, but passes the **original requested count** to OS read. When OS read returns a positive number, it advances the member position by `accounted_count`, rather than by the returned number. Zero/error results leave the position unchanged. A failed seek skips read. Completed non-stale paths release the locks in their observed order.

| Declared control | OS/result behavior | Member position afterward |
|---|---|---|
| Request8 at0, OS returns3 | Three bytes returned; remaining output stays untouched | 8 |
| Request8 at9 in a12-byte synthetic member, with explicit following archive bytes | OS receives8 and returns `jklFOLLO`, crossing the declared member end | 12 |
| Request8 at the source member end | No OS seek/read; return0 | Unchanged |
| Seek failure | No OS read; return−1 | Unchanged |
| Read returns0 or−1 | Same status; no positive count | Unchanged |

The synthetic archive segment explicitly contains `abcdefghijklFOLLOWING_BYTES`; these are test inputs, not recovered adjacent source data. This demonstrates the original two-count behavior under the declared service contract. No wrapper or device-level guarantee is inferred beyond the executed scope.

Four synthetic controls change raw directory word+32 to0/1/0x12345678/0xffffffff. Actual open/read/close and returned member bytes are unchanged. Together with the earlier loader/lookup work, this establishes that these admitted driver paths preserve/copy that word without using it for semantic integrity validation. It does not prove that every later parser or validator ignores it.

## Verification and remaining work

All executed instruction offsets have source-byte-checked REA evidence in both images. PC-relative literal locations used in the newly captured operations are independently calculated from raw instructions and their bytes compared across the two images. The matrix checks source/template immutability, saved registers/PR/stack, reference counts, destination guards, actual OS arguments, returned bytes and cursor effects. The independent raw verifier checks every declared scenario and refuses fabricated clipped requests, short-return cursor substitutions, stale-success claims, invented Vatican copy success and unexpected member-word reads.

REA captures: `ev_fa766657c017a3d388ba5a52ab84885fb6bce908ce168f1c712f6bfd94ad099b` (member IO), `ev_074e35755ea7b000bbd8266554209979e01cdf7775574c69a13eae24da9bbfd8` (open) and the retained root predicate capture. The complete prior lookup/string/copy evidence is reused with its existing identities.

Next establish any later member/body integrity validator and the source/copy allocation provenance needed by the restricted edit. Keep current source-extent stops explicit. A generated member still needs its own metadata, allocation/manifest and both-viewer readback gates. The public writer and source images are unchanged; Phase5 and deferred device acceptance remain incomplete.
