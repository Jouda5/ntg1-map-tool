# Bounded address-edit dependency contract

September 29, 2026. **Outcome: storage probe passed; edit export remains blocked.** This completes the next bounded audit from the [implementation plan](IMPLEMENTATION-PLAN.md). The [v7 repacker](MEMBER-REPACKER.md) remains unchanged-only. No modified member, ISO or container was written.

## Selection and evidence

The [frozen selection](../../work/address-edit-selection-v8.json) chooses Vatican primary and Monaco unchanged regression, both previously studied. It records the proposed change, seven finite count hypotheses, refusal controls and admission criteria. Four preliminary Monaco counts were already observed before this freeze; this is not a fresh hypothesis trial or a reserved semantic validation cohort.

| Selected field | Value |
|---|---|
| Member | `ED722_VA01_1.xac`, 11,540 bytes |
| Street-name ID / address group | 18 / 0 |
| Side / storage form | Right / nibble 1, explicit one-byte single |
| Proposed numeric value | `1 → 3` (same width and parity) |
| Member byte / section byte | 7,505 / 197 in `HAUSNUMMERN` |
| Opposite side | Absent, nibble 0 |
| Attached links | Vector block 0, word indexes 504 and 530 |
| Exact descriptor addresses | Member bytes 1,388 and 1,440 |
| Other Vatican address records | All empty |
| In-memory candidate SHA-256 | `be07e0b1ef777ed17f22674b18a8bb17b16ab5f594ca5d9c3ed0185e58eab3de` |

[The probe](../../work/address_edit_audit.py) creates the candidate in memory by replacing the parsed numeric side and serializing the section objects. It verifies that exactly byte 7,505 changes; the source byte remains `1`. The production decoder then reports `3` on the same two links, with every other address field unchanged. Ordinary `repack` still rejects the candidate with the original source digest. The probe returns a JSON report, never the candidate bytes or a writable map artifact.

[The independent verifier](../../work/verify_address_edit.py) imports neither the edit probe nor its writer. It rereads the ISO, checks the frozen source digests and framing, walks raw house fields and count candidates, reconstructs the one-byte diagnostic separately in memory and compares its digest/decoded result. It also uses the separate raw vector/house audits to validate all 904 supported source references across Vatican and Monaco. Monaco reconstructs byte-exactly through the ordinary repacker. Both runs verify nine vendor manifest payloads.

## Dependency results

| Dependency | Evidence | Decision |
|---|---|---|
| Number width and side flags | Explicit one-byte single; replacement is 1–255; flags unchanged | Storage check passes |
| Derived opposite side | Opposite side absent | No paired range to recompute in this selected group |
| Index, record lengths and placement | Same byte count; exactly one changed value; all section positions, lengths and other bytes unchanged | Known layout dependencies pass |
| Street ID and link chain | Same implicit name ID and word-reference chain; both targets are exact own-street forward descriptors | Known reference dependencies pass |
| Other addresses | All other Vatican records empty; independent whole-house comparison excludes unintended changes | No other decoded address value changes |
| `HAUSNUMMERN` entry count | Section +36 / member +7,344 is `1`; its generation rule remains unknown | **Block admission:** independence from the edited value is unproven |
| Preserved/shared member metadata | Remaining XAC/header, locality/MMI, dictionary and raster regions are unchanged; their full dependency meanings are unassigned | **Block admission:** copying bytes cannot prove value independence |
| FLDB allocation | Same member size would retain known offset/length geometry | No container write; unidentified directory word remains unresolved |
| Vendor manifest / device integrity | Changing a byte inside the parent archive would invalidate that archive's existing vendor MD5 | Image generation/manifest handling and device validation remain outside this contract |

The audit does **not** demonstrate that the unknown count or metadata actually depends on this number. It demonstrates that the project lacks evidence to waive those dependencies under the plan's admission criterion. Successful parsing and an unchanged byte layout establish storage validity only.

POI bytes are preserved and no POI research was resumed. This probe does not establish independent values for shared metadata or prove that every preserved region is optional.

## Entry-count controls

