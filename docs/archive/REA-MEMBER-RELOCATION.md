# Exact-rename member ledger and original section readback

October 22, 2026. The saved Vatican source, literal-only baseline and fixed rename now have a complete independently checked member byte ledger. Original firmware section-finder execution locates the expected frames in all three layouts, including every moved section. Its returned street pointer also supplies the original ZE header slice and public name reader: all48 names read correctly in both software images, first under namespace1 and then under the actual member ID **2904**.

This establishes bounded generic-finder/header/text behavior on supplied complete member buffers. It does **not** establish the actual detailed-member loader caller, allocation/lifetime, later integrity validation or changed-image admission. The [dependency decisions](../../outputs/rea-member-relocation-2026-10-22/dependency-decisions.json) consolidate what the accumulated rename evidence establishes and name those remaining gates. The [implementation plan](IMPLEMENTATION-PLAN.md) retains the main new-road foundations and all incomplete phase exits.

## Complete byte ledger

The [ledger builder](../../work/rename_dependency_ledger_v41.py) constructs candidates only in memory from the admitted saved source and exact v31 ZE sections. It compares complete candidate hashes with the frozen v31 results, independently rechecks generated street storage, and accounts for every section and all194 legacy nonstreet opaque spans /5,682 bytes. The [raw verifier](../../work/verify_rename_member_relocation_v41.py) imports neither the builder nor its relocation helper and independently assembles and walks all three layouts.

| Layout | Member bytes | ZE bytes | Generated / supplied ZE storage |
|---|---:|---:|---:|
| Original | 11,540 | 3,364 | Source |
| Baseline | 12,124 | 3,948 | 3,940 /8 |
| Edited | 12,136 | 3,960 | 3,952 /8 |

| Moved section | Original offset | Baseline | Edited |
|---|---:|---:|---:|
| ZE-NAMEN-MMI | 6,848 | 7,432 | 7,444 |
| HAUSNUMMERN | 7,308 | 7,892 | 7,904 |
| LOCAL POIS | 7,512 | 8,096 | 8,108 |
| RASTERINFOS | 11,484 | 12,068 | 12,080 |

Every unselected section remains byte-identical. The ledger includes source/generated street header fields and the complete generated/supplied street span partition, rather than only a list of differing bytes. The194-span partition is the retained historical ownership boundary; some fields within it now have consumer-backed storage contracts, including [v40 MMI](STREET-MMI-STORAGE.md). It is not a count of wholly unknown bytes or a new production coverage total. Existing POI bytes are copied/hashed opaquely; no new POI interpretation is performed.

## Original generic finder

[Entry2,400,946](../../work/rea_member_section_finder.py) receives a buffer, signed length, NUL-terminated label and optional payload-length output. It executes the original string-length routine652316, label comparator2006992, ASCII case conversion2010760 and big-endian u32 reader2394862. No returned pointer, size, comparison or byte-order result is supplied by a hook.

The query must contain1–16 bytes. Comparison folds only ASCII lowercase. A matching label must then contain only spaces or NUL through its16-byte field. The physical first match wins; success returns its **frame start**, with payload size excluding the20-byte frame. The routine advances using serialized payload size plus20. The optional length output is cleared before early argument failures.

This differs from a generic strict validator: short trailing fragments are ignored, and a synthetic positive payload size `0x7fffffff` wraps the signed extent calculation and returns a pointer despite missing payload bytes. Matching nonpositive sizes and ordinary overruns take distinct diagnostic paths. Those synthetic controls model only the logging service; the parser's decisions and subsequent instructions remain original. Changing the logger's return does not change the result. Missing retained memory is a fixture refusal, not an invented firmware error return.

The [operation audit](../../outputs/rea-member-relocation-2026-10-22/finder-operation.json) retains840 completed entries plus two expected missing-memory refusals across15 tests. All202 visited offsets have byte-checked evidence;442 retained instruction/data rows and29 raw/structured branches are checked. Literal pools and unrelated rows within capture windows are not treated as executable entries. The integer engine remains unchanged; a local observer records the true instruction PC, including delay slots.

