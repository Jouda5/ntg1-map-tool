# Exact-rename trailer interpretation and windows

October22,2026. Original accessor **2,483,426** now has an executable trailer-value/window contract for the saved48-name Vatican baseline/edit pair, under explicit unchanged runtime section-table inputs. All **768 source/edit entries** agree with an independent raw model in both software images, options0/1 and namespaces1/2904. The rename preserves every result in that declared domain.

The [complete report](../../outputs/rea-name-trailer-values-2026-10-22/report.json) includes480 window controls,48 base/wrap controls,16 same-width extended-encoding controls and16 runtime controls: **1,328 original entries /8,332,704 instructions**. There are1,324 completed entries, including real error returns, and4 explicit diagnostic fixture stops. The [corrected independent verifier](../../outputs/rea-name-trailer-values-2026-10-22/independent-verification.json), seven focused checks (six corrupted-report refusals) and six observed/unwrapped comparisons pass. The latter12 original entries are additional to the main report.

This establishes internal interpretation, not the complete mapped caller result or the source initialization of the runtime section table. Those remaining dependencies are concrete below; no member/image or phase admission follows.

## Actual input and output contract

The accessor takes owner, encoded name, u16 output array and signed16 skip in R4–R7. Stack arguments supply signed16 capacity in the low16 bits of the first word, then a u16 count pointer. It materializes the real context, calls original producer2,480,128 with request0x40, and reads the resulting trailer pointer from cache offset `3916 + 4*slot`. Text, prefix handling, tag skipping and pointer computation execute through original instructions.

| Runtime option | Interpreted element |
|---|---|
| 0 | Zero; consume one lead byte per iteration and use its high bit for continuation |
| 1 | Low7-bit code0–125 directly; code126 means `126 + next_byte`; code127 means a two-byte15-bit value. Add the selected runtime-table base modulo65,536. The original lead's high bit controls continuation. |

Option1 calls original helper **2,137,416** for each parsed element. Original namespace helper2,395,236 supplies the section index. With selector1, the real table helper reads halfwords at `collection + 376*section + 352` and `+354`; the trailer accessor uses the second halfword as its base. The first is independently populated with0x1234 so confusing the two fields is detectable. No base-lookup or desired-list return is hooked.

The initialized flag, root count4096, collection pointer and selected table halfwords are explicit runtime fixture inputs. Their source loader and field semantics are not recovered by this experiment. The declared base controls0,100 and65534 demonstrate address selection and wrapping; they do not assign source-map meanings to those numbers. Runtime options are selected through the original setter/getter under explicit caller configuration.

The raw fixed pair has38 names with trailers and10 without. For example, name22's trailer `80 81 02` produces three zeros in option0, and values0/1/2 plus the base in option1. Same-width synthetic replacements `fe 01 01` and `7f ff fe` exercise extended values127/1 and32766 respectively in option1. Option0 follows its own one-byte path, rather than silently adopting the option1 decoder. These diagnostics are separate from the saved rename candidate.

## Window and error behavior

The original loop can parse skipped elements without writing them. Its returned signed count is `parsed_elements − skip`, with no clamp at zero. A one-element trailer with skip3/capacity2 therefore completes with status0, count−2 and untouched array bytes. Capacity can stop parsing before the continuation ends; a zero-capacity window may still parse skipped elements.

| Case | Original outcome in the declared fixture |
|---|---|
| Trailer present | Status0; write selected u16 values and the actual signed count |
| Trailer absent | Status−1; first array element0xffff; count0 |
| First-invalid name index48 | Status−1; first array element0xffff; count0; no diagnostic |
| Null output or count pointer | Status−1; both mapped output/count guards remain untouched |
| Negative skip | Reach actual diagnostic; fixture stops before inventing its handling or return |

The missing-trailer error writes its first sentinel even when capacity is zero. The control deliberately retains a mapped first element and checks this behavior; it does not infer a safe zero-byte caller allocation. All normal completions check saved registers, PR, stack, serialized/table input immutability and output/count guards.

The first independent verifier incorrectly expected index48 to reach a diagnostic, borrowing the earlier single-hop accessor's behavior. Its [failure log](../../outputs/rea-name-trailer-values-2026-10-22/initial-verifier-failure.log) and original source remain retained. [Verifier v2](../../work/verify_rea_name_trailer_values_v2.py) checks this accessor's actual−1/sentinel/count0 exit. The declaration, original engine/adapter, complete1328-entry report and raw trailer/window model were unchanged; no source execution was rerun to fit the correction.

## Remaining mapped caller and evidence

The [static caller boundary](../../outputs/rea-name-trailer-values-2026-10-22/caller-mapping-boundary.json) identifies caller2,483,824, its100-element requests to this accessor and value mapper2,136,976 → range mapper2,136,228. The caller code compares mapped values with−1 and the last kept value. Its full range/cache/global-table path has not been executed here; mapped/deduplicated public output must not be inferred from the internal list alone. The current range-mapper capture is partial. Next obtain independently associated runtime range/table inputs and full needed callee coverage, rather than hooking the desired mapped answer or assuming a cache hit.

Retained REA captures cover all **830 executed instruction offsets**, with **13,028 checked byte rows** and **109 structured/raw branch checks**. All91 used PC-relative literal reads are calculated from raw instructions and paired-source checked. Two literal ranges at2,395,288 and2,395,296 lie outside the selected capture bytes and retain that separate raw-source provenance. Fresh focused REA calls succeeded; the older rejected helper read was not repeated.

The [adapter](../../work/rea_name_trailer_values.py), [audit](../../work/rea_name_trailer_values_audit.py), [declaration](../../outputs/rea-name-trailer-values-2026-10-22/declaration.json), [controls](../../outputs/rea-name-trailer-values-2026-10-22/controls.log) and [observation comparisons](../../outputs/rea-name-trailer-values-2026-10-22/observation-control.json) preserve scope and runtime boundaries. Both original images, frozen engine/readers, saved candidates and production writer remain unchanged. Source ISOs and protected reserves were not opened for this study; no POI interpretation was added.

Reproduce from the repository root into new paths:

```sh
PYTHONPATH=work python3 work/rea_name_trailer_values_audit.py NEW_REPORT.json
PYTHONPATH=work python3 work/verify_rea_name_trailer_values_v2.py NEW_REPORT.json NEW_VERIFICATION.json
PYTHONPATH=work python3 -m unittest work/test_rea_name_trailer_values_v2.py -v
```

This adds internal trailer interpretation to [single-hop references](REA-NAME-TAG-REFERENCES.md), [cache field/pointer production](REA-RENAME-CACHE-METADATA.md) and [complete fixed-rename search](REA-RENAME-SEARCH-VALIDATION.md). Continue the mapped caller/table provenance and remaining dictionary/key/MMI/opaque ledger, then allocation/integrity, a separate derived image and both-viewer readback. Independent routing/compiler inputs and stored quantity generation remain the main new-road gaps; Phases1–5 are incomplete,6gated,7parked and hardware validation deferred.
