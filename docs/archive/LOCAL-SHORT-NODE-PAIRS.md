# Short fields: attribute-bit-9 stop and node-pair association — v47

October 4 follow-up: [v48](LOCAL-SHORT-PAIR-GENERATION.md) completes the broader ordinary-pair/path trial. All twelve frozen models fail, and metadata/incidence inputs still leave conflicting fields. The association below remains valid in its eight-case scope; its next-task paragraph is historical. Use the implementation plan for the current queue.

October 4, 2026. **Attribute bit 9 alone does not generate the short fields.** A complete reused short-record inventory rejects the four declared aggregates and excludes single-valued generation from ordered attribute words, even with both boundary words/end tags. A subsequent source-addressed inspection finds a concrete ordinary node-pair association in eight records using four identical physical-path groups. That association is the next discovery input; it is not yet a validated generator or a legal-turn interpretation. Phase 2 remains incomplete.

## Frozen question and topology-only admission

The [selection](../../work/local-short-bit9-selection-v47.json) follows the [v46 bit-9 observation](LOCAL-SHORT-PATH-CONTEXT.md). Before complete source scoring, freeze four first-field candidates for short-control **bits 10–11**:

1. AND of all oriented attribute codes from bits **3–4**, retained as a control.
2. AND of codes on links with **attribute bit 9 clear**, with an empty subset producing zero.
3. OR of those bit-9-clear codes.
4. The first control forced to zero if any link has attribute bit 9 set.

Control **bits 6–7** are separately compared with OR of all oriented codes. Reverse traversal reflects the code's internal bits. The candidates do not name permissions or produce an entire control word.

Inventory all **191,637 short records / 150,344 directed groups** in the 65 corroborated v43 members. Build mode-0 components once per member. Admit a conditional field comparison only when exhaustive enumeration finds **exactly one nonempty vertex-simple path**, independently of control values and stored record multiplicity. Retain all other groups and counts. Limits are fixed at **64 nodes, 256 links, 1,000 paths and 50,000 states**; failures return a limit status and no partial path set.

| Topology status | Directed groups | Physical short records |
|---|---:|---:|
| Unique nonempty path, admitted | 29,642 | 29,642 |
| Multiple simple paths | 102,240 | 143,207 |
| Empty path / coincident selected nodes | 15,102 | 15,102 |
| Component limit | 3,358 | 3,684 |
| Search limit | 2 | 2 |
| Disconnected / path-count limit | 0 | 0 |

All admitted groups happen to have one stored record; this was not an admission filter. **2,254** admitted paths have a bit-9-set link, including **54** mixed set/clear paths. Source/body selection was not changed to improve scores. AU19/BE0K reserved bodies remain unopened.

## Results and input-domain exclusions

| First-field candidate | Exact first fields / 29,642 | Both fields exact / 29,642 |
|---|---:|---:|
| AND of all codes | 7,892 | 7,892 |
| AND of bit-9-clear codes | 6,784 | 6,784 |
| OR of bit-9-clear codes | 6,834 | 6,834 |
| Zero when bit 9 appears | 6,758 | 6,758 |

The separate second-field OR matches **8,044 / 29,642**. No exact first-field survivor exists. Stop this aggregate family without tuning or reserved access.

Two independently checked input domains provide stronger exclusions than a failed formula:

| Input signature | Distinct inputs | Inputs with conflicting first fields | Inputs with conflicting second fields |
|---|---:|---:|---:|
| Complete ordered interior attribute words and traversal directions | 1,796 | 653 | 593 |
| Those inputs plus both boundary attribute words and endpoint tags | 17,479 | 198 | 24 |

Thus no **single-valued** first/second-field function using only the corresponding inputs can explain all admitted records. This does not exclude generation with additional node/geometry/extension/record-role inputs or multivalued outputs. It does not establish that the vendor chooses the enumerated mode-0 path. [Complete cases](../../outputs/local-short-bit9-v47/discovery/cases.json), [label-free inputs](../../outputs/local-short-bit9-v47/discovery/inputs.json), [physical labels](../../outputs/local-short-bit9-v47/discovery/labels.json), [scores/failure indices](../../outputs/local-short-bit9-v47/discovery/scores.json) and [all conflicting groups](../../outputs/local-short-bit9-v47/discovery/domains.json) preserve the full scope.

## Supplemental physical-path source association

After main scoring, group the boundary-domain first-field conflicts by **member and exact ordered physical interior descriptors/directions**. All four such groups are retained, rather than selecting a favorite: two reciprocal French contexts and two reciprocal Lithuanian contexts, containing eight records in total. This supplemental exploration is disclosed post-discovery reuse. It does not alter any frozen candidate or score.

### FR0R: identical attributes/extensions and physical interior path

`112096 → 112278` and `112146 → 112278` both select ends **1,1**, traverse **112172 in reverse**, and have boundary attributes `0x22011063` at both ends. Both source links have the **same shared base 110614**, empty pair extension, list `[377]` and mode 2. Their selected source node is **112106**; target node is **112156**. Source geometry and individual incidences differ.

