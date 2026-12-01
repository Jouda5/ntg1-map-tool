# Consumer-backed non-POI MMI storage

October 22, 2026. V40 implements a canonical MMI serializer using the verified ZE eligibility and ordered-scanner contracts. Independent reconstruction matches **all 29,936 MMI bytes across twelve exposed source cases**, covering 2,590 names, 451 trees, 3,759 nodes and 2,815 leaves. The exact saved Vatican rename preserves all 70 supplied-prefix memberships, first eligible names, containing anchors and complete MMI bytes. A separate unchanged-member adapter also reproduces Vatican's 11,540 bytes and Monaco's 81,544 bytes exactly.

This removes the old four-model consensus from the supported storage implementation. It does not generate arbitrary tree topology or admit a changed member/image. The main new-road quantity and relationship-generation requirements remain open in the [implementation plan](IMPLEMENTATION-PLAN.md).

## Implemented contract

The [serializer](../../work/mmi_storage_v40.py) derives framing, counts, region addresses, alignment, packed parent storage, FBB markers and body lengths, child byte distances, leaf anchors, auxiliary offsets and terminal/count fields. Public recipes contain no stored leaf values or physical source offsets. The [contract](../../work/mmi-storage-contract-v40.json) declares the exact supported scope.

Leaf generation uses [actual catalog low-byte type equality and one-hop bit5 endpoint substitution before terminating ancestry](REA-MMI-ELIGIBILITY.md). It finds the earliest eligible raw-prefix name, chooses its containing sixteen-record block, and requires the [actual default ordered-scanner model](REA-NAME-SCANNER.md) to reach that same name from the block start. An order stop, missing match or nonterminating relevant ancestry refuses. Arbitrary unordered prefix membership is insufficient.

Auxiliary rows use the [verified low24 byte-offset projection](REA-MMI-LOOKUP-CONSUMER.md). Bit23 remains part of the address; the supplied upper byte remains unassigned metadata. Every generated offset, including the terminal boundary, must be aligned and below `2^24`. The canonical terminal upper byte is zero. This replaces the old serializer's low30 assumption without inventing meanings for the high byte or raw value words.

The admitted recipe domain is non-POI ZE groups10/11, catalog codes, the actual sixteen-record anchor layout and NUL-free public-reader text up to223 bytes, under either of the two pinned firmware identities/default collation profiles. Other text/profile domains refuse. Empty/absent auxiliary-table distinctions have synthetic coverage; empty MMI is not a new source-backed optional-section claim.

The following remain supplied: text/order/class/bit5/tag fields, parent targets and upper six bits, reserved header word, group/root selection, physical prefix topology, sibling flags, node widths, auxiliary names/high bytes and raw value words. Storage generation from these fields does not establish how an offline compiler chooses them.

## Independent verification and reuse

The [independent raw implementation](../../work/verify_mmi_storage_v40.py) imports neither the new producer nor the REA eligibility, scanner or collation models. It separately expresses the predicate, default weight ordering, periodic/order stops, breadth-first topology ownership and complete physical serialization. Both implementations independently extract equivalent recipes and reproduce complete source bytes under both pinned images.

The [frozen declaration](../../outputs/mmi-storage-v40/declaration-v2.json) reuses exactly the twelve already exposed v38 sources. The [source report](../../outputs/mmi-storage-v40/source-trial-v2/report.json) compares every leaf's membership, first name and stored anchor with the retained original predicate executions, and its scan-start/result with the retained actual FBB-to-scanner executions. All 2,815 agree, including EE04's discriminating first name420. No new original-instruction matrix, source ISO, POI body or unseen reserve was opened.

The [complete independent verifier](../../work/verify_mmi_storage_v40_audit_v2.py) reconstructs the full source results, stored recipes and emitted sections; checks the exact old/new rename and unchanged metadata; and independently walks both whole-member frames. Its [result](../../outputs/mmi-storage-v40/independent-verification.json) records zero errors. Prior native/raw source audits remain evidence for the source bytes; a new native Swift serializer is not claimed here.

The first audit trial failed before completing its first source case because its witness check compared a stored anchor ordinal with an encoded scan-start record ID. Original FBB returns `anchor * 16` in the ID. The [failure log](../../outputs/mmi-storage-v40/source-trial.log), original declaration and initial audit/verifier remain unchanged. The [correction](../../outputs/mmi-storage-v40/initial-audit-correction.json) changes only those witness comparisons in separately named v2 audit/verifier files. The producer, independent serializer and inputs were unchanged; the completed result uses the separately frozen v2 declaration.

## Member adapter and exact-edit boundary

The [new adapter](../../work/member_repacker_v40.py) adds generated MMI storage to the existing unchanged-only member parser. Its inventory explicitly records supplied fields, unassigned reserved/index/value subspans and upper parent bits. Both complete source members remain byte-identical. The inherited public writer rejects an actual same-size MMI mutation and a changed expected size; production writer behavior is unchanged.

For the exact saved v31 baseline/edit, the generated MMI remains identical to the source MMI. All 70 leaf memberships and first-ID/anchor results remain identical under both firmware profiles. This composes with the already completed [physical search](REA-RENAME-SEARCH-VALIDATION.md), [cache metadata](REA-RENAME-CACHE-METADATA.md), [single-hop references](REA-NAME-TAG-REFERENCES.md) and [source-backed mapped associations](REA-NAME-MAPPED-TRAILERS.md). This storage audit does not broaden their query/runtime domains or independently prove all edited search behavior.

The [MMI dependency update](../../outputs/mmi-storage-v40/rename-dependency-update.json) records the closed storage dependencies and the remaining supplied/unassigned fields separately. Unchanged storage alone does not prove that every possible consumer is independent of changed text.

**Next:** consolidate the exact-edit affected-field ledger, identify each remaining dictionary/key/opaque relocation dependency, then establish the required allocation/integrity contract. New tree construction is needed only when an operation actually changes its topology. A separate derived image and both-viewer validation remain later gates; hardware acceptance remains deferred. All four unfinished v39 files and previous snapshots remain intact.

## Checks

The [focused log](../../outputs/mmi-storage-v40/focused-tests.log) records **54 passing tests**, including14 new serializer controls and the existing eligibility/scanner/auxiliary/member contracts. Six additional [report tests](../../outputs/mmi-storage-v40/report-controls.log) pass, including **14 corrupted-report/output refusals**. Controls cover exact type versus even-class grouping, deep ancestry, endpoint bit5 versus tag targets, order-stop rejection, anchor/width boundaries, branch origin, high-byte preservation, bit23/24-bit limits, malformed topology, edit membership changes, false export claims and altered source output/recipes.

```sh
PYTHONPATH=work python3 -m unittest work/test_mmi_storage_v40.py work/test_mmi_storage_v40_audit.py -v
PYTHONPATH=work python3 work/verify_mmi_storage_v40_audit_v2.py outputs/mmi-storage-v40/declaration-v2.json outputs/mmi-storage-v40/source-trial-v2 /tmp/mmi-v40-verification-new.json
```

Choose an unused verification output. The [study manifest](../../outputs/mmi-storage-v40/manifest.json) binds code, declarations, retained failures, source identities, outputs and checks. No changed map image or phase exit follows from this milestone.
