# Shared-list locality/rule-text candidate — v54, October 5, 2026

## Subsequent code/path result

The [v55 trial](SHARED-LIST-TMC-CONTEXT.md) now rejects internal/external presence as a complete bit-8 explanation and retains all actual signed-code fields. Its boundary-transition examples motivate the next typed traffic-code continuity question; no field rule is promoted.

## Result

**All 1,091 list entries on the 315 selected physical links resolve into their member's ZF-NAMEN table.** All fifteen tables decode completely: **21,450 records**, with no unsupported table or out-of-bounds value. Native Swift, Python and the independent raw reader agree on every complete record/class/anchor and every selected mapping.

The resolved text includes road numbers, destinations and class-4 signed codes. This gives a more informative source context than the [rejected street-name identity](SHARED-LIST-NAME-IDENTITY.md), but **literal ZF indexing remains a candidate namespace**. Valid bounds or plausible text alone do not establish a universal reference rule, summary-bit generator, rule execution or legal travel direction.

## Declaration and coverage

The [pre-discovery declaration](../../work/shared-list-locality-selection-v54.json) freezes **3,751 bindings** after synthetic controls and before source capture/comparison. It reuses all 104 v52 pair-only conflict cases, all 315 distinct boundary/interior links and the same fifteen members. No new member or reserved body is selected. Header tile IDs were inspected during the preceding handoff, but no neighbor/list hypothesis was scored.

Complete ZF-NAMEN records are decoded with the separately evidenced version-3 grammar and explicit global ZF-TOKEN dictionary identity/hash. The fresh native capture verifies all nine vendor MD5 payloads, hashes every complete member and retains every framed locality section byte. Python checks these bytes and parses all records; the independent raw reader reconstructs the full word/text streams and all anchor resets without using the production text parser. Unsupported tables would remain explicit, and literal values outside their table would remain unresolved without shifting or wrapping.

| Check | Result |
|---|---:|
| Selected conflicts / physical links / members | 104 / 315 / 15 |
| Complete decoded records | 21,450 |
| List occurrences / resolved occurrences | 1,091 / 1,091 |
| Unresolved occurrences / unsupported tables | 0 / 0 |
| Class-4 occurrences among selected list entries | 425 |
| Full-suite Python tests | 756 |

The three new tests preserve list order/repetitions, explicit missing IDs and strict normalized widths/complete record IDs. **756 tests pass in 7.716 seconds**. These implementation checks do not independently validate namespace semantics. The [final evidence](../../work/shared-list-locality-v54-evidence.json) retains all inherited bindings, new code, selection, complete native/source comparison, raw verification and logs.

## Concrete mapped examples

| Member / link offset | Literal mapping examples |
|---|---|
| BE00 / 29234 | `1833 → R0`, `1331 → E40`, `1330 → E19`, `895 → +601P11038` |
| DE6K / 39720 | `49 → +D01+11995`, `1429 → A61`, `1507 → E31` |
| FR0R / 25986 | `11 → +F32-12378`, `229 → A35`, `445 → E25`, `625 → STRASBOURG`, `256 → COLMAR` |
| NL01 / 23792 | `1200 → E312`, `1082 → A58`, `1367 → KNOOPPUNT PRINCEVILLE`, plus three class-4 codes |
| SW00 / 41360 | `807 → E22`, `647 → +E33P05192`, `891 → KALMAR`, `916 → LASARETT` |

These are decoded source values, not independently checked road signage or permission assignments. Country-specific numeric record classes remain supplied; their complete semantic meanings are unassigned.

## External TMC context, consulted after the result

The class-4 strings are **consistent with TMC references**. TomTom's official format describes a hexadecimal country code, two-digit table number and five-digit location code. TISA's conflation guidance uses `P`/`N` for positive/negative internal links and `+`/`-` for external links. This correspondence is an inference about the NTG1 strings; those documents do not establish this database's leading sign, list-index convention or summary bits. [TomTom reference](https://docs.tomtom.com/intermediate-traffic-service/documentation/endpoint-documentation/tomtom-traffic-flow-intermediate-service-protobuf), [TISA guidance, §§2–3.1](https://tisa.org/wp-content/uploads/SP22002_TISA-Guidelines-for-TMC-conflation_version_2.1_web-1.pdf).

The fetched [TISA v2.1 PDF](../../outputs/shared-list-locality-v54/TISA-TMC-conflation-v2.1.pdf), dated February 8, 2022, is retained and hashed in the final evidence. No source model was revised after comparing the list IDs. The external context supplies a new input question, rather than validation of the current namespace.

The existing [class-4 packed tail inverse](LOCALITY-TAIL.md) independently establishes fixed text positions and four-byte storage for a narrower historical cohort. Leading sign, hex tag, table number, separator and location number remain distinct fields. Investigate their actual relationship to the selected summary/path context before assigning NTG1 routing meanings.

## Reproduction

Use fresh output paths; reports refuse overwriting. Replaying the reused cohort is not untouched validation.

```sh
swiftc -parse-as-library -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Names.swift explorer/Sources/Costs.swift work/SharedListLocalitySourceV54.swift -o work/ntg-shared-list-locality-v54-source-replay
work/ntg-shared-list-locality-v54-source-replay mbndvdca-entg1v19_valid.iso work/shared-list-locality-selection-v54.json outputs/shared-list-locality-v54-replay-native.json
python3 work/shared_list_locality_v54.py mbndvdca-entg1v19_valid.iso work/shared-list-locality-selection-v54.json outputs/shared-list-locality-v54-replay-native.json outputs/shared-list-locality-v54-replay-report.json
python3 work/verify_shared_list_locality_v54.py mbndvdca-entg1v19_valid.iso work/shared-list-locality-selection-v54.json outputs/shared-list-locality-v54-replay-native.json outputs/shared-list-locality-v54-replay-report.json outputs/shared-list-locality-v54-replay-verification.json
python3 -m unittest discover -s work -p 'test_*.py'
```

Code: [capture/comparison](../../work/shared_list_locality_v54.py), [native reader](../../work/SharedListLocalitySourceV54.swift), [independent verifier](../../work/verify_shared_list_locality_v54.py), [tests](../../work/test_shared_list_locality_v54.py). Reports: [native](../../outputs/shared-list-locality-v54/native.json), [comparison](../../outputs/shared-list-locality-v54/report.json), [verification](../../outputs/shared-list-locality-v54/verification.json).

## Next work

Declare a bounded class-4 code/path association trial using the complete 104 matched cases. Test the externally motivated internal/external distinction against summary bit 8, keeping source, interior and target roles explicit. Preserve signs and malformed/missing cases; do not assign the leading sign to graph orientation or legal access. Require complete source/native/raw evidence and independent validation before a field rule can be promoted. If the candidate fails, retain all failures and use the actual mapped field context to choose the next source question.

Phase 2 still lacks full relationship applicability, occupancy/widths, ordering/multiplicity, remaining controls, access/turn semantics and controlled new-graph generation. POIs and rejected cost/FE branches stay parked. Apps, production writer and source ISO remain unchanged; member export refuses.
