# Global group/entity associations — v68–v70, October 5, 2026

## Result

**GR and LD lists both partition the same 2,905 tile IDs, independently identified by the established neighbor directory and 5,810 XAC headers.** Member header fields +78/+80 associate each tile with its GR/LD record. Complete ordered lists can now be generated from per-tile tags without copying source membership lists. Both framed sections still reconstruct exactly: **18,288 bytes**.

This establishes source associations and scoped storage generation. New-map tag selection, LD unknown metadata, FE operands and travel permissions remain unresolved. **805 Python tests pass**, with independent native, producer and raw checks. Phase 2 is incomplete; app/production/export behavior is unchanged.

## V68: complete tile identity

The [declared audit](../../work/group-tiles-selection-v68.json) captures the complete `NACHBARN` directory and every XAC member's first 100 header bytes. The native established parser and separate raw parser agree on all **2,905 directory rows**, neighbors and **5,810 version-9 headers**, with no omissions. The GR words cover every tile exactly once. IDs are contiguous `0..2904`, so direct IDs and zero-based directory ordinals remain numerically equivalent.

| Fixed interpretation | Resolved occurrences | Unresolved | Uncovered IDs |
|---|---:|---:|---:|
| Direct | 2,905 | 0 | 0 |
| Minus one | 2,904 | 1 | 1 |
| Plus one | 2,904 | 1 | 1 |
| Byte-swapped | 144 | 2,761 | 2,761 |
| Zero-based ordinal | 2,905 | 0 | 0 |
| One-based ordinal | 2,904 | 1 | 1 |

This is an explicit source association, not unique proof of reference units or geographic group selection. [Complete source/controls](../../outputs/group-tiles-v68/verification.json), [final evidence](../../work/group-tiles-v68-evidence.json): **3,919 bindings**, **798 tests**. Native/Python freshly admit nine expected vendor MD5 payloads and current global/header bytes. Class-reserve headers are included; their class bodies and POIs are not interpreted.

## V69: FE local tile/group association stop

The [separate declaration](../../work/fe-tiles-selection-v69.json) tests thirteen fixed lookups in both byte orders on all three retained FE cases, with all twelve ordinary/optional controls from the earlier selected v42 records. Models include direct tile IDs, flattened/own-group positions, and four fixed packed group/slot layouts with both slot origins.

**Every FE prediction misses the source tile and its directory neighbors.** Some BE interpretations resolve to real but distant tiles; LE interpretations resolve none. Direct 989 resolves to `FR4M`, and 566 to `DE75`, rather than the respective NL00/DE01 source or a neighbor. Numeric bounds do not establish references.

Same/neighbor is a declared necessary screen for these local tile association candidates. It is not a universal constraint on FE execution; distant references and other meanings are not disproved. No framing, ordering or permission rule follows. Keep this finite model family stopped.

Every native/producer/raw candidate, target member and control agrees. Fresh Python verifies complete current global/NL00/DE01 hashes and all **15 previously selected node records**, including operand/control bytes. This is not another audit of the original 2,256-node storage cohort. [Complete predictions](../../outputs/fe-tiles-v69/verification.json), [final evidence](../../work/fe-tiles-v69-evidence.json): **3,931 bindings**, **801 tests**. The v42 failures and framing/incidence ambiguity remain intact.

## V70: LD layout and member-tag generation

The [separately frozen model](../../work/group-membership-selection-v70.json) explains all **38 LD records** and **2,905 unique tile occurrences**. LD offsets are record-relative; member offsets are framed XAC-header-relative.

| LD field | Established association/storage |
|---|---|
| +0 / +2 | Literal `LD` / BE u16 extent `14 + 2 × tile_count` |
| +4, BE u16 | Entity tag matching member +80 for every listed tile |
| +6, u8 | GR tag matching member +78 and the associated GR header word |
| +7, u8 | Supplied low flags; meaning unresolved |
| +8, BE u32 | Supplied word; meaning unresolved |
| +12, BE u16 | Following tile count |
| +14 onward | Ordered BE u16 tile IDs |

