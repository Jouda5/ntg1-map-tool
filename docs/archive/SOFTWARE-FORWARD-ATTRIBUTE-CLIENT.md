# Forward-descriptor attribute consumer — v147–v157

**Finalized follow-up, v158–v165:** [The local-record consumer checkpoint](SOFTWARE-LOCAL-RECORD-CONSUMER.md) establishes the selected caller endpoint selector, completes the conditional branches, confirms base-four numeric decoding and reused FI2G class widths, and maps summary bit 8 to internal flag 17. The next task is caller use of flag 17; the next-work paragraphs below retain the v157 handoff.

October 6, 2026. This extends [the vector getter studies](SOFTWARE-VECTOR-DATA-CLIENTS.md). The important new evidence is an actual software client of the descriptor/attribute storage, including predicates on the two bits currently decoded as local mode. Their travel meaning and generation remain unproved; Phase 2 is incomplete.

## Source associations and stopped leads

| Study | Result |
|---|---|
| [v147](../../work/software-vector-client-loop-v147-evidence.json) | Finalizes the earlier selected loop capture. The adjacent-output helper supplies internal collection words; subsequent calls use an object/index pair. Stop this path as a serialized-field lead. |
| [v148 failed](../../work/software-vector-access-v148-evidence.json) / [v149 corrected](../../work/software-vector-access-v149-evidence.json) | V148 declares nonexistent package filenames and stops before source capture. Preserve its [log](../../outputs/software-vector-access-v148/report.log). V149 inherits the actual package names from v147 and captures the continuation of the already exposed cached-vector branch, using the unchanged producer. |
| [v150](../../work/software-vector-frame-reads-v150-evidence.json) | An actual call reads buffer +16 with the previously verified big-endian reader. Source adds 20 and truncates to u16 for its step. It also reads a big-endian unsigned word at +52/+53, independently checked over all 65,536 values, and uses it as a pointer-table index. The loop advances by framed sizes and updates/compacts cached pointers. |
| [v151](../../work/software-vector-table-refs-v151-evidence.json) | Independently inventories 17 aligned words / 21 PC-relative uses of the exact table variable `205887176` in both software variants. No pointee memory is read. |
| [v152](../../work/software-vector-table-getter-v152-evidence.json) | A seven-instruction unguarded getter has complete bounded literal accounting, but no aligned entry pointers or direct BSR candidates. No actual entry call is established; stop it as the selected consumer lead. |
| [v153](../../work/software-vector-table-getter-v153-evidence.json) | The alternative getter at 2,128,900 checks readiness and an unsigned bound before returning the indexed block pointer. Its 21 local instruction rows and complete literal account agree independently. Twenty aligned entry-pointer words have 25 PC-relative uses. |
| [v154](../../work/software-vector-node-client-v154-evidence.json) | An actual call at 2,169,758 passes input R13 logically shifted right 16 to that getter. The client masks the low address with `0x7FFE`, reads buffer +20, checks descriptor high bits `C0`, then reads the next two bytes. The artifact's initial “node client” label is tentative: the `C0` test is consistent with a forward descriptor followed by its attribute header, rather than a coordinate record. |

Buffer +52 would correspond to payload +32 if the cached buffer starts at the section header. The native decoder uses payload +32 for boundary block identity. The source pointer-table use supplies a concrete association lead, but the full runtime buffer-origin contract and vendor meaning are still unproved. It does not authorize new block-ID generation or add writer coverage.

## Attribute prefix and local-mode bit consumer

[V155](../../work/software-forward-attribute-prefix-v155-evidence.json) independently checks the exact byte loads and selector branches in the actual getter client. The observed forward-descriptor check and following header loads are consistent with the existing descriptor/payload layout. The masked address and pointer calculations still need complete caller/bounds validation.

For attribute high byte `H` and the incoming value currently held in R14, the selected continuation is reached under these predicates:

| R14 value | Predicate |
|---|---|
| 0 | `(H & 0x10) != 0` |
| 1 | `(H & 0x20) != 0` |
| Other values | These two gates are bypassed |

These are exactly bit 0 and bit 1 of the decoder's stored local-mode field, `(headerWord >> 12) & 3`. All 256 high-byte values and five selector representatives agree in 1,280 independent cases. The other-value class follows from source comparisons against only 0 and 1. **R14's caller origin and meaning remain unknown.** This corroborates a consumer of the stored bits; it does not prove endpoint selection, access, one-way or turn permission semantics, or a rule for choosing the bits on a new graph.

The continuation also exposes the scalar/reference/index tests and skips of shared-attribute extensions. These are source leads for completing the record contract, not a newly admitted full parser or serializer.

## Post-attribute dispatch

[V156](../../work/software-forward-attribute-tail-v156-evidence.json) captures the source after the shared-attribute extension handling. It reads further header bytes and reaches an inline dispatch. Which record family and caller operation this represents must be established before identifying it with the detailed local-reference parser.

[V157](../../work/software-relationship-kind-dispatch-v157-evidence.json) verifies:

- Ordinal is the loaded high byte masked with `3`; all 256 byte cases agree.
- The four table bytes are `06 06 52 EA` at 2,170,404.
- `MOV.B` is followed by `EXTU.B`, so the offsets are unsigned. Treating `EA` as a signed offset would produce the wrong branch.
- The BRAF targets for ordinals 0–3 are **2,170,408; 2,170,408; 2,170,484; 2,170,636**.
- The selected windows expose bit-field transfers into internal rows with stride 20 and additional byte reads in the last branch. Complete widths, cursor changes, inputs and row meanings remain unproved.

These captures are bounded source windows; literal pools appearing as instructions in linear views are not promoted to code. Complete function entry, callee returns, initial runtime/mapping and device execution remain outside the established contract.

## Verification and next task

The full Python suite recorded at v155 passes **1,098 tests**. The subsequent v157 focused suite passes **seven tests**, including four new unsigned-dispatch/bounds/corruption checks. All **4,647 final v157 evidence bindings** were rechecked without mismatches.

Next associate the client entry/callers and R14's origin, then complete the three distinct dispatch branches and their cursor/field contracts. Compare those source-backed records against the existing detailed/local and hierarchy formats before assigning a family or semantics. Seek applicability, ordering/multiplicity and control/summary generation rules from these actual consumers. Reopen Phase 1 quantities only if a new associated quantity input or aggregation relationship appears.

Production apps/readers/writer are unchanged. No changed map/image, GUI or hardware test, protected CZ00/PO00 class body, semantic reserve or POI body inspection occurred. Phase 1 quantities, Phase 2 generation and legal travel remain unresolved.
