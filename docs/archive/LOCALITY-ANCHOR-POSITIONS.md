# Locality anchor positions, counts and stream pointers

October 3, 2026 — v16. **Outcome: the frozen positional generator passes the declared source scope and is integrated into unchanged-only repacking.** It selects records 0, 16, 32 and so on, derives the anchor count and twelve-byte row size, and computes stream-relative byte pointers from encoded record widths. All **168 text records / 15 anchors** agree with independent raw and native calculations. Eight-byte key generation remains unresolved; keys stay preserved. No changed-map export is enabled.

## Selection and freeze

The [selector](../../work/locality_anchor_select.py) reuses six small locality sections: VA01, MO00, DM0P, DM01, FRDL and AU1R. From the pinned inventory of **2,896 valid fixed headers**, it excludes those plus EE00 and CZ11, requires **at least four anchors**, then chooses the smallest section by bytes and filename. This reserves **`ED722_PO07_1.xac`**, with **50 records / four anchors / 440 section bytes**. Selection uses the fixed 76-byte header and source locations, without interpreting the reserved body.

The [selection](../../work/locality-anchor-selection-v16.json) declares the observation, candidate, fourteen models, acceptance and stopping condition. Eight focused tests, the candidate, probe, independent verifier, Swift audit and reused result were fixed in the [freeze](../../work/locality-anchor-freeze-v16.json), containing **77 input hashes**, before reserved body access. An initial pre-freeze regression directory is retained under `regression-initial/`; it lacks the final reset-control accounting and is excluded from the canonical evidence. No candidate or auditor changed after the freeze, and no further body was selected.

Reservation means held back within this experiment. Historical readers may have visited PO07; neither historical novelty nor a random sample is claimed. All source runs admit the read-only verified ISO through its nine vendor MD5 payload checks. They verify selected headers, source addresses, dictionary identity and full source snapshots.

## Generated dependence and remaining inputs

[The generator](../../work/locality_anchor_generator.py) receives compressed record objects, with no source anchor table, count or keys. For each record it validates locality word flags and serializes the compression operations to obtain the encoded width. It cumulatively sums these widths, selects `range(0, record_count, 16)`, requires each selected record to have prefix length zero and nonzero encoded bytes, and produces the count, `12 * count` and four-byte big-endian pointer values.

Zero-byte duplicate records advance the ordinal but leave the cumulative byte position unchanged. They cannot serve as generated anchors. A pointer is a **byte offset from the compressed-stream origin**; it excludes the section header, word region and anchor table.

| Field | Before v16 | v16 source dependence |
|---|---|---|
| Record selection | Original anchor targets | Every sixteenth record, beginning at zero; selected record must reset its prefix |
| Anchor count at section +24 | Source anchor extent | Number of generated record ordinals |
| Anchor region size at +32 | Source region length | Twelve bytes per generated anchor |
| Row pointer at anchor +8 | Original stored pointer | Sum of preceding encoded compressed-record widths |
| Eight-byte row key | Preserved source bytes | Preserved source bytes |
| Text, order, classes, compression and layout | Supplied source choices | Supplied source choices |

This establishes a bounded positional dependence. It does not establish text sorting, compression selection, general collation or key generation. Section offsets, alignment and reserved header metadata also remain source supplied. The writer compares the generated relationship with the source and refuses unsupported structures.

## Source result and negative controls

| Cohort/member | Text records | Anchors | Generated ordinals | Stream byte pointers |
|---|---:|---:|---|---|
| Reused VA01 | 6 | 1 | 0 | 0 |
| Reused MO00 | 35 | 3 | 0, 16, 32 | 0, 198, 300 |
| Reused DM0P | 6 | 1 | 0 | 0 |
| Reused DM01 | 21 | 2 | 0, 16 | 0, 205 |
| Reused FRDL | 23 | 2 | 0, 16 | 0, 112 |
| Reused AU1R | 27 | 2 | 0, 16 | 0, 140 |
| Reserved PO07 | 50 | 4 | 0, 16, 32, 48 | 0, 103, 137, 203 |
| **Total** | **168** | **15** | | |

Each prediction checks the entire pointer sequence, count and prefix-reset constraints. Matching one pointer does not count as matching a case.

| Model | Exact reused cases / 6 | Exact reserved cases / 1 |
|---|---:|---:|
| **Stride 16** | **6** | **1** |
| Stride 8 / 15 / 17 / 32 | 2 each | 0 each |
| Start at ordinal 1 / 15, then stride 16 | 0 each | 0 each |
| Floor count, dropping the partial final group | 0 | 0 |
| Extra terminal anchor at an exact multiple of 16 | 6 | 1 |
| Every nonempty prefix-reset record | 0 | 0 |
| Pointers in stream word units | 2 | 0 |
| Section-relative / payload-relative byte pointers | 0 each | 0 each |
| Reverse anchor order | 2 | 0 |

PO07 discriminates every competing stride, phase, floor count, unit, base and ordering control. **The terminal-anchor alternative remains equivalent.** None of the source cohorts has a nonempty record count divisible by 16, and none is empty. The tests cover 0, 1, 15, 16, 17, 31, 32, 33 and 50 records synthetically; they validate the chosen generator's boundary behavior without proving the vendor's boundary policy. If a source table has an extra terminal anchor, strict generation comparison refuses it. There was no post-trial resampling to resolve this gap.

