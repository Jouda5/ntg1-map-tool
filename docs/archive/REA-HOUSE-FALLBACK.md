# Original address fallback without a positive house number

October 30, 2026: original outer caller **3253916** now executes its separate
nonpositive-number path through **2175468 → 2173934 → 2171566**. In the declared
profiles it selects the first road reference of the first usable street-name
candidate and returns that road's midpoint. It uses the **ZE name/association
data**, not the house-number group's reference chain.

This complements [positive-number position selection](REA-HOUSE-POSITION.md).
It establishes bounded consumer behavior and result ownership. Address counts,
generated names/search/associations, relocation, export, quantity/travel generation
and the implementation-plan exits remain unfinished.

## Evidence and distinction from numeric lookup

The evidence folder is `outputs/rea-house-fallback-2026-10-29/`; the date reflects
when discovery began. Its checkpoint parent is the numeric-position manifest,
SHA-256 `ddb555b6e4c704465cf2fe63e375ae6689553b04eb48baf32f16531eb1e0959e`.

The original path publishes the actual ZE frame into the existing collection,
executes metadata routine 2474776 and initializer 2130052, and fills the original
name cache through 2480128 with request `0x42`. The road iterator reads the
name's block trailer and its ZE road association stream. Original geometry
routine 2166118 receives endpoint selector **1**, followed by the already verified
outer point copy and midpoint routine 1995672. The numeric path instead uses
HAUSNUMMERN and geometry wrapper 2166072 with selector zero.

A discriminating control swaps the first two street-18 association words at
member offsets 6434 and 6436, preserving all house-number bytes. The selected
reference changes from `0xfcd503f0` to `0xfcd50424`; the point changes from
(896904, 4656054) to (896884, 4656122). This confirms that the fallback reads the
association order, even when the numeric address reference remains unchanged.
The modified member is a diagnostic fixture, not an admitted exported map.

The caller's zero/negative query inputs, candidate order, optional point/reference
outputs and return status follow the original outer contract. Success returns 0;
exhaustion returns -1 after initializing provided outputs to zero. Nonstreet
records, bad tags, an index at the name count and nonpositive candidate counts
are covered. Invalid/nonstreet candidates before a valid street can be skipped.
The positive-number routine is not called on these runs.

The paths can select different roads for the same street. For Monaco street
255 and alias 256, no number selects `0x9e09259c`, point (534349, 4859661), while
positive number 5 selects `0x9e0925be`, point (534345, 4859672). The independent
models derive each selection from its own raw association or HNR data.

## Independent verification

| Experiment | Cases across both firmware images |
|---|---:|
| Successful discovery after explicit harness repairs | 2 |
| Runtime/candidate/output controls and the association-order mutation | 30 |
| Five reused Vatican/Monaco groups, query zero and minus one | 20 |
| Changed catalog values and a dictionary character | 6 |
| **Total accepted executions** | **58** |

All 58 runs pass independent returned-output verification and complete modeled
state checks. These cover the 232-byte outer locals including the fallback
iterator, 16,384-byte name cache, 10,240-byte metadata/geometry owner, 128-byte
geometry cache, guarded result buffers, the complete published collection,
root/tail and descriptor. Candidate/stack inputs are checked and source reads
must match their exact retained bytes and buffer addresses. No desired reference,
point, metadata result or name-cache content is supplied by a hook.

The state model derives expanded names, catalog pairs and trailer pointers from
raw ZE data. Metadata pointers/counts/base fields come from the raw frame and the
previously original-store-verified section-table pair. Association headers and
the selected word location determine the complete iterator state. The model
imports neither the execution producer nor the instruction engine.

The initial state model reversed two catalog destinations. Its 42 reported
cache mismatches and original model remain retained. Original literals at
2480636/2480640 establish that the catalog's first byte goes to cache +3660,
and its second to +3596. The corrected model was frozen before six new native
controls with catalog pairs `(19, 7)` and `(255, 0)`, and a dictionary byte changed
from `O` to `N`. Their complete cache changes match the raw model; the selected
association and point stay unchanged. Earlier data comparisons are retrospective
corroboration, not held-out validation.

Seventeen verifier tests pass: four positive groups and thirteen rehashed
semantic corruptions. They reject altered result/guard/reference bytes, catalog
and text cache data, trailer pointers, name-cache guards, metadata base, iterator
cursor, root initialization, candidate sequence, source reads and a hooked name
producer. Each corruption fails its expected semantic check.

The retained REA audit covers **2,581 executed instruction locations**, 293 direct
branches and 234 literals using 237 captures. Both firmware images pass the
independent opcode-byte, signed-branch and literal checks. `code-audit-v2.json`
includes the six state controls. The shared instruction engine is unchanged.

## Retained failures and service boundaries

The first discovery stopped in the host publication wrapper because its expected
request snapshot still described HNR after the ZE request had been prepared.
Version 2 refreshes that snapshot before original publication. It then stopped
at a declared memcpy service boundary: the original metadata context copy is
132 bytes, not the guessed 128. Version 3 admits the exact 4/132-byte service
extents established by original instructions. Both earlier paired failures remain
retained; neither is a firmware rejection.

The first long REA CLI capture exceeded the disassembler's effective input
buffer. A capture with an explicit buffer size replaces it in the audit; the
earlier file remains retained but excluded. An early verification/audit attempt
ran before the source-report file existed. The unchanged live run finished;
verification was then rerun, without restarting the producer. Those earlier
empty/error artifacts are retained.

The initialized owner/epoch, vector registration, cold name-cache allocation,
cold geometry-cache allocation, exact memcpy and lock/diagnostic services remain
explicit. The fixture admits one cold name-cache allocation per invocation;
repeated allocations/cache lifecycle and cross-section searches are not established.
The demonstrated metadata/name blocks are complete 16-record cache blocks.
This is original code executing in the bounded SH harness, not a full head-unit
boot. Source examples are already exposed Vatican/Monaco data, with no new
geographic validation reserve. Hardware validation remains deferred; POIs remain
parked.

Next expose the verified positive-number and fallback position behavior through
an additive reader API, preserving explicit supported-profile refusals and testing
native parity. Keep address generation and relocation requirements separate from
this read path, and retain Phase 1/2 generation as the critical path.

```sh
PYTHONPATH=work python3 -m unittest work/test_house_fallback_reports.py -v
PYTHONPATH=work python3 work/verify_house_fallback_state.py outputs/rea-house-fallback-2026-10-29/source/report.json
```
