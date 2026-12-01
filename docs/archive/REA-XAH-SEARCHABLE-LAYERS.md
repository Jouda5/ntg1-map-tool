# L1 anchors for searchable XAH ranges

A section with a positive higher-layer range needs a nonempty L1 range
for the original global lookup. The structural writer can represent an
empty L1 alongside positive higher counts, and the initializer accepts
that layout. The lookup still returns absent for those higher IDs.
The searchable writer rejects this combination before image generation.
[Searchable layer writer](../../webapp/ntg/xah_searchable_layers.py)

The source at 2135840 establishes section bounds from L1. It skips
zero-count L1 entries while looking for the next section bound.
The live control runs lose IDs 16–19 in the dense profile and 2–4
in the sparse profile. The values still lie within the header's total.
[Original live query evidence](../../outputs/rea-xah-generated-range-lookup-2026-11-05/query-verification-v2.json)

In the corrected dense and sparse fixtures, one synthetic count moves
from the first populated higher layer to L1 of the affected section.
The experiment retains total count, frame extents, omitted selectors,
raw metadata, FE and ETA. Independent byte comparison checks every
changed field. The transfer is a diagnostic control. For real data, the
writer requires an L1 anchor in the inputs and leaves allocation of
actual vector ranges to the map compiler.

Both corrected profiles return zero in both firmware images. All 66
distinct in-range lookups pass across the four runs. Four repeated
lookups also pass, and all eight out-of-range controls return absent.
The sparse profile still omits L2 and L4. The independent verifier
checks the complete captured state through readiness and return, the
range results, cache contents and result guards. The 496 reached lookup
locations are covered by the parent code audits.
[Corrected trial verification](../../outputs/rea-xah-searchable-layers-2026-11-05/verification-v1.json)

This establishes the L1 anchor rule and validates the corrected layouts
against original firmware. Vector generation, hierarchy and broader
search constraints remain part of the full map implementation goal.