## Independent checks and integration

- [Swift audit](../../work/LocalityAnchorAudit.swift) independently decodes text with native `NameDecoder`, records consumed bytes per record, selects ordinals by modulo 16 and sums those widths. Its generation path uses no original anchor targets to select records. It separately compares original pointers/counts and retains source keys plus earlier tail exports for the member verifier.
- [Independent raw verifier](../../work/verify_locality_anchors.py) imports neither the candidate/probe nor the Python name decoder. It uses the independent raw locality walk, derives record widths from decoded starts and the fully consumed stream end, reconstructs all fourteen models, and checks source locations, headers, snapshots, record digests, dictionary/manifest, complete predictions and native generation.
- [Eight study tests](../../work/test_locality_anchors.py) cover record-only generation, boundaries, changed encoded widths, zero-byte copies, reset refusal, all controls, structurally valid wrong ordinals, invalid extents/flags/addresses, native tampering and header selection.
- [Three integration tests](../../work/test_anchor_integration.py) check exact assembly, source-input annotations, preserved keys, independent span accounting, legacy-only nonperiodic structures and mutation refusal for count, size, pointer, compressed text and key bytes.

The verified-source CLI enables positional generation. Low-level `parse_member(..., locality_anchors=True)` requires the global locality dictionary and opts in. Earlier callers retain their explicit source-pointer inverse. Neither path admits edits.

The report adds `locality_anchor_generations`, preserving the older locality and tail tables. Each generated pointer has a `generated locality anchor stream byte offset` span. Pointer, +24 count and +32 size spans declare the remaining inputs: **source text-record order and compression choices; eight-byte keys remain preserved**. The independent member verifier checks generation against raw/native data and all key bytes as preserved spans. Projection into the older storage audit changes only its ledger view; earlier frozen auditor code remains intact.

| Whole member | Total bytes | Regenerated | Preserved | Result |
|---|---:|---:|---:|---|
| `ED722_VA01_1.xac` | 11,540 | 4,313 | 7,227 | Every byte equal |
| `ED722_MO00_1.xac` | 81,544 | 48,514 | 33,030 | Every byte equal |

Coverage totals are unchanged from v15 because these fields were already structured. The advance is removing original anchor counts and pointers as generator inputs. PO07 validates its locality section only; it is not an additional whole-member fixture.

All **384 Python tests** pass. The whole-member verifier rereads the source, compares exact output bytes, verifies complete nonoverlapping spans and dictionary dependencies, and checks fresh native locality/anchor/tail generation. The four v14 native payload/street/XAC/house reports are hash-rechecked and reused, not rerun. App sources/UI behavior are unchanged; no new app smoke test, hardware test, changed map or container/ISO write occurred.

## Evidence and reproduction

[Compact v16 evidence](../../work/locality-anchor-v16-evidence.json) records **22 new output hashes**, **111 prior output hashes**, **412 historical implementation checks**, source/dictionary identity, cohort/model totals and promotion limits. Before shared writer/verifier changes, **96** source/audit/test files were preserved under `outputs/pre-locality-anchor-v16-sources/` with a hash manifest. Earlier v7–v15 evidence, outputs and frozen candidate/auditor sources remain unchanged. Use the snapshots when reproducing historical shared writer versions.

```sh
python3 work/locality_anchor_probe.py mbndvdca-entg1v19_valid.iso outputs/locality-anchor-v16-replay/regression --stage regression
python3 work/locality_anchor_probe.py mbndvdca-entg1v19_valid.iso outputs/locality-anchor-v16-replay/reserved --stage reserved
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift work/LocalityAnchorAudit.swift -o work/ntg-locality-anchor-v16-audit
work/ntg-locality-anchor-v16-audit mbndvdca-entg1v19_valid.iso work/locality-anchor-selection-v16.json outputs/locality-anchor-v16-replay/native.json
python3 work/verify_locality_anchors.py mbndvdca-entg1v19_valid.iso outputs/locality-anchor-v16-replay outputs/locality-anchor-v16-replay/native.json outputs/locality-anchor-v16-replay/independent.json
```

Copy the pinned `headers.json` into the new replay directory before the independent verifier. Each command refuses an existing output. See [member reproduction](MEMBER-REPACKER.md#validation-and-reproduction) for whole-member checks. Source ISO access stays read-only.

## Subsequent standalone generation and next work

The [v17 locality section encoder](LOCALITY-SECTION-GENERATION.md) is now complete. It chooses prefix/literal-run compression and generates complete aligned sections from text and explicit class/order/dictionary/key/reserved-word inputs, without source operations or addresses. Independent raw/native readback agrees on 21 sections / 476 records / 42 anchors / 34 tail rows. A synthetic longer text updates downstream pointers and aligned size; all 396 tests pass. Source vendor boundary behavior, keys/search/class/device meanings and production member edits remain unvalidated. The v16 source-preserving repacker and frozen files/evidence above remain unchanged.

Next is standalone street section generation with explicit dictionary/anchor/optional metadata/association inputs and independent raw/native readback; see the [plan](IMPLEMENTATION-PLAN.md). Key punctuation, address count/edit, exact costs and POIs remain separate and parked.
