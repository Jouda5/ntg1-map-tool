# Original file-provider lookup and metadata

October 24, 2026, v49; declared October 23. This replaces the modeled application stat result from [v48](REA-NAME-FILE-LOADER.md) with the original acquisition/provider/filename-search/information path. Lower catalog iteration/information and the application block-read helper remain modeled services. Native catalog parsing, queued reads and complete lifecycle are not established.

The [paired report](../../outputs/rea-file-provider-2026-10-23/source-trial/report.json) passes **12 queries / 14 runtime calls**, all **six whole-file compositions**, **18 provider constructors** and **six post-cleanup target-name probes**. Independent checks cover complete provider/configuration bytes, metadata/output guards, service inputs/outputs, complete pool/collection bytes and raw target text. All **199 frozen execution inputs** remain unchanged. Retained REA evidence covers **3,182 executed offsets, 338 relative branches and 270 literals**; total original execution is **188,344 instructions**.

## Recovered application reference

The original provider constructor at **2,558,816** initializes its 76-byte operation table and 316-byte context. A supplied active registration then provides one lower catalog driver and a generation word. The original application helper **2,415,638** now executes, including its acquisition readiness check and original provider/context wrappers. It is no longer a result hook.

The original lookup path includes **2,919,864 → 2,557,780 → 3,537,176**. It enumerates the declared catalog and compares actual filename bytes through the original ASCII comparison/uppercase helpers. Source fixtures place the target after an unrelated entry. A separate case-folded query reaches the same record; a single-entry control with lower cursor 41 demonstrates that the returned cursor is not simply the enumeration ordinal.

For the exercised registered-file path, the original routines produce this 20-byte application reference:

| Word | Verified source/use |
|---|---|
| 0 | Provider object pointer |
| 1 | Registration generation, copied from the provider context and checked by later information queries |
| 2 | Registered lower-device slot, 0 here |
| 3 | Lower-driver cursor/reference value obtained through the original iterator accessor |
| 4 | Zero from original prefix initialization; further meaning is not established |

These are **runtime references, not new on-disc map fields**. The source reference is `[provider, 7, 0, 1, 0]`; the generation/cursor control produces `[provider, 13, 0, 41, 0]`. The original provider/context objects remain byte-exact across lookup and information calls.

Original wrapper **2,920,312**, provider information operation **2,557,196**, inner-reference builder **2,556,844** and dispatch helper **2,556,198** validate and forward that reference. The lower catalog-information service supplies logical length through the pointer forwarded by those original routines. The length is not embedded in the application reference, and this study does not recover its native on-disc parser.

## Observable failure and boundary behavior

- A missing query exhausts registered devices and returns **−102**. Its caller metadata and length outputs remain untouched, including the guard bytes. The fixture's lower end status is −154; the provider does not expose that status as its final not-found result.
- A generation mismatch returns **−101**, clears the length output and never calls lower catalog information. The supplied metadata reference and caller guards remain intact.
- A declared zero logical length is forwarded as zero. Synthetic whole-core controls then avoid allocation/block reads; this is not an empty-map admission claim.

Those error paths use the declared returning diagnostic service and stable lock services. Native abort/scheduler behavior is not inferred. The pre-matrix notes retain an initially incorrect missing-file expectation, the one-byte readiness-flag correction and explicit missing-instruction-range stops; no shared ISA change or source-scoring repair was made.

## Whole-file integration

The original stat path feeds [v48's whole-file core](REA-NAME-FILE-LOADER.md) directly. The application metadata placeholder is removed. The remaining modeled block-read service selects bytes using the actual generated device/cursor reference, rather than ignoring file identity.

All three retained member layouts—original and two in-memory reconstructions from saved ZE sections—pass in both firmware images. Original allocation, alignment, trim, ZE/MMI dispatch, internal-descriptor cleanup and subsequent name lookup remain correct. The edited target still reads `CENTRO DEL BOSCO, VIALE EXTENSION` after cleanup. Complete backing-buffer and collection predictions reuse the independently specified core contract; no changed member/container/image is emitted.

## Explicit remaining services

The fixture supplies an active registered catalog, not a native filesystem directory decoder. Its lower iterator emits catalog entries and its information method supplies filename/length properties. The original generic search, application-reference construction, validation and length forwarding execute over those inputs. Runtime locks are modeled as acquired/released. The application block-read helper at **2,413,876** remains modeled, with retained logical bytes clipped at EOF.

The registered-device producer, native catalog/extent parser and queued byte-read path remain open. In particular, no FLDB directory-word+32 meaning or 836-byte lookup-copy allocation follows from these runtime-reference fields. Full initialization, outer factory/parent, required warm/active-section paths and integrity/image gates remain explicit.

[Six operation tests](../../work/test_rea_file_provider.py) and [seven report tests](../../work/test_file_provider_report.py) pass; **36 deliberate report corruptions are refused**. Evidence: [execution declaration](../../outputs/rea-file-provider-2026-10-23/execution-contract.json), [independent verification](../../outputs/rea-file-provider-2026-10-23/source-verification.json), [operation audit](../../outputs/rea-file-provider-2026-10-23/operation-audit.json), [report controls](../../outputs/rea-file-provider-2026-10-23/report-controls.json), [preserved discovery notes](../../outputs/rea-file-provider-2026-10-23/discovery-notes.json). The [independent verifier](../../work/verify_file_provider.py) imports neither the execution harness nor the lower-service implementation.

## Next implementation work

Reuse the completed provider/stat family. Follow original block-read **2,413,876**, coordinator **2,934,520**, request wrapper **2,555,604** and request routine **3,296,232** to replace the remaining application read boundary. Resolve the actual lower catalog/extent and registration producer only as required by the controlled operation; do not reconstruct unrelated scheduler/boot paths as a new prerequisite.

Then close the remaining affected allocation/integrity dependencies before derived-image admission and both-viewer validation. Main new-road quantity/relationship generation and all phase exits remain incomplete.
