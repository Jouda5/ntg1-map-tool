# Complete software packages and stopped frame walk — v110

October 5, 2026. This follows the [consumer-source inventory](CONSUMER-SOURCE-INVENTORY.md). It captures exactly four software members, preserving both machine variants, to seek executable evidence for Phase 2. **Complete source capture passes; the declared E5X-only frame walk is incomplete on all four packages.** No compression, executable architecture or map-field contract is established.

## Frozen capture and independent checks

The [selection](../../work/software-capture-selection-v110.json) freezes **4,331 bindings** before complete member inspection. Only the previously exposed 4 KB prefixes and allocations supplied the framing hypothesis. All four complete members are extracted to fresh files by [Swift](../../work/SoftwareCaptureV110.swift), which independently revalidates all nine expected vendor MD5 payloads. [Python verification](../../work/verify_software_capture_v110.py) repeats those admissions, compares every current raw byte to the native extraction, checks the pinned prefix hashes and independently reconstructs every printable run, literal occurrence, declared frame and pair mismatch.

| Member | Complete bytes | SHA-256 |
|---|---:|---|
| B00306710.XB1D | 2,337,308 | `4a4e0d2a3a8ced9e95d3086a9696c4ca5c8beba56303802d03f6360b432c2411` |
| B00306710.XBD | 2,337,312 | `6c106f06cc888a568a8df75c1164b4099845defe624323e6d1a453794086bf4a` |
| B00306790.XB1D | 551,868 | `93ab8978568abcf68112b98292d3ab4c677380f078c98d118e5394672e23379d` |
| B00306790.XBD | 551,868 | `1729f8b5b33148dfe174555ff3f12cf22bde52db991fe43d0397b7c8938d721a` |

Total **5,778,356 bytes**. [Complete report](../../outputs/software-capture-v110/verification.json) retains all strings of at least six printable ASCII bytes and every aligned difference run. The two variant comparisons retain **2,319,007 differing aligned bytes / 12,692 runs** for B00306710 and **542,881 / 3,458 runs** for B00306790; the first XBD member has four extra bytes. They cannot be treated as identical bodies with only a machine-ID header edit.

There are zero whole-package occurrences of the six declared exact map-format literals. Compressed bodies may hide text; this is not an absence proof for map consumers. Incidental shorter `XAC` or `VXWORKS` substrings among retained printable runs are not linked functions or a format contract.

## Frame hypothesis and explicit stop

The [Python walk](../../work/software_capture_v110.py) and independent implementations follow only the declared outer start and successive declared sizes. They do not search arbitrary offsets for a desired frame:

1. Outer `E5 42` header: big-endian word +4 equals complete member size; word +12 is 2,048.
2. At 2,048: `E5 58 21 12`, declared size 3,184, remaining header words 0 and 16.
3. At 5,232: marker changes to `E5 56 4B 32`. The E5X-only walk stops here, preserving the entire tail.

The **3,184-byte frame is identical in all four packages**, SHA-256 `bb73684a13039645758a894cb297dca95aab74a545b3c53b21d948d22cc082d3`. It contains the previously observed loader diagnostics. A shared loader is a source association, not a routing rule.

| Member | Preserved tail bytes | Tail word +4 | Bytes after that declared span |
|---|---:|---:|---:|
| B00306710.XB1D | 2,332,076 | 2,332,072 | 4 |
| B00306710.XBD | 2,332,080 | 2,332,076 | 4 |
| B00306790.XB1D | 546,636 | 546,632 | 4 |
| B00306790.XBD | 546,636 | 546,632 | 4 |

All tail headers also have words `0x0C002000` / `0x0C002010` at +8/+12. These are observed values, without admitted load/entry-point meanings. The four trailing bytes remain unidentified; do not label them CRCs without a verified algorithm and loader association. The retained failure is not repaired inside v110.

## Next bounded foundation task

Separately declare the E5V wrapper/size/trailer question and an ISA-identification check on the common loader. Validate that each candidate relationship accounts for the complete bytes and preserves the variant differences. Establish supported instruction decoding and literal/control-flow associations before interpreting a decompressor, and derive its format/bounds before unpacking the software body. Seek actual map-section/field consumers afterward; generic loader strings do not reopen FE semantics or generate modes.

