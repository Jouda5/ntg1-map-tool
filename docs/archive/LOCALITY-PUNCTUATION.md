# Separate locality delimiter trial

October 3, 2026 — v12. **The revised candidate matches all 52 selected keys, but the reserved sample has no contributing target delimiters.** Independent validation for the new character rules remains incomplete, so the candidate is not integrated into the production repacker. This is a bounded stop for the punctuation branch; no additional bodies were selected after the trial.

## Observation, reservation and freeze

The retained [v11 Estonia counterexample](LOCALITY-ANCHOR-KEYS.md) is discovery here: record 16 `[(h7){h12}]` stores key `48e748e1e2000000`. The old candidate retained `{`, `}` and `]`; the source is consistent with their omission. Vatican, Monaco and Estonia are reused regressions, totaling 296 records / 20 anchors.

The [new selector](../../work/locality_punctuation_select.py) reuses the hash-pinned v11 inventory of 2,896 valid fixed headers. It excludes Vatican, Monaco, DM0P and EE00; requires at least **32 anchors**; then sorts by section bytes and filename. The larger minimum enriches anchor count without choosing from text. The [selection](../../work/locality-punctuation-selection-v12.json) was recorded before another body's keys were examined.

This reserves **`ED722_CZ11_1.xac`**, with **500 records / 32 anchors** in a 2,868-byte section. Body trial and independent audit reread the source location/header and verify all nine manifest payloads. “Reserved” means held back within this experiment; historical whole-disc readers may have visited the member. No random or historically untouched sample is claimed.

The [freeze](../../work/locality-punctuation-freeze-v12.json) pins code, selection, header inventory, eight new tests and the reused result before CZ11 body access. It defines two distinct gates: all keys must match; **each new delimiter must have an exact reserved contributing example that rejects both its identity and spacing controls**. Passing unrelated keys cannot establish a character mapping.

## Frozen candidate and controls

[The new primitive](../../work/locality_punctuation.py) keeps v11 collation unchanged and additionally deletes `{`, `}` and `]`. Replacement precedes eight-output-byte truncation and NUL padding. Unknown contributing bytes still reject. Separate controls keep each delimiter literal or emit a space; an additional mode spaces all three; the immutable v11 candidate remains a baseline. No new POI content was accessed and no historical primitive was modified.

| Mode | Reused exact / 20 | Reserved exact / 32 |
|---|---:|---:|
| v11 unchanged | 19 | 32 |
| Delete all three delimiters | 20 | 32 |
| Space all three | 19 | 32 |
| `{` identity | 19 | 32 |
| `}` identity | 19 | 32 |
| `]` identity | 19 | 32 |
| `{` space | 19 | 32 |
| `}` space | 19 | 32 |
| `]` space | 19 | 32 |

The retained Estonia anchor distinguishes each of the new omissions from identity and spacing. Each symbol contributes once in that reused case. The candidate therefore fixes the known failure without changing any previously matching reused key.

## Reserved result and limits

All 32 CZ11 anchors match every declared mode. **None of their contributing prefixes, or even their full anchor strings, contains `{`, `}` or `]`.** Every new delimiter's reserved contribution/discrimination count is zero. The all-key matching gate passes; the declared independent character-validation gate fails through missing informative coverage.

CZ11 does independently exercise existing digit weights, a hyphen, `=` and `_`. Those are regression support for inherited rules, not evidence for the delimiter additions. All 500 records fully decode under the bounded version-3 storage grammar; native and raw records agree. Combined software checks cover **796 records / 52 anchors**, with 468 independently recomputed mode predictions.

The trial ends with explicit uncertainty. No rule was changed or new body selected after reserved access. The candidate remains analysis-only. Keys, record order/anchor selection, class/tail meanings and dictionary generation remain source dependencies. The production writer still regenerates 4,313 Vatican / 48,510 Monaco bytes with source keys preserved; map editing remains blocked. No new whole-member repack, app UI or device test is claimed for this analysis-only change.