Node **112106** stores metadata `10 FF`, an ordinary pair `(1,0)` plus terminal padding. Its physical incidence order, mapped to forward links, is **[112146, 112172, 112096]**. Traversal from 112096 to 112172 uses `(2,1)`, matching neither orientation of that pair; its record fields are **(0,0)**. Traversal from 112146 to 112172 uses `(0,1)`, the stored pair's reversal; its fields are **(2,2)**. The reciprocal turn uses `(1,0)` directly and stores **(1,1)**. Target-node metadata is retained; it contributes no selected match in these cases.

### LT03: the selected target incidence distinguishes the fields

`116598 → 116422` and `116598 → 116626` select ends **0,1** and traverse **116550 in reverse**. Their source is identical; target attribute words are both `0x010B08A3`, with empty pair/list extensions. Node **116594** at the source has no metadata. Target node **116540** stores bytes `01 12`: pairs `(0,1)` and `(1,2)`, with physical forward-link order **[116422, 116550, 116626]**.

Arrival via 116550 and departure via 116422 uses `(1,0)`, a reversed listed pair; fields are **(2,2)**. Departure via 116626 uses `(1,2)`, a directly listed pair; fields are **(1,1)**. Both reciprocal cases agree with the opposite pair orientation.

For these eight cases only, the OR of code **1 for a directly listed physical turn / 2 for its reversal** equals both stored fields. This is an explicit source association, **not a universal incidence-order rule, permission meaning or validated field generator**. In particular it does not solve FE operands, optional metadata, wider summaries, branching record selection or the v46 metadata-free exception.

The [complete supplemental witnesses](../../outputs/local-short-bit9-v47/pair-witnesses.json) retain both members, all four groups, raw nodes, physical incidences, all metadata and boundary attributes/extensions/references. [Separate raw/native corroboration](../../outputs/local-short-bit9-v47/pair-verification.json) confirms all eight cases and four distinct selected nodes. No fitting of a new field rule occurs here.

## Checks, evidence and unchanged scope

- [Python candidates/index](../../work/local_short_bit9_v47.py), [complete producer](../../work/local_short_bit9_probe_v47.py) and [independent verifier](../../work/verify_local_short_bit9_v47.py). Recursive discovery and independent queue enumeration agree on all source identities, component dimensions, admission/status counts, complete paths and all failure/input-conflict indices. The two search-limited groups remain excluded. The verifier permits different first-hit enumeration-limit reasons; no such discrepancy occurred here.
- [Swift field audit](../../work/LocalShortBit9AuditV47.swift) independently uses bit-position booleans and produces **29,642** complete label-free predictions matching Python. A hand fixture and five native schema refusals pass. Cached source byte/graph provenance is inherited from v43 and hash-checked, not counted as a new 65-member ISO admission.
- [Supplemental capture/verifier](../../work/local_short_pair_witness_v47.py) rereads both complete source hashes and independently checks raw pair bytes plus freshly extracted native incidence order. The reused source Swift audit verifies **nine vendor MD5 payloads** and exports **51,125 nodes / 115,180 descriptors / 1,383 metadata records** from FR0R/LT03. Their selected physical pair association agrees; this is source corroboration, not untouched validation.
- [Eight tests](../../work/test_local_short_bit9_v47.py) cover flagged-only/mixed paths, independent aggregate controls, invalid/empty inputs, parallel/cyclic traversal, all limit refusals, multiple observed records without filtering, label separation and equal-path/boundary-context conflicts. **711 full-suite tests pass** (8.045 seconds). The earlier seven-test run/710-test log is retained; the input-domain test was added before discovery, and the final eight-test suite is separately recorded.
- [Pre-discovery freeze](../../work/local-short-bit9-freeze-v47.json): **2,546 bindings**. [Final evidence](../../work/local-short-bit9-v47-evidence.json): **2,562 bindings**, retaining every v46 binding. Supplemental source context is explicitly a later stage. The first Swift compile used a disallowed default module cache; rerunning with the existing workspace module-cache path succeeded. No candidate changed after freezing.

Apps, production writer and source ISO are unchanged; export remains refused. There is no newly validated travel-permission meaning or complete Phase 2 exit.

## Next bounded task

Declare a field candidate that includes **ordinary node pair direction contributions**, using the physical-incidence association above, and compare it on the complete topology-selected source sample with independent extraction/prediction. Test bit-9-clear/all path-code contributions as separately stated inputs and keep competing direct/reverse assignments as controls. Preserve FE/optional/extended-count refusals and branching/multiplicity; never select a path by matching the desired fields. Informative reserved validation remains required before promoting a rule. The FE escape branch stays stopped; this lead concerns ordinary pairs only.

## Reproduction

Use new output paths. The producer takes `SELECTION NEW_DIRECTORY`; it requires the saved pre-discovery freeze. Build the Swift audit with `swiftc -parse-as-library -swift-version 5 -O -module-cache-path work/swift-cache-parity`, then run it with `NEW_DIRECTORY/inputs.json NEW_DIRECTORY/native.json`. The verifier takes `NEW_DIRECTORY FREEZE NEW_VERIFICATION_JSON`. The supplemental tool uses `collect ISO DISCOVERY_DIRECTORY NEW_WITNESS_JSON`, then the existing source Swift audit takes `ISO pair-native-requests.json NEW_NATIVE_DIRECTORY`; supplemental verification uses `verify ISO WITNESS_JSON NEW_VERIFICATION_JSON --native NEW_NATIVE_DIRECTORY`. Existing files are refused. Replays do not become fresh validation.
