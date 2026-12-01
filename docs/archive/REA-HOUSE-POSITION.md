# Original numeric address position selection

October 29, 2026: original caller **3253916** now executes through indexed
house-number lookup, membership, first-reference production, road geometry and
position copying. For the declared positive-number profiles, the result is the
**midpoint of the first road reference of the first matching group/candidate**.
The number selects a group; this path does not interpolate its position within
that group's numeric range. This closes a numeric address-consumer dependency,
not address generation/export or the whole implementation plan.

The parent is the [reference-to-geometry checkpoint](REA-HOUSE-REFERENCE-GEOMETRY.md),
manifest SHA-256 `cfe956861206ea7bd0dd5ec99ef0cfa40f53764f99e4e5d9327a8f90a087c654`.
New evidence lives in `outputs/rea-house-position-2026-10-29/`; its manifest
preserves all parent bindings. No source ISO or historical input was modified.

## Original call and output ownership

The caller takes optional point output in R4, optional road-reference output in
R5, the candidate street-ID array in R6 and its signed count in R7. The requested
number is the first argument on the entry stack. Positive numbers use the path
verified here; nonpositive numbers branch to **2175468**, which remains a separate
unexecuted fallback dependency.

Before searching, the original caller initializes a provided point to twelve
zero bytes, copied from its ROM constant, and a provided reference to zero.
It opens candidates in array order with 3325380, tests groups with 3326216 and
advances groups through 3325070. Exhaustion or a nonpositive candidate count
returns -1. Original diagnostic behavior for rejected candidates remains in the
trace; a later valid candidate can still succeed.

On a match it calls 3327658, then 2166072 with selector zero and a local geometry
buffer. When point output is requested, original 616380 copies the target point
to that output and **1995672** combines it with the source point. The independent
reference output receives the encoded road reference at local geometry +12.
Success returns 0, not the candidate index. Null output pointers skip their
writes; a successful numeric match can return success with both outputs null.

The original midpoint function adds each pair of 32-bit coordinates with
32-bit wraparound and then arithmetic-shifts right by one. Negative odd sums
round downward. Its 16-bit field at point +10 is formed by adding the separately
halved unsigned endpoint fields, not by halving their sum. Thus two source
values 36535 yield 36534. Bytes 8–9 retain the copied target's values. These
are native point bytes; no geographic units or physical distance interpretation
are newly asserted here.

## Executed and independently checked evidence

| Declared experiment | Cases across both firmware images | Result |
|---|---:|---|
| Coordinate/origin/scale/ID variants, optional outputs, candidate order/count, numeric miss, range endpoints, later group and step-two miss | 56 | Pass |
| Signed coordinate-sum wrap and negative odd sums | 6 | Pass |
| Reused Vatican/Monaco numeric matches, misses and aliases | 24 | Pass |
| Initial discovery query miss | 2 | Correct -1 and initialized output bytes |

The initial discovery used query 1 in a synthetic record containing only 7.
Its misleading positive-case name and actual -1 results are preserved. The
independent model verifies the miss. Subsequent controls explicitly declare
matching queries before execution; the discovery was not relabeled as a match.

The independent model imports neither the instruction engine nor the execution
producer. It reconstructs candidate/group state and references from raw records,
decodes endpoint points independently and applies the byte-level midpoint rule.
The verifier checks complete 232-byte caller locals, guarded point/reference
buffers, cold cache and context, collection, root/tail, descriptor, candidate
array, stack argument and original call sequences. Actual observed vector and
ATTRIBUTE reads are checked against their declared buffers; write ranges and
the unchanged source inputs are checked as well.

Fifteen verifier tests pass: four positive experiment groups and eleven rehashed
semantic corruptions. Tests reject altered midpoint/scale/guard/reference/local
bytes, the wrong stack query, candidate order, missing or redirected midpoint
calls, a hooked midpoint function and altered source reads. Corruptions fail
their expected semantic checks rather than merely mismatching file hashes.

The complete retained REA audit covers **2,009 executed instruction locations**,
231 direct branches and 147 PC-relative literals using 234 captures, with
independent byte/branch/literal checks in both images. `code-audit-v2.json`
includes the added arithmetic boundary runs; the initial audit is retained.
No shared instruction-engine change was needed.

| Reused source query | Status | Native point (x, y) | +10 field | Road reference |
|---|---:|---|---:|---|
| Vatican street 18, number 1 | 0 | (896904, 4656054) | 37636 | `0xfcd503f0` |
| Monaco street 5 or alias 6, number 1 or 3 | 0 | (534195, 4859868) | 36534 | `0x9e092c1a` |
| Monaco street 255 or alias 256, number 5 | 0 | (534345, 4859672) | 36534 | `0x9e0925be` |
| Vatican 18/number 2; Monaco 5 or 6/number 2; Monaco 255 or 256/number 6 | -1 | (0, 0) | 0 | 0 |

Both ends of a synthetic 1–9 run and the retained Monaco numbers 1 and 3 select
the same point. This directly distinguishes the observed midpoint behavior
from an assumed fraction along the road based on the house number.

## REA execution and remaining scope

REA MCP tools were absent in this session. The installed public REA 6.7.0
launcher was located from existing registration. An offline npm lookup failed;
the existing package was used without installation. Doctor's sandboxed Swift
cache preparation and the first sandboxed provider call failed. The specific
static disassembly call succeeded through the authorized tool escalation, with
module caches directed to temporary storage. The failed provider result and
successful `midpoint-retry.rea.json` are retained. No registration or provider
configuration was changed. Successful CLI evidence does not establish an active
MCP connection.

These are controlled runs of original firmware in an initialized SH harness,
not a full boot or device test. Existing registration/context/cold-cache and
other service hooks remain explicit; the numeric caller, point copy and midpoint
function execute their original bytes. Source examples are reused corroboration,
not held-out validation. Synthetic coordinate-overflow controls test arithmetic,
not geographically valid new maps.

Next establish the separate nonpositive-number fallback and its result ownership
from a declared experiment, then expose only independently checked address
behavior through the bounded reader API. Required count generation, locality/
postcode links, generated search metadata and relocated associations remain open.
Phase 1/2 quantity/travel generation remain the critical path for new-road output.
Hardware acceptance stays deferred and POIs stay parked.

```sh
PYTHONPATH=work python3 -m unittest work/test_house_position_reports.py -v
PYTHONPATH=work python3 work/verify_house_position.py outputs/rea-house-position-2026-10-29/source/report.json
```
