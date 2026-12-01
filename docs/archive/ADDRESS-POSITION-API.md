# Address-position reader

November 1, 2026. The additive production reader
[`AddressPositionReader`](../../webapp/ntg/address_position.py) composes the established
numbered-address and no-number paths. It reproduces **78 whole-member native
cases** from the retained paired firmware runs. Its coordinate/midpoint helpers
also match **54 successful synthetic cases**. This is a reader milestone toward
Phase 4; address generation, export and the full implementation remain unfinished.

```python
from pathlib import Path
from ntg.address_position import AddressPositionReader

member = Path('outputs/member-repacker-v16/ED722_MO00_1.xac').read_bytes()
reader = AddressPositionReader(member, runtime_vector_base=40457)
numbered = reader.lookup([256], 5)
fallback = reader.lookup([256], 0)
# numbered: reference 0x9e0925be, native coordinates (534345, 4859672)
# fallback: reference 0x9e09259c, native coordinates (534349, 4859661)
```

Run from the repository with `PYTHONPATH=webapp`. Supply the runtime vector base
from the member's proven XAC-STRUKTUR record. The reader checks every vector ID
against that base; sequence consistency alone is not base provenance.

## Behavior

- Inputs are a complete member, an explicit unsigned 16-bit runtime base, an
  ordered list of logical street IDs within that member, and a signed 32-bit
  house number. Encoded firmware tags and cross-section candidates are outside
  this API. The reader does not mutate the member.
- Positive numbers use the existing version-5 right-side single/range/step-two
  group reader, including its backward aliases and declared refusals. The first
  matching candidate/group supplies its first road reference. A range does not
  interpolate between house numbers: Monaco 1 and 3 return the same point.
- Zero and negative numbers use the first ZE road association of the first
  eligible candidate. The complete compressed name stream is consumed using
  literal/dictionary/prefix/tag and escaped block-trailer framing. The first
  trailer block must agree with the first association. This check prevents a
  stale trailer from silently producing a plausible result.
- Forward descriptors resolve through unique reciprocal reverse descriptors,
  including cross-block references. Group/backlink coverage, vector counts,
  descriptor endpoints, association targets and field extents are checked.
  Attribute and local relationship payloads are skipped through their framing;
  this does not interpret access, turn restrictions or legal routes.
- Both paths return the firmware midpoint. Coordinate addition wraps to 32 bits
  before signed division by two; each endpoint scale is separately truncated
  before addition. The primary endpoint supplies the annotation byte: target
  for numeric lookup, source for fallback. Results expose exact `pointHex`,
  unsigned native coordinate bit patterns, scale, road reference, candidate
  index and selected logical ID. Numeric results also expose the selected
  group and canonical ID. These fields are not GPS coordinates or physical units.
- Supported misses return status/index -1, reference zero and twelve zero point
  bytes. Malformed or unsupported structures raise `InvalidError`. The API
  returns fresh result dictionaries; it does not emulate firmware cache state.

The topology reader supports version-3 framed vectors within the established
offset range, normal/extended coordinates and the existing metadata grammar.
Extended metadata-count 15 combined with optional flags remains a host refusal.
The numeric profile retains the existing house-group limitations, including
unsupported sides and extended absolute blocks. Whole-member native corroboration
is Vatican/Monaco and the already declared derived controls; broader source
acceptance and cache lifecycle/cross-section behavior are not established here.

## Verification

The [declaration](../../outputs/address-position-api-2026-11-01/declaration.json)
precedes batch scoring. The [verifier](../../work/verify_address_position_api.py)
imports the production reader but no execution producer, CPU interpreter or
expected-output model. It authenticates the parent manifest and each of 169
consumed evidence files, then compares directly with saved original-instruction
outputs. Runtime bases come from the retained original-store-verified table.

The [parity report](../../outputs/address-position-api-2026-11-01/native-parity-v2.json)
accounts for all **146 accepted runs** in the numeric/fallback checkpoints:

| Comparison | Runs | What is checked |
|---|---:|---|
| Complete-member API | 78 | Status and every exposed native point/reference output; selected logical ID on success. 72 have both output pointers, six have one or both absent. |
| Synthetic endpoint helpers | 54 | Both complete endpoint points; midpoint in the 50 runs with a result pointer. These toy vectors are not complete members. |
| Explicit exclusions | 14 | Four malformed encoded-tag cases outside the logical-ID interface; ten toy selection misses without endpoint outputs. |

These are reused firmware results, not new native executions or held-out
geographic validation. The retained source files are checked, not reclassified
as newly generated maps. Full firmware state verification remains in the
[numeric](REA-HOUSE-POSITION.md) and [fallback](REA-HOUSE-FALLBACK.md) checkpoints.

All **19 focused tests** pass. They cover parity, aliases, candidate precedence,
number/fallback divergence, range behavior, zero outputs, signed query/ID/base
domains, truncation, backlinks, group extents, counts, reciprocal topology,
stale name trailers, non-descriptor address references, changed association
order, arithmetic wrapping, scale truncation and annotation ownership.

```sh
python3 work/verify_address_position_api.py
python3 -m unittest discover -s work -p test_address_position_api.py -v
```

The initial implementation snapshot is retained. The first verifier attempt
failed on the saved report's embedded case object before comparison; its log
is retained. The first test run failed because its corruption fixture assumed
a zero trailer byte where the original byte was 0x80. The corrected mutation
preserves the continuation bit; the API was unchanged for that repair. Both
failed logs remain alongside the passing results.

## Remaining implementation work

This API is ready for bounded viewer/address-query integration. UI integration,
native Swift parity for this new API, generated address counts/sides and
locality/postcode links, arbitrary name/search generation and association
relocation remain open. No member or ISO is emitted by this reader.

Phase 1/2 forward quantities and relationship/travel generation remain the
critical path to a new road network. The runtime sum still has 1,059 retained
broader length failures; successful address lookup does not resolve them. Seek
new producer/compiler-input or configured-travel evidence before reopening
stopped families, then complete hierarchy, general writer and provider import
as specified in the implementation completion review. Phase 7 stays parked;
hardware acceptance remains deferred.
