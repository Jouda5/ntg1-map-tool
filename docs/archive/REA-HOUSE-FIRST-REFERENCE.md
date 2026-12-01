# Original first address reference and runtime-base provenance

October 27, 2026. Original wrapper **3327658** and decoder **3326754** now
execute after original HNR publication and metadata forwarding. The source
profiles also execute the original indexed house-number open. All **52 paired
synthetic cases / 56 wrapper calls** and **10 paired source cases / 20 wrapper
calls** pass independent full-state checks. This supplies the encoded vector
reference required by the next address-position consumer. It does not yet
produce an address position or admit address export.

## The runtime base was already established

The earlier [mapped name association study](REA-NAME-MAPPED-TRAILERS.md) proves
the missing input: `XAC-STRUKTUR L1` records have stride 44, beginning at frame
+24. Original stores at 2398404/2398418 copy record +16/+18 count/base to
collection row `376*section + 352/+354`. This study reuses those saved original
store results; it does not rerun or claim full firmware initialization.

Original HNR metadata helper 2134904 calls 2137416 with selector 1 and writes
the second word into **context +28**. It is a runtime vector base, not a Boolean
flag. Earlier numeric profiles explicitly initialized zero; they remain valid
for their declared numeric operations but are not source reference-production
profiles. The real table supplies Vatican section 2904 count 3/base **64725**
and Monaco section 1873 count 3/base **40457**. Independently read vector header
IDs agree with each complete three-vector interval.

The new discovery revisited several literal-reference candidates before finding
this existing source proof. Retained preliminary captures are discovery evidence,
not claims of newly executed initializers. In particular, the file named
`collection-base-writer.rea.json` captures a **range/index reader**, despite its
early filename; the actual pair stores are in the retained collection-level
source and earlier table-origin evidence.

## Verified version-5 reference behavior

The first-reference wrapper resets working chain cursor +76 from +72 and working
block/byte-offset +68/+70 from the previous-group pair +60/+62. It checks the
initialized epoch, invokes the original decoder and checks the epoch again.

The decoder reads absolute references with a short or extended block ID, or
one-/two-byte relative deltas from the working baseline. It stores the decoded
local block and byte offset, adds context +28 to the block modulo 65536, and
checks vector registration through 2128900. The successful result is:

```text
((runtime_base + local_block) mod 65536) << 16
    | (decoded_byte_offset & 0x7FFE)
```

The full working byte offset remains in context even when the output mask clears
its high or low bit. This distinction is exercised by controls, rather than
silently equating the working offset with the packed result.

A missing registered vector is skipped only when the reference's continuation
bit is set. The decoder advances by that reference's actual encoded width and
tries the next reference. A final missing vector returns -1/output zero. A
relative reference with an absent previous baseline also fails. A valid first
reference leaves the working cursor at that reference; repeating the wrapper
resets and returns the same first result.

An epoch mismatch before decoding returns -1/output zero without resetting the
working context. A mismatch after a successful lookup returns -1 **while
retaining the computed output**. Callers must honor status. Conversely, a
registered runtime ID zero at offset zero can succeed with output zero; the
output value alone is not the success indicator.

## Controls, source checks and boundaries

The [control declaration](../../outputs/rea-house-reference-runtime-2026-10-27/controls-declaration.json)
was frozen before execution, together with the independent model and verifier.
It covers absolute and extended blocks, base wrap, positive/negative short and
long deltas, offset wrap/masking, missing baselines, missing vectors, mixed
reference widths, early success, repeat stability and epoch changes. The
independent model imports no firmware engine or producer.

After controls passed, the [source declaration](../../outputs/rea-house-reference-runtime-2026-10-27/source-declaration.json)
selected only exposed Vatican street 18 and Monaco streets 5/6 and 255/256 in
both software images. These are reused corroboration, not held-out validation.
Both aliases preserve their queried identities and return their canonical
group's first reference:

| Source street | Runtime vector | Byte offset | Physical member descriptor |
|---|---:|---:|---:|
| Vatican 18 | 64725 | 1008 | 1388 |
| Monaco 5 / alias 6 | 40457 | 11290 | 12002 |
| Monaco 255 / alias 256 | 40457 | 9662 | 10374 |

Every returned descriptor belongs to the actual queried street according to
the independent name-association reader. Complete 128-byte contexts, collection
state, descriptors, input bytes and output guards are checked, along with every
runtime lookup, diagnostic, lock/unlock and original decoder call. Observed
writes must remain in declared stack/context/result/epoch regions.

Vector registration is an explicit service boundary returning presence for the
declared IDs. The first-reference decoder does not read the returned vector
body. The getter's actual registry implementation, full initialization, cache
replacement and epoch concurrency are not established by this profile.

[Nine focused tests](../../work/test_house_reference_reports.py) include positive
control/source baselines and rehashed corruptions of output, context guards,
lookup key, metadata base, original decoder call, descriptor and hook list.
All pass. The [code audit](../../outputs/rea-house-reference-runtime-2026-10-27/code-audit.json)
independently checks **1,153 executed offsets, 146 direct branches and 72
PC-relative literal reads**, using 205 retained REA captures and both original
image byte streams. No shared instruction-engine change was needed.

## Next implementation dependency

Compose the returned reference through original wrapper **2166072** into the
established vector reader **2165822**, preserving explicit cache/registry and
runtime-root inputs. Verify actual source positions and complete output state,
then trace ownership and result construction in outer caller **3253916**.
Do not infer an interpolated house position merely from a returned road endpoint.

Address count generation, remaining side/locality/postcode semantics, relocation
and export are still open. This does not resolve the rejected 913-versus-940
count hypothesis or the Phase 1/2 generation foundations. The restricted rename
and its viewer acceptance remain complete; POIs stay parked and hardware
acceptance remains deferred.

Implementations: [execution adapter](../../work/rea_house_reference_runtime.py),
[independent reference model](../../work/house_reference_runtime_model.py),
[full-state verifier](../../work/verify_house_reference_runtime.py),
[source/descriptor supplement](../../work/verify_house_reference_strict.py).

```sh
PYTHONPATH=work python3 work/verify_house_reference_strict.py outputs/rea-house-reference-runtime-2026-10-27/controls/report.json
PYTHONPATH=work python3 work/verify_house_reference_strict.py outputs/rea-house-reference-runtime-2026-10-27/source/report.json
PYTHONPATH=work python3 -m unittest work/test_house_reference_reports.py -v
```
