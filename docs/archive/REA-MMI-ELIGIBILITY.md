# Actual ZE class and parent eligibility

October 21, 2026. Original firmware now resolves two ambiguities left by the [v38 source models](STREET-MMI-CLASS-ELIGIBILITY.md): **catalog class low-byte equality**, rather than low-two-bit grouping, and **an unrestricted terminating parent walk**, rather than a two-edge limit. Both endpoints first receive a single parent substitution when their ZE row's low-byte bit 0x20 is set. That substitution is not terminal tag-chain normalization.

The [field operation](../../work/rea_mmi_lookup_fbb_fields.py) executes actual ZE predicate **3,330,288**, its class readers and its complete ancestry predicate. The non-POI ZE branch is selected by encoded kind `0x80000000`. Only context materialization and lock/epoch serialization are supplied as hooks. No class, parent, predicate result or traversal decision is replaced. The mapping remains conditional on `runtime = decoded offset + 0x0c002000`.

## Serialized field operation

| Source association | Actual use |
|---|---|
| ZE-NAMEN word table from framed +40; count at +60 | Two bytes per name: catalog ordinal in the high byte and flags in the low byte |
| ZE-NAMEN catalog count/pointer at +88/+92 | Reads the ordinal's u16 catalog row; the derived type is its **low byte** |
| Absent catalog | Derived type is the source ordinal byte's low nibble |
| ZE-NAMEN-MMI count/pointer at +24/+28 | Three-byte parent rows, projected to low18; `0x3ffff` is the terminating sentinel |
| Source ZE flags bit 0x20 | Replace candidate/root with its immediate parent once before ancestry comparison |

Predicate 3,330,288 first requires the derived type to equal the requested group. With hierarchy disabled it returns that type decision. With hierarchy enabled, the normalized candidate must equal the normalized root or reach it through repeated low18 MMI parents before the sentinel. Source callers are responsible for the admitted IDs and initialized context. Cycles without a matching root are outside the terminating domain and hit the harness instruction limit; they are not silently treated as false.

The real class chain is **2,486,826 → 2,486,618 → 2,486,248**. The ancestry chain is **2,476,978 → 2,477,294 → 2,476,504**, with original lower row readers. Tests distinguish class codes 8, 10 and 14 for group 10, catalog low-byte versus fallback behavior, three- and seven-edge ancestors, one-hop versus terminal substitution, unrelated roots, upper parent bits, hierarchy-disabled calls and nonterminating cycles. Bit 0x20 is explicitly independent of tag-presence bit 0x40.

The [field audit](../../outputs/rea-mmi-lookup-2026-10-21/fbb/fields-audit.json) retains **22,524 bounded cases**, with **442 dynamically visited original instruction offsets**, paired source spans and byte-checked REA captures. Ten focused tests pass in the [integrated log](../../outputs/rea-path-quantity-validation-2026-10-21/integrated-controls.log). The field model was frozen before source body scoring.

## Replay of the twelve exposed v38 cases

The [source declaration](../../outputs/rea-mmi-lookup-2026-10-21/fbb/source-replay-selection.json) retains exactly all twelve earlier cases, including the SI04 failures and already consumed HR0O/EE04 reserves. They are now reused discovery material. Original extracted ZE/MMI section hashes, earlier input/report bindings and the frozen predicate are checked. No new reserve, original ISO or POI section is opened.

The [complete replay](../../outputs/rea-mmi-lookup-2026-10-21/fbb/source-replay.json) matches **2,815/2,815 leaf anchors**, with zero failures or unknowns. It checks actual first eligible IDs, not only their containing anchors: **21,385 original predicate executions** verify the ordered decisions within the retained raw-prefix screen.

One earlier first-name ambiguity is resolved in **EE04**, tree byte **1563**, node byte **12**, group **10**, root **419**, prefix byte `56`. The actual predicate first admits name **420**; the earlier even-class variants admitted **419**. Both names lie under anchor **26**, so anchor equality alone concealed the difference. The exact type rule agrees with the earlier `two10` variants here; original execution, rather than this source example alone, establishes the unbounded parent walk and one-hop normalization.

## Remaining search/edit gate

This closes the class/depth predicate question under its stated context contract. This predicate replay still supplies leaf roots/groups/prefixes and uses the earlier decoded text/order and raw-prefix screen. A separate follow-up now establishes [actual FBB anchor/prefix traversal](REA-FBB-TRAVERSAL.md) on all 451 retained trees, with source selection/queries supplied. The full vendor text scanner, tree generation, folding/sort rules, upper parent bits, relocation and changed-name dependencies remain open. The diagnostic-selected POI branch at 3,330,412 was excluded before data access or semantic analysis.

The [auxiliary key lookup](REA-MMI-LOOKUP-CONSUMER.md) and this predicate supply separate search dependencies. R4 must next connect actual FBB traversal/text matching to the changed-name operation, then finish metadata and container dependencies with R6. The public writer continues to refuse changed members; no Phase 4/5 exit or rename export follows from this predicate alone.

```sh
PYTHONPATH=work python3 -m unittest work/rea_mmi_lookup_fbb_fields_tests.py -v
PYTHONPATH=work python3 work/rea_mmi_lookup_fbb_fields_audit.py /tmp/rea-ze-field-audit.json
PYTHONPATH=work python3 work/rea_mmi_lookup_fbb_source.py /tmp/rea-ze-source-replay.json
```

Choose unused output paths; the audit and replay preserve existing results.
