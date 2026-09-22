# Geometry inputs and precision bounds — analysis 0.20

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work.

Analysis 0.21: [junction context and local costs](JUNCTION-COSTS.md) adds a separately audited partial correction for FR65/FR01, with explicit context and numerical counterexamples.

Phase 1C of the [implementation plan](IMPLEMENTATION-PLAN.md) now has a source-level inventory and concrete negative tests. The exact quantity formula remains unresolved. This analysis also finds a strong packed-pair storage candidate in node metadata; its routing meaning and ordering are not established.

## Source-level inspection

The Swift exporter opens `mbndvdca-entg1v19.iso` through normal strict admission and verifies all nine vendor MD5 files. It inspects 16 selected directional records across 11 members: all eight short-length failures, the largest absolute cost residual in each of four distinct members, three large reciprocal asymmetries, and the CZ00 control 3890 → 4014. Selection is saved in `work/geometry-input-selection-v20.json` before analysis.

The targeted members contain 411,054 decoded nodes and 446,380 matched links, with no omitted geometry. The exporter retains 1,473 raw node records around selected paths and deterministic controls (point index modulo 997 equals 13), their incident edges, section inventories, member SHA-256 hashes and absolute ISO addresses. Every exported raw node is independently reread and checked against its words and final backlink. There are 417 deterministic control nodes; six contain metadata. Additional neighboring nodes bring the exported metadata-bearing count to 30.

**None of the 15 failure/asymmetry paths has metadata words on its interior or boundary nodes.** The CZ00 control has one such node. This excludes those local metadata words as the location of hidden shape/tangent inputs for these particular failures. It does not prove that every shape is already decoded or that no other section references the graph.

The SW1X cost failure is especially small: all five interior descriptors have the one-word payload `[368]`, with no scalar, pair, list or local tail. Its interior and boundary nodes have no metadata. Thus there is no unparsed per-link extension in those five payloads to supply the missing precision. The decoder still preserves unknown meanings in the shared attribute word and other sections.

## Hidden curves cannot explain all short-length failures

For each path, use a single local plane with the established ED722 coordinate conversion and the existing 111,195 metres-per-degree candidate. Fix the longitude scale at the path's mean latitude. Unlike varying the scale separately on each edge, this is one consistent metric in which adding intermediate points cannot shorten the path between existing vertices.

| Member and descriptor pair | Stored length | Fixed-plane chord sum | Difference |
|---|---:|---:|---:|
| FR8Y 227004 ↔ 698004 | 37 | 39.0776 m | −2.0776 m |
| IT5M 265716 ↔ 266268 | 30 | 32.3204 m | −2.3204 m |
| IT5M 314632 ↔ 315176 | 39 | 41.0640 m | −2.0640 m |
| SP91 691068 ↔ 691126 | 19 | 16.9908 m | +2.0092 m |

Six directional records, or three physical pairs, are shorter than their node-chord sums. In this metric, adding hidden curves while retaining the same vertices cannot fix those negative residuals. Vertex quantization, a different distance calculation or another length-generation rule remain possibilities.

A hypothetical nearest-native-integer model permits each point to differ by ±0.5 in X and Y. Relaxing shared-node dependencies yields conservative total-length bounds of 33.66–44.60 m, 25.81–39.16 m, 32.05–50.74 m and 12.38–21.88 m for the four rows above. All four stored lengths fall inside. This is only a necessary feasibility check: it neither recovers original coordinates nor proves that one jointly consistent latent path generates the stored value.

## Coordinate rounding alone also fails as a complete cost explanation

The same precision model gives conservative cost bounds while retaining the graph vertices, fixed local metric, table coefficients and analysis-0.18 length-plus-angle rule:

- A difference of two half-unit point cells permits one native unit of vector uncertainty per axis.
- Enclose that uncertainty in a disk of radius `hypot(xMetresPerUnit, yMetresPerUnit)`.
- For a segment longer than that radius, heading error is bounded by `asin(radius / segmentLength)`; otherwise use the full 180-degree bound.
- Bound each turn by the sum of its adjacent heading uncertainties, and bound each positive weighted length independently.

The independent segment bounds deliberately relax shared-point constraints. If the resulting broad interval misses the stored quantization interval, the assumed model is insufficient. Overlap does not validate it.

Two selected forward records fail under both final flooring and nearest rounding at their stored exponent:

| Member and forward descriptors | Stored expanded cost | Conservative candidate cost bounds |
|---|---:|---:|
| **FR65 377466 → 196574** | **33,296** | **29,176.36–31,883.62** |
| FR01 103052 → 102668 | 33,024 | 26,756.01–32,805.49 |

The FR65 case is the stronger next fixture: its upper bound still misses by more than 1,400 candidate units. Its interior/boundary nodes have no metadata; one interior edge has scalar 12. That does not establish the scalar's meaning or prove it supplies the missing term.

This rejects **nearest-native-grid precision alone under this fixed metric and unchanged cost formula**. It does not rule out other geometry, larger original quantization cells, additional penalties, different attribute interpretation or a different metric. The cost is still not identified as seconds.