The seven definitions were frozen before final evaluation. Counts below use all reader-accepted groups, including Monaco's two unassigned `00 00` groups and their computed reference occurrences. Those groups have no side numbers; excluding them changes only group/reference counts to 648/902 and still gives no 940 match. Numeric hypotheses use the existing supported side semantics; unresolved sides supply no invented numbers.

| Candidate meaning of header +36 | Vatican | Monaco |
|---|---:|---:|
| Stored header value | **1** | **940** |
| Address groups | 1 | 650 |
| Nonempty side descriptors | 1 | 911 |
| Reference occurrences | 2 | 904 |
| Side-reference pairs | 2 | 1,256 |
| Expanded side numbers per group | 1 | 1,633 |
| Distinct numbers per street and side | 1 | 1,504 |
| Distinct numbers per street | 1 | 1,450 |

All seven candidate counts are unchanged by the selected Vatican `1 → 3` diagnostic. Five happen to equal Vatican's stored `1`; **none equals Monaco's 940**. Therefore these candidates do not explain the header field across the two fixtures and cannot authorize preserving it on arbitrary edits. No coefficients, ad hoc exceptions or further candidates were fitted after this result.

## Executable contract and refusal tests

`probe_edit` admits only an in-memory diagnostic for an exact parsed one-byte single with a matching source hash and old value, a distinct nonzero replacement and an absent opposite side. It checks exact diff locations, parsed structures, decoded address fields and the ordinary repacker's rejection. Its result always reports `export_permitted: false` while the two internal dependencies remain unproven.

`require_exportable` recomputes that report from source bytes and raises `EditBlocked`. A caller cannot authorize output by editing a report boolean; there is no override or map-writing path. This is an executable refusal contract, not a general address editor.

[Eleven tests](../../work/test_address_edit_audit.py) cover source/old-value mismatches, zero/no-op/out-of-width and noninteger inputs, flags/references/index/opaque targets, explicit/derived opposite sides, wide/modifier forms, another unchanged address group, independent count definitions, header/index corruption, extra-byte edits and continued refusal after report tampering. The full suite passes **309 tests** (298 previous plus 11 new). No production app or v7 writer implementation changed; all 41 v7 evidence hashes still match. Native/UI builds were not rerun for this analysis-only change.

## Reproduction and retained outputs

```sh
python3 -m unittest discover -s work -p 'test_*.py' -q
python3 work/address_edit_audit.py mbndvdca-entg1v19_valid.iso outputs/address-edit-v8-replay
python3 work/verify_address_edit.py mbndvdca-entg1v19_valid.iso outputs/address-edit-v8-replay/report.json outputs/address-edit-v8-replay/independent.json
```

Use a new output directory. The verifier requires the retained `outputs/member-repacker-v7/report.json` as its baseline (override with `--baseline` for a reproduced v7 run). Both commands emit evidence JSON only. [Compact evidence](../../work/address-edit-v8-evidence.json) pins the selection, code/tests, baseline and output hashes. [Probe report](../../outputs/address-edit-v8/report.json) contains the preserved-span inventory and dependency ledger; [independent report](../../outputs/address-edit-v8/independent.json) records raw checks. Earlier v7 source/output artifacts are unchanged.

## Follow-up and next independent work

The [header +36 study](HOUSE-NUMBER-COUNT.md) is now complete as a bounded stop: 16 declared candidates fail on 23 header-selected sections, including clean discovery/reserved counterexamples. The count/edit gate remains blocked; do not repeat wider count sweeps without discriminating evidence. The follow-up [locality structure/text study](LOCALITY-NAMES.md) is complete; the key trial subsequently found a reserved failure; the delimiter follow-up lacked informative reserved symbols; the [tail inverse](LOCALITY-TAIL.md) is now integrated; the [text-derived tail milestone](LOCALITY-TAIL-ORDER.md) is now integrated; the [v16 anchor positional generator](LOCALITY-ANCHOR-POSITIONS.md) is integrated; the [v17 standalone locality encoder](LOCALITY-SECTION-GENERATION.md) is complete; next is standalone street generation, as recorded in the [plan](IMPLEMENTATION-PLAN.md). Historical code is retained in `outputs/pre-locality-v10-sources/` after shared repacker code changed. Opaque metadata/integrity dependencies remain open.
