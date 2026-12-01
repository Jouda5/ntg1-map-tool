# Original FLDB member control and metadata — October 24, 2026

V50 implements the original control routine at decoded offset **1,254,148**, composed with the existing actual member open/close. Its 38-entry signed-relative dispatch table has six destinations. The frozen paired matrix completes **260 controls, 20 opens and 20 closes / 94,384 instructions**. Independent verification checks complete 976-byte members, 272-byte guarded outputs, 160-byte container states, memory-write destinations and member/table read footprints. All **713 executed PCs, 59 relative branches and 62 literals** have retained byte-checked REA evidence in both images.

This closes the declared metadata/control consumer question. No admitted control reads the copied directory word +32 at member +148, and four controlled raw patterns preserve the predicted handler effects for short and maximum-length admitted names. Its meaning, wider integrity use, source allocation and changed-image admission remain unresolved. No checksum candidate was scored.

## Recovered control contract

Arguments are member pointer R4, unsigned request R5 and pointer/value R6. The routine decrements the request, bounds it against 37, then uses a signed 16-bit relative entry from decoded offset **1,254,196**. The 76-byte table is data, excluded from executable ranges. All 38 entries and both firmware copies are checked independently.

| Request | Destination | Original effect |
|---|---|---|
| 1 | 1,254,444 | Write wrapping u32 `(length − read_position)` through R6. Return remains **−1**, with no errno event. |
| 7 | 1,254,460 | If unsigned R6 is strictly less than length, store it at member +964 and return 0. Equal-to-length and greater fail −1, preserving position and without errno. |
| 8 | 1,254,438 | Return member +964 as signed 32-bit position; no output/member stores. |
| 37 | 1,254,372 | Enumerate the row selected by member +956, using container count/stride/table. Copy the NUL-terminated name to R6 +8 when in range; return 0, otherwise −1. **Increment +956 even at EOF.** |
| 38 | 1,254,272 | Fill the metadata fields below, returning 0. |
| Other declared codes | 1,254,478 | Invoke modeled errno service with **35**, return −1 and leave member/output unchanged. |

The separate enumeration cursor +956 and byte-read position +964 must stay distinct. Enumeration uses signed comparisons of multiplied cursor/count and stride; the admitted nonnegative, nonoverflowing domain does not establish arbitrary negative/overflow cursor behavior. Out-of-range requests 0, 39 and `0xffffffff` take the default handler.

Request 38 writes the following fields relative to R6. Unlisted bytes remain untouched; the final byte store covers offset 44 only.

| Offset | Width | Value |
|---|---|---|
| 0 | 4 | 0 |
| 4 | 4 | Member +116, copied file offset |
| 8 | 2 | `0x41ff` when stored name at member +124 equals `.`, otherwise `0x81ff` |
| 10, 12, 14 | 2 each | 0 |
| 16 | 4 | 0 |
| 20 | 4 | Member +120, logical length |
| 24, 28, 32 | 4 each | 0 |
| 36 | 4 | 2048 |
| 40 | 4 | Length shifted right 11 |
| 44 | 1 | 0 |

The actual root-open query `/` produces a stored name of `.` and zero offset/length. The fields above are described by their observed bytes; a complete external OS structure/type interpretation is not established.

## Declared source and controls

The [execution contract](../../outputs/rea-fldb-word-consumer-2026-10-24/execution-contract.json) freezes **39 inputs**, including both decoded firmware images, executable/model/verifier dependencies, prior normalized and independently retained raw directory reports, and 14 existing/new REA captures. Eight operation tests pass before the matrix. No shared instruction-engine code changed; a local subclass only attributes delay-slot reads to the actual slot PC.

The source member and root use the already exposed `kN172EUx13_1.db_XAC` directory. Each executes requests 1–38, three out-of-range requests, last-row and EOF enumeration, available-count underflow and equal-to-length seek rejection: 45 controls per context/image, 180 total. Actual regular open copies 836 retained table bytes. Root open follows its own original path. Neither reads a member body.

Synthetic tables use 32 rows, 36-byte stride, offset 4096 and length 12 for the first member. Two filename cohorts—`MEMBER.BIN` and a 23-byte ASCII name—each test raw word patterns 0, 1, `0x12345678` and `0xffffffff`, followed by requests 1, 7, 8, 37 and 38 in both images: 80 controls. Little-endian encoding of the controlled pattern is an input convention, not a claim about the field's semantic type. Every filename is NUL-terminated before the adjacent word.

The control read footprint excludes initial open/copy reads, which necessarily transfer the raw word. Exact instruction/field reads and every table byte are checked separately for each control. Complete non-stack write footprints catch even same-value writes that a before/after comparison alone would miss. Unknown names, unretained copy extents and unterminated/overlong names are not silently admitted by these controls.

## Verification and retained evidence

[Independent raw model](../../work/fldb_control_model.py) and [standalone verifier](../../work/verify_fldb_member_control.py) import neither the executor nor SH engine. The model rebuilds source inputs from the independent inventory, predicts complete open/control/close states, and preserves the unusual return/cursor effects. [Independent verification](../../outputs/rea-fldb-word-consumer-2026-10-24/independent-verification.json) passes all 300 entries. Seven [report tests](../../work/test_fldb_member_control_report.py) refuse **32 deliberate corruptions**, including field/output/state, dispatch/literal, read/write footprint and overclaimed admission changes. [Operation audit](../../outputs/rea-fldb-word-consumer-2026-10-24/operation-audit.json) checks frozen inputs, import independence and unchanged shared ISA.

New complete REA observations:

- [Control/table bytes](../../outputs/rea-fldb-word-consumer-2026-10-24/member-control.rea.json), Evidence `ev_efcd92912cf1c89c3c7ae3a42ff231e8e7f0a229a2b87756dfd21c2d194d366b`.
- [Dot literal and actual string-copy helper](../../outputs/rea-fldb-word-consumer-2026-10-24/control-strings.rea.json), Evidence `ev_9983dde7f29d3c12f0adcea6d9b6a155aae21826fd8af3e171bbe8b58f9d7212`.
- [Actual string-length helper](../../outputs/rea-fldb-word-consumer-2026-10-24/control-strlen.rea.json), Evidence `ev_d79cecfec8c6a170320aefc3da592babf9b3581310abc089a40d4e81263c6963`.

Earlier IO/lookup/copy/compare/fill captures supply the remaining original instruction evidence. [Preflight](../../outputs/rea-fldb-word-consumer-2026-10-24/preflight.json) retains the controls and prior source exposure; [canonical report](../../outputs/rea-fldb-word-consumer-2026-10-24/source-trial/report.json) records the frozen run. No canonical rerun or post-matrix rule correction was needed.

## Consequence and next work

Reuse this bounded metadata/control contract with [the original FLDB IO](REA-FLDB-MEMBER-IO.md); do not repeat the switch or filename-hash identity trials. It supplies no positive word +32 producer/input association and cannot justify a different checksum fit. The modeled heap/locks/errno and initialized runtime template/container remain explicit. No whole boot, native driver lifecycle, writable source extent, allocation policy, global integrity independence, changed member/image or phase exit follows.

The next ready implementation is [v49's remaining application read path](REA-FILE-PROVIDER.md#next-implementation-work): **2,413,876 → 2,934,520 → 2,555,604 → 3,296,232**, followed by relevant lower catalog/extent/registration and required lifecycle inputs. The exact rename still requires affected allocation/integrity and derived-image/both-viewer validation. Independent relationship and quantity generation remain mandatory for new roads.
