# Associated software decompression — v117

October 6, 2026. This follows the [associated SH loader function](SOFTWARE-LOADER-INPUTS.md). **All four software bodies decode successfully, with complete Python/C byte and counter agreement.** This opens static consumer research; it does not resolve Phase 2 map relationships or travel semantics.

## Source and frozen implementation

The [selection](../../work/software-unpack-selection-v117.json) binds 4,392 inputs before any package is decompressed. Prior packed prefixes and all v116 function instructions were already exposed; these are disclosed inputs, not untouched validation. The [Python decoder](../../work/software_unpack_v117.py) derives its sentinel bit buffer from function 1332. The separately compiled [C decoder](../../work/SoftwareUnpackV117.c) uses a remaining-bit counter instead. Both are new mathematical implementations from that source contract. The [official UPX NRV2D source](https://github.com/upx/upx/blob/devel/src/stub/src/arch/i386/nrv2d_d32-easy.S) provides a family comparison with different refill width; it was not copied or used as a drop-in decoder.

The format is **NRV2D with an MSB-first byte control refill** interleaved with literal and offset bytes:

- Initial prior distance is 1. A control 1 copies a literal; 0 begins an offset prefix.
- Start prefix at 1. Double/add the next bit; a following 1 ends it. Otherwise double `(prefix−1)`, add another bit, and repeat.
- Prefix 2 reuses the prior distance and reads the first length bit. Otherwise `(prefix−3)×256 + input byte` supplies the encoded offset. All-ones 32-bit value is EOF; distance is `(encoded >> 1)+1`, and first length bit is `(~encoded)&1`.
- Two length bits give a short value. Zero selects a variable data/continuation prefix starting at 1, then adds 2. Copy that length plus 1, with another byte only when distance is **strictly greater than 1,280**.
- Copy forwards, allowing overlap. End returns supplied R5 minus consumed bytes; it does not return decoded output size.

The implementation sign-extends the source `CMP/EQ #FF` immediate: EOF is `FFFFFFFF`, not `000000FF`. The copy-loop branch's delay-slot doubling is included in the next control extraction. A port toggle within one refill path saves/restores its temporary registers; data decoding omits hardware side effects. **No firmware is executed.** Stack/caller register preservation belongs to the previously verified static contract.

Bounds reject missing input, invalid lookbehind, overflowing prefixes, excessive bit steps and output beyond a declared **32 MiB** cap. The independent cap precedes source decoding; it is not selected from guessed output sizes. These safe decoder refusals do not claim that the original routine contains equivalent bounds or rejects every malformed stream.

## Complete package results

The [verifier](../../work/verify_software_unpack_v117.py) reads each current source allocation, checks its complete native capture SHA and common loader, preserves all envelope bytes, and compares every output byte and counter with C. The [report](../../outputs/software-unpack-v117/report.json) records hashes, all header words, controls and residuals.

| Package | Packed body bytes | Consumed bytes | Decoded bytes | Unused body bytes | R5 − consumed |
|---|---:|---:|---:|---:|---:|
| B00306710.XB1D | 2,332,056 | 2,332,052 | 4,633,204 | 4 | 20 |
| B00306710.XBD | 2,332,060 | 2,332,054 | 4,633,204 | 6 | 22 |
| B00306790.XB1D | 546,616 | 546,609 | 962,492 | 7 | 23 |
| B00306790.XBD | 546,616 | 546,612 | 962,492 | 4 | 20 |

Every decoded marker is `E5564B30`; its +4 size equals the complete output, +8 is `0C002000`, and +12 is `0C002010`. Total output is **11,191,392 bytes**. The +8/+12 words remain header/address observations, not proof of runtime mapping or whole-body SH code. Each package's decoded hash differs; equal paired sizes do not imply equal images.

Wrapper R5 includes sixteen header bytes. Its residual therefore equals 16 plus unused body bytes, explaining the previous count ambiguity without changing the wrapper contract. The full prefix, wrapper, packed body, unused body bytes and four-byte outer trailer are retained as separate immutable artifacts. Residual/trailer words and partially unused control bits are preserved, **not labeled checksums or disposable padding**.

All twelve declared source controls refuse: LSB control order and a one-byte shifted input produce invalid lookbehind; fixed 1,024-byte cap refuses output. Successful decoded framing corroborates the whole output; acceptance did not depend on seeing a plausible prefix alone.

## Tests, evidence and next work

Thirteen new tests exercise all literal byte values, initial/reused distances, overlap, short/extended lengths, both sides of the 1,280 threshold, EOF, trailers, every truncation of a synthetic stream, lookbehind, prefix overflow, caps and exclusive writes. **1,021 tests pass in 7.757 seconds.** An initial suite-launch TypeError left an empty log; the corrected invocation is preserved separately. It was a launcher error before test execution, not a codec source failure. [Tests](../../work/test_software_unpack_v117.py), [suite log](../../outputs/software-unpack-v117-tests/python-tests-2.log), [source log](../../outputs/software-unpack-v117-tests/report.log), [final ledger](../../work/software-unpack-v117-evidence.json): **4,423 bindings**.

Reproduce against a fresh output directory:

```sh
cc -std=c11 -Wall -Wextra -Werror -O2 work/SoftwareUnpackV117.c -o NEW_BINARY
# The frozen verifier uses the bound work/software-unpack-v117 binary.
PYTHONPATH=work:webapp python3 work/verify_software_unpack_v117.py mbndvdca-entg1v19_valid.iso work/software-unpack-selection-v117.json NEW_DIRECTORY
```

Next inventory associated non-POI map-section string/pointer leads, then validate actual function boundaries and instruction/data relationships before interpreting map fields. Initial boot/MMU/base assumptions remain open. No protected CZ00/PO00 class bodies, semantic reserves or POI bodies were inspected/scored. Production apps and the writer remain unchanged; changed-map export and hardware testing remain deferred under their existing gates.