## Node metadata: packed incidence-pair candidate

The inventory contains 8,184 metadata-bearing nodes. A fixed candidate interpretation handles 8,182; two NL00 records contain an unsupported `FE` escape.

For the supported short-count form:

1. Prefix bits 8–11 count the initial metadata words.
2. Interpret their bytes in stored big-endian order. Each ordinary byte splits into two four-bit values.
3. Both values fit zero-based incident-link bounds. A final `FF` byte pads an odd byte count.
4. Preserve separately the optional words selected by prefix bits 12/13. They do not belong to this pair stream. Extended count 15, `FE`, unsupported degrees and invalid indices remain rejected.

For example, CZ00 node record 4002 has prefix `8287` and metadata `2303 20FF`, giving candidate pairs `(2,3), (0,3), (2,0)`. The two-word form preserves the existing coordinate upper nibbles. The mixed form `9187 / 02FF 1100` has candidate pair `(0,2)` followed by the separate opaque optional word `1100`.

**The mapping from pair numbers to physical descriptor order remains a hypothesis.** The exporter supplies that candidate mapping for inspection. Bounds and inverse reconstruction do not establish vendor incidence ordering, pair direction, legal/prohibited turns or any travel permission. No production restriction decoder has been added.

### Fresh member check

Before examining additional metadata, eight members were selected: AU00, DE01, FI02, FR02, IT02, NL02, SP03 and SW03. Selection excludes the 19 discovery members, prior local-reference/endpoint/path/summary/cost audit cohorts, and the 11 targeted members. Each is the first sorted eligible detailed member in its region with at least 1,000 declared nodes. The stored selection lists the exclusion reports. These are fresh for this metadata hypothesis, not previously unread disc bytes.

The independent source extraction again verifies the nine manifest files. These members contain 379,635 nodes and 410,659 matched links with complete geometry; 1,216 raw nearby/control nodes receive direct source-word/backlink checks.

| Cohort | Metadata nodes | Exact supported reconstructions | Nodes with candidate pairs | Pairs | Opaque optional words preserved |
|---|---:|---:|---:|---:|---:|
| Targeted 11 members | 8,184 | 8,182 | 5,843 | 11,494 | 2,344 |
| Fresh eight members | 7,135 | 7,134 | 4,135 | 7,522 | 3,002 |

The fixed parser and inverse preserve prefix coordinate bits, pair order, padding and optional words. There are no self-pairs in the supported samples. This is an analysis-only storage primitive, not a complete semantic encoder or a whole-disc validation. The fresh check uses the same Python pair parser after an independent Swift source extraction; a second implementation of the pair decoder remains future work.

All three unsupported records remain explicit:

| Member | Node record byte | Raw metadata bytes |
|---|---:|---|
| NL00 | 480392 | `FE 03 DD 12 20 FF` |
| NL00 | 480430 | `21 FE 03 DD 02 FF` |
| DE01 | 255724 | `FE 02 36 12` |

An `FE` token followed by two bytes is a plausible escape framing, but three examples do not establish the referenced entity or runtime behavior. The decoder rejects these records rather than silently removing the escape.

## Reproduction and validation

```sh
sh explorer/test-geometry-inputs.sh > outputs/geometry-input-audit-v20.log 2>&1
sh explorer/test-geometry-inputs.sh --fresh > outputs/geometry-input-fresh-v20.log 2>&1
python3 work/geometry_input_probe.py > outputs/geometry-input-analysis-v20.log
python3 work/node_incidence_probe.py > outputs/node-incidence-v20.log
python3 -m unittest discover -s work -p 'test_geometry_input_probe.py'
python3 -m unittest discover -s work -p 'test_node_incidence_probe.py'
```

Derived fixtures and reports are `geometry-input-fixtures-v20.json`, `geometry-input-fresh-v20.json`, `geometry-input-analysis-v20.json` and `node-incidence-validation-v20.json` under `outputs/`. They include input hashes, source addresses, rejected records and separate cohorts. Selection files and reusable scripts are under `work/`; the Swift exporter is `explorer/Sources/GeometryInputAudit.swift`.

Eight focused tests pass. They cover reversal, fixed-metric lengths, length bounds, all 256 joint cell-corner configurations of a synthetic cost path, unsupported headings/factors, pair changes, padding, count changes, optional-word preservation and explicit escape rejection. Neither the app nor any ISO/map file is modified.

## Next experiment

Continue Phase 1C with **FR65 377466 → 196574**, using FR01 as a second counterexample. Independently inspect its shared attribute/pair/list data, scalar context and external section references, and test explicit alternative cost inputs against the precision bound. Preserve the independently forced path rather than fitting a different path to the desired cost. Merely adding curve points or adjusting final rounding is not an adequate explanation.

The metadata pairs are a separate promising routing lead for Phase 2: establish incidence ordering and the `FE` reference before assigning turn semantics. They are not evidence that the local cost precision problem is solved. Phase 1D's independent validation of an exact quantity rule and Phase 1E's production inverse remain pending.
