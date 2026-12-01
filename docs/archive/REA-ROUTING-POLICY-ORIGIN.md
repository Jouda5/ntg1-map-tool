# Original producers of the candidate policy values

October 23, 2026. Two bounded original code paths now produce the policy values previously supplied by routing fixtures. Policy A is derived from a runtime mode. The inspected policy B callsite stores a byte-gated comparison of two runtime word pairs. Their stores feed the existing selector in the same machine; no policy-result hook supplies either value.

The [complete report](../../outputs/rea-routing-policy-origin-2026-10-23/report.json) passes 456 policy-A cases, 2,048 policy-B callsite cases and 14 compositions with the retained Monaco source rows, across both original software images. The [independent verification](../../outputs/rea-routing-policy-origin-2026-10-23/independent-verification-v3.json) has zero errors. This removes a bounded policy-producing boundary, not the compiler's path/applicability input or the Phase 2 generation/travel exit.

## Actual policy A block

Execute decoded offsets **3,677,952–3,678,080**, stopping before 3,678,082. The block reads the existing runtime mode at `0x0c63e9e0` and writes policy A's halfword at `0x0c654ef4`:

```text
policy A = 1 when mode is 5, 7, 9 or 10; otherwise 0
```

This is the same mode global consumed by the established candidate selector. These numeric modes have no newly recovered vendor names or permission meanings. The containing application's call order and full enclosing routine are not executed here.

The complete write footprint includes six neighboring counters and a separate halfword at `0x0c652470`:

| Runtime branch | Counter effects, modulo 65,536 | Other published halfword |
|---|---|---|
| Mode 5/7/9/10 | Decrement the first two counters; increment counters 3 and 4 | 0 for mode 9, 1 for modes 5/7/10 |
| Other mode, current-object word+80 bit18 set | Decrement the first two; increment counters 5 and 6 | 0 |
| Other mode, bit18 clear | No counter writes | 0 |

All writes are original halfword stores. Every other mapped byte is preserved. The current-object pointer, its flags, initial counters and runtime mode remain explicit inputs. This block does not inspect the interior graph or generate stored relationship fields.

## Actual policy B predicate and callsite

Original callsite **2,817,100–2,817,114** calls the real predicate at **2,212,608**, normalizes its return and stores policy B at `0x0c657aa4`. The predicate reads these explicit runtime fields:

| Address | Observed use |
|---|---|
| `0x0c4596ed` | Byte gate; zero returns0 without reading the word pairs |
| `0x0c510e74`, `0x0c510e78` | First pair of full 32-bit words |
| `0x0c510e80`, `0x0c510e84` | Corresponding comparison pair |

```text
policy B = gate != 0 AND (first_pair != comparison_pair)
```

The comparison is exact full-word equality, including high bits. Every byte-gate value0…255 is tested with equal, first-word-different, second-word-different and both-different pairs, in both images. The callsite makes the original call and writes only the policy halfword; no copy, predicate or return-result hook executes.

These fields' initialization, semantic identities and application lifecycle remain unproved. The larger containing caller has additional admission/reset paths outside this slice. This is a concrete policy-producing path, not a complete census of every possible setter and not proof that the whole application always takes this path.

## Same-machine composition with source rows

The [previous actual reader report](../../outputs/rea-candidate-runtime-inputs-2026-10-21/report-final.json) supplies its already verified Monaco descriptor 956 endpoint 0 rows unchanged. No original reader or broad source/search matrix is rerun. The prior original initializer's default level −1 is reused; other runtime/cache fields remain declared fixture inputs.

The composition deliberately seeds the policy globals with unrelated nonzero sentinels. Original policy blocks overwrite those same globals before the original selector runs. Entry-register contexts are restored explicitly between the separate operations; this is not a contiguous application call-stack or boot reconstruction. Equal comparison words make policy B zero, avoiding the still-external target lookup/final-check boundaries.

| Declared scenario | Original selected result |
|---|---|
| Mode 0 or3 | First compiled row, target 3668 / rank 5 |
| Mode 5,7 or9 | No row: the source rows have clear stored bit 8 and fail the enabled policy-A gate |
| Mode 10 | No row: the selector's existing mode 10 early exit applies |
| Mode 5, forced second target | Second compiled row, target 2090 / rank 6; established forced-target bypass |

All seven scenarios pass in each image. No desired selection or policy result is hooked. The test adapter refuses composition that uses an opaque level, target-lookup or final-check result. Successful policy production does not admit arbitrary policy-B-on scenarios.

## Remaining field-to-input contract

