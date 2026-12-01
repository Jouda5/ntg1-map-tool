# Exact text and class-code association — v60, October 5, 2026

## Result

**Identical text does not establish identical full class codes across ZE-NAMEN and ZF-NAMEN.** The complete reused cohort contains 1,885 ZF records whose exact bytes also occur in ZE-NAMEN. None has a matching full code under either inherited index interpretation. This closes the declared full-code identity trial; it does not disprove every possible map/component association.

Fresh native/Python source admission, all complete current hashes, every decoded text/class record, every comparison and ambiguity agree with the independent raw check. **774 Python tests pass in 8.139 seconds**, including four new exact-match/context tests; the native source audit compiles and passes. No production reader/writer change, semantic label or changed-member export follows. Phase 2 remains incomplete.

## Frozen scope and controls

The [declaration](../../work/class-text-selection-v60.json) binds 3,825 inputs before scoring. It uses all fifteen v59 members, all 93,010 ZE records and 21,450 ZF records, complete street catalogs and the complete 248-word global map. All 315 selected links and 1,091 original shared-list occurrences remain in the own-link comparison.

For each ZF record, retain all ZE record IDs with identical raw text bytes and their original ordered class codes. Compare the mapped ZF code against this complete multiset. The two index interpretations remain **direct class byte** and **class byte minus six**. No case/space normalization, class subset, semantic category or fitted offset is introduced. Repeated text with competing codes stays ambiguous; an existential code match would not resolve that ambiguity.

Own-link context is separate from whole-tile text matching: compare each original shared-list record with the actual ZE names attached to that link. Retain empty own-name sets and every repeated reference. There is no bit-8 prediction in this trial.

## Complete scores

| Model | ZF records | No matching text | Code present | Code absent | Unresolved index with matching text |
|---|---:|---:|---:|---:|---:|
| Direct map index | 21,450 | 19,565 | 0 | 1,885 | 0 |
| Class minus six | 21,450 | 19,565 | 0 | 1,884 | 1 |

Of the 1,885 shared-text records, **1,675 have multiple different ZE codes**. All originals and ordered code lists are retained in the native report. Both complete hypotheses fail; no reserved validation was opened to rescue them.

All 315 selected own-link contexts agree. **89 links have own ZE names**, but none of the 1,091 list occurrences has exact text or text-plus-code equality with an own name under either interpretation. The other 226 links have no own ZE name. This corroborates a distinction between source annotations and own-name records; it does not assign execution/access semantics or prove all possible namespace relationships false.

## Retained source examples

- BE00 `AFFLIGEM`: ZF class 52 maps to `0x0605`; equal-text ZE records use `0x060B`.
- CH0H `AADORF`: ZF class 22 maps to `0x0105`; equal-text ZE records use `0x010A` and `0x0108`.
- FR01 `ANZIN`: ZF class 34 maps to `0x0305`; equal-text ZE records use `0x030A` and `0x0308`.
- IT00 `ARRIVI`: ZF class 40 maps to `0x0405`; equal-text ZE records use `0x040B`.
- SW00 `ÄNGAVALLEN`: ZF class 64 maps to `0x0805`; equal-text ZE records use `0x080B`.

These examples exhibit different lower bytes; the upper-byte relationship is not scored or promoted here. The whole-code failure does not justify inventing another offset.

An inspected own-link example, IT2I offset 18074, carries ZE name ID 51 `ADRIATICA, AUTOSTRADA` / code `0x040B`, alongside literal list texts `-501P01656`, `A14`, `E55`, `PESCARA`, whose direct map codes are `0x0004`, `0x0400`, `0x0400`, `0x0405`. These are actual stored names/annotations, not evidence that their codes mean the same entity category. No whitespace or alias normalization was scored after inspection.

## Independent checks and limits

Native capture uses the existing Swift street decoder and the unchanged v54 locality grammar, retaining raw bytes through Latin-1 display round trips. Python independently consumes complete word/dictionary/stream regions with the source-preserving parser. The raw street verifier separately decodes every text, optional metadata, catalog and association; the raw locality verifier checks every record and anchor. All text/class fields and every native/producer/raw score agree.

Both fresh Disc readers verify all nine expected vendor MD5 payloads. Complete global and fifteen member SHA checks agree with the preceding native capture. Graph/list context is explicitly reused from v43/v53 with current whole-member hashes; own street references are independently reread and checked against exact cached forward descriptors. This is reused discovery, not untouched semantic validation.

The synthetic tests exercise byte/case distinction, duplicate text with competing codes, a same-text wrong-code counterexample, unresolved indices, empty own-name sets and repeated list occurrences. Test success confirms these comparison contracts; it adds no routing meaning.

- [Final evidence](../../work/class-text-v60-evidence.json): 3,831 verified final bindings.
- [Candidate comparisons](../../work/class_text_v60.py), [native capture/scoring](../../work/ClassTextSourceV60.swift), [independent verifier](../../work/verify_class_text_v60.py), [four tests](../../work/test_class_text_v60.py).
- [Complete native records/comparisons](../../outputs/class-text-v60/native.json), [raw verification and own-link contexts](../../outputs/class-text-v60/verification.json), [test log](../../outputs/class-text-v60/python-tests.log).

## Reproduction

Use fresh output paths; reports refuse overwriting.

```sh
swiftc -parse-as-library -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Names.swift work/ClassTextSourceV60.swift -o work/ntg-class-text-v60-source-replay
work/ntg-class-text-v60-source-replay mbndvdca-entg1v19_valid.iso work/class-text-selection-v60.json outputs/class-text-v60-replay-native.json
python3 work/verify_class_text_v60.py mbndvdca-entg1v19_valid.iso work/class-text-selection-v60.json outputs/class-text-v60-replay-native.json outputs/class-text-v60-replay-verification.json
python3 -m unittest discover -s work -p 'test_*.py'
```

## Follow-up and current source direction

The separately frozen [v61 component trial](CLASS-COMPONENT-ASSOCIATION.md) now rejects all six complete/family/control models, with 778 tests passing and both reserves unopened. Stop cross-ZE/ZF text/component identity; no new mask, normalization or geographic fit is queued.

The subsequent [v62 global group capture](GLOBAL-GROUP-CONTEXT.md) supplies a separate structural source question for retained incidence FE escapes. Group names and numeric bounds do not prove an operand relationship. Establish region/entity structure independently before meanings or lookup.

Full Phase 2 applicability, widths, order/multiplicity, remaining controls, supported legal travel and controlled graph generation remain open. See the [phase review](PHASE-DEPENDENCY-REVIEW.md) and [implementation plan](IMPLEMENTATION-PLAN.md).
