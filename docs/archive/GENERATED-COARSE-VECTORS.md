# Generated coarse vector storage — November 8, 2026

The new [coarse vector writer](../../webapp/ntg/coarse_vector_writer.py) emits
complete version-3 compact vectors in dimensions 2, 3 and 4 with explicit
precomputed scalar/second quantities. Raw reconstruction, Python, Swift and
both original firmware readers agree on nine frames containing 36 nodes,
45 physical links and 75 numeric words. All 720 original reader calls pass.

This establishes coarse storage and original consumption from complete frames.
Quantities are supplied independent integer inputs. Their physical units,
forward aggregation, hierarchy class/partition selection and complete
member/image generation remain open. The 1,059 stored-quantity runtime-sum
failures are unchanged; this is not a reopened fit or vendor-reproduction claim.

The parent [class-membership checkpoint](HIERARCHY-CLASS-MEMBERSHIP.md) has
10,126 bindings, SHA-256
`28963cae43cbfd19661c95830db9f56ad4e3b713df28a7ba6517b0fada1a757f`.
The [new manifest](../../outputs/generated-coarse-vectors-2026-11-08/manifest.json)
extends it without changing historical inputs.

## Exact quantity and frame APIs

`encode_base4_exact(value, exponent=None)` in the
[new codec](../../webapp/ntg/quantity_codec.py) accepts integers from zero through
67,092,480. Without an exponent it selects the smallest exact exponent in 0–7.
An explicit exponent preserves noncanonical stored aliases. It refuses values
requiring a rounding policy, including 4,097, rather than introducing one.
Every one of the 32,768 u15 codes reconstructs exactly when its exponent is
preserved. For example, 16,368 can retain `0x23ff` instead of canonical `0x1ffc`;
zero can retain exponent-7 code `0x7000`.

`encode_coarse_vector(nodes, links, quantities, ...)` accepts the existing typed
native-coordinate nodes/links and one `CoarseQuantities` per semantic link ID.
Each quantity provides scalar, optional second value and optional explicit
exponents. Second-value presence is a vector-wide explicit boolean. Missing
or extra link inputs, inconsistent presence, invalid dimensions/ranges and
inexact values refuse. First runtime ID defaults to the current ID and may
be supplied separately for a caller-allocated consecutive member inventory.

The writer reuses the checked compact geometry/ATTRIBUTE generator, inserts
the numeric words and relocates every affected node, forward descriptor,
reverse incidence and backlink. The independent checker uses a separate
direct allocation/reconstruction algorithm. This emits no source-header copy.

| Stored component | Generated form |
| --- | --- |
| Vector version | 3 |
| Framed byte 57 | `2 * (dimension % 4)` |
| Framed byte 61 | `0x80` when the second quantity is present; zero otherwise |
| Framed bytes 52/54 | Runtime ID / member's first runtime ID |
| Forward payload | Direct ATTRIBUTE header, scalar code, optional second code |
| Continuation | Bit 15 on every payload word except the last numeric word |

Numeric slots are distinct from every coordinate, descriptor, ATTRIBUTE index
and backlink byte. The former synthetic coarse reader fixture deliberately
aliased its scalar with a backlink and was not a valid whole-frame encoder
admission. These nine complete frames remove that limitation for this profile.
There are no local relationship records or cross-block incidences here.

## Prospective controls and original results

The [declaration](../../outputs/generated-coarse-vectors-2026-11-08/declaration-v1.json)
hash-binds the semantic cases, serializer and independent original-output model
before generation/execution. Six cases cover dimensions 2–4 with/without a
second quantity. Three more independently change one scalar, change one second
quantity, or reverse physical node/link ordering. The graph includes parallel
links and explicit bidirectional, forward, reverse and closed attributes;
their stored bits are checked, without claiming new coarse legal-route tests.

Each case runs every link at both endpoints with requests 0, 8, 16 and 24
through original 2165822: 360 calls per build, 720 total. Original point decoding,
cache record construction, quantity decoding, geometry heading and output
construction execute without selected-output hooks. The existing explicit
context/cache allocation/vector-buffer/lock/four-byte-copy services are reused.
Their exact reported operands match the independent expectations. The adapter
enforces original saved-register/stack/PR restoration, cache/output canaries
and unchanged vector, ATTRIBUTE and coefficient inputs.

Every supplied scalar and second value survives unchanged. Dimensions 2–4
skip the primary ETA multiplication, including when the stored second value
is zero. Geometry heading executes when request bit 8 is set, or when request
bit 16 is set and the stored second value is zero. Otherwise the original
heading sentinel remains `0xffff`. Endpoint 0 reverses the published point
order and computed heading; it preserves the precomputed numeric quantities.
All 68 bytes of every export and the returned point/scalar/cost/flag/heading
fields agree with the model fixed before execution.

The scalar edit changes only bytes 136–137 in its dedicated numeric word.
The second-quantity edit changes only bytes 156–157. Dictionary, geometry and
addresses remain identical in those controls. Reordering relocates all five
forward descriptors while preserving graph/quantity semantics under the new
offsets. Both original reader calls to 2166456 address their dedicated stored
words, independently checked against the new layout.

## Validation and limits

The [independent verification](../../outputs/generated-coarse-vectors-2026-11-08/independent-verification-v1.json)
checks every complete frame/ATTRIBUTE byte from semantic input, separately
walks the physical backlink chain, proves numeric/structural slot disjointness,
and compares all raw/Python/Swift values. Its 14 corruption controls exercise
the actual gates for numeric words, exponent aliases, presence, pointers,
backlinks, padding, native values, runtime values, heading, complete exports,
unwanted primary multiplication and wrong numeric source pointers. Seven
[focused test groups](../../outputs/generated-coarse-vectors-2026-11-08/tests-v1.log)
pass, including every code/exponent-preserving inverse, boundaries, aliases,
payload relocation and unsupported inputs.

The [code audit](../../outputs/generated-coarse-vectors-2026-11-08/code-audit-v1.json)
checks 1,132 paired reached locations, 111 relative targets, 78 literal loads
and all 222 heading-table transfers per build. Existing retained REA captures
cover all required code/literal bytes; no duplicate capture or old matrix
rerun is needed. Actual indirect-call targets have support in reached fixed
call literals, not a new per-call register dataflow proof. Every original
numeric source pointer and conditional helper invocation is separately checked.

This is an authored standalone-frame matrix, not a vendor holdout or full
application boot/cache lifetime/native-loader test. Complete output bytes are
modeled; every internal RAM region and ordered write is not newly predicted.
Swift/Python command-line reader checks are not new viewer UI/image acceptance.
Only version 3, one compact northern coordinate group, direct dictionary entries
and straight links are generated. Required map fields outside this profile
are not silently assigned semantics.

## Next integration

The reviewed selector/cache contracts consume already compiled ranks/classes;
they establish no new independent membership producer. Their completed matrices
remain closed. The 36 class-01 failures and the stopped address/source-role
models remain preserved.

Next integrate a proper coarse member and its generated ATTRIBUTE data with
original XAH initialization/native publication and the actual runtime vector
getter. Join emitted coarse descriptor offsets to generated indexed detailed
paths, with independent cross-level pointer/readback checks. Continue class/
partition/coarse-boundary/duplicate generation from concrete independent inputs.
Explicit quantities remain a forward-generation gate, alongside Phase 1/2
relationships/legal travel, entity/address/empty-POI generation, integrated
writing and the licensed provider/image deliverable. No phase exit or overall
goal completion is claimed.
