# Address header consumer inventory — November 4, 2026

The two additional concrete literal-reference callers of HNR getter 2394472
have now been checked. Both use its returned pointer only as a presence test
in the inspected caller paths. Neither supplies semantics for header +36 or a
count-generation rule. Keep the rejected 913-versus-940 side-count hypothesis
stopped; this investigation proposes no replacement formula.

## Paired inventory and caller uses

The [static report](../../outputs/rea-house-header-uses-2026-11-04/static-verification.json)
scans both original software images for exact big-endian function pointers,
aligned PC-relative long loads of those pointers and direct `BSR` encodings.
The two images agree:

| Target | Exact pointer locations | Candidate PC-relative loads | Direct BSR candidates |
|---|---|---|---|
| Metadata 2134904 | 3325852 | 3325486 | None |
| HNR getter 2394472 | 2135140, 2189868, 2470964 | 2134982, 2189666, 2470902 | None |

Metadata's identified literal-reference caller is indexed open 3325380. The
known metadata transfer of stored header +36 into context +12 and indexed
open's signed-positive gate are reused evidence; no runtime matrix was repeated.
Getter load 2134982 belongs to that metadata operation.

The additional clients are:

- Function 2189432 calls the getter at 2189668. The returned R0 is tested at
  2189672. All inspected local paths reach the next standard-ABI call at
  2189688 without dereferencing or passing that returned pointer. Separate
  pre-existing collection state can affect the caller's status mask.
- Function 2470800 calls the getter at 2470904. It tests R0 at 2470908, then
  replaces it with immediate 1 in the branch delay slot at 2470912. The HNR
  contents are not inspected by that local use.

These are local caller-use proofs under the established SH calling convention,
ending when the result register is overwritten or the next call returns a new
value. They do not constitute a whole-program pointer/dataflow proof.

## Evidence, checks and stopping condition

Two new retained REA Rizin observations supply the client instructions/raw
bytes. Together with the inherited original metadata/getter/open observations,
the independent audit checks **678 static instruction locations, 89 encoded
relative targets and 84 literal loads** in five entry traces against both
images. The field `instruction_locations` is static coverage; there was **no
firmware runtime execution** in this study.

All five [guard tests](../../outputs/rea-house-header-uses-2026-11-04/static-tests.log)
pass: scoped positive results, synthetic pointer/direct-call inventory, refusal
of a returned-pointer dereference, refusal of passing it to the next call, and
refusal of a corrupted retained branch account. No source frame, field count,
numeric fixture, provider input, map or viewer changed.

The inventory is complete only for its exact byte/encoding search. It does not
exclude computed callers, function tables, differently materialized addresses
or direct global/collection access. **It does not prove that an arbitrary
positive header value is safe to generate.** The original offline production
rule remains unresolved. Reopen this count branch only with a concrete
discriminating producer/consumer/compiler input; do not repeat its numeric or
presence matrices.

The adjacent original diagnostic `acdbm_plz_infos_of_fe_gruppe` at firmware
2135506 identifies a concrete next metadata lead, with a function prologue at
2135558. This label is a discovery lead for the remaining postcode/locality
dependency, not proof of its source layout, runtime behavior or generation.
Trace its serialized source and actual callers before assigning fields.

Reproduce the saved static check with `python -m unittest discover -s work
-p test_house_header_uses.py -v`. The direct analysis writer creates its report
exclusively; use a new named output for a deliberate repeat. Preserve original
ISOs and all checkpoints. The full Phase 1–6 implementation goal remains active;
quantity/relationship/travel foundations, hierarchy, general writing and the
licensed provider conversion are still required. POIs/hardware stay deferred.
