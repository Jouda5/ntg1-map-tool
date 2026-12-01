# Original XAH acquisition and header initialization

The original database initializer now opens a generated XAH, publishes its
header, and reaches two independently checked rejection returns in both
decoded firmware images. A version 5 header passes the original width gate
and applies selector 2. The next required frame is the base
`XAC-STRUKTUR    `, distinct from the layered `XAC-STRUKTUR L1` frames.
No generated database has yet initialized successfully.

The [frozen checkpoint](../../outputs/rea-xah-header-initialization-2026-11-05/manifest.json)
extends the [filename prefix checkpoint](REA-FILENAME-PREFIX.md). The
initializer at 2395934 runs the original root constructor and prefix
producer, then calls 2425864 with `ED941.xah`, selected against native
`ED941.XAH`. Sector 33 reaches low backing address 0x16007e40. The
calculated member CRC goes to 2384762; 2385304 is not reached, so this does
not establish body CRC verification. Original compaction moves the bytes to
pool end minus logical length without requiring 16-byte alignment. The
temporary source's backing pointer and length are at +4 and +8. Its +0
view remains null. At 2396098 the original section finder receives this
backing and finds the header. The earlier 144-byte discovery ends at
2396936, an internal boundary.

Three legacy controls cover six paired publications and 98 header reads.
Versions 1 and 2 use a minimum 68-byte frame; version 3 requires 72 bytes.
Labels at frame +24/+40 are copied as bounded strings into root +0/+16,
including zero padding after NUL. Big-endian words +58/+62 go to root
+56/+58. Versions 1 and 2 keep the constructor's root +60 value of 1.
Version 3 reads a full big-endian DWORD at +68 and narrows it to that word.
The earlier discovery encoded only a BE16 at +68, which produced a DWORD
of 65536 and therefore a runtime value of 0. The frozen discovery remains
unchanged. Both option bytes are written as 1/0. The
[legacy storage encoder](../../webapp/ntg/legacy_xah_header.py) emits the
complete framed bytes; the legacy publication controls do not establish
whole-initializer compatibility.

Original 2396938 supplies root +60 to the collation selector at 2435112.
The explicit mode 0 and 2 cases set the control object's +4 and +16 words.
Lazy mode 1 was established separately and does not prove mode 2 sort
semantics. The gate requires root +64..+70 to equal
`20 0c 10 0c 10 0a 12`. Legacy widths use 10/18 in positions that need
12/16 and the original return is −10. The
[version 5 encoder](../../webapp/ntg/xah_header.py) emits a 120-byte header
with the required widths, count at +72 bounded to 4092, and an opaque
16-bit representable value in the DWORD at +76. The low signed half of
field +92 must not be positive; the bounded encoder emits zero. Selector
comes from DWORD +104 and the width array from +108. Additional fields in
later versions remain unresolved.

With count 4 and +76 equal to 2, the version 5 sample allocates the
original 8-byte range pointer table and 1504-byte collection. Their live
pointers are at loader globals +8/+12. Lookup at 2397498 seeks the base
structure. Its absence returns −1 through the original cleanup. Both
profiles return to the original caller boundary in both firmware images
with saved registers and stack preserved. Independent predictions account
for every captured object and all 65536 pool bytes, including the
allocation statuses, released temporary ownership, stale source bytes,
and incremented pool word at +36. The source states and checked returns
are recorded in the [rejection verification](../../outputs/rea-xah-header-initialization-2026-11-05/xah-initializer-rejection-independent-verification.json).
Actual continuation changes only executable scope at ten reached original
call entries. Each entry's opcode, original target and raw admitted words
are checked against both images. This is bounded discovery, not a new
native holdout or an unmodified full system boot.

The prior **“priority 25”** description of the state 13 boundary is
superseded. Original 2009480 → 1981756 identifies the current registered
task: the 456-byte table entry requires bit 0x04 in the word at +12.
Original 2009500 → 1986906 validates the object's +48 class pointer and
sums the two DWORDs at +176 and +180 modulo 2³². Four prepared task
profiles give eight paired runs and sixteen original getter calls without
hooks or services in that trial. Controls cover zero, wrap and a missing
registration flag. The separate call for the unregistered case supplies
its ID explicitly. Original 2009520 → 1985844 scales 25 by eight before a
blocking primitive. The counter and wait units, task creation and full
state 13 scheduler continuation are unresolved.

The [FE caller proof](../../outputs/rea-xah-header-initialization-2026-11-05/fe-key-source-verification.json)
checks nine paired static byte locations: call 2697124 supplies key 1;
2776214 supplies a DWORD from object +132; 2776224 takes the separate
reset path at 3278544. It does not establish execution of those callers,
the object field's producer, or a country-ID mapping. The appended FE
test frame is reused; its key and membership values do not validate a
coherent newly generated FE database.

The [combined code audit](../../outputs/rea-xah-header-initialization-2026-11-05/combined-code-audit.json)
checks 10,735 reached locations, 992 relative targets, 1,017 literal
loads and 80 computed transfers at seven sites. The checkpoint retains
early scope and writable-state stops, the false code candidate at
2392276 (a diagnostic string), and two corrected independent predictions:
the backing pointer is at source +4, and collection status remains 1
while only the range table reaches status 2 on the missing-structure path.
No original report was changed. The tests reject invalid encoder inputs
and altered publication, ownership, return, and task reports.

The next work is to generate and verify a base structure, then follow
layered ranges and later metadata checks through the original code. This
checkpoint changes neither viewer nor any map image or original ISO. No
new vendor or POI body was opened. No phase exit, provider conversion, or
hardware acceptance is claimed.
