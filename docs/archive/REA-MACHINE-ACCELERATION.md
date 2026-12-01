# Opt-in indexes for long instruction replays

October21,2026. The [index adapter](../../work/rea_machine_acceleration.py) accelerates repeated executable-range and mapped-memory lookups around the unchanged `sh_consumer_machine.py` instruction implementation. Existing running trials keep their original execution path. The prepared physical-section source and rename trials opt in only after their complete fixture/header setup.

The adapter indexes mapped intervals and allowed code spans. Original instruction decoding, arithmetic, delay slots, register effects, branch decisions and hooked runtime boundaries still execute. Each fetch reads current bytes; no opcode value, returned name/group/ID, comparison result or bitset is cached. Original map/overlay validation runs before adding a new interval to the index. Unknown code, alignment, ROM-write, unmapped-memory and overlay-boundary errors remain explicit.

The executable ranges must be fully prepared before acceleration and stay fixed. A changed range list refuses. Memory mapping topology must change through `map`/`map_overlay`; direct edits to mapping lists or resizing mapped arrays are outside this adapter's domain. Mutable values inside mapped storage and subsequent valid cache allocations remain supported. The reference engine remains available and unchanged.

## Verification and observed timing

The [audit](../../outputs/rea-machine-acceleration-2026-10-21/report.json) records:

- Five differential tests, including5,000 memory operations, dynamic RAM/overlay mappings, ROM precedence, boundary/alignment failures, delay slots, code admission and changed instruction bytes.
- All24 existing SH core tests passing through the accelerated factories.
-192 full lookup entries per execution path across both images, options0/1, namespace IDs0/1/1873/2904, both selectors and full/prefix/missing queries. Each path executes1,186,608 instructions. Every comparison has equal results, registers, flags/special registers, instruction counts, visited PCs, branch/call traces, mapped-memory digest and runtime hook records.
- Retained byte evidence for all3,057 executed firmware offsets in those lookup controls, with the additional FE branch check.

The small40-entry timing sample measured1.262× CPU speed, about21% less CPU time. A separately [frozen source benchmark](../../outputs/rea-machine-acceleration-2026-10-21/source-benchmark-declaration.json) selects30 already exposed Vatican alias1 queries: the first query of each kind in each physical tree. Its [report](../../outputs/rea-machine-acceleration-2026-10-21/source-benchmark.json) has exact final-state/outcome equality, agrees with the complete retained source results and measures1.292× CPU speed, about23% less CPU time. These timings describe those local samples, not a guaranteed speedup for every future corpus or elapsed wall time.

No current job is restarted or switched to the new path. The [physical-source declaration v3](../../outputs/rea-name-physical-section-2026-10-21/declaration-v3.json) retains its unused earlier freezes and adds the tested adapter before any source scoring. Its full query set, independent model, both options/images and prerequisite gates are unchanged. The [physical-rename declaration](../../outputs/rea-rename-physical-section-2026-10-21/declaration.json) likewise requires complete source and alias-rename reports first. Acceleration supplies no map semantics, phase exit or writer admission.
