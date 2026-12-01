# Generated street search and MMI topology

November 9, 2026. The street search writer generates name order, physical name
IDs, tag and parent references, periodic anchors and MMI FBB topology from
semantic records and requested search scopes. Its output composes with the
literal street serializer and the generated road association writer.
[Street search writer](../../webapp/ntg/street_search_writer.py)

The compiler sorts by default collation weights and raw bytes, preserving
input order for equal text. Both original firmware tables agree with all 256
weights used by the writer. Stable identities resolve after sorting, including
the one-hop tag target, low-18 parent target and group/root tree key. The compiler
checks terminating parent ancestry and applies the original low-byte class test
and one-hop parent substitution for each scope. Class codes, parent upper bits,
reserved word, semantic relationships and requested scopes come from the caller.

FBB siblings follow their earliest matching record so the original first-child
descent starts at the earliest eligible anchor. Prefix buckets branch when their
matches span anchors. A leaf selects the earliest anchor when its bucket fits a
single sixteen-record block, or when it represents the complete duplicate text.
The original scanner and post-filter resolve the remaining suffix and next
characters. The writer computes child offsets, minimal value widths, leaf
anchors, sibling flags, envelope lengths, parent storage and alignment. This
generates a query-equivalent tree from semantic inputs. Exact vendor topology
selection remains unspecified.

| Control | Name records | Trees | Semantic prefixes | Original calls | Road assignments |
|---|---:|---:|---:|---:|---:|
| Base | 45 | 5 | 153 | 190 | 8 |
| Edited | 35 | 5 | 160 | 190 | 6 |
| Extended widths | 317 | 5 | 897 | 20 | 8 |

Three authored members reproduce byte for byte on repeated construction. The
independent checker walks every physical vector and FBB node, resolves all
serialized parents and tags, and checks every semantic prefix against the tree.
It derives the expected lookup ID and full bitmap directly from eligible names,
then resolves returned IDs to actual road descriptors. Both original builds
match all 400 query outcomes over 4,218,720 executed instructions. A separate
wide control exercises 13 extended branch displacements and 61 extended leaf
anchors in its selected group-10 tree.
[Independent verification](../../outputs/generated-street-search-2026-11-09/independent-verification-v1.json)

The west `ALPHA, STREET` lookup moves from ordinal 32 to 23 after the edit.
Its associated member offsets change from `[100, 132]` to `[132]`. The east
lookup originally selects the equal-text record at ordinal 33 with offsets
`[104, 252]`, then reports the removed name absent. The alias root has a west
parent and an east tag, and its lookup follows the west ancestry. The complete
`ALPHA ROAD` query exposes both the terminal bit and the space continuation
bit, including duplicate names crossing the sixteen-record boundary.

The original enclosing entry 3,332,266 uses the generated ZE and MMI header
fields, derives groups 10 and 11 from the selectors, chooses the actual tree
and executes traversal, text scanning and the post-filter. Profile 0 is selected
by the original setter. The existing harness supplies initialized owner and
epoch state, namespace 1, context copies and cache allocation. Original code
populates the cache and the query result. The harness checks preserved registers,
stack, output guards and immutable inputs. Scope covers default minimum ID and
the declared 32-byte bitmap.

The first strict code audit stopped on an uncovered literal at 2,195,812. The
preserved diagnostic identifies a 36-byte gap and zero missing instruction rows.
One REA capture supplies the exact gap. The completed paired audit covers 2,971
instruction locations, 370 relative targets and 310 literal references using 520
captures. Five corrupted outputs or reports and five invalid compiler inputs
refuse. The original audit stop, capture request and evidence are retained.
[Code audit](../../outputs/generated-street-search-2026-11-09/code-audit-v2.json)

The generated profile uses the existing restricted ZE anchor-key serializer,
supplied metadata and an absent auxiliary table. Required work includes class
and area selection, trailer and auxiliary value producers, broader profile and
character coverage, and road/locality/address association generation. Whole
member loading, provider conversion, legal routes and final image validation in
both viewers remain active phase requirements. Phase 7 and hardware acceptance
remain deferred.

The [checkpoint manifest](../../outputs/generated-street-search-2026-11-09/manifest.json)
preserves the street association parent, declarations, inputs, source bindings,
runtime outputs, refusals and REA evidence. Reproduction uses the pinned Python
3.12 environment and decoded firmware pair, with fresh output directories.
The runner actions are `declare` and `run`, followed by the extended declaration,
`wide` and `verify` actions in `complete_generated_street_search.py`.