## Independent checks and retained evidence

[The probe](../../work/locality_punctuation_probe.py) retains exact source addresses, all keys/predictions and original-input contribution traces. [The native audit](../../work/LocalityAudit.swift) independently exports the complete text and original keys/pointers for all four selected members; it does not implement the revised key candidate.

[The independent verifier](../../work/verify_locality_punctuation.py) imports no candidate/probe/inverse or Python name decoder. It uses the independent raw storage decoder, native record parity and frozen independent v11 weights, with a separately implemented replacement table for this trial. It checks raw source bytes, header/location identity, full record digests, all predictions/traces, key coverage and the informative gate. It independently confirms **`promotion_gate_passed: false`**; that measured outcome is not an audit failure. Reservation ranking is recomputed against the pinned header inventory; the entire header scan is not independently rerun.

[Eight new tests](../../work/test_locality_punctuation.py) cover separate delimiter controls, original-input offsets/expansion/truncation, unknown-byte refusal, header reservation, missing informative coverage despite successful predictions, per-character control discrimination, inverse refusal/span accounting and raw evidence tampering. All **343 Python tests pass**. Existing production/source files and prior report/evidence hashes remain unchanged; 54 historical source/test/audit files were also verified and archived under `outputs/pre-locality-punctuation-v12-sources/` before possible integration, with a manifest.

[Compact evidence](../../work/locality-punctuation-v12-evidence.json) pins code, source/selection and report hashes. Detailed reports: [reused](../../outputs/locality-punctuation-v12/regression/report.json), [reserved](../../outputs/locality-punctuation-v12/reserved/report.json), [native](../../outputs/locality-punctuation-v12/native.json), [independent](../../outputs/locality-punctuation-v12/independent.json), [tests](../../outputs/locality-punctuation-v12/tests.txt). Source images and earlier evidence remain intact.

## Reproduction

Use fresh output paths. Header selection reuses the retained v11 inventory; the body trial uses the tracked v12 selection/freeze. This replays a published result, not a fresh reservation.

```sh
python3 work/locality_punctuation_select.py outputs/locality-punctuation-v12-replay --selection outputs/locality-punctuation-v12-replay-selection.json
python3 work/locality_punctuation_probe.py mbndvdca-entg1v19_valid.iso outputs/locality-punctuation-v12-replay/regression --stage regression
python3 work/locality_punctuation_probe.py mbndvdca-entg1v19_valid.iso outputs/locality-punctuation-v12-replay/reserved --stage reserved
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/LocalityAudit.swift -o work/ntg-locality-punctuation-v12-audit
work/ntg-locality-punctuation-v12-audit mbndvdca-entg1v19_valid.iso work/locality-punctuation-selection-v12.json outputs/locality-punctuation-v12-replay/native.json
python3 work/verify_locality_punctuation.py mbndvdca-entg1v19_valid.iso outputs/locality-punctuation-v12-replay outputs/locality-punctuation-v12-replay/native.json outputs/locality-punctuation-v12-replay/independent.json
python3 -m unittest discover -s work -p 'test_*.py'
```

## Next independent encoder work

Park blind punctuation sample expansion until discriminating evidence becomes available. The subsequent [tail dependency study](LOCALITY-TAIL.md) preserves a failed literal-F trial and independently validates a separately frozen four-byte code inverse. Current repacking reaches 4,313 Vatican / 48,514 Monaco regenerated bytes; all 362 tests pass. The [text-derived tail milestone](LOCALITY-TAIL-ORDER.md) is integrated; the [v16 positional generator](LOCALITY-ANCHOR-POSITIONS.md) is integrated; the [v17 standalone locality encoder](LOCALITY-SECTION-GENERATION.md) is complete; next is standalone street generation. The dated v12 results above remain historical; no key rule was integrated. External/class meanings, edit admission and POI work remain explicit and parked.
