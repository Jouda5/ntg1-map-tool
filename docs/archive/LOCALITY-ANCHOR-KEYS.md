# Bounded locality anchor-key trial

October 3, 2026 — v11. **Outcome: the frozen candidate fails one reserved anchor; production integration is withheld.** The study independently checks all 296 records and 20 anchors in three selected sections. It reproduces four reused keys and 15 of 16 reserved keys, exposing a specific missing punctuation case. The [v10 repacker](MEMBER-REPACKER.md) retains its exact-member coverage and preserves keys. Address editing and POI work remain parked.

## Observation, selection and freeze

The previous [locality structure study](LOCALITY-NAMES.md) established the shared global dictionary and anchor pointers. Reused Vatican/Monaco keys show additions needed beyond existing shared collation:

| Reused source text | Stored eight-byte key, hex | Discriminating behavior |
|---|---|---|
| `DST=[[(M3l11h2){M8}]*[(M10l11h3){-M8}]]` | `4453544de34ce1e1` | Delete `=` and `[`; uppercase contributing `l`; retain shared digit weights |
| `+F32P37886` | `2046e3e250e3e7e8` | Leading `+` becomes a space |
| `JARDIN EXOTIQUE` | `4a415244494e2045` | Existing ordinary prefix |
| `TZ=NO_TZ` | `545a4e4f545a0000` | Delete `=` and `_`; NUL padding |

The [header selector](../../work/locality_key_select.py) and [selection](../../work/locality-key-selection-v11.json) were saved before new body access. It inventories 2,896 intact detailed version-3 sections using only the fixed 76-byte header and framed section sizes. Exclude all three v10 members, require at least 16 anchors, sort by section byte size then filename, and reserve the first. This selects **`ED722_EE00_1.xac`**, with 255 records / 16 anchors in a 1,464-byte section. Its member ISO offset is 2,688,581,632 and its section offset is 196. The criterion enriches anchor count, without selecting from text or punctuation.

Vatican and Monaco are reused regression evidence. “Reserved” means body access was held back in this experiment; previous whole-disc readers may have seen Estonia. This is neither a random sample nor historically untouched data. The [freeze](../../work/locality-key-freeze-v11.json) pins candidate/control code, nine tests, selection, header inventory and the reused report before the reserved trial.

## Frozen candidate and controls

The [analysis primitive](../../work/locality_keys.py) reuses the established shared v33 character weights and punctuation rules, including terminal-parenthesis omission's existing ambiguity. It adds `+ → space`, deletion of `=`, `[` and `_`, and lowercase ASCII to uppercase. Replacement/expansion precedes eight-output-byte truncation and NUL padding. Unknown contributing bytes reject; suffixes after eight output bytes do not supply character evidence.

The lowercase alphabet rule is a candidate generalization: reused source directly exercises `l`. Other lowercase letters are synthetic coverage until source cases discriminate them. The study accesses no new POI bodies and changes no historical shared primitive.

Nine modes were declared before the trial: scoped candidate; unchanged shared v33; plus identity/deletion; identity/spacing for the added deletion group; lowercase identity; ASCII digit identity; and adjacent-space collapse. The controls distinguish several reused cases. Whitespace collapse remains indistinguishable on all successful keys in this selected cohort.

| Mode | Reused exact / four | Reserved exact / 16 |
|---|---:|---:|
| Scoped candidate | 4 | 15 |
| Unchanged shared v33 | 1 | 15 |
| Plus identity | 3 | 15 |
| Plus deletion | 3 | 15 |
| Added punctuation identity | 2 | 15 |
| Added punctuation spacing | 2 | 15 |
| Lowercase identity | 3 | 15 |
| ASCII digit identity | 2 | 8 |
| Collapse adjacent spaces | 4 | 15 |

Reserved successful prefixes provide digit-weight checks, but contain no contributing `+`, `=` or `_`, and no lowercase letters. They therefore add no independent validation for those additions. Their one contributing `[` and two lowercase `h` bytes occur in the failed case below.

## Reserved counterexample and stopping result

Estonia **anchor 1 / record 16**, compressed-stream byte 116, contains **`[(h7){h12}]`**. The exact source key starts at ISO byte **2,688,581,916**.

- Source name bytes: `5b286837297b6831327d5d`.
- Stored key: `48e748e1e2000000` (`H`, weighted `7`, `H`, weighted `1`, weighted `2`, three NULs).
- Frozen scoped prediction: `48e77b48e1e27d5d`.

