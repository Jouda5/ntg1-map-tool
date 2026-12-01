# Original address reference to road geometry

Completed October 29, 2026, from declarations and native runs retained on
October 27. This extends the [first-reference checkpoint](REA-HOUSE-FIRST-REFERENCE.md)
by composing original wrapper **2166072 → 2165822** with actual retained vector
bodies and the original ATTRIBUTE dictionary. It establishes the two road
endpoints returned for the first address reference. House-number interpolation,
the full outer address caller, address export and general map generation remain
unestablished.

## Evidence and result

The checkpoint is `outputs/rea-house-reference-geometry-2026-10-27/manifest.json`.
Its parent is the first-reference manifest, SHA-256
`b631d0f5d005d45b24704f34b0dcafbb01522141bb54f51d2ea36a147db0d4d1`.
The original two decoded firmware images execute in the existing initialized
SH instruction harness. This is controlled execution, not a full device boot.

| Declared group | Executions across both images | Independent result |
|---|---:|---|
| Point coordinates, extended ranges, origins, scales, vector IDs, descriptor flags and endpoint selectors | 30 | Full state and source-read checks pass |
| First auxiliary attribute pair and selectors | 12 | Full state and source-read checks pass |
| Five retained Vatican/Monaco address groups, selectors 0 and 1 | 20 | Full state and source-read checks pass |

All 62 cases execute original indexed house-number open, first-reference decode,
and geometry construction in one shared state. The independent checker uses
raw source records and separate point/reference arithmetic; it imports neither
the execution producer nor the instruction engine. It verifies complete
128-byte cache/output buffers, the 10,240-byte geometry context, house-number
context, root/tail, descriptor and full collection. It checks 1,552 observed
dictionary/vector reads against retained bytes and their registered addresses.

The retained REA audit covers all **1,751 executed instruction locations**, 192
direct branches and 123 PC-relative literals using 232 complete captures.
An independent audit verifies instruction bytes, signed branch displacement
and literal bytes in both firmware images. Printed disassembler branch labels
are not used to override structured destinations and raw bytes.

Fifteen verifier tests pass: three positive complete groups and twelve rehashed
semantic corruptions. Altered coordinates, auxiliary data, guards, endpoint or
quantity requests, unexpected quantity calls, wrong vector addresses/root,
modified source reads, source writes, missing original readers and undeclared
hooks are rejected for their expected semantic reason, not merely a stale hash.

## Supported behavior

Wrapper 2166072 sign-extends its endpoint selector to one byte and calls 2165822
with request register R7 equal to zero. The original path reads both points
through 2168820. Selector zero returns the descriptor's **target point first**
and source point second; a nonzero selector returns source first and target
second. The selector byte is retained in the result. Selector 255 is covered by
a synthetic control. The returned coordinates are native integer coordinates;
this checkpoint does not assign them geographic units.

The result occupies 68 bytes of a 128-byte guarded buffer: primary point at 0,
encoded road reference at 12, secondary point at 16, normalized attribute at 28,
auxiliary words at 32/36, flags at 40, vector header word at 44, defaults
`0x3ffff` at 48/52, and zero scalar/ETA/heading fields at 56/60/64, with selector
at byte 66. The remaining guard bytes are unchanged. No quantity-calculation
entry is executed for this wrapper's zero request.

| Reused source group | Encoded first reference | Source point | Target point |
|---|---|---|---|
| Vatican street 18 | `0xfcd503f0` | (896918, 4656002) | (896891, 4656106) |
| Monaco streets 5 and 6 (alias) | `0x9e092c1a` | (534201, 4859861) | (534189, 4859876) |
| Monaco streets 255 and 256 (alias) | `0x9e0925be` | (534352, 4859663) | (534339, 4859682) |

The ATTRIBUTE frame is 8,220 bytes from the previously known ED722.xah member.
Its acquisition verifies the complete 1,077,088-byte member against SHA-256
`5b5d288a29e9a3fcc882a54a04ac7ef7eb1b0f293502825c39bab8693f22d694`.
The original ISO was read only. No new geographic validation reserve was opened.

## Preserved failure and boundaries

The initial independent model deliberately refused auxiliary attribute pairs.
It passed the first 30 controls but could not verify the Vatican source profile,
whose attribute `0x420110a6` contains the first pair. The empty initial source
verification file and explicit `source-verification-boundary.json` are retained.
This was a model scope boundary, not a firmware rejection.

Version 2 adds the first pair from original instructions 2167654–2167694: two
16-bit words, with their high bits masked (`0x7fff7fff`), populate cache +56.
Twelve separately declared paired controls verify this extension before it is
applied to the unchanged twenty source executions. The second auxiliary pair
(attribute bit 28) remains explicitly refused. The synthetic fixture is a
bounded two-point consumer fixture, not a generated valid whole-map structure;
its pair words alias pre-existing toy backlink/terminal words.

Vector registration, context retrieval, a forced cold-cache miss and single
allocation remain explicit services. Four-byte memcpy, locks and diagnostics
retain their declared harness boundaries. Original collection-store evidence
supplies the runtime base pair, which the host materializes in the collection;
this checkpoint does not rerun the whole initializer. It does read actual vector
bodies through original geometry readers, unlike the preceding registration-only
reference checkpoint. Reused Vatican/Monaco cases corroborate the rule; they are
not held-out validation.

## Next dependency

Execute original outer caller **3253916** with declared candidate street IDs and
the requested house number on its entry stack. Verify candidate/group choice,
result copy ownership and its separate output reference. Retained static code
shows the numeric path calling the now-composed reference/geometry functions;
the nonpositive-number path instead calls 2175468 and remains a separate scope.
Do not infer interpolated house positions merely from these road endpoints.
Quantity/travel generation remain the Phase 1/2 critical path; this result closes
one required address consumer dependency only.

Reproduce the independent checks with:

```sh
PYTHONPATH=work python3 -m unittest work/test_house_geometry_reports.py -v
PYTHONPATH=work python3 work/verify_house_geometry_inputs.py outputs/rea-house-reference-geometry-2026-10-27/source/report.json
```
