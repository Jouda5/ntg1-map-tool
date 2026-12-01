# Independent Swift address reader

Completed November 2, 2026, from the November 1 declaration. The additive
`explorer/Sources/AddressPosition.swift` implements the supported address reader
in Swift, without calling Python or a firmware prediction model. It returns
native point bytes, the selected road reference, logical candidate identity,
numeric canonical/alias identity, and the member-relative road offset.

This closes native reader parity for the declared profile. Native viewer query
integration is next; address generation, counts/sides/locality/postcode semantics,
relocation, new-map export and Phases 1/2 generation remain unfinished. No source
member or ISO was written. In-memory malformed/synthetic fixtures are reader
controls, not admitted writer operations.

## Supported behavior

- Complete member framing and explicit unsigned 16-bit runtime vector base,
  checked against every vector identity. The caller must obtain the base from
  the appropriate XAC-STRUKTUR table; this reader cannot authenticate provenance
  of a caller-supplied integer on its own.
- Version-3 vector topology with complete node/group coverage, counts and
  unique reciprocal forward/reverse descriptors. Unsupported extended metadata
  combinations refuse, as in the bounded Python reader.
- Positive signed-32 queries use version-5 right-side single, run and step-two
  groups, backward aliases, candidate/group order and the first road reference.
  All groups in each inspected canonical record are validated before selection.
  Empty/disabled records miss; unsupported sides, chains and malformed IDs refuse.
- Nonpositive queries use the first eligible ZE street association, with exact
  compressed-name consumption and escaped block trailers. The first trailer
  block must agree with the first associated road.
- Midpoints reproduce the native signed 32-bit sum wrap and arithmetic shift,
  separately truncated scale halves and primary endpoint annotation. Numeric
  lookup uses the target as primary; fallback uses the source. Number ranges
  do not interpolate along a road.
- Misses return status/index -1, reference zero and twelve zero point bytes.
  The typed Swift API accepts logical IDs and Int queries; range checks enforce
  unsigned-16 IDs and signed-32 numbers.

## Validation

`work/verify_address_swift.py` authenticates 169 evidence files against the
browser checkpoint and compares the compiled Swift program directly with the
retained original firmware outputs. It imports no Python address reader,
prediction model or emulator. All 146 native cases are accounted for:

| Comparison | Result |
|---|---:|
| Complete-member status/reference/point/selected-street cases | 78 pass |
| Toy-vector source/target endpoint cases | 54 pass |
| Of those toy cases, midpoint output available | 50 pass |
| Explicit exclusions: malformed encoded street IDs | 4 |
| Explicit exclusions: toy selection misses without endpoint output | 10 |

Native null output-pointer controls omit only their absent output fields; every
whole-member status is checked. These are reused firmware and geographic
fixtures, not held-out validation or new firmware execution. The CLI's physical
road offset and canonical/alias fields are additionally covered by focused
controls; the native consumer reports do not directly expose every Swift field.

All 18 `work/test_address_swift.py` tests pass, including numeric/fallback
differences, aliases, candidate order, descending step-two groups, relative
references across groups, base wrap, annotation/scale arithmetic, disabled entry
counts, malformed tables/topology/names/aliases and output clearing on misses.

Initial failures are retained: the first build lacked an outer Swift `try` on a
throwing short-circuit expression; the first parity run rejected HNR because the
literal frame tag had one extra space. The source snapshots, compiler diagnostic
and failed comparison remain under `outputs/address-swift-2026-11-01`.
The corrected implementation passes without changing source evidence or expected
outputs.

A fresh build through the supplied script produced the identical binary hash
and complete parity report; all 18 tests also pass against that fresh binary.
This is local reader-build reproducibility, not generated-map reproducibility.

## Reproduction

From the repository root:

```sh
sh explorer/build-address-audit.sh work/ntg-address-audit
NTG_ADDRESS_AUDIT=work/ntg-address-audit python3 -m unittest discover -s work -p test_address_swift.py -v
NTG_ADDRESS_AUDIT=work/ntg-address-audit python3 work/verify_address_swift.py
```

By default, tests and the verifier use the retained `outputs/address-swift-2026-11-01/ntg-address-audit`
binary whose identity is included in the report. The build command produces a
separate binary so the historical checkpoint stays unchanged; the environment
override above tests that fresh build. The audit accepts
one JSON request per line (`lookup`, `points`, or `midpoint`) and returns one JSON
result or explicit error per line. File inputs are limited to bounded members;
the audit does not open full ISOs.

The checkpoint inherits all 3,037 browser bindings unchanged. The original
viewer sources, historical plan, Python API and firmware execution engine remain
unchanged. The mutable latest handoff is deliberately outside the frozen inputs.
