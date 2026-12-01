# Typed code continuity — v56, October 5, 2026

## Result

**A common canonical class-4 traffic code does not generate bit 8.** Every predeclared scope/field-identity control fails across all **104 retained pair-only conflicts**. The main full-path predicate matches **92/104**, with **12 failures and no unknown**. The best field-deletion control matches 94; it also fails and supplies no promoted rule.

All 520 ordered edge appearances, 725 class-4 appearances, physical traversal directions, literal record references, canonical code fields, common identities and every failure index agree with native Swift/Python/independent raw checks. **765 full-suite Python tests pass**. This closes the typed common-code trial; it does not close Phase 2.

## Predeclared hypothesis and controls

[V55](SHARED-LIST-TMC-CONTEXT.md) retained a uniform external code with bit 8 set and an external-to-internal target transition with bit 8 clear. The new [declaration/freeze](../../work/shared-list-continuity-selection-v56.json) binds **3,780 inputs** before scoring. It tests whether at least one canonical class-4 identity survives source, all three interiors and target.

Identity is the exact tuple **leading sign, hex tag, first number, separator and second number**. The sign stays an unassigned storage field: it is neither inverted from physical direction nor labeled a permission. Other list record classes remain in complete source context. The test uses the separately decoded class-4 fields rather than fitting raw list values; the rejected generic list-equality/subset family stays stopped.

Controls check endpoints only, interiors only, omission of the leading sign, and omission of the internal/external separator. They isolate scope/identity dependencies and cannot replace the declared main predicate after scoring. Empty code sets predict clear; an unsupported class-4 field makes its affected scope unknown. Order and duplicates remain in the retained context, though the existence predicate uses a per-edge set.

## Complete scores

| Model | Matches / 104 | Failures | Unknown |
|---|---:|---:|---:|
| Common full code across source/interiors/target | 92 | 12 | 0 |
| Common full code at endpoints | 92 | 12 | 0 |
| Common full code across interiors | 81 | 23 | 0 |
| Full-path common code without leading sign | 92 | 12 | 0 |
| Full-path common code without separator | 94 | 10 | 0 |

All models and every failure remain frozen. No sign, role, path, class or identity adjustment was made after scoring. The cohort is selected reused discovery, not a full-corpus trial or untouched validation. No control passes exactly, and no broader validation was opened to rescue this failed family.

## Full retained counterexample context

The main predicate has eleven set-bit/no-common-code cases and one clear-bit/common-code case. This rejects both implications in the selected scope.

- **FR0R index 61176**, source 25986 → target 26336, stores bit 8 **clear**, while every link maps the identical `+F32-12378` code. The source's other records are class-32 `A35`/`E25` plus class-34 `STRASBOURG`/`COLMAR`; the other four links retain only `A35`/`E25`.
- **FR01 indices 57929/57933** store bit 8 **set** despite an external/internal code transition. Every link retains class-32 `A2`/`E19`.
- **NL00 index 127799** stores bit 8 **set** while two external traffic references become two internal references. `A58`/`E312` remain, with their order changing.
- **NL01 indices 130636/130645** store bit 8 **set**, despite changed code identities and class-52 `ANTWERPEN` appearing only on part of the path. `A16`/`E19` remain.
- The full report also retains NL01 130633/130646/130944/130947 and SW01 198636/198734. All twelve main failures were inspected in complete non-class-4 record context, without scoring another annotation predicate.

These are literal decoded text/class observations. They do not establish road-sign execution, country class semantics, a traffic-code-only input exclusion for all possible functions, or legal travel. A failed common-code predicate is narrower than proof that no traffic-derived rule can exist.

## Verification and source admission

The producer rechecks every complete current member SHA against v54 native source. The native audit independently uses per-edge coverage counters rather than the producer's set intersection, retaining the original physical directions and complete reference/code context. The raw verifier reopens all fifteen members and the explicit dictionary, independently redecodes every locality record/anchor and code field, normalizes actual list words and reconstructs every identity/prediction/failure.

V54's nine-payload native manifest admission is reused explicitly. V56 rechecks current complete source bytes and full raw sections but does not claim a new native whole-ISO manifest pass. All comparisons agree. Five new tests exercise an interior break hidden by endpoint equality, sign preservation, separator transitions, repeated/multiple common codes and empty-versus-unknown behavior. The suite passes **765 tests in 7.756 seconds**.

[Final evidence](../../work/shared-list-continuity-v56-evidence.json) retains all inherited/new bindings and every report/log. Code: [candidate/producer](../../work/shared_list_continuity_v56.py), [native coverage audit](../../work/SharedListContinuityAuditV56.swift), [independent raw verifier](../../work/verify_shared_list_continuity_v56.py), [five tests](../../work/test_shared_list_continuity_v56.py). Reports: [complete context/scores](../../outputs/shared-list-continuity-v56/report.json), [native](../../outputs/shared-list-continuity-v56/native.json), [verification](../../outputs/shared-list-continuity-v56/verification.json).

## Reproduction

Use new output paths; reports refuse overwriting. This replays selected reused discovery.

```sh
swiftc -parse-as-library -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift work/SharedListContinuityAuditV56.swift -o work/ntg-shared-list-continuity-v56-audit-replay
python3 work/shared_list_continuity_v56.py mbndvdca-entg1v19_valid.iso work/shared-list-continuity-selection-v56.json outputs/shared-list-continuity-v56-replay-report.json
work/ntg-shared-list-continuity-v56-audit-replay work/shared-list-continuity-selection-v56.json outputs/shared-list-tmc-v55/native.json outputs/local-pair-domains-v52/witnesses.json outputs/shared-list-continuity-v56-replay-native.json
python3 work/verify_shared_list_continuity_v56.py mbndvdca-entg1v19_valid.iso work/shared-list-continuity-selection-v56.json outputs/shared-list-continuity-v56-replay-report.json outputs/shared-list-continuity-v56-replay-native.json outputs/shared-list-continuity-v56-replay-verification.json
python3 -m unittest discover -s work -p 'test_*.py'
```

## Next source question

The remaining annotations differ in ways that neither traffic-code presence nor continuity explains. Before another class/annotation candidate, seek an explicit definition/source relationship for the ZF record classes, preserving every non-code record and physical role. The subsequent [v57/v58 capture](ANNOTATION-CLASS-CONTEXT.md) now locates `ZF-LTMAP` and preserves a failed first body layout; the next separate locator/count question precedes any class association. Names or numeric class values alone are insufficient to assign semantics. The continuity family remains stopped; no arbitrary country/class fitting is queued.

Full Phase 2 applicability, occupancy/widths, order/multiplicity, remaining controls, legal access/turn semantics and controlled graph generation remain incomplete. Source ISO, apps and production writer are unchanged; changed-member export remains refused.