The [frozen member trial](../../outputs/rea-member-relocation-2026-10-22/source-trial/report.json) runs108 finder entries:18 declared label/case/miss queries ×3 layouts ×2 images. Every pointer and payload size agrees with the independent raw iterator. The verifier reconstructs the **exact unique member-read footprint** for each call; all reads lie in20-byte frame headers and none in section payloads. All173 source-executed finder offsets and their four used literal reads have retained paired-byte provenance.

The helper has established global-database callers. This trial does not prove that a detailed-member loader uses that helper, or execute the caller which publishes ZE/MMI pointers into the runtime collection. That association is a concrete remaining investigation.

## Original whole-buffer text composition

The [first bridge](../../work/rea_rename_member_readback.py) passes the pointer from original finder execution to the original ZE header slice2131410…2131598 in an equivalent full-member mapping, then executes the original public reader. The header computes anchor/word/dictionary/stream/catalog pointers into that member. The reader's separate fixture buffers are no longer the source of those header-derived pointers.

The initial trial passes288 public reader entries and six header slices under the existing initialized namespace1 fixture. A separately [declared physical trial](../../outputs/rea-member-relocation-2026-10-22/physical-declaration.json) derives member ID2904 from the unchanged XAC header+76, executes the original namespace header store, and reads all288 names again with actual encoded inputs `0x8b580000 | index`. It reuses the108 completed finder results and byte ledger; it does not rerun them. Both complete reports remain preserved.

The [physical result](../../outputs/rea-member-relocation-2026-10-22/physical-trial/report.json) and [independent verification](../../outputs/rea-member-relocation-2026-10-22/physical-independent-verification.json) pass. All48 records retain class/bit5/tag/trailer context; baseline text equals the source, and only edited record1 changes. Actual source-header and reader member accesses stay inside ZE. The verifier checks every retained read value against its member bytes and every224-byte public output against independent raw text. All902 visited original header/reader offsets have retained byte/branch evidence.

Runtime option0 and the earlier stable owner, epoch, fresh cache and context-materialization services remain explicit. This manually composes two original operations on matching mapped buffers; it does not execute full member loading or runtime collection ownership. [Complete physical search](REA-RENAME-SEARCH-VALIDATION.md), [cache metadata](REA-RENAME-CACHE-METADATA.md), [single-hop tags](REA-NAME-TAG-REFERENCES.md) and [mapped associations](REA-NAME-MAPPED-TRAILERS.md) remain separate reused contracts with their original option/query domains.

## Remaining admission and checks

The [consolidated decisions](../../outputs/rea-member-relocation-2026-10-22/dependency-decisions.json) distinguish complete byte inventory, supported storage, observed consumer contracts and unresolved gates. Supplied reserved words, association words, parent upper bits, auxiliary high bytes/values and other legacy opaque fields do not acquire universal independence from byte equality. General topology/class/relationship generation remains separate.

Next associate the actual detailed-member loading/validation caller and section-pointer publication. Follow the required allocation/length/integrity inputs, including the836-byte copy's source extent/lifetime and later directory word32 use where relevant. Numerical remaining intervals of164/152 bytes do not establish allocation. Then implement an admitted changed container/image, independent refusal checks and both-viewer validation. Hardware acceptance stays deferred. The public mutation guard and source images remain unchanged; no changed member/image is saved here.

There are **23 passing synthetic tests** across the finder, view construction and namespace bridges, plus **seven report tests with17 corrupted-claim refusals**. These reject omitted spans/variants, altered offsets/sizes/read footprints, changed namespace/encoded IDs/text, foreign-section reads and false export/integrity/independence claims. The [study manifest](../../outputs/rea-member-relocation-2026-10-22/manifest.json) preserves declarations, complete captures, source identities, results and checks.

```sh
PYTHONPATH=work python3 -m unittest work/test_rea_member_section_finder.py work/test_rea_rename_member_readback.py work/test_rea_rename_member_readback_physical.py work/test_rename_dependency_views_v41.py work/test_rename_member_relocation_report_v41.py -v
PYTHONPATH=work python3 work/verify_rename_member_relocation_physical.py outputs/rea-member-relocation-2026-10-22/physical-declaration.json outputs/rea-member-relocation-2026-10-22/physical-trial /tmp/rename-member-verification-new.json
```

Use an unused verification output. All sources are reused discovery; no new reserve or source ISO is opened by this study.
