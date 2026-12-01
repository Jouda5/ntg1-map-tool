# Local summary attribute fields — analysis 0.17

October 4 Phase 2 update: [v43 raw/native source corroboration](LOCAL-SUMMARY-BIT8.md) recovers all 1,167 retained failures. Conflicting labels for equal source/endpoint and ordered attribute-word path inputs exclude those domains as complete generators. Pair/list extensions and relationship context remain leads; bit 8 stays unassigned.

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

Analysis 0.22: [side-link minimum field](SIDE-LINK-MINIMUM.md) resolves three more summary bits with independent validation and a limited inverse; exact costs remain unresolved.

**Analysis 0.18 update:** [LOCAL-COST-FORMULA.md](LOCAL-COST-FORMULA.md) identifies the omitted angular component and replaces the global-profile assumption with an attribute-driven primary-table selector. This greatly improves the second-quantity model; exact arithmetic and rounding remain unresolved.

Five bits of the first longer-record value match the expanded attributes of the **source boundary link**: bits 3, 4, 10, 11 and 12, mask `0x1C18`. This holds for every tested longer reference, including references whose interior paths branch. A decoder and limited encoding primitive now separate these bits from the remaining unassigned fields.

The second quantity remains unresolved. The cost-table experiments below reject several simple generation rules; they do not establish a replacement cost formula or physical units.

## Source attribute relationship

For a detailed local reference from descriptor A to descriptor B:

```
firstExtraWord & 0x1C18 == expandedAttributes(A) & 0x1C18
```

Use A's expanded dictionary word after its existing shared-record resolution. Use the local record belonging to A, not the shared record's local tail. For the reciprocal B → A summary, use B's expanded attributes. The bits retain their numeric positions; no swapping or orientation inversion is needed for this mask.

This extends analysis 0.16, which identified bits 11–12 on interior path edges. The new boundary-link rule does not require reconstructing the interior path. Bits 3 and 4 can differ between reciprocal summaries because their respective source attributes differ. Their semantic meanings—such as any relation to travel permissions—remain unassigned.

Example from the fresh audit, `ED722_AU18_1.xac`:

| Direction | Source expanded attributes | First extra word | Source-linked bits | Unassigned bits |
|---|---:|---:|---:|---:|
| 18646 → 18738 | `0x66081431` | `0x1431` | `0x1410` | `0x0021` |
| 18738 → 18646 | `0x66081429` | `0x1429` | `0x1408` | `0x0021` |

Here the first-word difference `0x0018` follows the two source attribute words. Both other extra values are unchanged: `[10093, 348]`. This explains the difference within the established mask; other examples have differences outside it that remain unresolved.

## Independent validation

The discovery fixture exporter records all 56,924 topology-forced paths from analysis 0.16, with raw source/target payloads, expanded attributes, interior edge directions and chord lengths. Bitwise comparisons identify the source relationship independently of the numerical quantity models.

The Swift audit opens the verified ISO through normal strict admission. It selects sorted detailed-member indices congruent to 57 modulo 61, excluding all 19 discovery fixtures, and adds CZ00/FRDX as regressions. The 46 fresh members are disjoint from earlier modulo-17, modulo-37 and modulo-47 audit cohorts. Two selected members contain no longer references; their empty counts remain in the report.

| Coverage | Records checked | Mask matches |
|---|---:|---:|
| Discovery, forced paths in 19 tiles | 56,924 | 56,924 |
| Fresh longer references, 46 tiles | 205,758 | 205,758 |
| Fresh + regression, 48 tiles | 215,238 | 215,238 |

The audit includes **all longer references** in each selected tile, not just forced walks. Every packed word reconstructs exactly. Applying the source-bit update with unchanged source attributes also reconstructs all 215,238 complete local records exactly. There are zero structural errors and zero `0x1C18` mask counterexamples. This is sample coverage, not a whole-disc proof; regression overlap and reciprocal directions are explicitly retained.

### A nearby rule that fails

Copying expanded attribute bit 19 into summary bit 8 looks plausible in discovery: it matches 56,891 of 56,924 forced paths. But the fresh/regression audit matches only 214,071 of 215,238 references, leaving **1,167 failures**. Every fresh-audit failure is retained with its member, source/target descriptor, expanded source word and raw prefix values in `rejected_bit8_rule_counterexamples`.

