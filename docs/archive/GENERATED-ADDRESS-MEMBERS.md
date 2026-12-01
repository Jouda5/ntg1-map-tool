# Generated numeric addresses on named roads

November 9, 2026. The house-number writer builds a version-5 `HAUSNUMMERN`
frame from the current ordered street identities, actual ZE name associations,
emitted detailed vectors and semantic numeric groups. It calculates each road's
block ordinal and word address, backward alias distances, the complete u24
street index including empty slots and its terminal entry, and frame layout.
[House-number writer](../../webapp/ntg/house_number_writer.py)

The writer checks actual forward and reciprocal descriptors before encoding.
Every reference must carry the canonical street ID in the serialized ZE
association region. An alias also needs ownership of every reference in the
resolved canonical row. The alias target must precede it in the current name
table. Numeric group and reference order come from the input, preserving the
original candidate and group precedence. The numeric codec writes absolute
short-block references and the established endpoint and step forms.

| Control | Name slots | Canonical groups | References | Original calls |
|---|---:|---:|---:|---:|
| Base | 47 | 5 | 9 | 18 |
| Edited and reordered | 37 | 4 | 6 | 14 |
| Wide alias | 319 | 5 | 9 | 6 |

Three authored members reproduce byte for byte. The raw checker independently
walks nodes and reciprocal descriptors, confirms the exact ZE ownership, and
decodes every indexed numeric group, alias chain and reference against the
semantic inputs. The edited member removes and adds roads and names, reverses
vector block order and changes the runtime vector base. The short alias distance
changes from 1 to 0. The wide chain exercises a distance of 282 in two bytes.
[Independent verification](../../outputs/generated-address-members-2026-11-09/independent-verification.json)

Both original builds and the Python and Swift reader libraries agree on 19
queries. Cases cover derived right-slot parity, descending and extended numeric
ranges, overlapping groups, empty names, misses, equal-text street identities,
candidate precedence and aliases. The later group for house number 22 changes
from name 34 resolving to 32 at road offset 132, to name 24 resolving to 23 at
road offset 238. The resulting native midpoint moves with the authored road.
[Reader comparison](../../outputs/generated-address-members-2026-11-09/reader-verification.json)

The original caller at 3,253,916 executes the indexed open, numeric selection,
first reference and midpoint through the retained harness. The full-state
verifier checks complete output and local/cache state, ABI, candidate order,
publication descriptor, source bytes and 738 vector/dictionary reads. It uses
supplied initialized registry, allocation, lock and file services. Retained REA
captures cover all 2,104 executed locations, 258 relative targets and 142
literal references. Four corrupted members and five invalid writer inputs
refuse in the independent controls.
[Code audit](../../outputs/generated-address-members-2026-11-09/code-audit.json)

The numeric slots and positive header entry word at +36 are explicit inputs.
The three trials use 17, 29 and 41 as entry words. These values exercise the
consumer gate independently of numeric counts. Physical side assignment,
header count generation, road/locality/postcode membership and generated
fallback trailers remain required. Validation covers positive-number lookup
and midpoint readback on synthetic members. The remaining provider and image
deliverables include final container integrity, legal travel and both viewers.

The additive checkpoint binds the completed street-search parent, declarations,
binary members, original execution reports, reader comparison and independent
refusals. Original ISO integrity verification is inherited from the parent.
[Checkpoint manifest](../../outputs/generated-address-members-2026-11-09/manifest.json)
