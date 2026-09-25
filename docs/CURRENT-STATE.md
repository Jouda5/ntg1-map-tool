# Current state and next work

Updated September 25, 2026 through [analysis 0.37](POI-EXTENSION-REFERENCES.md): both readers decode paired-width POI extension references and preserve raw bytes; 46,729 targets independently verify. [Reader parity](READER-PARITY.md) records the earlier integration. Use the [implementation plan](IMPLEMENTATION-PLAN.md) for execution and the [work index](../work/README.md) for algorithm status. Historical analysis notes are evidence records; their old “next” paragraphs are not the current queue.

**Both readers now decode street names and POI entities; a complete new-map encoder is still unproven.** The open-ended geometry/rounding search stays parked. Remaining name/search work and a restricted no-change member repacker can proceed independently. No final platform has been selected: SwiftUI is currently macOS-specific; Python provides the Linux-capable alternative.

## Established capabilities and remaining gaps

| Area | Established in the documented scope | Still missing |
|---|---|---|
| Source and containers | Strict admission of `mbndvdca-entg1v19.iso` through nine vendor MD5 checks; ISO/FLDB/section reading | Integrated allocation, all internal address/integrity dependencies and unit acceptance |
| Geographic viewer | ED722 transform, graph/OSM display, street hover labels, local/global POIs, experimental attribute overlays | Full curves/shape data, persistent label placement and broader geographic guarantees |
| Graph and attributes | Explicit compact/extended coordinates, record framing, reciprocal and shared-payload references, several inverse/relocation primitives | Attribute meanings, access/one-way/turn semantics, scalar/metadata interpretation and complete boundary behavior |
| Local relationships | Target addresses, endpoint groups, five source-linked bits and the side-minimum field | Which relationships must exist, remaining controls, branching behavior and complete quantity generation |
| Quantities | Table storage, base-four packing, strong conditional integer cost lattice | Source-independent geometry-to-quantity rule, mixed coefficients, junction behavior and new exponent selection |
| Block headers and hierarchy | Q15 latitude-scale generator; XAC partitions; hierarchy indexes and compact list storage | Full path execution, class-01/class-10 generation, coarse graphs and aggregate quantities |
| Names, POIs and addresses | Complete street text, POI text/records, signed positions, categories/cuisines, scoped main and extension reference addresses; raw extra and zero-pair marker; search evidence through 0.33 | Global city/area fields, general collation/code page, zero-pair fallback, extension ordering/access semantics, cross-member viewer navigation, extra-bit meanings, interpolation and reversible generation |
| Writer | Field/record inverses and limited buffer mutations | A member repacker, supported edit/dependency contract, generated networks and hardware behavior |

Both apps render lines between decoded graph nodes with decoded street names and POI overlays. Display uses the contributor's Latin-1 convention; the local 0.31 study independently supports only its stated character subset. Stored orientation, inferred road attributes and conditional topology walks are not established legal routing. The native coordinate transform remains empirical for ED722.

## Cost research: what the results mean

The fixed v25 geometry candidate correctly predicts both quantities on **89,660 / 126,050 eligible fresh directional records (71.13%)**. All **36,390 fresh mismatches** remain. Branches, mixed factors, side links and quantized lengths are additional excluded scope.

The v24 **122,054 / 122,054** cost reconstruction result uses angular residuals inferred from the stored cost and length. It is strong evidence for the scoped arithmetic lattice and a checked packing operation; it is not a geometry-derived generator. In the v25 combined audit, source-conditioned reconstruction is **135,948**, while stored-geometry prediction succeeds on **97,560**. These measures must stay separate.

Analysis [0.28](COORDINATE-CELL-LIMITS.md) rejects the fixed kernel plus both-axis half-cell uncertainty for three raw-checked FI2G paths. Their opposite-sign discrepancies also reject a universal positive correction. Constructed coordinate witnesses on other paths do not recover original inputs. The retained cohort has been reused; it is no longer untouched validation.

The cost research branch can reopen when a new independently associated field, aggregate, geometry source or executable observation discriminates models. The existing FI2G cases remain diagnostic controls. Merely trying more rounding variants or fitting more coordinates is no longer the default task.

## Execution priorities

1. **Remaining search/POI semantics:** investigate global city/area references and the optional u16 after the city field, using explicit source name-table addresses. Extension ordering/access meanings remain separate from the decoded storage rule. Zero-pair fallback waits for an explicit entity relationship or device evidence; coincident listings do not authorize link inheritance. Opaque flags and broader collation remain open; extension highlighting and cross-member global viewer navigation are separate integration work.
2. **Member repacker:** regenerate known structures, preserve inventoried opaque spans and compare the entire member. Reject unsupported relocation/mutations. This tests integration of existing inverses without claiming a new-map compiler.
3. **Local metadata and controls:** establish incidence ordering/`FE` escapes or a remaining control rule from source relationships, independently of the exact cost formula.
4. **Hierarchy and general encoding:** continue as their required semantics become available. Provider import remains deferred; unit acceptance and routing behavior require separate evidence.

The plan gives each task a bounded deliverable and stopping condition. Phase 1 is incomplete but is no longer a serial gate for all other work. No percentage-complete estimate for the overall encoder is justified.

## Evidence and reproduction

- [Encoder requirements](ENCODER-READINESS.md) retains the cross-layer dependency inventory and historical evidence.
- [Format notes](FORMAT-NOTES.md), [shared attributes](SHARED-ATTRIBUTES.md), [local relationships](LOCAL-LINK-REFERENCES.md), [endpoint groups](LOCAL-ENDPOINT-GROUPS.md), [side minimum](SIDE-LINK-MINIMUM.md), [partitions](VECTOR-PARTITIONS.md) and [block metrics](VECTOR-METRICS.md) document the principal structural/field rules.
- [Integer cost](INTEGER-COST-AND-PRECISION.md), [integer geometry](INTEGER-GEOMETRY.md), [precision diagnostics](GEOMETRY-PRECISION-DIAGNOSTICS.md) and [precision limits](COORDINATE-CELL-LIMITS.md) distinguish supported arithmetic, failed candidates and conditional witnesses.
- The earlier files under `docs/validation/` concern historical recovery inputs and parser revisions. Their omissions/count mismatches are not current verified-source failures. Newer local parsers have substantial sampled validation, not a new complete-disc semantic audit.
- Older wrappers and some audit entry points still hard-code `ntg1.iso`/`ntg1.map`; consult the work index before using them. The app's initial filename discovery also retains legacy defaults; select the verified ISO explicitly if it is not already remembered.

For this review, all **96 Python tests** and the **Swift synthetic suite** pass. These establish implementation health for the tested logic. No whole-disc scan or hardware test was run. Experimental cost kernels remain outside the app build. Original ISO/map files and historical report bytes were preserved.