Bit 8 is therefore excluded from the encoding mask and preserved unchanged. The source-linked mask does not expand to include a merely high-correlation field.

## Decoder, exports and limited inverse

`LocalWideSummaryWord` splits a u15 first extra word into:

- `sourceLinkedBits`: bits selected by `0x1C18`.
- `unassignedBits`: every other bit, selected by `0x63E7`.

`decode` and `encode` preserve all 15 bits. Invalid widths and overlapping field masks are rejected. Detailed Explorer geometry exports now include these fields as `wideSummaryWord` within each longer `localReferences` record, alongside the original `prefixValues`. A mismatch with the source attributes adds a diagnostic without discarding resolved addresses or raw data.

`LocalLinkReference.replacingWideSourceBits(sourceAttributeWord:)` updates only these five bits of the first extra word. It preserves all other packed bits, both remaining extra values, the target address, target-end selector and block selection. It returns a new record in memory and discards derived contextual annotations for revalidation. Short records are rejected. Target relocation retains the decoded packed-word split.

This is deliberately a partial encoder primitive: changing source attributes may require recomputing other summary fields, relationships, costs or permissions. Updating this mask alone does not make an edited road database consistent or vehicle-compatible.

Regression tests include a concrete changed-word encoding, an unchanged CZ00 source, preservation of all unassigned bits including bits 13–14, invalid u15/u32 values, overlapping masks and rejection of short records. The actual geometry-loader audit also verifies serialized field exports. The app rebuild and regression suite pass; only existing macOS deprecation warnings remain.

## Second quantity: rejected cost models

The current verified image's `ETA-KOSTEN` section was re-extracted and reconstructed exactly. Its decoded content is identical to the earlier `cost-tables-v08.json`, so the following comparisons do not mix differing tables from the two source images. The new table is saved separately as `cost-tables-v17.json` with strict-admission provenance in the audit report.

For each topology-forced path, one candidate predicts:

```
sum over interior edges:
    groundChordMetres * table[64*profile + 8*(attribute & 7) + ((attribute >> 5) & 7)]
```

Source and target boundary edges are excluded, as in the independent path construction. This tests the earlier table-index hypothesis; neither the index meanings nor profile choice have been established. The numeric comparison tolerance is `max(64 candidate units, 5% of the expanded second value)`.

| Base-four second-value comparison | Matches / 56,924 paths |
|---|---:|
| Profiles 1–4, which have identical table values | 1,947 |
| Best tested profile, profile 5 | 4,502 |
| Profiles 6–7 | 3,733 |

Testing 80 layout/profile combinations—10 through 14 mantissa bits, base-two/base-four exponent steps, and eight profiles—does not produce a reliable alternative. The best score remains 4,502. An exploratory linear fit adding interior edge count and source/target boundary chord lengths reaches only 8,290 matches even on its fitting data. Its coefficients are retained as a rejected diagnostic, not installed in any writer or decoder.

These failures show that those simple combinations are insufficient. They do not individually falsify the existing base-four packing candidate: unknown index rules, additional penalties, missing geometry or other fields could also explain disagreement. The reader continues to preserve the second value without naming it travel time or deriving speed limits.

## Reproduction and next blockers

Run from the project root; the numerical exploration scripts use NumPy:

```sh
python3 work/local_summary_probe.py
sh explorer/test-local-summaries.sh
python3 work/local_summary_fields.py
python3 work/local_summary_direction.py
python3 work/local_quantity_models.py
sh explorer/test.sh
sh explorer/build.sh
```

Reports are `outputs/local-summary-fixtures-v17.json`, `local-summary-fields-v17.json`, `local-summary-direction-v17.json`, `local-quantity-models-v17.json` and `local-summary-validation-v17.json`. Source ISOs and recovery maps remain unchanged. The Swift audit verifies all nine vendor MD5 files; Python discovery inputs retain their nine-file verification provenance.

Next investigate the 1,167 bit-8 failures and the still-unassigned low fields, then compare second-value asymmetries on identical forced geometry against the remaining raw fields. Exact metre rounding, branch selection, hierarchy block-list generation, complete curves, names and legal routing remain encoder requirements.