| Candidate dependency | Current provenance | Still required for generation |
|---|---|---|
| Relationship existence/applicability and interior path | Precompiled local records; Monaco node 946 retains alternatives 886/950/1668 | Independent compiler/path rule; runtime filtering does not choose the serialized records |
| Target identity | Actual wide-record reader, runtime block plus serialized target offset | Target/path generation and relocation from a supported graph |
| Rank | Stored summary low 3 bits; conditional known-path side-minimum bridge exists | Independent path choice before applying that field rule |
| Internal flag 17 | Stored summary bit 8 through the actual reader | Its independent generation and supported travel meaning |
| Order and multiplicity | Physical serialized sequence; selector tests the first eligible record at each rank | Compiler ordering/multiplicity rule, including tied ranks |
| Current level | Actual default−1 initialization and runtime hash/cache lookup | Provenance of populated runtime entries and relevant lifecycle |
| Policy A | Actual mode-derived block established here | Runtime mode provenance only where required by a supported operation |
| Policy B | Actual byte-gated pair comparison and publication established here | Relevant word/gate provenance and lifecycle; admitted target/final-check composition when needed |

Next pursue the populated-entry producer or code consuming the selected result to seek a discriminating graph/path input. Do not repeat the completed default-level or policy matrices. Follow another policy forwarding chain only if it closes a named required dependency. A precise offline-compiler boundary is preferable to assigning travel semantics to a runtime mask or mode.

## Evidence and checks

The [declaration](../../outputs/rea-routing-policy-origin-2026-10-23/declaration.json) precedes discovery scoring. The [execution contract](../../outputs/rea-routing-policy-origin-2026-10-23/execution-contract.json) freezes all 74 inputs before the complete matrix and source composition. All remain unchanged. Both firmware identities, explicit big-endian decoding and the conditional runtime mapping `file offset + 0x0c002000` are retained.

All 331 executed policy/selector offsets have retained REA bytes; 45 used literal reads and 44 relative branches match raw decoding and the paired image. Every new policy instruction executes, and [both outcomes](../../outputs/rea-routing-policy-origin-2026-10-23/parent-branch-review.json) execute for all eight new conditional instructions. New REA observations retain complete records:

- Policy-A block: `ev_f55a071a24cb75df0f64d168828981ef04caa761e718836ac77a8bad05464f4a`.
- Policy-B callsite: `ev_ffb06e2fbbb174864cf8c6845f868ef701eb22f1270b7cff495af59af0e3a421`.
- Policy-B predicate: `ev_2fcc19606ff2be3cda965ee0a00c96a12f3b1ec532310f135d85798685a5b704`.

Six operation tests, two memory short-circuit controls and seven report tests pass. The [short-circuit controls](../../outputs/rea-routing-policy-origin-2026-10-23/short-circuit-controls.log) confirm that gate0 succeeds without mapped comparison words, while gate1 refuses before publishing policy B. An enabled mode also runs with an unmapped current-object pointer because that branch does not read the object. The report checks reject 22 distinct corruptions or unsupported claims. Independent verification imports neither the producer, selector nor instruction engine. The shared engine and previous studies are unchanged.

Failures stay preserved. The initial synthetic model inverted the neighboring mode 9 halfword; original `CMP/EQ`, `MOV -1`, `NEGC` establishes `1-T`, and the corrected model/tests pass before source scoring. The first independent verifier expected a delay-slot instruction PC where the write observer records its outer branch PC. The second incorrectly required ascending memory-allocation order for changed bytes. The final verifier checks the precise observed PC and exact changed-byte cardinality/set. [Both verifier corrections](../../outputs/rea-routing-policy-origin-2026-10-23/verification-observation-correction.json) and [ordering correction](../../outputs/rea-routing-policy-origin-2026-10-23/verification-order-correction.json) preserve earlier sources/logs; the original source report is not rerun or modified.

The [study manifest](../../outputs/rea-routing-policy-origin-2026-10-23/manifest.json) binds the complete evidence. No ISO, protected reserve or new POI body is opened, and no changed member/image is emitted. Production mutation guards and phase exits are unchanged; hardware acceptance remains deferred.

```sh
PYTHONPATH=work python3 -m unittest work/test_rea_routing_policy_origin.py work/test_routing_policy_short_circuit.py work/test_routing_policy_origin_report.py -v
PYTHONPATH=work python3 work/verify_routing_policy_origin_v3.py outputs/rea-routing-policy-origin-2026-10-23/execution-contract.json outputs/rea-routing-policy-origin-2026-10-23/report.json /tmp/policy-origin-verification-new.json
```

Use a new verification output path. Reading this checkpoint does not require another original matrix execution.
