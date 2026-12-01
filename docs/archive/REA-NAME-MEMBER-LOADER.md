# Actual selected name-section loading and dispatch-mask correction

October 23, 2026 validation of the October22 frozen trial. The original section-loading API now publishes the saved Vatican street/MMI frames into the runtime collection, and the original getters and consumers use those published pointers. All three saved layouts pass in both software images: six publication calls, twelve getter calls, six MMI metadata calls, six ZE header slices and288 public name reads. Independent verification checks complete descriptor/link states, the whole declared collection and every returned name.

This closes the selected-region pointer-publication boundary left by the [generic finder experiment](REA-MEMBER-RELOCATION.md). It also corrects an inverted dispatch-mask interpretation in the older v135 study. It does not execute whole-file acquisition, parent-buffer release, warm replacement or integrity validation, and it does not admit a changed image. The [implementation plan](IMPLEMENTATION-PLAN.md) retains those gates and the main new-road requirements.

## Original executed path

| Decoded-file entry | Executed role |
|---:|---|
| 2155272 | Actual API wrapper calls2434016 with its original R6=1 delay slot |
| 2434016 | Walks the supplied region using framed lengths and the actual registry |
| 2430620 /2430704 | ZE /MMI callbacks select collection element+184 /+216 |
| 2429240 →2429200 →2386970 | Admission, source-region transfer and cache-descriptor publication |
| 2385726, 2384882, 2385008 | Original cursor/state updates |
| 2394368 /2394420 | Actual getters return the published ZE /MMI frame pointers |
| 2135230 | Original MMI metadata API uses that live getter |
| 2131410…2131598 →2481720 | Original ZE header and public text production use the published frame |

The [implementation](../../work/rea_name_member_loader.py) executes those original instructions in the unchanged bounded integer engine. Only two declared runtime-service leaves1981262/1981568 and diagnostics are modeled during publication. No source pointer, callback status, alignment result, descriptor update or getter result is returned by a hook. Original wrapper/callee stack and preserved-register checks pass.

The caller still supplies a live region descriptor and initialized request: physical namespace2904, second request halfword1, nonzero opaque request+16 and request mask0x80. Source-root count2905 comes from the previously [original-store-produced selected root fields](../../outputs/rea-trailer-table-origin-2026-10-22/source-store-execution.json). Cache objects start empty. Other collection bytes in the main trial are declared zero fixture state, not recovered complete initialization. A separate nonzero-metadata control confirms that publication preserves all bytes outside the selected two objects.

Only the actual contiguous ZE/MMI region is processed; other member callbacks and POI semantics are not executed. The whole retained member remains mapped and unchanged. Buffer/window creation, request-field provenance beyond these preconditions and later retention/release remain explicit inputs to this study.

## Corrected dispatch rule

The [older v135 model/report](../../outputs/software-dispatch-lookup-v135/report.json) says the callback runs when `(auxiliary & request_mask) == 0`. That is wrong for nonzero auxiliary words. Original execution and the delayed branch instructions at2434330–2434338 establish:

```text
callback: auxiliary == 0 OR (auxiliary & request_mask) != 0
fallback: auxiliary != 0 AND (auxiliary & request_mask) == 0
```

| Registry auxiliary | Request mask | Actual behavior |
|---:|---:|---|
| 0 | Any | Callback |
| 0x80 | 0 | Fallback; consume without publishing |
| 0x80 | 0x80 | Callback; publish admitted ZE/MMI frames |
| 0x80 | 0x40 | Fallback |

The first `BT/S` uses the preceding auxiliary-zero test before its delay-slot `TST`; the following `BF/S` takes the callback on a nonzero overlap. The old raw checker incorrectly used the positive post-slot condition for that `BF/S`. The zero-auxiliary case was already enabled by the old model and must stay unconditional; simply complementing the old predicate is also incorrect. [The precise erratum](../../outputs/rea-member-loader-2026-10-22/dispatch-mask-correction.json) clarifies the frozen declaration's shorthand about that exception.

The initial [mask0 observation](../../outputs/rea-member-loader-2026-10-22/initial-mask-observation.json) returned outer status0 and consumed both frames, while leaving both cache pointers zero. Mask0x80 publishes both. Original controls distinguish every mask bit, disjoint masks and zero auxiliary under both images. Registry overrides are explicitly synthetic runtime overlays; source execution uses unchanged registry bytes. Earlier files remain frozen. Instruction/stride/callback-address evidence remains useful; the old inverse-mask semantic conclusion is superseded. This is a loading-selection mask, without a routing-permission or summary-bit meaning.