The candidate retains `{`, `}` and `]`, which enter its generated prefix. The stored key is consistent with omitting them along with the already omitted delimiters. This single observation is a **future hypothesis**, not a validated general mapping: no candidate was changed, no corrected trial was scored, and no further bodies were selected after reserved access. Every declared mode fails this anchor. All streams fully decode and the native export agrees with the independent raw records, so the counterexample is not explained by a compressed-text boundary discrepancy.

The declared all-anchor acceptance gate fails. Key fields remain preserved in ordinary repacking; exact v10 member totals remain 4,313 Vatican / 48,510 Monaco regenerated bytes. The analysis contains a strict inverse helper for matching source keys, but the production repacker does not call it. Anchor inventory/order, key generation for general text, class/tail meanings and sort construction remain unresolved.

## Verification and retained evidence

[The probe](../../work/locality_key_probe.py) keeps every anchor, original source address, generated key/control and contributing-byte trace. The [native audit](../../work/LocalityAudit.swift) independently exports all 296 records and 20 source keys/pointers using native text decoding. It does not implement the new key candidate.

[The independent verifier](../../work/verify_locality_keys.py) imports neither the candidate/probe nor the inverse/Python text decoder. It uses the independent raw storage decoder, compares native records, reconstructs all nine predictions with a separate table, checks contribution positions, full record digests, source snapshots, anchor coverage and totals. It verifies the stored header inventory's reservation ranking and rereads selected source headers/locations; it does not independently rescan every eligible header. It passes while confirming that the candidate fails. The report's `candidate_passed: false` is the measured result, not an audit failure.

[Nine new tests](../../work/test_locality_keys.py) cover discriminating reused keys, controls, expansion/truncation with original positions, contributing unknown bytes versus suffixes, header-only reservation, unique reset targets, strict inverse refusal, raw prediction/trace tampering and generated-span accounting. All **335 Python tests pass**. No production code or app UI changed; no new UI or device acceptance claim follows. Old evidence/source/output hashes were reverified unchanged; 45 v10 source/test/audit files are also archived under `outputs/pre-locality-key-v11-sources/` with a manifest.

[Compact evidence](../../work/locality-key-v11-evidence.json) retains hashes and the full counterexample. Detailed reports: [reused](../../outputs/locality-key-v11/regression/report.json), [reserved](../../outputs/locality-key-v11/reserved/report.json), [native](../../outputs/locality-key-v11/native.json), [independent](../../outputs/locality-key-v11/independent.json). Source images and old report bytes remain unchanged.

## Reproduction

Use fresh output paths. The frozen selector/candidate is replayed; this is not a new reserved trial. The new header inventory should match the pinned inventory bytes.

```sh
python3 work/locality_key_select.py mbndvdca-entg1v19_valid.iso outputs/locality-key-v11-replay --selection outputs/locality-key-v11-replay-selection.json
python3 work/locality_key_probe.py mbndvdca-entg1v19_valid.iso outputs/locality-key-v11-replay/regression --stage regression
python3 work/locality_key_probe.py mbndvdca-entg1v19_valid.iso outputs/locality-key-v11-replay/reserved --stage reserved
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/LocalityAudit.swift -o work/ntg-locality-key-v11-audit
work/ntg-locality-key-v11-audit mbndvdca-entg1v19_valid.iso work/locality-key-selection-v11.json outputs/locality-key-v11-replay/native.json
python3 work/verify_locality_keys.py mbndvdca-entg1v19_valid.iso outputs/locality-key-v11-replay outputs/locality-key-v11-replay/native.json outputs/locality-key-v11-replay/independent.json
python3 -m unittest discover -s work -p 'test_*.py'
```

These commands use the pinned tracked selection/freeze for the body trial. The independent report verifies candidate outcomes and will again record the same reserved failure.

## Next bounded task

The [separate delimiter trial](LOCALITY-PUNCTUATION.md) is complete: all 52 keys match, but its header-reserved Czech anchors contain no target delimiters, so independent character validation remains incomplete. No revised key candidate is integrated. Park blind punctuation expansion; the [tail code inverse](LOCALITY-TAIL.md) is now integrated with independent fresh validation; the [text-derived tail milestone](LOCALITY-TAIL-ORDER.md) is now integrated; the [v16 positional generator](LOCALITY-ANCHOR-POSITIONS.md) is integrated; the [v17 standalone locality encoder](LOCALITY-SECTION-GENERATION.md) is complete; next is standalone street generation, as recorded in the [plan](IMPLEMENTATION-PLAN.md). Keys, class/tail semantics, address-edit admission and POI work remain unresolved/parked.
