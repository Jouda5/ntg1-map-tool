# Annotation class source context — v57–v59, October 5, 2026

## Result and scope

The [v56 continuity trial](SHARED-LIST-CONTINUITY.md) rejects all five tested common-code predicates. The subsequent global inventory identifies `ZF-LTMAP`, but its name does not establish a record-class mapping. **The first declared body layout fails; the separate v59 locator/count storage check passes.** Class/reference association and meanings remain unproven. No Phase 2 relationship or summary generator follows.

Both captures independently admit all nine expected vendor-MD5 payloads in Swift and Python and check the complete current global-member SHA. V58 also checks the complete fifteen reused members, all 21,450 ZF-NAMEN record classes and their complete ZE-NAMEN catalogs. POI bodies are not interpreted; no app or production writer changes follow.

## V57: complete global framing

All eighteen sections of `ED722.xah` agree between native, Python and raw framing checks. The inventory consumes all 1,077,088 bytes with no trailing region. `ZF-TOKEN` occupies framed offset 8,380 / size 2,528; the following `ZF-LTMAP` occupies offset 10,908 / size 528 / version 1.

This is a source-location result only. Section names, adjacency and numeric bounds do not prove an association with local class bytes or language/type semantics.

- [Declaration](../../work/annotation-header-selection-v57.json), [final evidence](../../work/annotation-header-v57-evidence.json): 3,791 pre-capture and 3,796 final bindings.
- [Native source audit](../../work/AnnotationHeaderSourceV57.swift), [independent verifier](../../work/annotation_header_context_v57.py).
- [Complete inventory](../../outputs/annotation-header-context-v57/native.json), [verification](../../outputs/annotation-header-context-v57/verification.json).

## V58: preserve the rejected layout

The separately frozen hypothesis interprets framed +24 as a u32 count, with u16 rows from +28 and total extent `28 + 2 * count`. It fails: +24 contains **32**, which would require 92 bytes, while the actual section has **528 bytes**. Both implementations therefore report `map_status: unsupported` and admit **zero interpreted rows**.

Two declared index screens—direct class index and class minus six—consequently remain unresolved for all 133 member/class appearances. Their zero matches are not evidence against a semantic mapping: the prerequisite layout failed. The full raw map bytes and class/catalog inventories remain available without inventing replacement offsets.

The verification log's `PASS explicit map shape: 0 rows` means the independent audit reproduced this unsupported result; it does **not** mean the proposed shape passed. Frozen code/logs retain that wording, and the final ledger states the failure explicitly.

- [Declaration](../../work/annotation-class-map-selection-v58.json), [final evidence](../../work/annotation-class-map-v58-evidence.json): 3,800 pre-body and 3,805 final bindings.
- [Native capture](../../work/AnnotationClassMapSourceV58.swift), [independent verifier](../../work/annotation_class_map_v58.py).
- [Raw bytes and complete native context](../../outputs/annotation-class-map-v58/native.json), [independent inventories/result](../../outputs/annotation-class-map-v58/verification.json).

No new synthetic tests were added for these read-only captures. Native compilation and current source comparisons pass. The 765-test full-suite result belongs to v56; the phase review separately reran 36 existing contract tests successfully.

## V59: located u16 storage and inverse

Literal captured bytes contain u32 **32 at +24** and u32 **248 at +28**. V59 separately freezes and validates the locator/count interpretation: 248 u16 values start at +32, with `32 + 2 * 248 = 528`. The bounded encoder derives the locator, count and frame extent from explicit words/reserved-word input and reproduces every byte. It preserves order, duplicates and full u16 values; malformed identities/versions, extents, counts and locators refuse. V58 stays unchanged.

**Historical correction:** [v31 observations](../../outputs/name-global-table-observations-v31.json) already recorded 248 words after +32, including the first 26 values. This is formalized storage and independent corroboration of reused evidence, not a newly discovered layout. The earlier rejected direct character-map interpretation remains unchanged.

Fresh native and Python checks admit all nine expected vendor MD5 payloads. Complete current global/member hashes, all map words, all fifteen class/catalog contexts and every index-screen result agree with the independent raw verifier. Five storage/control tests bring the full Python suite to **770 passing tests in 7.808 seconds**; native compilation passes. Only standalone storage/audit files change; no production integration or changed-member export is enabled.

| Inherited catalog screen | Member/class appearances | Present | Absent | Unresolved |
|---|---:|---:|---:|---:|
| Direct class-byte index | 133 | 15 | 118 | 0 |
| Class byte minus six | 133 | 9 | 79 | 45 |

The minus-six screen is an inherited control, not a newly selected offset. Catalog membership alone supplies no reference or semantic proof. In particular, absence does not reject all possible class mapping: street names and locality/rule records can describe different entity types. Every match, nonmatch and unresolved index remains in the report.

All 248 map values are unique. The first twenty are 0–19; the other 228 form 38 groups of six, each sharing an upper byte with lower bytes `0, 3, 5, 6, 7, 12`. These are literal numeric properties. Language/type labels remain unassigned.

- [Declaration](../../work/annotation-map-selection-v59.json), [final evidence](../../work/annotation-map-v59-evidence.json): 3,813 pre-scoring and 3,819 final bindings.
- [Storage inverse](../../work/annotation_map_v59.py), [native capture](../../work/AnnotationMapSourceV59.swift), [independent raw verifier](../../work/verify_annotation_map_v59.py), [five tests](../../work/test_annotation_map_v59.py).
- [Native source](../../outputs/annotation-map-v59/native.json), [complete verification/screens](../../outputs/annotation-map-v59/verification.json), [test log](../../outputs/annotation-map-v59/python-tests.log).

### Reproduction

Use fresh output paths; source reports refuse overwriting. This is reused storage verification, not untouched semantic validation.

```sh
swiftc -parse-as-library -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift work/AnnotationMapSourceV59.swift -o work/ntg-annotation-map-v59-source-replay
work/ntg-annotation-map-v59-source-replay mbndvdca-entg1v19_valid.iso work/annotation-map-selection-v59.json outputs/annotation-map-v59-replay-native.json
python3 work/verify_annotation_map_v59.py mbndvdca-entg1v19_valid.iso work/annotation-map-selection-v59.json outputs/annotation-map-v59-replay-native.json outputs/annotation-map-v59-replay-verification.json
python3 -m unittest discover -s work -p 'test_*.py'
```

## Follow-up and current question

The separately frozen [v60 exact-text/class-code trial](CLASS-TEXT-ASSOCIATION.md) is now complete. Both full-code interpretations have zero matches among 1,885 shared-text ZF records; all own-link exact-text comparisons also fail. Full records, ambiguities and source references agree independently, with 774 tests passing. This rejects complete identity, not every possible shared numeric component or map meaning.

The subsequent [v61 numeric component trial](CLASS-COMPONENT-ASSOCIATION.md) also fails every fixed model; no language/type meaning or summary predicate follows. That text-identity family is stopped. The current separate source question is [v62 global group context](GLOBAL-GROUP-CONTEXT.md), before any incidence FE operand association.

Phase 2 still requires relationship applicability, controls, ordering/multiplicity, widths, supported travel semantics and controlled graph generation. Changed-member export remains refused. See the [phase review](PHASE-DEPENDENCY-REVIEW.md) for the complete dependency order.
