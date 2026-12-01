# FLDB lookup, copy extents and completed loader evidence

October 21, 2026. The [coverage supplement](../../outputs/rea-fldb-directory-2026-10-21/coverage-supplement.json) closes the five missing REA instruction rows in the frozen [directory-loader study](REA-FLDB-DIRECTORY.md). A separate [lookup matrix](../../outputs/rea-fldb-member-lookup-2026-10-21/report-v2.json) now establishes filename selection and its actual copy boundary. Neither result admits a changed member/image or establishes the integrity meaning of directory word+32.

## Loader coverage supplement

After account usage again permitted calls, REA returned evidence `ev_fe00d07f53945e8ffa4025b519a1e2cda78dcfa19365f71cded7b4c9ba582885`. It supplies the five previously missing instructions at decoded offsets **1,257,412…1,257,420**. The [supplement verifier](../../work/rea_fldb_coverage_supplement.py) rechecks all29 original study bindings, the original independent verification, both image hashes, all17 helper instruction rows and the raw relative branch. Six focused controls include rejection of missing rows, incorrect bytes/branches, truncation and artifact mutation.

The retained loader matrix therefore has complete REA instruction coverage for its402 executed offsets. Its original nine-container /5,955-row /18-entry result is reused, without rerunning or changing the original matrix. The old partial report and two rejected tool observations remain historical evidence. Additional preview bytes outside the helper's proven code range are excluded from this supplement.

## Actual lookup and copy contract

The new [adapter](../../work/rea_fldb_member_lookup.py) executes lookup entry **1,256,316**, actual filename hash **1,256,184**, exact string comparison **651,632**, copy wrapper **651,408** and worker **665,124**. The machine's opcode semantics are unchanged and there are no returned-name, selected-row, hash, comparison or copy hooks. Initialized header/table/index bytes come from the completed original loader outputs, transferred to a fresh fixture. This is composition rather than whole loader/open/lookup lifecycle execution.

| Input or field | Observed use |
|---|---|
| R4 / R5 / R6 | Initialized container object / NUL filename query / destination |
| Object+136 /+140 | Loaded raw directory / separate filename-hash index; both must be nonzero |
| Object header+12 /+16 | Row count / byte stride; their product bounds the scan |
| Per-row hash index | Compared with the actual query hash before string comparison |
| Row+8 | Exact case-sensitive NUL filename; hash collision alone cannot select a row |
| Physical row order | First exact matching row wins, including duplicate names |
| Successful match | Calls the original copy with **836 bytes**, from the matching row start, then returns0 |
| No match | Returns−1 and leaves destination bytes unchanged |

All retained source rows have stride36. A successful request for836 bytes is therefore not a request for one source row. The full copy includes subsequent table bytes when present. The implementation maps exactly the retained table extent and no allocator slack or following archive bytes.

The [declared matrix](../../outputs/rea-fldb-member-lookup-2026-10-21/declaration.json) covers first/middle/last names, missing queries and changed-case queries in all nine source containers:37 source scenarios, plus six changed-input controls. Across both images, **86 original entries /906,992 instructions** produce:

- **58 complete operations**, including22 exact836-byte copies independently checked against retained source bytes;
- **26 stops at the actual copy entry**, where the full requested source extent is unavailable; these have no successful return or fabricated output;
- **two actual unmapped-read refusals**, from executing the last-row copy without added padding.

Four controls change only raw row word+32, using0/1/0x12345678/0xffffffff. They leave the chosen source and successful return unchanged; the new bytes pass through the real copy. Another control forces a first-row hash collision followed by two exact duplicate names: actual comparison rejects the collision and selects the first exact name. These results concern lookup/copy only. They do not establish that another operation ignores word+32 or that a writer may alter it.

Every executed instruction offset has byte-checked REA evidence in both original images, with raw relative-branch checks. The [independent verifier](../../work/verify_rea_fldb_member_lookup.py) reconstructs normalization and query selection directly from retained raw directory bytes, rebuilds changed controls separately and checks the complete declared matrix. It imports neither the lookup adapter nor its model. Its report has zero errors; separate corruption controls reject missing image results, wrong copy sources, changed output and treating a copy-boundary stop as success.

## Caller boundary and next required work

The [captured open-call site](../../outputs/rea-fldb-directory-2026-10-21/member-open-caller.rea.json) calls lookup at1,255,124 and passes an output pointer at its allocated object's+116. Static bytes after that call check its status and load the copied row's first word. This is a caller lead, not execution of its complete allocation, locks, file operations or lifetime. Later reads of the copied name buffer, member length and any integrity validator remain to be associated and executed before writer admission.

The actual836-byte copy prevents treating a successful name match as proof that a36-byte source row is sufficient for full execution. Small tables and last rows remain bounded at the declared extent. Do not add guessed slack, reinterpret following bytes as fields, revive the rejected filename-hash/checksum identity, or infer free-space allocation from this study.

## Preserved corrections

The initial execution matrix finished, but evidence finalization failed because a historical capture stored a direct Evidence record instead of an MCP wrapper (`KeyError: content`). The [v2 audit](../../work/rea_fldb_member_lookup_audit_v2.py) accepts both shapes; the original adapter, model, cases and instruction semantics are unchanged. The initial audit and failed log remain retained.

Independent verification initially compared the full retained archive prefix with the loader's32-byte normalized header; a separate saved correction selects the actual fixed header. A second correction uses a Python-version-compatible prefix slice. Both initial verifier snapshots and the correction record remain retained; the original execution report was unchanged.

Phases1–5 remain incomplete, Phase6 remains gated and Phase7 POIs remain parked. Member/image export and deferred hardware acceptance are not established here.
