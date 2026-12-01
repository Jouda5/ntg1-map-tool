# Corrected Python and Swift numeric readers — November 4, 2026

The additive [Python reader](../../webapp/ntg/house_numeric_reader.py) and
[Swift reader](../../explorer/Sources/HouseNumericReader.swift) now agree on
**396 cases / 714 groups**, including every logical street in the complete
exposed Vatican/Monaco sections, eight low-4 controls, all 50 generated numeric
profiles and four new extended-reference controls. Each implementation matches
all **344 saved number-membership queries** and the relevant original group
context fields. The new four controls additionally pass full 128-byte original
context/EOF checks on both firmware images: eight image executions, 16 original
indexed-open/iterator entries.

This implements the corrected numeric grammar in production-library locations.
The earlier position APIs and both viewers still use their bounded profiles;
this checkpoint does not widen their admission or complete address generation.

## Public contract

Python's `read_numeric_groups(frame, street_id)` and Swift's
`HouseNumericReader.read(frame, streetID:)` return equivalent street/group data:

- Queried/canonical logical street IDs and complete backward-alias chains.
- Ordered groups with frame-relative start/end and reference-chain offsets.
- Raw numeric flags, original normalized classes, positive first/last endpoints
  and step 1/2, separately for both numeric slots.
- Local block/word references, including extended block IDs and relative carry
  between references/groups with modulo-32,768 word arithmetic.
- Ordered raw low-4 controls, the control active at each group and the terminal
  control value. Their user-visible meaning is not assigned.

The readers support the [version-5 contract](REA-HOUSE-NUMERIC-ENCODER.md):
variable-width singles, compact 10-bit ranges, signed-delta and 16-bit endpoint
ranges, right-derived C/D ranges and extended E/F endpoints. The right-derived
step comes from its own descriptor. Endpoints stay compact; reading a range up
to `0x7fffffff` does not enumerate its numbers.

Python also exposes `find_numeric_group(frame, street_ids, number)`. It returns
the first group matching either numeric slot in candidate order, without
selecting a physical road or point. Swift's `NumericSide.contains` supplies
the same membership operation for callers that retain the street/group data.
Aliases are included in the street-read result.

Both implementations validate framing/index bounds, alias termination and
backward targets, reference termination, a first absolute reference, positive
signed-32-bit endpoints and step-two parity. Unsupported profiles raise a host
error: old versions, right nibble 4, left C/D, zero flags inside an ordinary
stream, nonpositive/overflowing endpoints, overlong integers beyond five bytes
and malformed input. Low-4 control-only/trailing records retain their raw
control result even when no numeric group follows. Header +36 is checked only
through the established signed-positive runtime gate; its generation rule is
still unknown.

## Evidence and independent comparisons

[The declared cases](../../outputs/house-numeric-readers-2026-11-04/cases-v2.json)
reuse 392 saved original-code cases from the
[numeric encoder](REA-HOUSE-NUMERIC-ENCODER.md) and
[complete source stream](REA-HOUSE-NUMERIC-SOURCE-STREAM.md). These are reused
validation evidence, not fresh source firmware executions or holdouts. No
completed numeric/membership matrix was rerun in firmware.

For every group, validation checks original normalized classes, numeric
endpoints, group end, chain start, active/terminal controls and final reference.
Complete Python/Swift output parity covers all intermediate reference lists;
generated cases also compare those lists with the declared semantic references.
Original intermediate reference stores are not separately snapshotted.

The four fresh reference controls cover block 128, block 32,767, mixed absolute/
relative widths and a negative relative delta wrapping word 0 to 32,767. The
inherited independent stream model predicts every original context byte and
EOF effect. The [new bridge audit](../../outputs/house-numeric-readers-2026-11-04/bridge-code-audit.json)
checks 903 executed locations, 112 encoded relative targets, 55 literal loads
and 94 observed iterator edges against both images and retained REA captures.
Publication edges were not collected; declared logged lock services remain
boundaries. The prior source/generated code audits are inherited.

The final [V2 report](../../outputs/house-numeric-readers-2026-11-04/v2/verification.json)
reuses the 392 successful V1 reader records and runs the four corrected bridges.
V1's four failures are retained: a local variable shadowed the publication module,
and one final relative reference mistakenly retained its continuation bit. The
latter failed the independent model before original execution; neither issue
is classified as firmware rejection. V2 changes only the bridge harness/control
and leaves both reader implementations unchanged.

A prior Python import preflight also failed because this host needs postponed
evaluation of `list[int]` annotations. Its source/error are retained separately;
the annotation correction preceded declaration and scoring. Swift type checking
and optimized compilation succeed with Swift language version 5.

## Checks, reproduction and remaining work

All five [test groups](../../outputs/house-numeric-readers-2026-11-04/reader-tests.log)
pass: complete native-evidence verification, 25 malformed host-input refusals
in both languages, signed-positive header gates/type domains, candidate
precedence/large compact ranges and 14 corrupted/incomplete report refusals.
These are reader host guards, not a new firmware malformed-stream contract.

Verify saved results with `python work/verify_house_numeric_readers.py` and
`python -m unittest discover -s work -p test_house_numeric_readers.py -v`.
The direct test-script entry point and trial runners exclusively create their
declarations; use a new version/output when deliberately repeating them.
Swift's standalone JSON-lines adapter can be rebuilt from
`HouseNumericReader.swift` and `HouseNumericAudit.swift` with `swiftc
-swift-version 5 -O`; neither AppKit nor the historical viewer is needed for
the core reader.

Next compose these readers with the existing address-position/reference logic
in additive Python/Swift paths, verify candidate precedence and full point/
ownership results for the wider numeric forms, then expose the admitted result
through both viewers. Explicitly handle unknown controls and actual road/vector
existence rather than deriving a physical side from slot names. Preserve the
frozen historical inputs and reuse the completed geometry/vector contracts.

Address counts, physical side/road selection, locality/postcode, graph relocation,
name/search generation, the Phase 1/2 foundations, supported hierarchy, general
writer and licensed provider conversion remain required. The count hypothesis
913 versus 940 and the 1,059 broader quantity failures remain rejected. Original
members and ISOs are unchanged; POIs/hardware remain deferred.
