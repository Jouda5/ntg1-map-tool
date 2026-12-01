# REA name/search consumer checkpoint — October 20, 2026

R4 now has an actual firmware consumer for the non-POI MMI header and a narrower **24-bit offset contract** for its auxiliary index. The FBB class/depth ambiguity remains open. Restricted rename export remains refused.

The [replay](../../work/rea_name_search.py) checks actual big-endian SH instruction bytes against an independent integer model, using the shared bounded instruction engine. The [final report](../../outputs/rea-name-search-2026-10-20/audit-final.json) retains REA evidence IDs, exact source identities, complete getter references, code/literal identity between both larger decoded software variants, and executed addresses. The conditional image base remains `0x0c002000`; this is synthetic replay, without a head-unit runtime or boot-mapping proof.

## Named section association

Exact, space-padded registry records previously exposed by [v131](SOFTWARE-SECTION-CALLBACKS.md) bind `ZE-NAMEN` to callback **2430620**, and `ZE-NAMEN-MMI` to **2430704**. Both use the collection pointer stored at `0x0c4596cc`, stride **376**, and pass the resulting cache address to helper **2429240** with stack argument **3**:

| Section | Cache slot within collection record | Getter |
|---|---:|---:|
| ZE-NAMEN | 184 | 2394368 |
| ZE-NAMEN-MMI | 216 | 2394420 |

The callbacks' helper is an explicit hook in replay; this checkpoint proves the callback arguments, not that helper's complete loading behavior. The getters sign-extend the incoming low sixteen bits and accept `0 <= index <= signed_count`, where the count is the halfword at `*0x0c4596c4 + 56`. The metadata consumer below independently uses the stricter `index < signed_count`; the inclusive getter boundary is retained rather than normalized away.

A separate source association requested by R1 identifies **ZF-NAMEN** with slot **120**: its named callback **2430234** loads stride 376 from literal **2430560**, collection global `0x0c4596cc` from **2430588**, and reads the cached pointer after adding `0x78` at **2430392–2430394**. This supports the slot-120 getter **2394196** as ZF-NAMEN. The complete ZF callback was captured and byte-checked but was not added to the R4 behavioral replay; R1 owns its further consumer tracing.

## Actual MMI header readers

Function **2135230** calls MMI getter **2394420**, rejects a missing cached section or unsigned header version at framed **+20** of at most one, and reads the auxiliary index/value fields with the bytewise BE32 helper **2394862**. With initialized runtime, valid section index, non-null output and section pointer `S`, it returns zero and writes:

```text
output[0] = BE32(S + 44)
output[1] = S + BE32(S + 48)       // arithmetic wraps at 32 bits
output[2] = BE32(S + 52)
output[3] = S + BE32(S + 56)
```

Invalid index, missing section, version zero/one or null output returns `-1`. A null output invokes a diagnostic helper, explicitly hooked in the test. The runtime initialization path is outside the contract. The firmware extractor does not itself turn absent zero-count/zero-pointer tables into null pointers: all-zero fields produce `[0, S, 0, S]`. Consumers must use the counts as well as the pointers. Its reads work with an unaligned `S`, because version and BE32 values are assembled from bytes.

Two short branches in a separate section-context builder call the same proven MMI getter and BE32 reader:

| Entry slice | Header fields consumed | Destination within incoming R11 object |
|---|---|---|
| 2131684–2131714 | count +24; section-relative parent pointer +28 | count +56; absolute pointer +52 |
| 2131724–2131760 | section-relative FBB pointer +36; extent +40 | absolute pointer +72; extent +76 |

These slices are replayed with a present cached MMI section and stop before the next unrelated branch. They establish header addressing, not parent-row interpretation or FBB traversal. The offsets correspond to the already established [physical MMI inventory](STREET-MMI-INVENTORY.md).

## Auxiliary-index address formation

Actual calls to header extractor **2135230** occur at **2489062** and **2489888**. The first caller then passes the returned index pointer/count to an eight-byte-row search helper. This checkpoint does **not** emulate that helper or establish which row/key it chooses.

Once that helper has returned a selected row `P`, the closed slice **2489118–2489148** reads packed words at `P+4` and `P+12`, masks each with **`0x00ffffff`**, and adds the values-region pointer returned by the header extractor. Thus the selected row and its successor delimit values by:

```text
first_address = values_base + (BE32(P + 4)  & 0x00ffffff)
next_address  = values_base + (BE32(P + 12) & 0x00ffffff)
```

The high **byte** does not participate in these two address calculations; bit 23 does. This narrows the earlier physical inventory's low-thirty-bit offset candidate for this firmware consumer. It does not assign meanings to the upper byte, establish that every bit in that byte is a flag, or recover how index/value entries are generated. The slice does not validate the selected offsets against region bounds. Its caller subsequently computes an item count from the address difference divided by four; full value interpretation remains unproved.

This is a concrete R4 dependency improvement: an integrated rename audit can check the actual consumer's 24-bit address projection while preserving the unassigned upper byte. It does not establish that a rename may preserve auxiliary metadata or search bodies unchanged.

## Validation and boundary

The full replay passes **198,694 cases**: 16 callback argument cases, 131,072 signed-sixteen-bit getter cases, 66 initialized metadata/error/version cases, all 65,536 combinations of the two upper packed bytes, 2,000 deterministic full-width offset pairs and four parent/FBB header slices. Both decoded variants have identical selected code and literals; behavioral witnesses run on both. All returned REA rows are checked against their artifact bytes; selected direct branch destinations are independently reconstructed. REA calls use explicit `asm.arch=sh`, `asm.bits=32`, big endian and a block large enough for the requested rows.

[Eight focused regression tests](../../work/rea_name_search_tests.py) pass, including the stricter caller boundary, unaligned header reads, absent fields, unknown-instruction refusal and a discriminating counterexample to low-thirty-bit addressing. [Harness corrections](../../outputs/rea-name-search-2026-10-20/harness-corrections.json) retain fixture/stopping-boundary mistakes; they are not source-format findings. Initial successful output is preserved separately from the final capture-complete report.

Reproduce from the repository root with a new output filename:

```sh
PYTHONPATH=work python3 -m unittest work/rea_name_search_tests.py -v
PYTHONPATH=work python3 work/rea_name_search.py outputs/rea-name-search-replay.json
```

No source ISO or map/POI/reserve body was opened. No production reader/writer, source ISO or existing frozen artifact was changed. No UI or hardware test occurred. Required next boundaries are the actual auxiliary search helper/key comparison and the consumer of the FBB pointer returned by the context builder. The four class/depth models in [v38](STREET-MMI-CLASS-ELIGIBILITY.md), root/prefix generation, parent upper bits, index upper-byte/value generation, dictionary independence and container update rules still block a complete restricted-rename contract.
