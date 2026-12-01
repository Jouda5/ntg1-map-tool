# Selected locality-group table — static checkpoint

November 5, 2026. Following the [global locality query checkpoint](REA-GLOBAL-LOCALITY-QUERY.md),
the original selected-group getter now has a concrete table producer and root
metadata dependency. This checkpoint establishes static provenance in both
unchanged software images. It executes **no target instructions**, opens no new
vendor/POI map body or ISO, and changes no writer, image or viewer admission.

## Table and selection

Firmware coordinates below are offsets in the decoded image at base
`0x0c002000`; RAM addresses are given explicitly.

| Entry | Static operation |
|---|---|
| 3278384 | Read selected index at `0x0c464498`; return signed 16-bit row field +4 from the 20-byte table at `0x0c5e7928`. There is no index validation inside this getter. |
| 3278408 | Return the selected row's 32-bit name ID at +8. |
| 3278432 | Clear the 16-bit count at base+4596884, repeatedly call 2194616 with index/count and the next row, stop on nonzero status, zero key or 100 rows, then zero one terminal 20-byte row with 651444. |
| 2194616 | Sign-extend the input index to 16 bits and call metadata reader 2194000. |
| 3278544 | Store the supplied index directly, without validating it. |
| 3278644 | Scan nonzero row keys; on a match store and return its physical index; on miss return -1 without selecting another row. |

The builder does not first clear the entire row table. The row reader initializes
named fields while leaving padding +6..7 and +18..19 untouched. The terminal row
is separately zeroed. Future execution checks must compare full rows and guards,
including padding, rather than only returned group values.

## Metadata dependency and fields

Reader 2194000 calls root pointer getter **2134584**. That getter requires the
global ready flag and reads **root+204**; a missing pointer returns -1. The
reader checks an epoch, uses option getter2149112, admits versions1..4, obtains
the record region through the big-endian offset at framed+28 and reads the
16-bit record count at framed+32. Negative or out-of-count indices fail.

| Frame version | Record representation | Runtime row fields |
|---|---|---|
| 1 | Fixed 8 bytes | BE16 key at0, BE16 group at2, BE32 name ordinal at4; count at runtime+12. The derived +14 flag depends on whether the key lies in18..19. |
| 2 | Fixed 8 bytes | BE16 key at0, byte group at2, flags byte at3, BE32 name ordinal at4; flag bit0 goes to runtime+14. |
| 3–4 | Variable `LD` records, BE16 stride at2 | BE16 key at4, byte group at6, flags at7, BE32 ordinal at8; flag bit0 goes to runtime+14 and bits1..2 to+16. Prior rows are traversed using their stored strides. |

The final name ID is statically composed as
`(ordinal & 0x3ffff) | ((group & 0x3ff) << 18)`.
The exact literal is **1023**, not127. Later ORT publication admits group0..127;
the selected getter returns its signed row value. These are separate contracts.
No supported physical group or filename rule follows for values above127.

The firmware registry's `COUNTRY` row at2433148 points to callback2431496.
That callback targets **root+428**, so it does not establish publication of the
needed root+204 pointer. The captured SMART-header callback is also retained as
discovery evidence; no source association for root+204 is promoted here. Names
such as country, locality or group do not prove the unresolved key meanings.

## Verification and continuation

[The audit](../../work/audit_locality_group_ownership.py) requires clean reached
local traces for ten entries, exact firmware hashes and paired bytes. Two
code-evidence passes independently check retained Rizin opcodes, signed relative
targets and literal bytes: **529 locations,42 relative targets and52 literals**.
Its `code_proof.executed` member is an inherited
auditor field name containing **static locations**, not execution evidence.
Indirect calls and their runtime operands remain unexecuted. The
[checkpoint manifest](../../outputs/rea-locality-group-ownership-2026-11-05/manifest.json)
preserves the query checkpoint and every inherited binding.

Next identify the original publisher/source of root+204. Then declare generated
version1..4 metadata controls before scoring original reader, table builder,
key/index selection and both getters. Include empty/one/many records, duplicate
and zero keys, missing selection, 100-row termination, padding fills, version/
tag/index errors and ten-bit versus later seven-bit boundaries. Bounds imposed
by the harness must remain distinct from original diagnostics.

Compose actual returned admissible groups with the already completed ORT
allocation/publication/read/search path. Establish original filename construction
separately: the earlier supplied `ED722_3.ort` string is not that evidence.
Required profile/language, supplementary/excess, integrity, tag/trailer and
locality/postcode/address association inputs still block complete locality and
image generation. Phase1/2 foundation exits remain critical for a new road
network. POIs and hardware remain deferred; the overall goal is unfinished.
