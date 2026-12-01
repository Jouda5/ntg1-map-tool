# Paired wide-reference junction context — v51, October 4, 2026

Follow-up: [v52](LOCAL-PAIR-INPUT-DOMAINS.md) now completes the wider forced-corpus audit queued below. Pair-only signatures have ten conflicts / 104 records outside this conditional subset; all matched contexts are retained. List identity is the subsequent question. V51 evidence and scope remain unchanged.

## Result

The [v50 role audit](LOCAL-WIDE-TRANSIT-ROLES.md) found 2,106 source/end near/far pairs with equal control words and 36 bit-8 clearing transitions. V51 captures **all 2,106 pairs**, their complete physical path geometry, every turn's incidence order and metadata, and all incident edges with both endpoint node records. It establishes an additional input exclusion and retains matched pair-value differences; it does not decode bit 8 or complete Phase 2.

Current raw bytes and independent native inventories agree on **63 members, 21,503 selected nodes, 19,462 selected edges and 15,133 turn appearances**. Every pair is retained, including unchanged-bit controls. Native Swift independently calculates every directed vector, dot product, signed cross product and squared chord length. An independent verifier reselects every physical path and incidence, checks all context coverage and counts, and corroborates source member hashes, raw descriptor words and selected metadata.

## Added junction and geometry

The near reference ends at link E's entry. Its physical boundary sequence includes E as the final boundary edge. The far sequence includes E as its last interior edge, then crosses the added exit junction to target T. V51 retains source-boundary and target-boundary directions explicitly: the source boundary is traversed toward its selected endpoint, and the target away from its selected endpoint. No source field is used to choose a branch.

| Near/far bit-8 state | Pairs | Added absolute chord deflection |
|---|---:|---|
| Clear / clear | 1,898 | 0°–153.5546° |
| Set / set | 172 | 0°–72.7076° |
| Set / clear | 36 | 0.0464°–26.4189° |

There are no zero-chord added turns in this corpus; the implementation retains them as explicitly degenerate on synthetic inputs. Angle envelopes overlap. No threshold was fitted, and this is chord geometry from stored coordinates, not recovered vendor geometry or a cost formula.

In **35 of the 36 clearing pairs**, the added junction has ordinary metadata with neither incoming/outgoing pair direction listed. The remaining clearing pair has unsupported optional metadata, which is preserved. All 172 retained-set and 1,898 clear/clear cases also have ordinary pair code zero. Ordinary exit-pair presence alone cannot explain clearing; the optional case is not dropped or interpreted as an FE operand.

## Conditional input-domain exclusions

After complete capture, a separate declaration fixed five domains before computing collisions. A subsequent separate declaration independently verified those raw partitions and removed storage continuation bits: pair data uses low 15 bits; list data uses low 14 bits. It also tests pair values without list values. The source's **near bit 8 and near control word are explicit supplied inputs** in every domain. None generates those inputs or relationship occupancy.

| Normalized conditional inputs | Distinct inputs | Conflicting inputs / cases |
|---|---:|---:|
| Three boundary attribute words, modes and traversal directions | 992 | 2 / 5 |
| Above plus boundary pair values, without lists | 994 | 0 / 0 |
| Above plus boundary pair and list values | 1,186 | 0 / 0 |
| Boundary extensions plus complete ordered exit incidence/metadata | 1,903 | 0 / 0 |
| Above plus exit incidence chord vectors | 2,106 | 0 / 0 |
| Complete path extensions, geometry and turn metadata | 2,106 | 0 / 0 |

The first domain's two conflicts exclude a deterministic conditional rule from these word/mode/direction/seed inputs alone. Extension values are additional independently observed context. **An empty conflict set does not prove a generator or causation.** Every geometric signature is unique, so these geometry domains supply no repeated-input validation at all. The raw extension domains have 1,188 / 1,905 inputs respectively; normalization merges storage-only distinctions without creating new conflicts.

All five matched word/mode conflicts are retained with complete source frames:

| Member, source → far target | Near/far bit 8 | All three normalized boundary pairs |
|---|---|---|
| CS10, 1612 → 2044 | Set / set | `(0, 256)` |
| GR0C, 5852 → 5366 | Set / clear | `(0, 128)` |
| FR2G, 9468 → 11122 | Set / set | `(0, 256)` |
| NL01, 21472 → 21956 | Set / clear | `(0, 128)` |
| SW00, 41512 → 41844 | Set / clear | `(0, 128)` |

These compare two input groups, not one five-case group. Pair **equality** across boundaries is true in both outcomes; the actual numeric values differ. Lists and geometry also differ, so no causal or permission meaning is assigned to the pair words. The earlier [v44 equality/subset models](LOCAL-EXTENSION-RELATIONS.md) remain failed; these observations do not repair them.

## Evidence, stages and limits

- [Pre-capture declaration](../../work/local-transit-context-selection-v51.json), [raw-domain declaration](../../work/local-transit-domains-selection-v51.json), [separate normalization declaration](../../work/local-transit-normalization-selection-v51.json), [final evidence](../../work/local-transit-context-v51-evidence.json).
- [Complete raw/native capture](../../work/local_transit_context_v51.py), [native geometry](../../work/TransitGeometryAuditV51.swift), [independent context verifier](../../work/verify_local_transit_context_v51.py), [domain audit](../../work/local_transit_domains_v51.py), [independent partitions/normalization](../../work/verify_local_transit_domains_v51.py).
- [Summary](../../outputs/local-transit-context-v51/summary.json), [context verification](../../outputs/local-transit-context-v51/verification.json), [normalized domains](../../outputs/local-transit-context-v51/domain-verification.json), [all matched conflicts](../../outputs/local-transit-context-v51/domain-witnesses.json).

All **740 Python tests** pass (six new integer geometry/schema tests). The native hand fixture and five schema refusals pass. Declaration stages disclose which previous statistics were known. The five matched conflicts were indexed after scoring; no untouched validation or field generator is claimed. No reserved AU19/BE0K body was opened. Existing source admission and native inventory are pinned; this is current scoped source checking, not a new whole-disc scan.

Production writer, both apps and source ISO are unchanged. Export remains refused. Complete applicability, occupancy, widths, ordering, multiplicity, controls and travel semantics remain Phase 2 requirements; no phase exit is closed.

## Next bounded work

Audit the **numeric pair-value input** over the complete previously forced wider-record corpus, retaining source/end modes and full physical directions. Separate pair values from list values and from continuation flags. Retain matched word/mode conflicts and test whether pair-only signatures still conflict outside this conditional seeded subset. Identify an explicit pair-field/path relationship before a separately declared generator; do not substitute a lookup of this reused corpus, fit a geometric threshold, or restart the failed equality family. Any proposed forward rule still requires independent informative validation and a supported graph-generation contract.
