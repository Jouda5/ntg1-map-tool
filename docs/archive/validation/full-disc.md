# Full-disc decoder validation

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](../../IMPLEMENTATION-PLAN.md) and [approach review](../../APPROACH-REVIEW.md) for current work. These counts describe a historical recovery image/parser revision, not current verified-source coverage.

All 5,810 XAC members were inspected. This measures the implemented subset; it does not certify full map decoding or encoder correctness.

| Metric | Count |
|---|---:|
| blocks | 59,100 |
| skipped blocks | 43 |
| nodes | 98,828,004 |
| skipped nodes | 54,179 |
| links | 107,752,628 |
| matched links | 107,824,991 |
| declared links | 107,834,415 |
| cross block links | 10,224,921 |
| links without coordinates | 72,363 |
| name associations | 68,324,496 |
| unmatched name links | 11,363 |

46 tiles have a mismatch between reciprocal matches and declared link counts in decoded blocks.
5579 supported name tables decoded; 0 name-table errors; 0 street-association errors.

Damaged blocks and ambiguous coordinates are omitted. A missing or unreadable section header can prevent discovery of later sections, so omitted-block counts do not enumerate everything lost to disc damage. The detailed JSON retains per-file decoder notes.

Street-association decoding includes a byte-for-byte unchanged-data serialization check for each accepted association region. Unidentified block header words and padding are preserved. This is not a relocation test or a complete map encoder.

27 mismatching tiles have no omitted blocks. Counts alone cannot certify topology.

## Association exceptions

None.

## Name-table exceptions

None.
