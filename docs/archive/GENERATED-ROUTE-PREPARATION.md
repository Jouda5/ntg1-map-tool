# Original route preparation and fork geometry

The generated fork now reaches the original route scheduler after two original
request-preparation fragments. Both decoded firmware builds produce identical
reports on the base, edited and closed forks. The fixture reuses the generated
vector and attribute frames and the authored turn controls.
[Parent route checkpoint](GENERATED-ROUTE-DRIVER.md)

## Endpoint references and budgets

At 3394136–3394226, original 3694540 resolves both 80-byte endpoint registry
rows. It reads the A endpoint and the two T endpoints, sets the destination
reference at their midpoint and computes the distance. The start is
`(1015800, 5559991, 32477)`, the destination is
`(1015931, 5559995, 32476)` and the integer norm is 130. Each endpoint
scale is shifted before addition to obtain the midpoint scale.

Original 3695300 selects distance band zero and writes the six budget rows.
The wrapper copies the first three columns into the scheduler arrays.

| Row | First | Second | Third | Fourth |
|---|---:|---:|---:|---:|
| 0 | 240 | 470 | 3860 | 40 |
| 1 | 140 | 370 | 1560 | 60 |
| 2 | 200 | 450 | 1500 | 60 |
| 3 | 300 | 700 | 2800 | 60 |
| 4 | 420 | 800 | 1000 | 2 |
| 5 | 380 | 2500 | 10000 | 0 |

At 3395128–3395148, the wrapper runs 3694540 again and calls 3707658.
The latter writes the full reference table at `0xc647d90`. The active
rows hold start, start, destination and destination. The two interval
weights are respectively `(0,0)`, `(130,0)`, `(0,130)` and `(0,0)`.
Attachment count and flags are zero. The other eight rows stay empty.

The harness supplies request indices, the endpoint registry, attempt one, the
mode-zero configured filter, an empty optional attachment slot and zero source
weights. It composes the two fragments at declared boundaries and enters the
scheduler in the same memory. The scheduler returns, then the harness calls
the original selector. Full wrapper orchestration and production settings
provenance remain open.

## Geometry commit and turn controls

After the first turn-aware expansion returns, the geometry caller reads the
forward pair list through 3682624 → 2379386. The original lower reader writes
neighbor count three at frame +0x1c38 and pair count zero at +0x1c3c in all
three cases. This is the count passed to 3676940 for both P and D. The
predicate returns one and 3682734 changes a cost term from 4200 to zero
for each. The later 3682904 → 3676436 commits each 152-byte slot. This
separates the predicate's cost decision from the commit.

| Case | Turn-aware fork slots | Geometry commits | Legal meetings | Selected path |
|---|---|---|---:|---|
| Base | P, D | P, D | 16 of 16 | A→P→G→T |
| Forbid A→P | D | P, D | 8 of 15 | A→P→G→T |
| Close both turns | Empty | P, D | 0 of 14 | A→P→G→T |

The selected score is 20242 in each case. Both restrictions reject the
selected path. Next trace the candidate gate before the geometry commit and
the physical inputs to the original pair reader. A nonempty serialized
pair-list control should distinguish its effect on scoring from any effect
on eligibility. Check committed slots, queued predecessors and final legality
separately.

## Reproduction and limits

The replay and verifier are versioned and create outputs exclusively.
The retained pilots record the divider admission and instruction-support
stops, the observer's call/return correction and the correction to the
56-byte geometry stride and signed immediate. The verifier derives the
prepared geometry, checks the pair predicate and reconstructs each meeting
chain against the authored directed graph. It checks 11,976 paired code
locations and verifies the original computed transfers. The generated fork
is a bounded control. Provider conversion and both derived-image viewer checks
remain open.
[Verification](../../outputs/generated-route-preparation-2026-11-06/verification-v2.json)