## Borrowed frames and complete source result

The [frozen source declaration](../../outputs/rea-member-loader-2026-10-22/declaration.json) reuses the exact original, baseline and edited member bytes established by v41. All inputs are exposed discovery. The [source result](../../outputs/rea-member-loader-2026-10-22/source-trial/report.json) contains the original call arguments, published objects, descriptor state, getters, metadata and every name output.

| Layout | Selected region start | Region bytes | Published MMI offset |
|---|---:|---:|---:|
| Original | 3,484 | 3,824 | 6,848 |
| Baseline | 3,484 | 4,408 | 7,432 |
| Edited | 3,484 | 4,420 | 7,444 |

The pointers refer directly into the supplied member. Cold transfer publishes each frame address and full framed length, advances the source descriptor to the region end with zero remaining bytes, and links the two cache descriptors into its list. The cache cursor is then reset to the published address. MMI becomes the list head with ZE next; the backward links agree with that insertion order. These observed links do not prove who owns or later frees the underlying allocation.

The [independent verifier](../../work/verify_name_member_loader_source.py) imports neither the producer nor its instruction engine or callback models. It reconstructs the source variants, computes the complete cold descriptor/list states and SHA256 of all1,092,280 collection bytes, and independently checks exact header-only publication reads. It validates actual transfer-call arguments, both getter pointers, MMI fields, ZE context origins and all288 complete224-byte name outputs against raw text and the previous physical-ID report. The [verification](../../outputs/rea-member-loader-2026-10-22/independent-verification.json) has zero errors.

All493 source-executed loader/getter/metadata offsets have retained evidence:1,607 checked instruction/data rows,111 raw/structured branches and37 paired literal reads. All902 header/reader offsets reuse their earlier complete captures. The first operation audit passed its15 tests but omitted an already retained BE32 capture from its coverage list; its [failure](../../outputs/rea-member-loader-2026-10-22/operation-audit.log), original audit and [correction](../../outputs/rea-member-loader-2026-10-22/operation-evidence-correction.json) remain preserved. The complete v2 operation audit adds that cached capture and explicit getter pools; source scoring follows its success and the frozen declaration.

Two isolation controls strengthen the dataflow check. Poisoning the fixture's duplicate word/anchor/dictionary/stream/catalog buffers leaves original text production correct from the published member. Prefilling unrelated collection metadata with nonzero bytes confirms that only the selected cache objects change.

## Remaining gate

Outer status0 alone is insufficient. Disabled masks or rejected request conditions can consume data without publication; corrupted section bodies can also publish because these callbacks are not semantic/integrity validators. Incomplete input returns1 through the actual wrapper. An unaligned transfer produces no progress and refuses. Warm duplicate replacement deliberately stops at an undeclared callee; that is a fixture boundary, not a firmware rejection.

Next trace the request/region producer and the caller after dispatch, including descriptor retention/release. Keep the selected parent buffer live until its consumers finish; this study has not established the production lifetime policy. Required FLDB allocation, source-copy836 extent/lifetime, later word32 use, length/integrity updates and a separate derived-image/viewer gate remain open. Main relationship/path/policy and stored quantity/exponent generation remain incomplete. Hardware acceptance stays deferred; source images and the production mutation guard are unchanged.

There are **15 operation tests plus two isolation tests**, and **eight complete-report tests with25 corrupted-claim refusals**. The operation audit records160 completed tracked entries and two expected warm-fixture stops. The [study manifest](../../outputs/rea-member-loader-2026-10-22/manifest.json) binds code, corrections, source identities, complete results and checks. No changed member/image is written.

```sh
PYTHONPATH=work python3 -m unittest work/test_rea_name_member_loader.py work/test_name_loader_published_buffer.py work/test_name_member_loader_report.py -v
PYTHONPATH=work python3 work/verify_name_member_loader_source.py outputs/rea-member-loader-2026-10-22/declaration.json outputs/rea-member-loader-2026-10-22/source-trial /tmp/name-loader-verification-new.json
```

Choose an unused verification output. Reading this source checkpoint does not require rerunning completed search or mapped-association matrices.
