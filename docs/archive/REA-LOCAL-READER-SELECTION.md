# Actual compiled local records feeding candidate selection

October 21, 2026. The source bytes for Monaco descriptor **956** now feed the complete original local-record reader, and its successful rows feed the original candidate selector. The [completed matrix](../../outputs/rea-local-applicability-2026-10-21/reader-selection-report-v2.json) passes **12 reader entries + 24 selector entries / 9,420 instructions**, in both software images. Six focused tests pass, and the [independent verifier](../../outputs/rea-local-applicability-2026-10-21/reader-selection-independent-verification.json) checks all source fields and concrete selection outcomes with zero errors.

This removes the supplied candidate-row boundary for this declared source/runtime case. It does not generate relationships or recover the compiler's path through a branch. The original reader and selector run in separate initialized fixtures; transferring produced rows between them is composition, not execution of their whole enclosing routine or complete cache/OS initialization.

## Source inputs and actual results

The full retained V19 Monaco member and own-release ATTRIBUTE bytes are hash-checked. Descriptor956 is vector0-relative244, in the framed vector beginning at member byte712; its actual runtime block ID is40457. No source ISO, new member/reserve or POI body was opened.

The [original reader adapter](../../work/rea_local_applicability.py) executes entry2,169,680, actual metadata and base-four helpers, with explicit vector-buffer and lock/diagnostic services. It verifies saved registers/stack/PR, output guards and unchanged source buffers. No path, target, rank, numeric result or produced-row hook supplies answers.

The [composition implementation](../../work/rea_local_reader_selection.py) compares against an independent walk of the two physical class7 records:

| Physical order | Target member descriptor | Rank | Expanded first number | Expanded second number | Stored bit8 |
|---:|---:|---:|---:|---:|---:|
| 0 | 3668 | 5 | 44,768 | 640 | Clear |
| 1 | 2090 | 6 | 38,880 | 555 | Clear |

Targets use the actual header block ID and serialized target words. Flags follow the established summary-bit transfer. The numeric fields are stored-word expansions, without newly assigned units. Row word+4 is not claimed as a semantic output; its zero in this fixture comes from initialized RAM.

The selector consumes actual produced flags and targets, with cached level and policyB off. Those runtime settings remain explicit inputs; policyB and an uncached resolver refuse rather than receiving fabricated results.

| Explicit runtime diagnostic | Actual selection |
|---|---|
| Ranked selection, current level0 | First record, rank5 |
| Current level5 | Second record, rank6 |
| PolicyA requires bit8 at the declared low threshold | No selection with both source bits clear |
| PolicyA with threshold4 | First record; the low-threshold bit gate does not apply |
| Forced second target with otherwise rejecting rank/level inputs | Second record; forced-target path bypasses those gates |
| Missing forced target | No ranked retry |

A separately declared one-byte diagnostic sets the first stored summary's bit8 at member byte962. The actual reader changes only the corresponding internal flag17, and policy-gated selection changes from no selection to the first record. Targets and numeric values remain unchanged. This is a consumer control, not a rule for generating bit8, permission or a changed map.

## Failed reads do not supply an empty list

The source payload has mode1. Endpoint0 publishes two rows; **endpoint1 returns−1 before publishing a count**, leaving the fixture's `0xa5` count marker unchanged. The retained instructions show mode gate2,169,862 branching through2,169,878 to unlock/return−1. Actual caller3,779,006/3,779,008 enters selection only on zero; nonzero branches to3,780,604 outside the admitted selector operation.

The first test expectation incorrectly treated endpoint1 as a successful empty list. Its [source/test snapshots](../../outputs/rea-local-applicability-2026-10-21/reader-selection-initial-sources/snapshot.json) and failed log remain preserved. The corrected outcome model follows the original branch and blocks selection. Negative generation and generation changes after reads likewise refuse, even if output storage contains bytes. None of these return codes establishes legal one-way travel.

## Evidence and remaining compiler boundary

All **679 executed offsets**, **52 used literal reads** and **77 executed relative branch rows** have retained byte/literal/branch evidence. No new REA read was requested. An initial evidence-finalization attempt rejected a historical undersized Rizin observation containing `UINT64_MAX` source offsets. The [corrected declaration](../../outputs/rea-local-applicability-2026-10-21/reader-selection-declaration-v2.json) records exclusion of that entire unusable observation; original execution, source selection and the model stayed unchanged. The failure and original audit script remain preserved.

The original reader loads the precompiled targets, summaries and quantities. The selector ranks those relationships; it does not select or generate their detailed interior paths. At Monaco node946, alternatives886/950/1668 remain unresolved for these targets. Seek an independent compiler/path-applicability input there; do not choose a walk from its desired stored rank/cost or resume failed occupancy/name/pair-only families. Class, relationship existence/multiplicity/order, bit8 generation, legal travel, quantity packing and image export remain open.

```sh
PYTHONPATH=work python3 -m unittest work/test_rea_local_reader_selection.py -v
PYTHONPATH=work python3 work/rea_local_reader_selection_audit_v2.py NEW_REPORT.json
python3 work/verify_rea_local_reader_selection.py NEW_REPORT.json NEW_VERIFICATION.json
```

Use new output paths. No phase exit or production mutation guard changed.
