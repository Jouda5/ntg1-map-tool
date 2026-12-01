# Local reference endpoint groups — analysis 0.15

October 4 Phase 2 v45: [short-record multiplicity checks](LOCAL-SHORT-MULTIPLICITY.md) retain five source-checked bidirectional one/two groups. Endpoint-compatible opposite records are not necessarily individual semantic partners; do not impose one-to-one reversal. All tested field-reflection rules remain incomplete.

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

**Analysis 0.16 update:** [LOCAL-PATH-SUMMARIES.md](LOCAL-PATH-SUMMARIES.md) uses these tags to reconstruct topology-forced interior paths, test the longer-record values against ground distances and identify a two-bit path-attribute consistency rule. Distance failures and branching cases remain explicit.

Detailed local-reference tails have two ordered groups associated with the stored link ends. The payload mode records which groups are present. Short records carry an explicit source-end bit; the target word carries an inverted end selector. Longer records' source ends can be recovered from reciprocal references. This resolves another storage rule needed by an encoder, while the relationships' routing purpose remains unknown.

## Observed rules

`from` and `to` refer to the existing forward descriptor's stored graph orientation. They do not mean permitted driving direction.

| Field | Observed endpoint-group interpretation |
|---|---|
| Local payload mode bit 0 | A `from` group is present |
| Local payload mode bit 1 | A `to` group is present |
| Record order | All `to` records precede all `from` records; preserve order within each group |
| Short-record control bit 5 | Source end: 0 = `from`, 1 = `to` |
| Target word bit 0, both widths | Target end: 0 = `to`, 1 = `from` |
| Longer-record source end | Invert the target low bit of same-width reciprocal records pointing back to the source descriptor; all must agree |

Thus modes 1, 2 and 3 contain respectively the `from` group, the `to` group, or both. A group marked present is nonempty. This applies only to detailed `_1.xac` tails, not higher-level quantity suffixes. A mode-0 payload has no such list and is outside the endpoint API.

For short records A → B, a compatible reciprocal B → A must swap both source and target endpoint tags. Multiple records may meet that test; they are counted and retained separately. For longer records, no control/prefix bit perfectly predicts the source end in the discovery sample. The implementation uses reciprocal context rather than inventing an equivalent of the short-form bit-5 rule. If that context is absent or ambiguous, it leaves endpoint annotations unavailable and adds a diagnostic, retaining the decoded addresses and raw data.

The stored-end labels have empirical graph support, not a vendor declaration: among 5,294 short references whose links share any graph node in the discovery sample, 5,100 select the same node. The fresh/regression audit finds 10,380 such coincidences among 10,736 shared-node pairs. The exceptions are retained. Most local references do not connect links sharing a node at all. Endpoint labels must therefore not be treated as proof of direct turns, legal maneuvers or coincident junctions.

## Independent evidence and scope

The Python discovery probe indexes references by their source and target forward-descriptor byte addresses. Every one of the **159,728 records** in the existing 19-tile fixture set has a reciprocal reference. All **74,966 short records** have compatible endpoint tags. All **84,762 longer records** have a unique source-end assignment from same-width reciprocal target tags.

Rather than merely reconstructing a mode mask, the Python endpoint probe enumerates every possible split into an initial `to` group and a final `from` group. Exactly one split satisfies the source tags and original mode for each of **92,282 tails**.

A separate Swift audit uses the actual detailed geometry loader on **48 fresh tiles plus CZ00, NL01 and FI01 regressions**. Fresh tiles are sorted detailed-member indices congruent to 37 modulo 61, excluding all 19 discovery tiles; they also differ from the previous analysis's modulo-17 sample.

| Coverage | Tails | Short records | Longer records | Total records |
|---|---:|---:|---:|---:|
| Python discovery, 19 tiles | 92,282 | 74,966 | 84,762 | 159,728 |
| Swift fresh tiles only, 48 tiles | 200,541 | 108,629 | 196,510 | 305,139 |
| Swift fresh + regression, 51 tiles | 217,976 | 125,562 | 211,348 | 336,910 |

Every Swift tail passes endpoint ordering, mode regeneration and unchanged raw-tail encoding. Every referenced target is an accepted forward geometry edge; compatible reciprocal annotations swap both ends. The audit requires complete matched-link counts and no omitted blocks. There are **zero errors**. The 51-tile totals include 279,360 records with one compatible reciprocal and 57,550 with two. This is sample coverage, not a whole-disc endpoint audit. Regression tiles overlap the discovery sample and must not be counted as fresh evidence.

Endpoint reciprocity does not imply that two records have identical remaining fields. In the discovery sample, only 81,462 of 84,730 longer records with a unique reciprocal have the same three prefix values as their reciprocal. Those differences are evidence against blindly copying a relationship's full record to its reverse.

## Decoder and inverse primitive

Detailed geometry JSON exports now add `endpointSelection` to each successfully resolved `attributeDecoding.localReferences` record:

```json
{
  "source": "from",
  "target": "to",
  "compatibleReciprocalRecords": 2
}
```

`LocalLinkTail.endpointSelections` requires same-address-pair reciprocal context supplied by the caller. `LocalLinkTail.modeForEndpoints` regenerates modes 1–3 from an already chosen, correctly ordered sequence of source ends. It rejects empty lists and interleaved/reversed groups. The existing inverse encoder preserves the raw control/prefix fields; annotations do not change encoded bytes. Relocation discards derived endpoint evidence so it must be revalidated against the new targets.

Regression tests cover both groups, all three modes, duplicate compatible reciprocals, wrong endpoint tags, different-width records, ambiguous/missing reciprocal evidence, invalid low bits, mode disagreement and invalid group order. Geometry integration tests check successful annotations and preservation of resolved addresses when endpoint annotation fails. These primitives return data only; they do not modify the source image.

## Remaining encoder blockers and next experiment

This identifies group occupancy and endpoint tags, not when a new road relationship should exist. Other control bits, the three longer-record values, applicability to hierarchy walks and class-01/class-10 block-list construction still need decoding. The earlier short-form dependency rule's 39 overinclusion cases, or 35 with its bit-5 endpoint filter, have not been resolved by this analysis. No new legal-route filter has been installed.

Next, compare the remaining control fields on records that share endpoint tags but differ in their other fields. Test any applicability rule on the retained block-list counterexamples and fresh paths. Longer-record prefix asymmetry provides a separate small set of paired fixtures for testing quantities or path-dependent information. Complete shapes, names, costs and permissions remain required before generating a replacement map database.

## Reproduction

Run from the project root:

```sh
python3 work/local_control_probe.py
python3 work/local_endpoint_probe.py
sh explorer/test-local-endpoints.sh
sh explorer/test.sh
sh explorer/build.sh
```

Derived reports are `outputs/local-control-probe-v15.json`, `outputs/local-endpoint-probe-v15.json` and `outputs/local-endpoint-validation-v15.json`. The Python probes check the fixture's nine-file verification provenance; the Swift audit opens `mbndvdca-entg1v19.iso` through normal strict admission and verifies all nine vendor MD5 files anew. Source ISOs and recovery maps remain unchanged.
