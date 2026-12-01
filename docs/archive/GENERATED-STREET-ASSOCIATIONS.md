# Generated street-name associations

November 8, 2026. A production binding API now generates street-name association
storage from stable name, block and road identities and actual emitted detailed
vectors. It removes the caller's need to supply numeric name markers, block
ordinals, forward descriptor offsets, group sizes, counts or padding.
[Production API](../../webapp/ntg/street_associations.py)

Five authored controls compose it with the existing literal street serializer
and complete generated vectors. Independent raw reconstruction and the Python
and Swift reader libraries agree on all geometry, names and associations in
15,232 member bytes. This is standalone synthetic-member readback; it does not
establish new disc-image acceptance or execution of original NTG1 instructions.

| Control | Blocks | Nodes | Roads | Names | Name markers | Assignments | Association bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Base | 2 | 7 | 8 | 5 | 7 | 8 | 56 |
| Relocated | 2 | 7 | 8 | 5 | 7 | 8 | 56 |
| Edited | 2 | 7 | 5 | 5 | 6 | 6 | 48 |
| All roads unnamed | 2 | 7 | 8 | 5 | 0 | 0 | 8 |
| Empty | 0 | 0 | 0 | 0 | 0 | 0 | 8 |

Counts across controls repeat some semantic roads; they are 29 emitted physical
records and 22 emitted assignments, not 29 unique provider roads. The controls
are authored validation, with no untouched vendor holdout.

## Input and generation contract

`encode_street_associations(names, blocks, road_names)` takes ordered unique name
identities, `StreetBlock` objects and `RoadNames` rows. Each block contains its
stable identity, framed member offset, generated `EncodedVector` and an explicit
unknown 16-bit group word. Each physical road needs exactly one row, including
an empty name tuple for an unnamed road. Unknown identities, duplicate rows,
duplicate name assignments and missing road coverage refuse. Place-name records
may intentionally have no road association. Equal text uses separate identities;
parallel roads remain separate physical records. Alias order and assignment-row
order do not change storage.

The API verifies complete framing, the supported compact direct detailed
profile, every decoded node and reciprocal link, and complete node/forward/
reverse relocation maps. Offsets must be aligned, ordered, nonoverlapping and
within member addressing. Associations cannot point at a coordinate, backlink,
reverse descriptor, omitted link or invented forward offset. Name identities
fit the 15-bit marker namespace; road offsets fit the unmarked even u15 field.
The highest name ordinal, 32,767, is checked without confusing its `ffff` marker
with the separate eight-byte terminator.

Canonical storage follows physical block order, then name ordinal, then physical
forward offset. Each nonempty block emits one group. The count called `groups`
by the existing readers counts name markers, not block headers. Empty/unnamed
controls emit only the eight `ff` bytes. The result returns association bytes,
both counts, generated name ordinals and legacy group/vector recipes for the
existing standalone serializer. The [composition controls](../../work/generated_street_association_controls.py)
use those generated recipes directly; they contain no authored numeric road
descriptor or numeric name-ID inputs.

## Mutation and independent checks

The relocated control reverses vector-block, node and link order, shifts enclosing
frame positions and swaps equal-text name identities in the table. Every relative
road descriptor and every absolute road address moves. Independent raw traversal
recovers the same semantic road/name assignments, including aliases and the two
parallel roads.

The edited control removes four roads and one node, adds a road and a node,
changes a retained road's endpoint, removes two name identities and adds two.
Every surviving absolute descriptor moves. The generated member contains exactly
the intended associations; removed names and roads do not leave stale targets.
Each control is constructed twice and the complete member bytes match.

The [raw verifier](../../work/verify_generated_street_associations_v2.py) imports no
writer or production name/geometry decoder. It separately walks backlinks,
checks all semantic coordinates and incidences, reconstructs physical maps and
all association bytes, and compares complete names/geometry/association results
with both reader libraries. The [additional audit](../../work/audit_generated_street_associations_v2.py)
replays every saved proof, applies the existing independent complete literal
street-storage audit, derives semantic aliases from final member addresses and
checks the mutation inventory.

Thirty focused tests pass, including the ten new identity/layout/mutation groups
and twenty existing literal street regressions. Ten altered artifact/report
controls refuse: wrong valid name identity, reverse descriptor, group word,
declared count, terminator, physical map, reported name ordinal/count, missing
native alias and false reliability. The final independent audit covers eight
blocks, 28 node records, 29 road records, 20 name records, 20 markers and 22
assignments. [Independent audit](../../outputs/generated-street-associations-2026-11-08/independent-audit-v2.json)

Two comparison errors remain preserved. The first trial removed `reliable` from
the actual name result while retaining it in the raw expectation. V2 requires
the flag to be true and compares it unchanged. The extra audit initially required
byte-identical JSON captures; Swift's object-key ordering varies. Its V2 requires
exact generated binary bytes and equal parsed JSON values. All base binaries and
JSON values from the failed trial remain unchanged. Neither correction changes
the production writer, semantic inputs or generated data. All original sources,
declarations, partial outputs, diagnostics and corrected versions are retained.

## Remaining integration requirements

The semantic assignment of a provider name to a road is an input. Ordered name
records, class/area meanings, tags/trailers, MMI topology, the unknown group word,
anchor selection and broader language/search profiles remain separate required
producers or explicit supported inputs. The authored words `39a5` and `f00d`
test preservation; no meaning is assigned to them. The existing serializer's
restricted anchor-key domain is unchanged. No opaque source MMI or trailer data
was transplanted to the new graphs. The empty synthetic member does not prove
that an empty section is optional in a final map image.

Reuse this binding/storage contract for graph/name edits. Next resolve the
required metadata/MMI and road/locality/address association producers, then
compose affected counts, dictionaries, integrity, empty-POI structures and
container/image layout. Original readback is required for concrete unresolved
writer dependencies; the completed name/search/I/O matrices need not be rerun.
The Phase 1/2 quantity/relationship/legal-travel foundations, hierarchy generation,
licensed provider conversion and independently checked image in both viewers
remain mandatory. No complete phase exit or overall-goal completion follows.

The [checkpoint manifest](../../outputs/generated-street-associations-2026-11-08/manifest.json)
preserves the eligibility-boundary parent and all new code/evidence. Original ISO
admission remains inherited; no original ISO or new firmware code region was
analyzed. Normal checkpoint bindings are rehashed for preservation.
Hardware acceptance remains deferred.

To reproduce the controls, use new output folders and the pinned source versions.
Build `GeneratedStreetAssociationReadback.swift` with `Core.swift`, `Geometry.swift`,
`Attributes.swift`, `Names.swift` and `Costs.swift`, then run the V2 declaration and
trial with `PYTHONPATH=work:webapp`. Existing output files are exclusive creations.
