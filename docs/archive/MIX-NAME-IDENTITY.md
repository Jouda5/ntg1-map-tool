# MIX tuple/name-record association — v80/v81

## Result

The unchanged **fine-member, zero-based ZE-NAMEN record-ID** interpretation passes all eight discovery and eight reserved MIX rows: **56 tuple occurrences** resolve to one common raw text and catalog class code per row. All fifteen competing interpretations fail the complete sets. This establishes a scoped source association, without establishing external entity types, MIX scalar/flag/count meanings, FE execution or relationship/travel generation. **Phase 2 remains incomplete.**

Fresh native and Python admission each verify the nine expected vendor MD5 payloads. Complete source hashes, all normalized records and every independently scored match/failure agree. The full Python suite passes **836 tests**; the final ledger binds **4,059 artifacts**.

## Declaration and retained preflight correction

The [v80 selection](../../work/mix-name-identity-selection-v80.json) freezes 4,046 bindings before any candidate scoring. It reuses the v74 eight discovery rows and eight reserved rows, chosen by literal pair counts; each set has 28 tuples and 56 fine/coarse members. Models combine:

- Fine or coarse tile member, using the tuple first word with bit 15 masked off.
- ZE-NAMEN street-table records or ZF-NAMEN locality/rule-text records.
- Zero-based ID, one-based ID, stream byte position or stream word position.

There are sixteen fixed models. The record comparisons require a unique common raw text across every tuple, and separately a unique common `(text, class code)` pair. Numeric bounds alone cannot pass. All tuple records, unresolved targets, duplicate-position ambiguities and failures are retained.

Source-schema inspection caught a preflight error: the v80 verifier expected `mix.sha256`, while the pinned source schema uses `section_sha256`. No source trial or scoring ran under that verifier. Preserve the original v80 selection/code. The [v81 selection](../../work/mix-name-identity-selection-v81.json) freezes 4,048 bindings with a separate corrected verifier, identical models/cohorts and the disclosed correction. It is not a changed hypothesis after seeing scores.

## Complete table readback and exact comparison scope

| Trial | Members | Named tables | Normalized records | MIX rows / tuples |
|---|---:|---:|---:|---:|
| Discovery | 56 | 84 | 156,838 | 8 / 28 |
| Reserved | 56 | 84 | 112,313 | 8 / 28 |

The cohorts contain 112 distinct members. Every record in every selected named table is compared among native decoding, the Python production parser and independent raw parsing. The normalized fields are record ID, raw text bytes, source record word, stream start, prefix reuse and catalog class code (or the locality record-class byte). Full section and member hashes are checked, not only selected record bytes. The raw street audit also consumes complete record metadata/anchors/catalog/association framing and verifies exact forward references with an independent vector walk.

**Optional tags and trailers are consumed by the parsers but are not emitted or compared in this normalized record schema.** Their values, widths and possible relationship to the MIX scalar are the next separate investigation. Text/class agreement does not prove their meaning, language/collation behavior, or that every identically labelled record represents the same external entity.

The literal candidate MIX rows are reread from their original source bytes. The original 10,758-row versus proposed 7,349-count failure remains unchanged; this trial does not admit a complete MIX storage inverse.

## Scores and reserved gate

| Model | Discovery text / text+class | Reserved text / text+class |
|---|---:|---:|
| Fine ZE-NAMEN, zero-based ID | 8 / 8 | 8 / 8 |
| Fine ZE-NAMEN, one-based ID | 1 / 1 | 4 / 4 |
| Coarse ZF-NAMEN, one-based ID | 0 / 0 | 1 / 1 |
| Other thirteen models | 0 / 0 each | 0 / 0 each |

The successful discovery passes complete source and independent score checks. The [reserved freeze](../../work/mix-name-identity-reserved-freeze-v81.json) pins 4,054 bindings before reserved name-body reads. No model or rule changes follow. The eight reserved MIX/name associations had never been scored; some member prefixes and hashes were already exposed separately by v79, so these are not claimed wholly untouched member bodies. V74 geometry and v77 counter models remain unscored on their reserves.

Examples from the successful model:

| Row | Cohort | Common raw-text display | Class code |
|---|---|---|---:|
| 0 | Discovery | ABBARETZ | 776 |
| 16 | Discovery | AILLY | 776 |
| 521 | Discovery | CHANTEPIE | 776 |
| 8576 | Discovery | HATTINGEN | 264 |
| 3441 | Reserved | WEPION | 777 |
| 4683 | Reserved | HRADEC KRALOVE | 1288 |
| 7930 | Reserved | LEIRIA | 1288 |

Row 16 uses distinct IDs 26, 41 and 30 in three members, all with the same text/class. These place-like labels are descriptive observations; membership in ZE-NAMEN does not make them ordinary road names or establish municipality semantics.

## Verification and artifacts

Five new synthetic tests cover bounds without identity, ordinal bases/competing tables, text agreement with class disagreement, duplicate stream starts, byte/word units, missing/negative targets, empty evidence and export refusal. All **836 tests pass**.

- [Native capture](../../work/MixNameSourceV80.swift), [models](../../work/mix_name_identity_v80.py), [tests](../../work/test_mix_name_identity_v80.py), [corrected independent verifier](../../work/verify_mix_name_identity_v81.py).
- [Discovery native](../../outputs/mix-name-identity-v81/discovery-native.json), [verification](../../outputs/mix-name-identity-v81/discovery-verification.json).
- [Reserved native](../../outputs/mix-name-identity-v81/reserved-native.json), [verification](../../outputs/mix-name-identity-v81/reserved-verification.json).
- [Full test log](../../outputs/mix-name-identity-v80/python-tests.log), [final ledger](../../work/mix-name-identity-v81-evidence.json).

Reproduction requires a fresh output path:

```sh
work/ntg-mix-names-v80-source mbndvdca-entg1v19_valid.iso work/mix-name-identity-selection-v81.json discovery NEW-NATIVE.json
PYTHONPATH=work:webapp python3 work/verify_mix_name_identity_v81.py mbndvdca-entg1v19_valid.iso work/mix-name-identity-selection-v81.json discovery NEW-NATIVE.json NEW-VERIFICATION.json
PYTHONPATH=work:webapp python3 -m unittest discover -s work -p 'test_*.py'
```

The frozen binary uses its v80 name in both trials; the selection/verifier correction is v81. The reserved verifier additionally enforces the frozen discovery gate and reserved ledger. Launch reserved native capture only after that gate and freeze, as in the recorded trial. Source images, production apps and the ordinary repacker are unchanged. No changed member or ISO is exported.

## Next foundation question (historical v81 handoff)

Separately capture and independently compare optional tag/trailer values and widths for all 56 matched tuple records before scoring a MIX scalar/reference hypothesis. Preserve text/class and all failed controls; no automatic whole-disc name sweep follows this scoped result. The next hypothesis must specify how this source entity context can help generate a required Phase 2 relationship or explain a retained FE operand. Phase 1 quantity requirements and the Phase 2 applicability, ordering/multiplicity, controls, travel and controlled-new-graph exits remain open. POIs stay parked.

## Subsequent complete metadata and tuple generation

[V82–v85](MIX-ENTITY-GENERATION.md) now compares full selected optional metadata, adds thirteen tag windows, and generates all 56 tuples from explicit text/class keys over complete supplied catalogs. Nine bit-7 controls fail discovery; no flag rule is admitted, and reserved flag predictions stay unscored. The latest suite has 846 tests; the next task is complete same-text variant metadata. Earlier next-task text above is historical.
