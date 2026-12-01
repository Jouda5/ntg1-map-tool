# Automatic OpenStreetMap alignment — assessment, 2026-09-11

> Planning status, September 17, 2026: this is an evidence note; its next-step paragraphs are historical. Use the [implementation plan](IMPLEMENTATION-PLAN.md) and [approach review](APPROACH-REVIEW.md) for current work. Manual calibration is no longer pending for the supported ED722 viewer.

## Decision

**Executed September 11:** recovered an empirical ED722 angular transform, checked it against OSM in six regions, and implemented the single background toggle. `longitude = x / 72000`, `latitude = y * 0.000009`; no per-tile or per-region adjustment is applied. The full findings, 339 filtered control candidates, unfiltered errors and outlier analysis are documented in the existing [FORMAT-NOTES.md](FORMAT-NOTES.md); user behavior is documented in [README.md](../../README.md) and remaining encoder implications in [ENCODER-READINESS.md](ENCODER-READINESS.md).

The original assessment below correctly identified that analysis 0.9 did not itself establish geographic placement. The subsequent execution supplied new independent geographic evidence. This implementation is an empirical debug transform for recognized ED722 headers, not a vendor CRS declaration or full-disc accuracy certification.

Completed: source-addressed header/node inventory, small OSM vector reference extracts, fixed-formula multi-region checks, visual comparison, invertible shared map viewport, automatic persistent toggle, bounded tile loading/cache and visible attribution/retry, app build, existing synthetic tests, 339 geographic regression fixtures and live Monaco/Vatican UI checks. Intermediate shape decoding remains a separate follow-up. Broader extreme-region checks, datum metadata and encoder quantization remain documented limitations.

Reviewed [ENCODER-READINESS.md](ENCODER-READINESS.md), [HIERARCHY-REFERENCES.md](HIERARCHY-REFERENCES.md), [PAYLOAD-REFERENCES.md](PAYLOAD-REFERENCES.md), [README.md](../../README.md), the shared-attribute and cost notes, and the geometry, reference-anchor and map-view code. The documents are evidence about the format, not authorization to carry out their unrelated encoder tasks.

## What changed and why it matters

- Version 0.6 resolves 22,687,835 payload backward references. These are descriptor addresses, not geographic references.
- Version 0.7 separates shared dictionary attributes from local link tails. This gives a better starting point for decoding curved geometry; physical field meanings remain unresolved.
- Analysis 0.8 establishes cost-table storage and a candidate numeric suffix representation. Units remain unknown, so these values cannot yet establish metres per native unit.
- Analysis 0.9 matches 491,182 indexed higher-level descriptors and checks 653 lower/higher-level path starts. `ReferenceAnchorAudit.swift` compares integer X/Y equality between decoded nodes. These are internal correspondences, not WGS84 control points.
- `Geometry.swift` still exports native integer coordinates and explicitly leaves geographic projection undecoded. `MapView.swift` still requires a manual geographic anchor and metres-per-unit input.

The new checks strengthen evidence that related graph levels share coordinates. They do not prove one projection or origin applies across every country, tile, or database release.

## Work required for a single background toggle

1. **Inventory the native coordinate system.** Export intact XAC bounds, vector reference coordinates, tile IDs and relevant XAH/RAS header fields across geographically separated tiles. Retain source byte offsets and recovery-map identity. Look for global versus regional origins, axis/sign conventions, angular quantization and explicit projection parameters. Header extents are candidate coverage rectangles, not geographic control points or actual tile boundaries.

2. **Establish independent geographic controls.** Identify stable, distinctive junctions in the existing Monaco and Vatican examples, then add widely separated regions, including Czechia, western Europe and northern Europe. Record each decoded node's exact source address together with its independently checked OSM node/location, source date and uncertainty. Use several unambiguous controls per region; a country name or approximate city centre is insufficient. Obtain reference vector data for small areas when needed rather than infer exact junction positions from rendered tile pixels.

3. **Recover the transform.** Test simple fixed-point angular scales, axis swaps/signs and offsets first, followed by plausible projected-coordinate models. Determine datum, units and any regional parameters. Fit a general affine model only as a diagnostic if simpler models fail; a locally good fit does not establish the native projection. Report parameters and residuals for all controls and reserve entire regions as independent validation data. Prefer a format-derived formula; an empirical formula may be used only within its demonstrated coverage.

4. **Validate before enabling automatic alignment.** Check withheld junctions, neighboring-tile seams and equivalent nodes across graph levels. Report median, 95th-percentile and maximum position errors in metres, broken down by region, plus correspondence uncertainty. As an initial debugging target, seek approximately 10 m or better at confidently matched unchanged junctions with no systematic regional drift; this is a proposed acceptance criterion, not measured accuracy. Investigate outliers instead of averaging them away. Include forward/inverse coordinate checks for future map generation, but do not treat round trips as independent geographic validation.

5. **Integrate the verified projection.** Introduce a tested projection component with explicit dataset applicability and forward/inverse transforms. Convert geometry to the same Web Mercator viewport used for raster tiles. Update rendering, fitting, node hit testing and tile-extent queries consistently; the current integer-linear hit-testing assumptions need review when the transform becomes nonlinear. Use floating-point positions throughout rendering. Replace calibration inputs with a persistent OSM On/Off toggle for supported datasets; show a clear unavailable state for unrecognized coordinate systems. Validate visual alignment at multiple zoom levels and across sector changes.

6. **Harden the existing tile prototype during integration.** Keep attribution visible on the map even with settings collapsed, use a link to OSM copyright, bound decoded-image memory and request concurrency, expose loading failures, avoid repeated failure retries on redraw, and validate numeric inputs while manual calibration exists. Audit current provider requirements before shipping. The README's claim of no network access is already stale because the opt-in tile prototype makes network requests.

## Separate follow-up: road curves

Decode the local payload modes and intermediate shape-point grammar after establishing geographic placement. Determine coordinate origin, delta encoding, point ordering and any inherited shape fields. Validate endpoints against decoded nodes and curves against stable reference roads. Straight links can align at junctions yet cut across bends; that is a geometry limitation, not necessarily a projection error.

Complete hierarchy command execution, suffix cost units, turn restrictions, road classes and full name decompression are not prerequisites for geographically placing the current node/link view. Names and independently established distance units could help the investigation, but the alignment work need not wait for them.

## Deliverables and stopping condition

- A reproducible coordinate inventory and source-addressed geographic control fixture.
- A projection report with candidate comparisons, withheld-region errors and explicit applicability.
- A projection implementation and focused geographic regression checks once the evidence passes.
- A map view with a single background toggle, verified on multiple regions and zoom levels.

If no model generalizes, document the specific failing regions and inspect their header/coordinate metadata for regional parameters. Do not ship per-tile auto-fitting as a correctness check: fitting each generated map to its background could hide the coordinate errors the debugger is meant to reveal. Future generated maps should be checked against independent geographic fixtures as well as encoder/decoder round trips.
