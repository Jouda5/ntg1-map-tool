# Global group physical storage — v63–v67, October 5, 2026

## Result

**Subsequent v68–v70 result:** [Global group/entity associations](GLOBAL-GROUP-ENTITIES.md) identifies tile words and member tag fields, completes LD storage, and generates membership lists from those tags. It also records the failed local FE tile/group screen. The text below retains the v67 checkpoint.

The complete first `FE GRUPPEN` region equals the `L3 GRUPPEN` body: **5,940 bytes**. The remaining FE region is **6,344 bytes**. Independently checked physical storage now reconstructs **all 18,288 framed bytes**, including section locators/counts, record extents and word counts. This is research storage generation, with explicit supplied values; it is not an integrated writer or a decoded FE reference.

There are **16 GR records** in the common region and **38 LD records** in the remaining FE region. The duplicate L3 region contains the same sixteen GR records. GR records contain **2,905 u16 words** in total. Their header words are observed as `0..15` and remain supplied; the words' entity meanings are unassigned. LD payloads remain opaque. Phase 2's applicability, controls, ordering, FE/incidence interpretation and travel semantics are incomplete.

**795 Python tests pass.** Independent Swift, producer Python and raw Python agree on every record, word, padding byte and fixed control. Fresh Python source admission verifies nine expected vendor MD5 payloads, the complete global SHA and every group byte; Swift audits the frozen native source capture, not a new native ISO read. No app/production changes, class-reserve access, POI interpretation or changed member/image export follows.

## Physical layout established in this source

Offsets below are relative to framed sections or individual records.

| Structure | Field | Storage |
|---|---|---|
| FE section | +24 / +26 | BE u16 first-region locator 36 / first-region record count 16 |
| FE section | +28 / +32 / +34 | BE u32 second-region locator 5,976 / BE u16 record count 38 / supplied reserved word |
| L3 section | +24 / +26 | BE u16 body locator 28 / record count 16 |
| GR record | +0 / +2 | Literal `GR` / BE u16 total record byte extent |
| GR record | +4 / +6 | Supplied BE u16 header word / BE u16 following word count |
| GR record | +8 onward | Supplied u16 words; extent equals `8 + 2 × word_count` |
| LD record | +0 / +2 | Literal `LD` / BE u16 total record byte extent |
| LD record | +4 onward | Supplied opaque payload |

The GR extents consume **5,938 bytes**, then `00 00`; LD extents consume **6,342 bytes**, then `00 00`. Both **padding to four-byte alignment** and **always two terminal zero bytes** fit all current source regions. The serializer chooses aligned storage; the uniquely correct vendor rule is unproven. Empty streams, changed word counts and other padding lengths are synthetic storage cases, not untouched source validation or edit admission.

The complete section inverse derives frame sizes, locators and section record counts from encoded records. It supplies reserved words, GR header/word values and LD payloads explicitly. Exact equality of reconstructed source bytes does not establish new group membership, new LD values or routing behavior.

## Trials retained separately

| Trial | Outcome |
|---|---|
| [v63 declaration](../../work/group-regions-selection-v63.json), [evidence](../../work/group-regions-v63-evidence.json) | Complete shared-region identity and mixed-width header inverse pass; 783 tests. A synchronized start shift preserves equality but loses the observed `GR` prefix. Equality alone cannot select boundaries. |
| [v64 declaration](../../work/group-records-selection-v64.json), [evidence](../../work/group-records-v64-evidence.json) | All five models treating record +4 as a u32 extent fail. Second region starts with a different tag. Zero admitted record-inverse bytes; 787 tests. |
| [v65 declaration](../../work/group-context-selection-v65.json), [evidence](../../work/group-context-v65-evidence.json) | Fixed literal word/tag context identifies a separate u16 extent lead; no grammar scored. Earlier 787-test result retained. |
| [v66 declaration](../../work/group-frames-selection-v66.json), [evidence](../../work/group-frames-v66-evidence.json) | Inclusive u16 extents reach sixteen/thirty-eight records but fail complete consumption at terminal zeros. Treating GR +4 as a u32 word count fails fifteen of sixteen records. Zero admitted inverse bytes; 791 tests. |
| [v67 declaration](../../work/group-storage-selection-v67.json), [evidence](../../work/group-storage-v67-evidence.json) | Split GR fields and explicit padding controls pass complete storage/readback; 795 tests. Fixed-two and align-four remain source-equivalent. |

V64 and v66 code, declarations, scores and failures are preserved unchanged. Each follow-up was separately frozen before scoring reused source. This sequence uses exposed discovery bytes, not untouched semantic validation. The old [v42 address failures](NODE-INCIDENCE-ESCAPES.md) remain intact.

## Reproduction

Use fresh output paths; reports refuse overwriting. The frozen selections bind original code/binaries and inherited evidence. Replay binaries must use new paths.

```sh
swiftc -parse-as-library -swift-version 5 -O -module-cache-path work/swift-cache-parity work/GroupStorageAuditV67.swift -o work/ntg-group-storage-v67-replay
work/ntg-group-storage-v67-replay work/group-storage-selection-v67.json outputs/group-regions-v63/verification.json outputs/group-storage-v67-replay-native.json
PYTHONPATH=work:webapp python3 work/verify_group_storage_v67.py mbndvdca-entg1v19_valid.iso work/group-storage-selection-v67.json outputs/group-storage-v67-replay-native.json outputs/group-storage-v67-replay-verification.json
PYTHONPATH=work:webapp python3 -m unittest test_group_regions_v63 test_group_records_v64 test_group_frames_v66 test_group_storage_v67
```

- [V67 serializer](../../work/group_storage_v67.py), [native audit](../../work/GroupStorageAuditV67.swift), [independent raw verifier](../../work/verify_group_storage_v67.py), [focused tests](../../work/test_group_storage_v67.py).
- [Full native fields/controls](../../outputs/group-storage-v67/native.json), [current-source verification](../../outputs/group-storage-v67/verification.json), [full test log](../../outputs/group-storage-v67/python-tests.log).
- [V63 fields and boundary controls](../../outputs/group-regions-v63/verification.json), [v64 failed models](../../outputs/group-records-v64/verification.json), [v65 literal context](../../outputs/group-context-v65/context.json), [v66 failed models](../../outputs/group-frames-v66/verification.json).

## Next source association

Separately declare a complete GR-word/entity identity audit against the established `NACHBARN` tile directory and member header tile IDs. Establish LD payload structure or explicitly retain unknown prefixes before interpreting its contents as entities. Numeric ranges, matching tags and group header ordinals alone do not prove references.

Only an independently supported entity association can justify testing the candidate FE operands 989/566. Keep class/text identity stopped, CZ00/PO00 class reserves unopened, POIs parked and all export refusals intact. No Phase 1 or Phase 2 exit is completed here.