A preliminary **SH-family interpretation remains a candidate**. At frame offsets 18/24, halfwords `D177`/`D174` yield literal positions 496/492 and values `0x00000FF0`/`0x400000F0` under the documented PC-relative `MOV.L` formula: align PC to four bytes, then add four plus four times the displacement. This formula comes from [Renesas' SH-4A Software Manual, table 3.4 and section 9 MOV](https://www.renesas.com/en/document/mas/sh-4a-software-manual). It does not identify the binary's exact chip or prove the architecture. Those two source observations occurred after v110 capture and must be disclosed before a later ISA trial. Require meaningful branch/literal/string associations and controls rather than accepting a plausible opcode listing. No instructions were executed, no disassembly tool was run and no compressed body was unpacked in this milestone.

Do not replace this consumer evidence task with another arbitrary combination of failed mode inputs. Quantity, relationship applicability, ordering/multiplicity, control/summary generation, FE meaning and legal travel remain open. No map/class/POI bodies, reserved semantics or GPS/voice packages were inspected in this capture.

## Loader trials v111/v112 — identification still incomplete

The subsequent [v111 report](../../outputs/sh-loader-v111/report.json) and [v112 report](../../outputs/sh-loader-v112/report.json) both record a failed static SH-subset identification gate. Neither establishes an exact CPU, compression format, map-field consumer or travel semantics. The source capture above remains valid.

| Trial | Recorded result | Remaining limitation |
|---|---|---|
| v111 | 919 decoded rows, 11 pointed strings, two unknown words and one outside target | Independent branch choices and assumed direct-call returns admit infeasible paths into data |
| v112 | 272 decoded rows, 277 states, one pointed string; no unknown words, outside targets or depth stops | Persistent flag/direct-return tracking removes those paths, but traversal stops at indirect jumps through registers containing saved return addresses |

The v112 independent raw checker agrees on all modeled reachable states and transitions. Its declared identification gate still requires at least four distinct direct string associations; one does not pass. A clean partial trace is insufficient. Recorded full suites pass **971 tests** for v111 and **979** for v112. The [v111 ledger](../../work/sh-loader-v111-evidence.json) exists; v112 now has a [final ledger](../../work/sh-loader-v112-evidence.json), with all 4,357 bindings verified. Its gate remains failed; no Phase 2 generation task is complete.

**Subsequent result:** [v113](SOFTWARE-RETURN-CONTRACTS.md) now supports the saved PR/register helper contracts and retains modified-address stops. The next prerequisite is loader load/caller-address and MMU/mapping evidence before extending the trace. Treat those transformations as unresolved source relationships until validated. Retain both failed trials, preserve the acceptance criteria, and finalize the evidence before proposing compression or map consumers. No firmware was executed, no body unpacked and no changed map admitted.

## Tests and ledger

[Six new tests](../../work/test_software_capture_v110.py) cover valid declared frames, refusal to search past an invalid marker, malformed/zero/truncated frame stops, outer-header refusals, exact strings/literals and complete pair differences/growth. The full suite passes **965 tests in 7.750 seconds**. [Final ledger](../../work/software-capture-v110-evidence.json): **4,340 bindings**, all verified, including every extracted file and complete native/raw reports. No production app/writer changes, new GUI/hardware tests, source mode scoring, export or phase completion.

## Reproduction

Use a fresh destination directory and report path; existing files refuse overwriting:

```sh
swiftc -parse-as-library -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift work/SoftwareCaptureV110.swift -o NEW_NATIVE_BINARY
NEW_NATIVE_BINARY mbndvdca-entg1v19_valid.iso work/software-capture-selection-v110.json NEW_CAPTURE_DIRECTORY
PYTHONPATH=work:webapp python3 work/verify_software_capture_v110.py mbndvdca-entg1v19_valid.iso work/software-capture-selection-v110.json NEW_CAPTURE_DIRECTORY NEW_VERIFICATION.json
```
