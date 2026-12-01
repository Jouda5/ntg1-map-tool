# REA on NTG1: directional record comparison — October 20, 2026

**REA now analyzes the project's actual raw SuperH software through its Rizin command tool.** The investigation recovered and instruction-tested the comparison tail of the previously opaque policy-B final check. This supplies a concrete missing consumer contract; input-record generation, record namespace and legal travel remain open. No map writer or derived image was produced.

## Working analysis route

The restarted Codex chat successfully called REA's `binary_session` and `execute_rizin_command` MCP tools. The deep `open_binary` importer still lacks raw SuperH admission. Its separate Rizin command tool accepts an explicit artifact path without that importer. An initial call reached this tool but failed with `ENOENT`; installing the official Homebrew `rizin` formula supplied the missing executable. The observed installation is Rizin 0.9.1, package 0.9.1_1, on macOS arm64. This required no change to REA's source or Codex approval settings.

The selected artifact is `outputs/software-unpack-v117/B00306710.XB1D.decoded.bin`, SHA-256 `1bc30bd3dafda8cfe457878ce237a8caeae1bf553e5d53fa633a1324d7b103c7`. Every admitted REA observation checks its unchanged before/after digest. The associated XBD image is independently identity-checked; its selected full callee code/literals are identical. V16/V19 package identity was established by the earlier [release comparison](V16-RELEASE-COMPARISON.md).

Use REA's `execute_rizin_command` with the explicit artifact path and, for example:

```text
e asm.arch=sh; e asm.bits=32; e cfg.bigendian=true; b 1024; pdj 384 @ 3400816
```

Offsets here are file coordinates. The existing conditional execution mapping adds `0x0c002000`; Rizin was not silently rebased. Big-endian decoding was corroborated against the previously established numeric helper at 2,166,456 before following the new routine. Rizin's own [architecture documentation](https://book.rizin.re/src/tools/rz-asm/intro.html) describes its SuperH plugin.

Two limitations matter. The first long disassembly exceeded Rizin's default 256-byte block and produced invalid/incorrect later rows despite exit status zero. That observation is preserved and rejected. Subsequent calls explicitly increase the block; the audit matches all 642 emitted rows in the four admitted captures against actual source bytes and checks selected control-flow targets independently. Also, Rizin disassembles `SHLD` but leaves its ESIL semantics empty in the numeric helper. This study does not claim Rizin emulation or native SuperH decompilation.

## New source-backed behavior

The [candidate-selection study](ROUTING-CANDIDATE-CONSUMER.md) left final-check return values as supplied fixtures. Its eligibility helper calls file offset **3,400,816**, runtime address **0x0c340470**. This study establishes the comparison from **3,401,342** to the epilogue boundary **3,401,608**, after the routine's list producers. The earlier fast paths and list production are outside the executable comparison contract; some whole-routine returns can bypass this tail.

Inputs are two explicit runtime lists of four-byte records, their counts, and a strict selector. The supported harness domain is 0–10 records per list with valid, non-overlapping mapped storage. Records are two big-endian u16 words. Equality requires the second word to match exactly and compares the first word under mask **0x3ff7**. Equivalently, it compares first-word bits 0–2, 4–7 and 8–13; bits **3, 14 and 15** are ignored by this operation.

The singleton path extracts those fields separately; the general loop loads the mask literal at 3,401,628. They implement the same relation. No vendor field names or map namespace have been recovered.

| Selector | Observed comparison-tail result |
|---|---|
| Strict | Different counts return 1 before matching. With equal counts, return 0 if each left record has a matching right record; otherwise return 1. |
| Non-strict | Return the number of unmatched left records, which can exceed 1. |

Matching searches the right list without consuming its entries. On a match, the routine overwrites the left slot with its last active record and decrements the active left count. It can reuse the same right match, so this is directional membership with an optional count check, rather than a multiset comparison. For distinct keys A and B:

| Left | Right | Strict result |
|---|---|---:|
| A, A | A, B | 0 |
| A, B | A, A | 1 |
| A, B | B, A | 0 |

