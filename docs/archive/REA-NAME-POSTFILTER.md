# Actual ZE next-character post-filter

October 21, 2026. The selected-name search's post-filter at **3,331,392** now executes its real iterator, record producer/decoder, default comparator and class/ancestry predicate. It produces a next-character bitset and distinguishes one matching physical name from multiple matches. Source/renamed-candidate scoring of this post-filter is still pending; the [scanner source replay](REA-NAME-SCANNER.md) is a separate completed operation.

The [implementation](../../work/rea_name_postfilter.py), [eleven tests](../../work/rea_name_postfilter_tests.py), [declaration](../../outputs/rea-name-postfilter-2026-10-21/declaration.json) and [audit](../../outputs/rea-name-postfilter-2026-10-21/operation-report.json) preserve that boundary. Fifty-two original entry runs agree with an independent ordered-name/bitset model across both images, with all successful execution offsets covered by retained byte-checked REA rows.

The actual call at **3,333,078** supplies query, candidate encoded ID, group and root in registers, followed by a bitset pointer, byte extent and a flag derived from FBB return type2. Within the admitted extent domain 0…128, the source requires at least 32 bytes; the upper bound belongs to the harness. It clears the admitted bitset, scans from the supplied ID, applies the real predicate and default raw-prefix comparison, and sets the bit for each matching name's raw byte immediately after the query. Byte 0 marks a complete name.

| Result | Observed contract |
|---:|---|
| −2 | Invalid extent/range or admitted error exit |
| −1 | No matching physical name |
| 0 | Multiple matches, or a successful call with the first-only flag |
| 2 | Exactly one physical match with full scanning |

Duplicate records count separately even when their text/next byte is identical. For names `AB`, `AC`, `ACD`, query `A` sets next-byte bits `B` and `C`; query `AC` sets both terminal byte 0 and `D`. Query `AB` has a single match, terminal bit 0 and result 2. With the type2-derived argument nonzero, the routine stops after the first match and returns 0; this establishes a flag effect, not a general tree-generation meaning for FBB type2.

Tests cover empty queries, complete names, duplicate text, classes/groups, full ancestry and one-hop flags, case ties/expansions, missing results, minimum extent, empty ranges, periodic checks and an unsorted-input stop. The source roots/groups/default engine and runtime boundaries match the scanner. Real root classifier **2,195,538** executes; runtime option **2,149,112** remains fixed to zero. POI dispatch is excluded and no POI data is read. No returned text, comparator, predicate or bitset is hooked.

The [enclosing lookup at3,332,266](REA-NAME-LOOKUP.md) now has a twelve-test synthetic audit and separately frozen whole-source/fixed-rename trials. Complete those reports before claiming combined search acceptance. Its runtime study identifies the option's serialized initial value1; the earlier zero hook and new original-accessor zero configuration are explicit conditional profiles, not universal runtime behavior. Both source tree/prefix and generated-text readback alone leave the combined edit gate open. Profile1, locale switching, query preparation outside that API, general FBB construction and R6 container/writer acceptance remain separate.

```sh
PYTHONPATH=work python3 -m unittest work/rea_name_postfilter_tests.py -v
PYTHONPATH=work python3 work/rea_name_postfilter_audit.py /tmp/rea-ze-postfilter.json
```

Use an unused audit destination. Existing results are preserved.
