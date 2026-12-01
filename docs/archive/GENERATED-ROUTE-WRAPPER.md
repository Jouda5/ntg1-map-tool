# Original route retry and a topology-preserving closure

November 7, 2026. Both firmware builds now execute the original scout
wrapper through its final return on the generated fork. The first
attempt honors both ordinary node pairs. With zero meetings, the
wrapper restores its saved context and reports `KEINWEG`. Its retry
relaxes geometry eligibility, reaches 14 forbidden meetings and returns
`OK` with A→P→G→T. This makes first-attempt legality insufficient for
admitting this generated map profile.
[Node-pair checkpoint](GENERATED-ROUTE-NODE-PAIRS.md)

## Failure transfer and retry

The replay enters the original context-save call at 3394268. The
wrapper initializes both queues, the full 2,250-node free list and
the route annotation tables. It prepares the endpoint references
and calls the scheduler from 3395160.

On the first closed attempt, 3395182 calls 872332 with error code 1.
Original 1040876 writes that code to the saved context. The P1 restore
target at `0x8c451558` uses the original code at file offset 4519256.
The original RTE restores the status and resumes at 3394272, with
the saved stack and preserved registers. The original formatter
publishes the error label. The selector remains unreached on this
arm. The replay supplies the current task object, inactive callback
and privileged processor state. The instruction extension uses the
Renesas status-register, banked-load and RTE definitions.
[Renesas SH-4A Software Manual](https://www.renesas.com/en/document/mas/sh-4a-software-manual)

The wrapper's retry policy advances the attempt counter from one to
five. It sets four profile flags including `0xc6ab320` before the
second scheduler run. At the final return, the node-pair closure
selects A→P→G→T at score 24442. Every one of its 14 candidates violates
an authored turn restriction.

## Representing the restriction as topology

For one forward-only arrival, the test writer puts prohibited
departures on a separate physical node at the same coordinates.
The allowed departures stay connected to the original arrival.
The writer regenerates the physical addresses and the short
relationship groups. An independent movement comparison checks
that the split preserves every authorized movement, and the raw,
Python and Swift readers verify the two complete standalone frames.

| Control | Meetings by attempt | Legal final meetings | Original result |
|---|---|---:|---|
| Ordinary pairs, one forbidden turn | 8 | 8 | OK, A→D→H→T |
| Ordinary pairs, both turns forbidden | 0, 14 | 0 | OK, forbidden A→P→G→T |
| Split topology, one forbidden turn | 8 | 8 | OK, A→D→H→T |
| Split topology, both turns forbidden | 0, 0 | 0 | KEINWEG, return value 0 |
| Closed P attribute with generated cost settings, both turns forbidden | 7 | 0 | OK, forbidden A→D→H→T |

The split closure survives both attempts with identical geometry
coordinates and no candidate meeting. Both builds return through the
original no-route arm after the second recovery. This profile covers one
arrival and forward-only stored links at the edited junction. It does
not yet establish general multi-arrival turn encoding or the treatment
of split vertices by hierarchy, address and provider conversion.

## Closed-link cost settings

The configuration slice at 3688860 selects weights 51, 205, 0 and 128
in the four supplied profile cases. The cost slice calls original
3688680, 616518 and, for nonzero weights, 3400772. It writes the cost
pair at `0xc646418` and `0xc64641c` at 3689668 and 3689692. With
weight zero the words are 636 and 17,180,100. In the live closed-link
replay the previously unmapped instruction 3696728 reads 17,180,100
twice. The wrapper completes, with all seven final meetings taking
the forbidden D turn. The supplied configuration bytes remain an
input boundary.

## Evidence

Five paired wrapper controls, four paired cost controls and two
standalone frame readbacks are independently verified. The original
code audit checks 13,832 paired locations. Earlier formatter and
annotation-table setup stops, two settings-fragment boundary
corrections and the original illegal-route outcomes are retained.
The replay uses a supplied wrapper prologue frame and earlier
request/registry and budget setup. Provider conversion and
derived-image acceptance remain open.
[Independent verification](../../outputs/generated-route-wrapper-2026-11-07/verification-v1.json)
