# Shared-list street-name identity — v53, October 5, 2026

## Subsequent source context

The [v54 audit](SHARED-LIST-LOCALITY-IDENTITY.md) now resolves all selected values in the separate locality/rule-text table. Its mapped TMC-compatible codes supply the next path/summary question, with namespace/permission semantics still unpromoted.

## Result

**Literal shared-list values are not the selected road links' ZE-NAMEN street-name IDs.** All **315 distinct physical links** from the **104 v52 pair-only conflicts** have nonempty lists, and none has even one list value in common with its actual street-name associations. Ordered, multiset and set identities all fail. **226 links have no street-name association at all.**

Every selected list value fits its member's street-name count. Numeric bounds therefore supply a concrete misleading control: they admit all 315 links despite zero own-link intersections. No shift, modulo, alternative ID convention or metadata meaning was fitted after the result. The hypothesis is rejected; the result supplies no bit-8 generator or travel-permission rule.

## Declared scope and evidence

The [pre-discovery declaration](../../work/shared-list-names-selection-v53.json) freezes **3,722 bindings** before the complete name-association comparison. It reuses every matched v52 case and all fifteen members; it selects no new member or reserved body. [V52](LOCAL-PAIR-INPUT-DOMAINS.md) retains the original physical paths and complete raw payload/node frames.

The native capture verifies all **nine vendor MD5 payloads**, hashes each complete current member and reads its complete section framing, vector addresses and ZE-NAMEN words/associations. Python checks the same physical association inventory using the existing reader. A separate verifier directly parses the raw framed association blocks, sentinels, active name IDs and forward-descriptor addresses, independently recomputing every selected comparison and count.

Complete inventories cover **93,010 names and 590,426 association records**. Every association addresses a forward descriptor in the pinned graph. Native/Python/raw inventories and all comparisons agree. This is current source corroboration on reused cases, not fresh semantic validation. POI bodies are not interpreted.

| Check | Result |
|---|---:|
| Selected conflicts / members | 104 / 15 |
| Distinct selected physical links | 315 |
| Links with all list values within name-table bounds | 315 |
| Links with any own-name ID intersection | 0 |
| Ordered / multiset / set equality | 0 / 0 / 0 |
| Links with no associated street name | 226 |
| Cases where every link's list equals its own names | 0 |

**753 full-suite Python tests pass**, including six comparison controls. Existing native source capture, independent raw records and count verification are substantive source checks; no new native synthetic semantic rule is claimed. The [final evidence ledger](../../work/shared-list-names-v53-evidence.json) binds the declaration, inherited evidence, code, native reports, complete comparison report, verification and logs.

## Reproduction

Use fresh output destinations; published files refuse overwriting. Replaying these reused cases is not untouched validation.

```sh
swiftc -parse-as-library -swift-version 5 -O -module-cache-path work/swift-cache-parity explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Names.swift explorer/Sources/Costs.swift work/SharedListNamesSourceV53.swift -o work/ntg-shared-list-names-v53-source-replay
work/ntg-shared-list-names-v53-source-replay mbndvdca-entg1v19_valid.iso work/shared-list-names-selection-v53.json outputs/shared-list-names-v53-replay/native
python3 work/shared_list_names_probe_v53.py mbndvdca-entg1v19_valid.iso work/shared-list-names-selection-v53.json outputs/shared-list-names-v53-replay/native outputs/shared-list-names-v53-replay/report.json
python3 work/verify_shared_list_names_v53.py mbndvdca-entg1v19_valid.iso work/shared-list-names-selection-v53.json outputs/shared-list-names-v53-replay/native outputs/shared-list-names-v53-replay/report.json outputs/shared-list-names-v53-replay/verification.json
python3 -m unittest discover -s work -p 'test_*.py'
```

## Next source question

The separate [ZF-NAMEN table](LOCALITY-NAMES.md) contains locality **and rule text**, with its own record IDs and an explicitly matched global ZF-TOKEN dictionary. Investigate literal references into that actual table next, preserving complete class/text records and every out-of-bounds or unsupported case. A numeric match alone cannot establish the namespace or rule execution. Declare the interpretation and controls before comparison, use raw/native records, and retain this rejected ZE-NAMEN branch unchanged.

This investigation remains Phase 2 input decoding. It does not reopen name/search generation, POIs, list-equality sweeps, FE escapes or cost fitting. Relationship applicability, occupancy, widths, ordering/multiplicity, remaining controls, travel semantics and controlled new-graph generation remain incomplete. Apps, production writer and source ISO are unchanged; export remains refused.