These are controlled runtime witnesses. They do not establish that real producer output contains duplicate keys or that firmware has a defect. A uniqueness invariant could make the distinction irrelevant for real maps; that invariant remains unproved.

The actual candidate-eligibility call stores **1** in stack argument +24 in its call delay slot. The callee sign-extends that argument and stores it as the strict selector. Independent original-caller executions confirm the argument in all eight declared endpoint/policy-A scenarios with policy B enabled. Thus this caller selects strict behavior **when execution reaches the comparison tail**. Its return-zero test is already established by the preceding study.

## Verification and evidence

The [behavioral model and harness](../../work/routing_signature_consumer.py) compare a field-tuple/set formulation against original SH instructions in the existing integer engine. The engine gained `CMP/PL` with signed boundary tests. The only external boundary in this tail is four-byte copying, modeled with explicit read-before-write memory behavior and preserved other registers; this is not execution of that callee or the full head unit.

- **149,629** model/original-instruction comparisons: 14,450 exhaustive small-list cases, 131,072 exhaustive singleton first-word cases, 4,096 seeded cases up to ten records, and eleven witnesses.
- **11** witness replays on the paired XBD software image, plus complete identity of the selected full callee code/literals.
- **133/133** comparison-tail instruction rows execute. Both outcomes execute for **16/17** conditional rows. The remaining taken edge is impossible in the admitted domain: a prior positive-count guard implies `SP <= SP + 4*right_count - 4`.
- **Four** instruction/literal mutations change results and are detected. The first mask mutation control initially used the singleton path, which never reads that mask literal; the failed control is preserved and the corrected general-loop witness is separately validated.
- **27** focused tests and the full **1,151-test** Python suite pass. Canaries and right-list identity checks pass for every original comparison execution.

Primary results: [comparison audit](../../outputs/rea-ntg1-2026-10-20/comparison-audit-v2.json), [full-suite log](../../outputs/rea-ntg1-2026-10-20/python-full-tests.log), [portable REA evidence bundle](../../outputs/rea-ntg1-2026-10-20/rea-evidence-bundle.json), and [small provenance manifest](../../work/routing-signature-consumer-evidence.json). The original 149,627-case report remains historical; the second report adds two branch witnesses and the caller executions. The [initial mutation-control failure](../../outputs/rea-ntg1-2026-10-20/audit-initial-failure.json) remains preserved.

REA Evidence IDs: numeric helper `ev_b073dbad2dbedcf311dd587c20506cd83cf5dd1e15f10a609aeb0b624ba0e668`; corrected callee window `ev_6a6dc094eb88e11591ef29239b53312d1c55bbe079d0edae1c6d747dc2225aed`; tail `ev_352b80935f562e0b91d8c1a2590e7eb981825ad38b63a88670b672b7f58d6944`; caller `ev_761c6e36ff57b24746772c2e25a3ea8ffbece826024c77243768a0473482e70d`. Raw command observations retain provider version as unknown; the separate installation version observation does not change that evidence field.

Reproduce into a new report path, preserving prior evidence:

```sh
PYTHONPATH=work:webapp python3 -m unittest work.test_routing_signature_consumer work.test_sh_consumer_machine work.test_routing_candidate_consumer
PYTHONPATH=work:webapp python3 work/audit_routing_signature_consumer.py NEW_REPORT.json
```

## Consequence for map generation

The final check has a supported comparison tail instead of an entirely arbitrary return value. A new map generator must supply records whose relevant fields meet this directional relation in the actual runtime context. This does not derive relationship applicability, rank, summary bit 8, physical ordering, cost quantities or travel permissions.

The next firmware question is the input-list producer referenced by the callee at file offset **2,197,266**: establish its output record meanings and association with serialized map data before converting this comparison into generation inputs. Its address comes from a verified PC-relative literal; its behavior is not analyzed here. Continue the declared V16/V19 relationship fixtures from the existing plan. No phase exit, edited-member admission, app feature or hardware-acceptance claim changes.
