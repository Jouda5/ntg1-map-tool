# MMI auxiliary-index lookup consumer — October 21, 2026

The firmware now supplies a complete **auxiliary-index key lookup and value-range operation**, extending [the header/address checkpoint](REA-NAME-SEARCH.md). It projects an encoded identifier, searches the actual MMI index with the firmware comparator, and derives the selected value bounds. This operation does not traverse the FBB tree or decide street-name class/ancestry eligibility. R4 remains incomplete and export remains refused.

[Implementation](../../work/rea_mmi_lookup_consumer.py), [audit](../../work/rea_mmi_lookup_audit.py), [eight regression tests](../../work/rea_mmi_lookup_tests.py), [declaration](../../outputs/rea-mmi-lookup-2026-10-21/selection.json), [report](../../outputs/rea-mmi-lookup-2026-10-21/audit-final.json).

## Actual operation and source evidence

The operation starts at **2489058**, immediately after the caller has obtained the section index in R0. The incoming stack retains an encoded identifier at **SP+40**. Successful execution stops at **2489150**, after both values-region addresses have been computed, before a separate helper call. This is a complete local lookup operation, not the containing caller's full return contract.

All seven callees execute their real selected software instructions, without helper hooks:

| Entry | Function in this operation | Evidence |
|---|---|---|
| 2135230 | MMI header extraction | Reused October 20 byte-bound capture |
| 2394420 | MMI cached-section getter | Reused October 20 byte-bound capture |
| 2394862 | Bytewise big-endian word reader | Reused October 20 byte-bound capture |
| 2395304 | Encoded-identifier projection | `ev_bbb956f676fc3053b6d72ccdad22a19cb372eaa591c33278f8bc07991cc56080` |
| 2394826 | Big-endian search-key encoding | `ev_f64fdb72910e0dc422686a8443adfa01c84e98329cdc91a3f3aafbce5525f6dd` |
| 646732 | Exact binary search, row stride supplied as eight | `ev_6fbd39b1c49068668b8cc69df96e9c42a83e36081448cc14f770bd9c4ddd4612` |
| 2488620 | Three-byte unsigned key comparator | `ev_1760f0291398ba21f4747c6e9b4dd23ece6c87f8f18ff93cb7884e85a7f6a87e` |

The header extractor's result supplies the index count/pointer and values pointer. Its initialized-runtime and valid-cache assumptions remain explicit. Conditional software image base is `0x0c002000`; no boot mapping or head-unit runtime has been demonstrated.

For an unsigned input `encoded`, projection **2395304** computes:

```text
if encoded >> 30 is 1 or 2, or encoded >> 29 is 6:
    key = encoded & 0xffff
else:
    key = encoded & 0x3ffff
```

These are numeric encoded-identifier tag tests. They do not interpret the logical class codes examined by the [v38 class/depth study](STREET-MMI-CLASS-ELIGIBILITY.md).

The four-byte big-endian key is passed to binary search. Comparator **2488620** compares **bytes +1, +2 and +3**, in order, as unsigned bytes. The first byte of each key word is not read. Thus index ordering/equality in this operation uses the low **24 bits**, rather than the complete u32. Both comparator null-pointer guards return equality; these guards are recorded separately and do not make null search buffers valid inputs to the operation.

The search uses the nonterminal count from framed MMI **+44**, index pointer from **+48**, row stride eight and the fixed comparator above. It requires an **exact match**. It does not use a predecessor row when no exact key exists. The physical terminal row lies beyond the searched count: it supplies the last matching row's successor offset but is not itself searched.

For selected row `P`, the successful result is:

```text
values_base = section + BE32(section + 56)
first = values_base + (BE32(P + 4)  & 0x00ffffff)
next  = values_base + (BE32(P + 12) & 0x00ffffff)
```

The new replay closes the previously hooked/unknown **row-selection boundary**. It independently models unique-key membership by set/list lookup, rather than implementing a second binary search. Wrong full-u32 key comparison, signed-byte comparison, predecessor selection, low30 offset masking, and searching the terminal would produce different results in the retained cases.

No match exits to **2489572**. A failed metadata extraction exits to **2489038**. These are exact local exit boundaries; later diagnostic/cleanup/return behavior of the containing caller is not emulated. Duplicate/unsorted key policy remains outside the model contract. The selected search code can return a middle duplicate; no earliest-duplicate guarantee or canonical generation policy follows.

## Evidence quality and validation

The audit binds both existing decoded software images by SHA-256 and compares all selected instructions/literals between them. It reuses five prior captures with their preserved manifest hashes and retains four new REA captures, totaling **1,229 byte-checked rows**. Every captured instruction byte is checked independently against the source artifact, and direct branch destinations are independently decoded. REA calls explicitly select SH, 32-bit and big endian, with adequate block size.

Rizin 0.9.1 has a relevant presentation defect: bytes **`a0e3`** at **2489114** display as `bra 0x0025fae4`, while the JSON `jump`, ESIL and independent signed-twelve-bit decoding correctly yield **`0x0025fce4` / 2489572**. The audit records this disagreement. Execution and branch checks use the raw instruction semantics and correct JSON target.

The final audit passes **99,300 cases**: all 65,536 combinations of two ignored key-first-byte values; 30,720 lookups across every subset of eight boundary keys, fifteen query values and eight numeric tag classes; 3,000 deterministic random cases; 28 paired-image witnesses; ten metadata-error cases; and six comparator null-guard cases. The eight focused regression tests also pass.

Synthetic section storage is bounded to forty nonterminal rows plus a terminal. Packed-word tests deliberately include arbitrary upper bytes, unaligned bytewise section access, and offsets outside the mapped values storage. This tests the address calculation and its lack of bounds validation; it does not claim that every synthetic section is physically valid MMI. Value bodies are never dereferenced by this operation. A [retained harness correction](../../outputs/rea-mmi-lookup-2026-10-21/harness-correction.json) fixes u32 wrap in a witness fixture; no source-format hypothesis changed.

Reproduce from the repository root, using a new report filename:

```sh
PYTHONPATH=work python3 -m unittest work/rea_mmi_lookup_tests.py -v
PYTHONPATH=work python3 work/rea_mmi_lookup_audit.py outputs/rea-mmi-lookup-replay.json
```

## Exact remaining R4 boundary

Recorded runtime section reads are limited to version bytes **+20/+21**, auxiliary header bytes **+44..+59** and the auxiliary index rows. There are no reads of parent/FBB header **+24..+43**, parent rows, FBB bodies, street text/classes or value bodies. Numeric witnesses 419 and 420 are synthetic direct-identifier queries; they do not choose between the v38 class-0/class-2 interpretations.

Consequently, the demonstrated auxiliary-index operation is not the missing FBB text/class lookup path. The separate context-builder slice **2131724–2131760** already supplies the FBB pointer/extent in an incoming object's **+72/+76**; its downstream consumer remains the exact unresolved boundary. No unique root/prefix generator, class filter, ancestry depth, upper-byte meaning, value generation rule, dictionary independence or export permission follows from this checkpoint.

Only previously exposed software and synthetic buffers were used. No source ISO, map body, POI body or protected reserve was opened; no source-body scoring or new untouched-source claim occurred. No shared engine, production reader/writer, top-level plan, source image or earlier frozen artifact was changed. Hardware testing remains deferred.
