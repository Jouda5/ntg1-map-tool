# Actual FBB anchor and next-character traversal

October 21, 2026. Original firmware now executes the complete FBB character traversal, including its real sibling expander, first-anchor descent, encoded-ID helpers and memset/fill callees. It agrees with the independent retained grammar on **451 source trees / 3,759 nodes**, returning all **2,815 leaf anchors** and **1,395 proper-prefix bitsets**. This establishes the tree/anchor boundary. A leaf can return before the remaining query suffix is tested; the downstream name scanner still determines the actual text match.

The [implementation](../../work/rea_fbb_traversal.py), [thirteen tests](../../work/rea_fbb_traversal_tests.py), [synthetic audit](../../outputs/rea-fbb-traversal-2026-10-21/operation-report.json) and [source replay](../../outputs/rea-fbb-traversal-2026-10-21/source-report.json) are isolated research artifacts. They do not change production MMI models, names or writer admission. The [declaration](../../outputs/rea-fbb-traversal-2026-10-21/declaration.json) states the synthetic operation scope; the separate [source declaration](../../outputs/rea-fbb-traversal-2026-10-21/source-declaration.json) freezes the operation before new source scoring.

## Real caller and complete operation

Offsets are decoded-file offsets with the same conditional runtime mapping `file + 0x0c002000`.

| Entry / caller | Established use |
|---|---|
| **3,332,472 → 3,329,124** | Actual name-lookup caller invokes the FBB operation; literal at 3,332,732 identifies its entry |
| **3,329,124** | Query string, selected raw tree body, output bitset, bitset byte extent and stack fifth argument pointing to an encoded ID |
| **3,328,688** | Expands one sibling list into 256 byte types and 256 u32 values/pointers |
| **3,328,466** | Descends through the first physical node/child until a leaf and returns its value shifted left four |
| **2,395,360 / 2,395,304** | Preserve the encoded namespace/section bits and project the new numeric index |
| **651,444 → 666,020** | Original memset/fill implementation clears the bitset and temporary tables |

The existing section-context builder supplies the MMI FBB pointer/extent at context+72/+76. The captured outer caller parses the FBB envelope, selects a root/group and invokes this routine on a selected body. The standalone harness supplies that tree choice and query; it does not execute the complete outer selection or initialization. Source replay selects exact `FBB1` bodies from the unchanged independently audited MMI envelope, preserving every physical tree and its root/group.

On entry the routine clears the encoded ID's index while preserving its namespace/section bits. Within the admitted nonnegative extent domain, it requires **at least 32 bitset bytes**; smaller extents return **−2** before clearing or traversing the output. The source compares signed32 `extent*8` against 255. The harness admits extents 0…128; this is a harness bound, not a firmware maximum or a complete overflow contract.

For each sibling, the expander indexes a table by the **unsigned character byte**. A branch has type −1 and points to `node_start + 2 + value`; a leaf has type **1** or **2** according to control bit 5. Bit 6 distinguishes branches/leaves and bit 7 terminates the sibling list. Value decoding starts with control low4, then reads up to three seven-bit extension bytes when bit 4 is set. Thus the actual consumer supports two through five total node bytes, including nonminimal widths. The older source grammar admitted only two/three-byte nodes and leaf type1; the wider forms and type2 are established here with synthetic original-instruction controls, not promoted as observed source content.

The operation has three successful/failed query outcomes:

- **Missing character:** return −1, leaving the encoded index zero and the cleared bitset unchanged.
- **Branch:** consume that query byte and repeat on the selected child list.
- **Leaf:** return its type, 1 or 2, and encode its numeric value shifted left four. **The remaining query suffix is not read.**

When the query reaches its terminal NUL at a sibling list, return **0**, set one bit for every present immediate character (`byte/8`, bit `byte%8`), and encode the first physical descendant's leaf anchor. This supplies a next-character set and a scan-start boundary; it does not imply a unique matching name. Duplicate sibling characters overwrite earlier lookup-table entries, while the empty-prefix fallback follows the first physical node. Tests deliberately distinguish these two behaviors; no canonical duplicate policy is inferred.

## Independent source validation

Exactly the twelve previously exposed v38 members are replayed. SI04/IR0L and consumed HR0O/EE04 reserves remain reused discovery material. The original extracted MMI section hashes are checked against both the prior replay and frozen v38 evidence. No new reserve, original ISO or POI data is opened.

For every tree, the fixed query set contains each complete leaf prefix, the same prefix followed by byte `23`, and every distinct proper prefix including empty. Expectations come from unchanged prior v34 structural nodes and their physical child/prefix paths, not the new traversal model. All **7,025 queries** agree in both images: **14,050 original entry executions**, zero mismatches or unsupported NUL queries. The 2,815 suffix controls return the same leaf outcomes; the 1,395 proper-prefix controls reproduce exact bitsets and first anchors.

Six retained REA captures contain **864 independently checked row byte strings** and **74 checked structured relative branches**. Every one of the **405 source-replay instruction offsets** has retained byte evidence. Raw 12-bit branch arithmetic is authoritative; Rizin's previously identified incorrect textual long-branch destinations are not used. All successful callees execute original instructions; only diagnostic exits refuse via a hook. Saved registers, SP/PR, output canaries and unchanged tree/query buffers are checked.

Thirteen focused tests pass, with **1,104 successful paired entry runs** plus explicit malformed/truncated refusals. They cover all nonzero character bytes, NUL in a prefix bitset, both leaf types, missing characters, early leaf returns, first-descendant fallback, duplicate siblings, all value-width boundaries, nonminimal extended branches, encoded-ID projection and the minimum bitset extent. The initial test caught a reversed guard interpretation: the [preserved failure](../../outputs/rea-fbb-traversal-2026-10-21/initial-guard-failure.log) and [correction](../../outputs/rea-fbb-traversal-2026-10-21/guard-correction.json) record the exact literal and branch. The operation was corrected and frozen before source replay; no source cohort or geometry model was changed.

## Next dependency

Follow-up: [the actual record producer/default scanner](REA-NAME-SCANNER.md) now supplies original-decoded text and returned IDs for all 7,025 retained queries. The earlier unresolved scanner boundary below is closed for its declared default runtime; enclosing lookup and edited search/bitset dependencies remain the current work.

The captured caller invokes **3,330,784 at call 3,333,030** after receiving the anchor. That scanner calls actual record reader **2,481,720** and query/name comparator **2,434,904**, and invokes the already established ZE predicate **3,330,288** for the ZE namespace. Caller 3,333,078 separately invokes the post-filter at 3,331,392. These are actual call associations; their full text-decoding/folding/iteration behavior is not yet modeled.

Next complete that non-POI record/text scanner with original readers and compare actual returned name IDs. Keep tree selection, root/group generation, folding/sort dependencies, upper metadata, changed-name tree construction and R6 relocation/container work explicit. Do not treat leaf-anchor agreement as a complete name match or permission to preserve search fields after a rename. R4 and the phase exits remain open.

```sh
PYTHONPATH=work python3 -m unittest work/rea_fbb_traversal_tests.py -v
PYTHONPATH=work python3 work/rea_fbb_traversal_audit.py /tmp/rea-fbb-operation.json
PYTHONPATH=work python3 work/rea_fbb_traversal_source.py /tmp/rea-fbb-source.json
```

Use unused output paths. The audits preserve existing results. The source replay's frozen operation bindings must remain identical; later changes require a separately declared trial.
