# Complete version-5 address stream comparison — November 4, 2026

The corrected original numeric grammar now predicts the complete indexed-open
and iterator state for **every logical street** in the exposed Vatican and
Monaco sections. Eight separately declared low-nibble-4 controls also pass.
The 342 declared cases produce 684 paired street/control runs and **2,004
original indexed-open/iterator calls**, with 20 warm publication runs. All
complete 128-byte contexts, status values, actual call inputs, continuity and
EOF effects agree with the independent model on both firmware images.

This is the next source gate after the [semantic numeric encoder](REA-HOUSE-NUMERIC-ENCODER.md).
It establishes reliable source parsing for these complete sections. Count,
physical side, locality/postcode, relocation and address-image generation
remain unresolved; no phase exit follows.

## Declared coverage and results

[The declaration](../../outputs/rea-house-numeric-source-stream-2026-11-04/declaration.json)
binds the source members and both implementation/model files before execution.
Every logical street is included, with no successful-record filter. These are
exposed sources and therefore reused corroboration, not held-out validation.

| Complete source | Logical streets | Empty streets | Aliased streets | Parsed groups | Side descriptors | Low-4 controls | Header +36 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Vatican VA01 | 48 | 47 | 0 | 1 | 1 | 0 | 1 |
| Monaco MO00 | 286 | 143 | 2 | 650 | 913 | 0 | 940 |

Groups and descriptors include logical alias expansion. Monaco's raw descriptor
nibbles are: absent 387, single 566, step-two 241, consecutive 14, right-derived
D 87, right-derived C 3 and compact-range 8 twice. Original contexts preserve
the range classes and normalize single class 1 to 5. Every group/reference
boundary and numeric endpoint is checked against original state, rather than
using the older inferred decoder to choose source parsing.

The [source inventory](../../outputs/rea-house-numeric-source-stream-2026-11-04/source-inventory.json)
and [complete trial](../../outputs/rea-house-numeric-source-stream-2026-11-04/v1/verification.json)
retain every result. Both aliases are resolved by original indexed open;
complete contexts verify the resulting numeric ranges/reference pointers while
preserving the queried encoded street ID. Reference handling includes all
source chains and carry between groups. The supplied collection vector base
is zero; this experiment does not compose physical-vector or position lookup.

## Low-nibble-4 controls

Original version-5 parser 3323630 stores the high nibble in context +42 when
the low nibble is 4, then reads another flag within the same iterator call.
The eight explicit controls establish:

- Values 0, 1 and 15 are stored as supplied.
- Repeated control bytes replace the previous value.
- The value persists across ordinary groups until another control replaces it.
- A trailing control can change +42 and clear numeric/pointer fields before
  the iterator returns −1; its public cursor is not committed past the control.
- A control-only nonempty record returns −1 with its partial state preserved.

These behaviors are verified in the saved original calls and direct test
assertions. No retained source exercises this control; its user-visible meaning
is still unknown. Treat it as an explicit control boundary when broadening
production APIs, rather than displaying it as an ordinary absent side.

## Count stopping condition

Correcting the stream grammar **does not repair the rejected side-count rule**:
the independent source census still yields 913 Monaco descriptors versus
stored 940. There are no low-4 source controls to account for that difference.
No alternative count formula was tested or fitted. The existing original
consumer evidence establishes a positive header gate and value propagation,
not the field's semantic generation rule. Stop this count hypothesis until
a concrete discriminating producer/consumer/compiler input is found.

## Audit, reproducibility and limits

The [instruction audit](../../outputs/rea-house-numeric-source-stream-2026-11-04/code-audit.json)
checks 1,039 executed locations, 138 encoded relative branch targets and 58
literal loads against retained REA observations and both original images. It
checks all 135 retained iterator branch edges, with three explicitly logged
lock-service call boundaries. Publication instructions are included, but
publication branch edges were not collected. The retained observations are
reused code evidence, not newly captured runtime evidence.

Audit V1 incorrectly required hooked lock targets themselves to appear in the
executed original-instruction set. Its source and failure account are retained;
V2 checks the three boundary calls against actual call/event logs and allows
only the declared lock entries. No native/model/case rerun or result correction
was needed. All four [test groups](../../outputs/rea-house-numeric-source-stream-2026-11-04/report-tests.log)
pass: complete coverage, direct original control persistence, eight malformed
model-boundary refusals and 15 corrupted/incomplete report refusals. Malformed
model refusal is not claimed as complete firmware malformed-input behavior.

Verify saved results with `python work/test_house_numeric_source_stream.py`.
The verifier and audit use exclusive result creation; write a new named output
when deliberately repeating them. Original streams are read-only and ABI
preservation is checked by the inherited harness. Warm publication, storage,
locks and service hooks remain explicit. No original member, ISO, production
reader or viewer changed; hardware was not exercised.

Next replace the wider-format inferences in additive production Python and
Swift readers, validating against these saved full contexts and the previous
50 generated numeric profiles. Preserve the bounded position APIs until their
wider input profiles have their own integration checks. Then continue required
address associations and independent name/locality generation; the missing
Phase 1/2 foundations remain critical for new-map delivery.
