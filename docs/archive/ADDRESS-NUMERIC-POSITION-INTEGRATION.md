# Wider numeric address positions and viewer services — November 4, 2026

The corrected numeric readers now feed additive Python/Swift position paths
and both viewer services. **59 declared cases / 118 original firmware calls**
pass independent complete caller-state checks; both implementations match
the resulting point, reference, candidate/group and endpoint ownership. This
extends numeric address lookup beyond the earlier right-side byte profiles.
It does not generate addresses, settle section counts or complete a map writer.

Python's [NumericAddressPositionReader](../../webapp/ntg/address_position_numeric.py)
reuses the established geometry/name/fallback reader and replaces positive
numeric selection with the corrected numeric grammar. The additive
[Swift position version](../../explorer/Sources/AddressPositionNumeric.swift)
retains the independent geometry/name/fallback implementation and uses
`HouseNumericReader` for numeric groups. Build it instead of the frozen
`AddressPosition.swift`; they intentionally provide the same viewer-facing types.

## Selection and reference behavior

The first group matching either numeric slot in candidate order supplies its
first available registered reference. The point remains the original road
midpoint; a larger numeric value does not interpolate along the road. Existing
nonpositive street-association fallback is retained and regression-checked.
Raw low-4 controls can accompany numeric queries without an assigned alphabetic
or user-visible meaning.

Working offsets and packed references differ. A declared later-group control
produces working word index **16,434**, byte offset **32,868**; the original
reference mask yields descriptor byte **100**. Both readers now apply that
mask before locating the road. The original returns reference `0x00070064`
and its independently verified midpoint for this case.

The APIs do not infer global vector absence from a member's missing data.
References outside the supplied member are unsupported unless the caller
explicitly supplies `known_missing_blocks` / `knownMissingBlocks`. Only those
declared missing vectors may be skipped in a continuation chain. One control
declares block 1 missing and selects a subsequent block-0 reference. Loaded
vectors cannot simultaneously be declared missing. Normal viewer services
supply no such assumptions and refuse unresolved cross-member references.

## Original execution and independent verification

The [final declaration](../../outputs/house-position-numeric-2026-11-04/v3/declaration.json)
contains all 50 semantic numeric profiles, a right-derived-only match, working
offset masking, explicit missing-vector continuation, alias/candidate order,
a wide miss, a raw-control/wide match and three exposed Monaco class-8/C/D
queries. Numeric bytes are generated from declared endpoints; synthetic
references target a structurally complete two-node/one-road fixture. Supplied
ATTRIBUTE/namespace inputs remain explicit; this fixture is not a provider-map
compiler, vendor quantity rule or generated section-count proof.

Original caller 3253916 runs through indexed open/parser, membership, iterator,
first-reference production, geometry, copy and midpoint instructions. The
[independent verification](../../outputs/house-position-numeric-2026-11-04/v3/native-verification.json)
checks every caller-local byte (232), complete cache/context, guarded point/
reference results, collection/root/descriptor/array/stack state, call ownership,
2,796 source reads and allowed writes. Both images pass all 118 calls: 116
successes and two deliberate misses. The generic selection model is separate
from both production readers and preserves the caller's initial canaries.

[Reader verification](../../outputs/house-position-numeric-2026-11-04/v3/reader-verification.json)
also checks the selected candidate/group from actual original call order,
point/reference bytes, both complete endpoint points, numeric coordinate/scale
fields and physical descriptor offset. The
[code audit](../../outputs/house-position-numeric-2026-11-04/v3/code-audit.json)
checks 2,480 locations, 301 encoded relative targets and 151 literal loads
against retained REA captures and both images. Actual branch edges were not
retained. Warm publication, registry/cache/storage and specified services are
still bounded execution conditions; no full boot or device test is claimed.

The initial preflight failed to store negative synthetic coordinate bounds as
32-bit bit patterns. V2 then completed all original calls and reader point
comparisons, but independent structural verification rejected the unset
**group** bounding box. Those sources/results/failures are retained. V3 adds
the correct group bounds and passes every independent check; production reader
code is unchanged between V2 and V3. The three exposed source cases are reused
corroboration, not holdouts or newly discovered semantics.

## Viewer integration and actual image checks

The browser entry point is
[address_numeric_app.py](../../webapp/address_numeric_app.py), using the additive
verified-disc service and the existing address panel. The new native build is
`outputs/NTG1 Numeric Address Explorer.app`, compiled from the wider position
version and the existing query/service/panel/map code. Previous viewer apps and
frozen files remain unchanged.

Both service paths read the actual previously validated derived ISO. The
[native disc report](../../outputs/house-position-numeric-2026-11-04/v3/native-disc-verification.json)
and [browser HTTP report](../../outputs/house-position-numeric-2026-11-04/v3/browser-http-iso-verification.json)
each verify all nine protected ISO manifests and match all three wider Monaco
queries to original firmware points/references and runtime base 40,457. The
browser check invokes the actual image-open/address handlers through Flask's
test client. Fresh GUI clicks/screenshots were not performed. The base viewer's
historical section-wide inferred decoder/overlays are not replaced by this
address-query integration.

All five position test groups pass, including 12 semantic output corruptions,
explicit/unknown registration, offset masking, invalid-road refusal and the
preserved fallback. All 12 browser HTTP service tests and 14 compiled native
service/query-model checks pass, including image-switch, stale-result, domain
and verification guards. Xcode's initial GUI build failed when its macro
subprocess tried to create a nested sandbox; the V2 build uses Swift's supported
`-disable-sandbox` subprocess option while retaining the surrounding execution
restrictions. It compiles and ad-hoc signs successfully. Both logs are retained.

Verify saved results with `python work/verify_numeric_position_readers.py`
or `python -m unittest discover -s work -p test_numeric_positions.py -v`.
Use the virtual environment for browser service tests. Trial builders and
direct report writers target exclusive/versioned artifacts; preserve the
frozen app/output when rebuilding another version.

## Remaining work

Stop expanding the completed numeric reader/midpoint matrices. Address header
+36 still yields the rejected 913-versus-940 side-count result; physical side,
locality/postcode and relocation generation remain open. Next investigate
concrete consumers of the forwarded header word/context +12, or required
locality/name metadata producers, only where they discriminate a writer input.
Do not fit another count formula or invent a value from the positive gate.
The original ISOs are untouched; the only image read here is the existing
restricted rename, not a newly generated network.

Phase 1/2 forward quantities and relationship/travel generation remain critical,
followed by supported hierarchy, general graph/name mutations, reproducible
image writing and the independently checked licensed provider conversion.
The full Phase 1–6 goal remains active; POIs/hardware stay deferred.