Both direct header associations match **5,810/5,810**. Repeated headers for each tile agree. Swapped fields match both on 676 headers; byte-swapped fields and either shifted-field control match both on zero. Every LD entity has one GR tag in this source.

Generation receives explicit per-tile `{tile_id, group_word, entity_word}` tags and per-entity low flags/u32 metadata. It checks duplicate-header consistency, deduplicates tile identities, groups tiles by tags, sorts record tags and sorts each tile list. Counts/extents/section locators and padding derive from those inputs. Independent implementations regenerate every GR/LD record and both complete sections.

All **16 GR** and **38 LD** ascending lists match. Reversal matches zero GR lists and five LD singleton lists. Empty/additional tile cases, conflicting tags, widths and padding boundaries are synthetic storage checks; new-map semantics have no untouched validation. Align-four/fixed-two padding remains source-equivalent.

Membership/order/count inputs are reduced, but tag selection and unknown LD metadata remain supplied. No country/geographic meaning is assigned to tags solely from filenames or numbers. This does not generate local turn relationships or admit a changed member/image.

[Complete fields/generation](../../outputs/group-membership-v70/verification.json), [final evidence](../../work/group-membership-v70-evidence.json): **3,943 bindings**, **805 tests**. Native v70 audits frozen captures; Python freshly verifies complete global/group bytes and every header. No new app smoke test or untouched cohort is claimed.

## Tools and reproduction

- V68: [native source](../../work/GroupTileSourceV68.swift), [predictor](../../work/group_tiles_v68.py), [raw verifier](../../work/verify_group_tiles_v68.py), [tests](../../work/test_group_tiles_v68.py).
- V69: [predictor](../../work/fe_tiles_v69.py), [native audit](../../work/FETileAuditV69.swift), [raw verifier](../../work/verify_fe_tiles_v69.py), [tests](../../work/test_fe_tiles_v69.py).
- V70: [tag/list generator and LD storage](../../work/group_membership_v70.py), [native audit](../../work/GroupMembershipAuditV70.swift), [raw verifier](../../work/verify_group_membership_v70.py), [tests](../../work/test_group_membership_v70.py).

Use fresh output/binary paths; retain frozen files.

```sh
swiftc -parse-as-library -swift-version 5 -O -module-cache-path work/swift-cache-parity work/GroupMembershipAuditV70.swift -o work/ntg-group-membership-v70-replay
work/ntg-group-membership-v70-replay work/group-membership-selection-v70.json outputs/group-tiles-v68/native.json outputs/group-membership-v70-replay-native.json
PYTHONPATH=work:webapp python3 work/verify_group_membership_v70.py mbndvdca-entg1v19_valid.iso work/group-membership-selection-v70.json outputs/group-membership-v70-replay-native.json outputs/group-membership-v70-replay-verification.json
PYTHONPATH=work:webapp python3 -m unittest test_group_tiles_v68 test_fe_tiles_v69 test_group_membership_v70
```

## Next Phase 2 question

Keep v69's local tile/group FE models stopped. The global framing inventory also identifies `FE_MIX_INFO` and `VIA-LISTE`, with no structural/semantic audit in this branch. Separately declare a literal source/framing capture before testing any operand/reference or routing meaning. Names alone establish neither.

Retain LD unknown metadata and new-map tag-selection requirements. Local applicability, controls, widths, ordering/multiplicity, incidence/FE execution and independent travel semantics still need completion. POIs remain parked, class reserves remain uninterpreted, and Phase 1 quantities stay mandatory.

## Subsequent source-context work

[V71–v73](GLOBAL-RELATION-TABLES.md) complete the MIX/VIA source capture, validate VIA physical storage and retain the failed MIX count model. The finalized descriptive projection supplies a separately testable tile/node association question. Use the current plan for priorities; this note retains the v68–v70 scope.
