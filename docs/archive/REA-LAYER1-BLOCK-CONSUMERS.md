# Original hierarchy corridor block collection

November 7, 2026. Original `collect_corridor_blocks` at 2464136 now runs
through its return in both firmware builds. It consumes queued coarse-road
rows through original 3232122, iterates their hierarchy command streams and
writes packed per-block corridor information through original 3234000.
The corresponding getter is 3233788.
[Independent execution verification](../../outputs/rea-layer1-block-consumers-2026-11-07/priority-verification-v3.json)

The associated diagnostic strings name `collect_corridor_blocks`,
`lt_get_korridor_block_info`, `lt_set_korridor_block_info` and `lt_get_vector`.
Their exact PC-relative operands, pointer words and bounded strings agree in
both original binaries. This is static naming evidence; the null-pointer
error branches containing those names were not exercised.
[Paired name association](../../outputs/rea-layer1-block-consumers-2026-11-07/names-verification-v1.json)

## Actual use of the command classes

The collector first initializes every declared global block to value 7.
For each queued road it calls original 3235256 three times, with maximum
command classes 1, 2 and 3. Each pass calls original 3235674 until refusal.
The returned detailed runtime ID is read from the original output word.
The collector lowers its current corridor value only when that value
exceeds the pass number.

| Referenced block | Resulting corridor value |
| --- | ---: |
| Absolute command or compact class 01 | 1 |
| Compact class 10, absent from an earlier accepted class/path | 2 |
| Controlled class 11, absent from an earlier accepted class/path | 3 |
| Unreferenced declared block | 7 |
| Detailed band cleared by an area-only row or ready loaded-area record | 0 |

The same physical ordinal changes between values 1 and 2 when only its
compact class bits change. Overlapping references across queued roads keep
the minimum, and reversing those rows preserves the final table while
changing its write history. Absolute commands and class 01 share the first
pass; they do not receive separate corridor values. Class 11 is a declared
runtime control. Historical map scans found no class 11 source commands.

An area-only row uses original 3232578 and 2137416 to obtain its declared
detailed band. When the band's first corridor value is nonzero, the
collector writes zero to every block in that band. Repeating the row skips
the second clearing. At the terminating row, original 2464900 separately
walks the supplied loaded-area list. Original 2394104 checks the collection
marker/tag/pointer. A ready band clears each nonzero value. An unready
marker takes the original quiet diagnostic and preserves the values.

The table packs two four-bit values per byte: even runtime IDs use the low
nibble, odd IDs use the high nibble. Original setters preserve the other
nibble, including the final unused nibble after the odd global count.
The supplied owner state 0 changes to 1 on entry and 2 on release; state 3
is preserved. The original row getter repairs a supplied invalid context
lifecycle value from 0 to 3 and emits its own quiet diagnostic.

## Correct compact serialization

The [new compact serializer](../../webapp/ntg/compact_reference_blocks.py) emits
declared increasing u16 block ordinals. Gaps 0–62 use one byte. A gap of 63
or more uses low-six-bit value 63 followed by an absolute big-endian u16.
Each separate class starts from zero. The generated streams include first
ordinal zero, gap 62, gap 63 and independent class resets; original firmware
returns their exact rebased block IDs.

Four regression tests also cover large first/later absolute values,
empty lists and malformed classes/order/ranges. The frozen older Swift
serializer remains intact. This new component serializes supplied lists;
it does not choose their members or extend the existing absolute-only
indexed-section writer to compact paths.

## Verification and retained boundaries

Thirteen paired controls return normally and agree exactly. The verifier
predicts all eight relevant context/owner/backing/command/loaded/root/
collection regions, every ordered write, all original setter/getter
arguments, diagnostics and complete iterator states. Per firmware build it
checks 223 iterator returns and 10,347 writes: 10,023 initial reset writes,
287 later corridor-value writes and 37 owner/context writes. Every one of
675 recorded command reads matches its source byte, and every required
opcode/ordinal byte is covered. Low synchronization sites and balance,
the original return and saved ABI are checked. Twelve deliberate report
corruptions are rejected.

The first behavior verification passed and stopped at incomplete code
evidence. REA capture
`ev_fa433c90a38513ade3b49f84e1cb314c9ee1f5516384d36c23930eaad4a8cb48`
adds 42 executed locations and 32 literal bytes. The next source-read check
incorrectly expected the absolute road descriptor/orientation bytes to be
read. Original block iteration skips those final two bytes and reads the
opcode and block ordinal. The corrected checker requires exactly that
independent field domain. All original reports and both verifier stops are
retained. No firmware replay was repeated for these verifier corrections.
The final code audit covers 1,146 paired original locations.

The harness supplies queued coarse rows, command storage and owners,
the global block count, warm area metadata/runtime bases, generation,
loaded-area list and a quiet diagnostic profile. Only the two established
lowest synchronization services are modeled. No row result, iterator,
corridor value, owner transition or diagnostic is hooked. The values'
minimum behavior supports a priority interpretation; subsequent scheduling
and physical vector IO have not been executed by this checkpoint.

## Remaining hierarchy work

This establishes how the original client uses the class distinction.
It supplies no independent compiler rule selecting class 01 or class 10
members. Retain the 35 selected-end class-01 overinclusions and the eight
older neighborhood misses. The resolved continuation rule and authored
absolute-path writer do not remove these membership failures.
[Existing membership counterexamples](LOCAL-LINK-REFERENCES.md)
[Authored path writer](GENERATED-LAYER1-PATHS.md)

Next follow the corridor table's later consumers to associate values 0/1/2/3
with actual requested block work. Use independent relationship applicability
and coarse partition/boundary inputs before proposing another membership
rule. Generate required coarse roads, duplicates and quantity aggregation.
Complete hierarchy, general writing, provider conversion and derived-image
acceptance remain open. The
[checkpoint](../../outputs/rea-layer1-block-consumers-2026-11-07/manifest.json)
preserves the full authored-path parent inventory.
