# Requested house-number matching

October 27, 2026. Following [the original indexed house lookup](REA-HOUSE-NUMBER-CONSUMER.md)
has established the original **number-membership predicate** at decoded firmware
offset **3326216**. A new additive Python search API agrees with every admitted
source-context query. This closes the requested-number membership dependency
within the one-group address profile; selection of a single address position or
route destination remains unresolved.

## Original function and controls

The original ABI is `R4 = 128-byte decoded HNR context`, `R5 = requested number`.
For a valid context it returns 1 if either side matches and 0 otherwise. It
preserves the complete context and ABI registers and makes no calls within the
admitted cases. The paired harness executes the original code with no hooks or
runtime services; only context and stack storage are supplied.

The supported canonical context classes are 0 (absent), 5 (single), 2 (inclusive
range) and 3 (inclusive step-2 range). Ascending and descending ranges both work;
step-2 membership also requires the requested number to have the first endpoint's
parity. Class 16 takes the out-of-table nonmatch path. These are context classes,
not an admission of new serialized side forms.

For context version at most 4, requests greater than 65535 are mapped to 65534
or 65535 according to parity. Version 5 retains the requested value. This
synthetic compatibility branch does not establish version-4 frame decoding.
The admitted query domain is a nonnegative signed 32-bit integer.

The [frozen synthetic declaration](../../outputs/rea-house-selection-2026-10-27/controls-declaration.json)
predicts **38 profiles in both images: 76 executions**. It includes left/right
single, ascending/descending range, parity, either-side match, no side, invalid
class and old/new-version wide-query boundaries. The independent mathematical
model imports no execution engine or producer. Complete contexts, status,
original call absence and the full matrix pass
[independent verification](../../outputs/rea-house-selection-2026-10-27/controls-independent-verification.json).

## Actual source contexts

Only after those controls passed, the [source declaration](../../outputs/rea-house-selection-2026-10-27/source-declaration.json)
froze queries 0 through 6 over six original successful open contexts: Vatican
original/edited, Monaco street 5/alias 6 and street 255/alias 256. Both firmware
images execute every query, giving **84 predicate calls**. The complete contexts
come from the previous checkpoint's original publication/index/numeric path;
this is reused exposed source evidence, not fresh reserved validation.

| Source context | Matching queries in 0–6 |
|---|---|
| Vatican street 18, original | 1 |
| Vatican street 18, byte-7505 edit | 3 |
| Monaco street 5 and alias 6 | 1, 3 |
| Monaco street 255 and alias 256 | 5 |

Every other queried value is rejected by the predicate. Both images agree and
all contexts remain unchanged. The
[source verification](../../outputs/rea-house-selection-2026-10-27/source-independent-verification.json)
passes without supplying the selection result or hooking number comparisons.
Empty street 17 remains an earlier indexed-open failure and is not turned into
a successful numeric context for this experiment.

## Search implementation

[find_house_number](../../webapp/ntg/house_number_search.py) composes the previous
bounded `lookup_house_numbers` API with exact single/step-2 number membership.
It keeps the queried/canonical street IDs and alias chain, adds
`requestedHouseNumber` and `matched`, and returns the matching group's complete
existing road-reference chain. A nonmatching query has an empty `groups` list;
`status` continues to describe whether the underlying street lookup succeeded.

The [API check](../../outputs/rea-house-selection-2026-10-27/search-api-native-verification.json)
matches all **84 original predicate results**. For every match, it also checks
each returned reference against the original numeric parser's actual block and
byte-offset stores. It binds the member identity and verifies each context's
provenance in the saved original open result. Five focused API tests cover alias
lookup, complete chain preservation, descending step-2 boundaries, empty and
nonmatching results, and invalid queries. Five checker tests include a passing
complete report and rehashed status/context/call corruption plus incomplete
matrix refusal. All ten pass.

The APIs remain additive and independently callable; they are not wired into
the historical viewer reader. They do not choose one road within a group's
chain, interpolate a position, generate a route destination or admit address
image export. The older reader, repacker and first house checkpoint stay
byte-exact. Header-count generation and locality/postcode semantics remain open.

## Code evidence and next operation

The [code audit](../../outputs/rea-house-selection-2026-10-27/code-audit.json)
checks **114 executed offsets, 24 direct branch targets and two literal reads**
against both images and two complete REA captures. It also checks **296 actual
computed table transfers** against the original signed table bytes and confirms
all 32 table bytes match between the images. Semantic admission remains limited
to the declared context classes; matching table bytes alone do not establish
every class's production rule.

The [bounded caller-lead scan](../../outputs/rea-house-selection-2026-10-27/predicate-caller-leads.json)
finds predicate literal-load candidates at **3004696, 3248588, 3253766 and
3254024**. Each is near a load of the already established indexed-open entry.
Next establish an actual call chain and its requested-number iteration,
reference selection and result ownership. A raw pointer/load candidate is not
yet a confirmed caller. Reuse the completed membership and lookup matrices.

The complete map goal remains active. A1/B1 routing/quantity generation,
hierarchy, locality/postcode/address production and import are incomplete.
[The experimental restricted rename image](REA-RESTRICTED-RENAME-IMAGE.md)
remains available; its native/browser visual acceptance is pending the locked
Mac and hardware acceptance remains deferred.
