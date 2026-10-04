# NTG1 encoder requirements and evidence

October 4, 2026 status: The [v38 non-POI class/hierarchy study](STREET-MMI-CLASS-ELIGIBILITY.md) resolves all three SI04 failures and validates **2,288/2,288 discovery + 527/527 reserved leaf anchors**. Four fixed class/depth variants pass; exact eligible-name sets and universal parent depth remain ambiguous. **674 tests**, 23 producer/raw/native synthetics and fifteen report/gate refusals pass. Production/apps/ISO and member export remain unchanged. New HR0O/EE04 reserves are now exposed discovery material. Production whole-member coverage stays **4,313 / 48,514 bytes**. Full search/metadata/container dependencies still block a changed map. Phase 5 software completion and derived-image viewer validation remain pending; the user explicitly defers NTG1 hardware testing. Viewer readback will not prove device acceptance. The phase review now prioritizes a bounded Phase 2 local control/summary audit; MMI physical storage and controlled street-edit dependencies remain pending; native house-number display still lags Python and POIs remain parked. See the [completion audit](PHASE-5-STATUS.md), [current state](CURRENT-STATE.md) and [plan](IMPLEMENTATION-PLAN.md).

September 17 assessment: [APPROACH-REVIEW.md](APPROACH-REVIEW.md). Current capabilities are summarized in [CURRENT-STATE.md](CURRENT-STATE.md); execution follows [IMPLEMENTATION-PLAN.md](IMPLEMENTATION-PLAN.md).

September 22 integration: [street-name decompression](NAME-COMPRESSION.md) and [local/global POI reading](POI-DECODING.md) now run in both viewers; see [reader parity](READER-PARITY.md). The general cost generator is unproven and its open-ended precision search is parked. A restricted member repacker remains independent work. Reading stored text/quantities does not establish search-index generation or a new-map writer; those still require supported dependencies and semantic/device validation.

September 23 evidence: [0.32](POI-PUNCTUATION.md) and [0.33](POI-PREFIX-COVERAGE.md) add scoped punctuation weights and terminal closing-parenthesis omission. [0.34](POI-ROAD-REFERENCES.md) decodes short local references as block:u8 + offset:u8 and checks 73,574 reconstructed reference bytes, preserving source width. Changing a target must account for block/offset fields, width flags and any downstream record-block offsets; automatic mutation/relocation is not implemented. Global references are next. Complete collation, dictionary/index construction and reversible entity dependencies remain open.

The inventory and versioned evidence below remain useful. Their “next” instructions and historical descriptions are not the current queue. In particular, cost packing from a source-inferred residual is not forward geometry prediction, and successful coordinate witnesses are not recovered source inputs.

## Historical analysis summaries

Analysis 0.28: [limits of coordinate precision](COORDINATE-CELL-LIMITS.md) rejects the current integer geometry rule plus half-cell uncertainty as a complete cost generator. All retained failures were screened; three FI2G paths remain impossible even with both axes variable and common cell-origin shifts. Opposite-sign raw-cost discrepancies exclude a universal extra nonnegative penalty. Source checks and independent numerical verification pass; constructed shared-vertex witnesses remain diagnostic data, not decoded coordinates or an encoder.

Analysis 0.27: [arithmetic and missing precision](GEOMETRY-PRECISION-DIAGNOSTICS.md) narrows Phase 1 with exact small heading envelopes and rejected lookup/rounded-norm controls. The source companion search finds no alternate vertices near either SP3A counterexample in the declared vector-coordinate scope. Retained summary totals have disjoint supports and cannot supply independent overlapping per-link measurements. Under the frozen integer candidate, X-only subcell witnesses reproduce both SP3A targets, while continuous Y-only changes within ±0.5 cannot. These witnesses do not recover source coordinates. These are input/formula constraints; no complete cost generator is established.

Analysis 0.26: [vector-block scale and coefficient constraints](VECTOR-METRICS.md) adds an exact generator for the u16 Q15 scale at vector section +22: floor the integer Y-bound midpoint before cosine, then floor the scale. All 59,886 words regenerate; geometry exports retain the decoded field. A writer changing block latitude bounds must update this dependency. The field's routing role remains unproven, and 3,198 same-block physical paths reject any constant-scale fix under the current integer rules.

Analysis 0.25: [integer geometry and rounding order](INTEGER-GEOMETRY.md) independently checks a fixed integer-vector candidate on 47 fresh members: 89,660 / 126,050 eligible records reproduce both quantity inputs and the packed cost. All 36,390 mismatches are retained. Joint subcell witnesses explain compatibility of the ten short controls, but do not recover original geometry. Input precision, the remaining arithmetic, general junctions and exponent selection still block a complete writer.

Analysis 0.24: [integer cost residuals and shared-vertex precision](INTEGER-COST-AND-PRECISION.md) validates a conditional integer cost decoder/packer on all 122,054 eligible fresh records. Deriving the integer length and angular inputs from geometry, generalizing beyond the scoped subset, and choosing new exponents remain unresolved.

Analysis 0.23: [pair categories and fixed arithmetic](JUNCTION-PAIR-ARITHMETIC.md) validates another partial junction candidate on 48 fresh members and rules out a broad uniform-heading-grid explanation for FR9N. Exact cost generation remains blocked by geometry/arithmetic and junction semantics; the persistent plan records the retained fixtures and next experiments.

Analysis 0.22: [side-link minimum field](SIDE-LINK-MINIMUM.md) resolves three more summary bits with independent validation and a limited inverse; exact costs remain unresolved.

Analysis 0.21: [junction context and local costs](JUNCTION-COSTS.md) adds a separately audited partial correction for FR65/FR01, with explicit context and numerical counterexamples.

Analysis 0.20 follow-up: [geometry inputs and precision bounds](GEOMETRY-INPUTS.md) rules out several simple explanations on source-addressed fixtures; exact quantity generation remains unresolved.

Execution status: [IMPLEMENTATION-PLAN.md](IMPLEMENTATION-PLAN.md). Analysis 0.19 tests precision controls and qualifies reciprocal-path evidence in [LOCAL-PRECISION.md](LOCAL-PRECISION.md); the exact cost writer remains unresolved.

The [current-state review](CURRENT-STATE.md) now covers the September 17 strategy revision. Versioned sections below retain historical findings and superseded next steps.

Historical 0.18 summary: analysis 0.18 finds a strongly supported approximate second-quantity formula using attribute-selected primary costs and auxiliary-weighted heading changes. See [LOCAL-COST-FORMULA.md](LOCAL-COST-FORMULA.md). Exact arithmetic, geometry and rounding remain open; this is not yet a byte-exact cost writer.

## Geographic display update — September 11, 2026

ED722 now has an empirical, independently checked geographic transform: `longitude = x / 72000`, `latitude = y * 0.000009`. The background viewer applies these fixed constants automatically, gated by the intact version-9 ED722 XAC identity. Six regions yielded 339 filtered junction correspondence candidates; unfiltered errors, outlier diagnostics, source addresses and limits are retained in `projection-validation.json` and summarized in [FORMAT-NOTES.md](FORMAT-NOTES.md). This resolves the manual-calibration dependency for the ED722 debug viewer. It does not establish a vendor datum declaration, full-disc geographic accuracy, compatibility with other releases, or a writer's integer rounding rules.

The inverse formula is available for floating-point positions, but new-map encoding still needs a deliberate quantization rule and independent geographic fixtures. Encoder/decoder round trips alone could agree on the same incorrect coordinate convention. Curved shape decoding remains the next display-specific gap; hierarchy path execution and cost units remain separate routing/encoder work. Original points and source addresses remain native in geometry exports, with an added `ED722-angular-v1` coordinate-system identifier.

This is a working specification for the recovered ED722 database. It is not a complete format specification. Version 0.7 adds shared attribute-record decoding and structural re-encoding to the existing payload-reference and coordinate work; there is no replacement-map encoder yet.

## What an encoder must keep consistent

| Layer | Decoded evidence | Still required for correct new content |
|---|---|---|
| Disc filesystem | ISO9660/Joliet extents and FLDB members | Preserve the required disc identity/layout; establish all unit-specific acceptance requirements |
| FLDB | Little-endian member directory, byte offsets, lengths, 36-byte stride | Meaning of the final 32-bit directory word; alignment/allocation policy; regenerate directory and manifest consistently |
| Section framing | 16-byte names, big-endian payload lengths | Inventory all internal relative/absolute offsets before changing sizes |
| Nodes | Backlink-delimited records, group bounds, compact X/Y and explicit signed20 extended X/Y with inverse encoder; empirical ED722 geographic transform | Remaining upper-prefix metadata, coordinate-mode selection, quantization, datum metadata and broader geographic validation |
| Links | Reciprocal references, payload framing, and same-block payload backward distances with relocation primitive | Exact payload reuse/override semantics, complete attributes/shapes and node metadata; distinguish storage direction from travel permissions |
| Street associations | Name IDs, complete text and forward-link byte addresses | Remaining tag/trailer semantics; update associations when graph records relocate |
| Name compression | Complete token/literal/prefix grammar, duplicate names, tag/trailer framing and anchors | Language/variant handling, stable sorting, dictionary construction and complete search-key generation |
| Tile directory | Tile IDs, directed `NACHBARN` lists, and boundary peer-node addresses validated across files | Slot roles, hierarchy construction, travel permissions and semantics of asymmetric neighbor lists |
| Attributes and costs | Attribute dictionary indexing, escaped high/low words, optional pair/list fields and shared-record resolution; higher-level two-word suffix identified | Semantic packed-field meanings, local mode/shape grammar, suffix units, cost rules, travel permissions and turn restrictions |
| Display | Partial node/link view, source provenance and automatic ED722/OSM geographic background | Intermediate shapes, broader projection validation, label placement, road styling and other feature geometry |
| Address/POI search | Local/global records, text/address fields, signed positions, categories/cuisines and full/short nonzero local road associations | Global references, zero local references, opaque flags, house-number interpolation and index/record generation |
| Hierarchies | All 65 smart-container directories validated: tile IDs, offsets, section lengths and empty entries | Coarse graph construction, reference-section semantics, shortcuts, load tables and cross-level consistency |
| Integrity | Recovery intersections, embedded MD5 manifest and exact extraction | Reproducible unchanged-data round trip of all semantics; resolve unexplained checksum fields and software/voice manifest mismatches |

## Newly decoded street-association format

`ZE-NAMEN` version 2 payload header fields:

- +52: u32 number of name groups, counted separately in each block.
- +56: u32 number of name-to-link references, including multiple names for one link.
- +60: u32 section-relative byte offset to the association region.
- +64: u32 region length.

All integers here are big-endian. A block group has u16 vector-block ordinal, a preserved unidentified u16 word, and u32 byte length for the following word stream. Word `0x8000 | nameID` starts a name group. Subsequent words with the high bit clear are even **byte offsets from that vector section's start** to forward-link descriptors. Name IDs index this tile's name table. The next block group is aligned to four bytes. Eight `FF` bytes terminate the region.

The reader checks boundaries, name IDs, alignment, both declared counts and termination. It retains association-source offsets. The decoded link addresses are matched to accepted geometry; unmatched associations remain reported. Multiple names on a link are preserved. The Map tab can highlight all accepted links for a name ID.

An in-memory unchanged-data serialization check reconstructs block ordinals, lengths, name markers and link addresses, preserving the unidentified header word and alignment bytes. Its output must equal the entire original association region. This tests this region's structural interpretation only; it does **not** establish complete name decoding, relocation of other sections, or vehicle compatibility.

## Newly decoded tile directory

`NACHBARN` version 1 starts with a four-byte header. Each subsequent u16 sequence contains tile ID, neighbor IDs, and `FFFF` terminator; trailing `FFFF` padding is permitted. All references must address existing rows. The current directory contains 2,905 rows and 14,723 references, with 13 asymmetric ordered pairs. The reader preserves that asymmetry.

`XAC HEADER` version 9 payload +56 is a u16 tile ID matching the directory. Different level files can share a tile ID. Header bytes marked unreadable are excluded from the ID-to-filename lookup. Neighbor relationships alone do not identify a drivable boundary crossing.

## Required validation sequence

1. Expand structural and semantic checks to all intact tiles, retaining exact failure locations and refusing to guess damaged bytes.
2. Decode names completely and validate every search anchor and reference; resolve address/POI structures and routing fields.
3. Rebuild each decoded structure unchanged and compare bytes; retain unknown fields explicitly. An opaque byte copy does not count as semantic decoding.
4. Test controlled changes in derived fixtures: add/remove/relocate a node, link, name and tile. Recalculate every affected offset, backlink, count, index, hierarchy and checksum. Validate that references still resolve.
5. Only after the decoder/encoder agree on those changes, convert a small licensed source-map fixture, compare geometry and legal routing behavior, and evaluate a derived disc image on suitable test hardware.

The next highest-value decoding targets are complete name records, link attribute/shape grammar, and cross-tile/cross-level link references. These prevent a graph that looks plausible from being mistaken for a valid routable database.

## Full-disc counterexamples

**Version 0.5 update:** the 27 counterexamples without omitted blocks listed below now match exactly. Payload continuation boundaries exclude lookalike pointers, and opaque node prefixes are kept out of the link sequence. The historical list remains for reproducible regression testing. See `link-regressions-v05.json` and [FORMAT-NOTES.md](FORMAT-NOTES.md) for the new rules and their limits.

The 5,810-tile audit found 46 link-count mismatches. Nineteen have omitted blocks; 27 do not. Of those 27, twenty have one fewer match than declared and seven have one extra candidate. The excess candidates occur in FI0M_1, FR57_1, FR73_1, FRDX_2, IT4K_1, NL0R_1 and SP4U_1. All names have the `ED722_` prefix and `.xac` suffix. These are priority fixtures for decoding the complete descriptor grammar. Do not correct counts by deleting arbitrary edges or inventing a missing edge.

The full audit accepted 68,324,496 street-name associations; 11,363 point to links without accepted visible geometry. Counts and region serialization agree, but label text, routing semantics and complete graph coverage remain separate validation requirements. Detailed results are in [full-disc.md](validation/full-disc.md) and `full-disc/geometry-validation.json`.

### Extended-coordinate blocker resolved in version 0.5

The low two nibbles of the extended prefix encode biased X/Y upper bits, giving signed20 coordinate deltas. All 7,797,632 extended records in readable blocks pass exact decode/re-encode checks; all 98,882,183 nodes satisfy their stored group bounds. The inverse preserves the unidentified upper prefix byte and rejects out-of-range deltas. It does not choose a compact/extended record mode, regenerate metadata, or relocate any record. The native geographic projection and upper-prefix metadata still require decoding.

### Node boundaries and cross-file correspondences

The prefix's metadata word counts, two optional-word flags, and observed extended-count form now locate connection records directly. Metadata contents remain opaque. The reader also extracts the four boundary peer slots and preserves empty slots and order. A six-tile audit resolved all 1,618 non-empty references to coincident, reciprocal nodes across ordinary tiles and higher-level `.b` containers. Global IDs can have duplicate physical copies: 2,071 duplicates were verified identical. An encoder must update every required copy and every reference consistently; choosing arbitrary duplicate content or treating byte offsets as word offsets is invalid.

The final whole-disc record audit reconstructs all 98,882,183 readable node records unchanged, framing 107,834,415 forward descriptors with zero layout errors. It parses 592,396 boundary tails but does not yet validate every peer target. Opaque metadata and payload reconstruction is structural evidence only.

### Higher-level container offsets

All 65 `.b`/`.v` smart directories now pass exact span and tile-marker checks, covering 14,525 entries, including 2,768 absent vector/reference sections. A replacement writer must regenerate these member-relative offsets and header-inclusive lengths when sections move, retaining empty entries and their tile markers. The `.b` names spans follow the vector span even when no vector is present. See [FORMAT-NOTES.md](FORMAT-NOTES.md) for field offsets and `smart-index-validation-v05.json` for each entry. Directory framing does not establish how to derive coarse graphs or reference tables from new roads.

### Payload reuse addresses — version 0.6

First-payload-word bit 11 selects a backward reference. Its low 11 bits are the distance in words from the current forward descriptor to an earlier forward descriptor in the same vector block. The decoder now validates that target and exports its member-relative byte address. The encoder primitive can regenerate this distance while retaining all other header bits, rejecting zero, forward and out-of-range references. All 32,752 combinations of upper-bit patterns and nonzero 11-bit distances pass unchanged reconstruction tests; relocation tests independently move the source and target.

This removes an additional hidden relocation dependency. It does not yet establish which target fields are inherited or overridden, so the reader does not substitute the complete target payload. The next payload task is to resolve those reuse rules and the upper mode bits against the global attribute table and following words. See [PAYLOAD-REFERENCES.md](PAYLOAD-REFERENCES.md) and the independent whole-disc `payload-validation-v06.json`. This run uses the newer recovery map currently in the project; older coverage totals above remain historical.

Disc validation: 108,552,368 link payloads in 66,072 readable block copies across 5,843 `.xac`/`.b` members; all 22,687,835 backward references resolve, with zero invalid targets and zero chains. Duplicate higher-level copies are included. Every target has a multiword payload; which portions it contributes still needs semantic decoding.

### Shared attributes — version 0.7

Direct payloads select the 2,048-entry `ATTRIBUTE` dictionary. Escape flags consume high/low packed-word overrides; expanded flags then govern a two-word field and a bit-14-terminated list. A reference selects these shared fields while retaining its own scalar, local mode and tail. Mode-0 detailed links end after these fields; higher levels have an additional two-word suffix whose meaning remains unknown.

The structural encoder exactly reconstructs 893,582 direct records in a 66-member sample, including regenerated continuation flags. Tests also change individual fields and list lengths. Preserved local tails remain opaque, and expanded attribute bits are not yet assigned semantic road or routing meanings. See [SHARED-ATTRIBUTES.md](SHARED-ATTRIBUTES.md), `attribute-encoding-sample-v07.json` and `attribute-validation-v07.json` for grammar, validation scope and remaining work. Next priorities are the higher-level suffix and local mode grammar, followed by semantic interpretation of the now-expanded attribute words.

The full structural scan accounts for all 108,552,368 readable payloads with zero errors; 95,481,414 mode-0 records independently satisfy the expected zero-word/two-word local ending rule. The full scan's raw field reconstruction is distinct from the sample's structured encoder verification.

### Cost-table storage and numeric candidates — analysis 0.8

The `ETA-KOSTEN` decoder/serializer now validates its two addressed regions (512 and eight u32 values) and reconstructs the source section unchanged. A candidate table index uses attribute bits 0–2 and 5–7 and explains 884 of 1,161 small suffix pairs for identical profiles 1–4. This does not establish profile selection or routing semantics.

A 12-bit mantissa/three-bit base-four exponent is a supported suffix packing candidate. The broad scan found 201 boundary encodings that a normalization-only writer would change. The experimental encoder can preserve the source exponent and refuses to guess rounding for unrepresentable new values. Physical units and quantity aggregation remain unresolved. See [COST-SUFFIXES.md](COST-SUFFIXES.md) and its reports; next validate against independently matched lower-level paths before using these numbers to generate routes.

### Explicit hierarchy references — analysis 0.9

All 4,843 non-empty `LAYER 1 VERWEISE` sections now parse and reconstruct exactly. Their 491,182 indexed path starts match paired higher-level forward descriptors; all indexes regenerate from the independent descriptor lists. The stream contains 2,574,772 framed commands. Index and absolute-reference relocation primitives preserve path-start and stored-orientation flags.

Across four level-3 samples, all 653 first absolute references match lower-level source coordinates; four single zero-opcode paths also match both endpoints. Compact command semantics and nonzero absolute opcodes remain unresolved, so most paths cannot yet be expanded or used to validate aggregate quantities. See [HIERARCHY-REFERENCES.md](HIERARCHY-REFERENCES.md). Decode those commands next, then return to path-level cost and quantity checks.

### Command count experiments — analysis 0.10

The verified replacement image reproduces and expands the hierarchy anchor checks to 2,028 paths in 11 tiles. An absolute opcode interpreted as an additional-link count strongly outperforms ±1 count controls, but an attribute/bearing continuation heuristic still fails 16 of 384 adjacent-anchor segments. The fixture exporter and geographic counterexample report isolate a unique two-hop NL00 continuation as the next small decoding target. In 69 paths, a trailing compact byte follows a zero-opcode reference that already reaches the destination; compact bytes cannot simply be mapped to unconditional extra edges. These are constrained hypotheses and negative evidence, not complete command execution. See [REFERENCE-COMMANDS.md](REFERENCE-COMMANDS.md).

### Exact path constraints and fresh samples — analysis 0.11

All 4,421 anchors match in 19 verified-image tiles. Previously unseen tiles reject the strongest earlier continuation heuristic (387/402 next-anchor matches); shared street names also fail as a universal continuation rule. An exact bounded search finds 658 unique and 128 ambiguous walks among all 786 adjacent-absolute segments, with no impossible or budget-limited cases. These walks remain conditional on the opcode count and no-immediate-backtracking assumptions; compact commands, legal travel and whole-path execution remain unresolved. See [REFERENCE-PATH-CONSTRAINTS.md](REFERENCE-PATH-CONSTRAINTS.md) for fixtures, geographic exports, tests and exact scope.

### Ordered groups, compact block lists and XAC partitions — analysis 0.12

All 491,182 indexed paths have ordered absolute / class-01 / class-10 groups. Compact groups decode as two increasing, mutually disjoint block-ordinal lists, also disjoint from explicitly referenced blocks. All 1,978,363 compact bytes reconstruct exactly; their domains agree with independently decoded XAC vector partition boundaries in 2,772 detailed members. New primitives decode those partitions and regenerate compact deltas, rejecting unsupported gaps. The lists' engine role and generation from new roads remain unresolved. Whole absolute-group constraints now cover all 4,421 sampled paths: 4,063 unique conditional candidates and 358 ambiguous paths, with none impossible or budget-limited. See [REFERENCE-BLOCK-LISTS.md](REFERENCE-BLOCK-LISTS.md).

### Additional boundaries, empty regions and path domains — analysis 0.13

Version-9 XAC fields 164 and 168 are two more vector-base-relative block boundaries, respectively within the first and third partition bands. All 5,810 XAC members and 59,886 vector blocks pass; inverse reconstruction checks 209,160 bytes across all six boundaries and the associated count/base/span fields. The decoder now supports all 69 legitimate empty vector regions using the `FFFFFFFF` base sentinel. Node/link totals and the consecutive global-ID sequence also reconcile with every vector block header.

All 4,063 baseline unique paths and their first-partition immediate neighbors stay inside explicitly referenced plus class-01 blocks. Exact neighborhood-derived class-01 lists still fail eight fixtures, so a writer cannot yet generate them by this rule. Restricting walks to the recorded node-block domain narrows 161 of 358 baseline ambiguous paths to one independently reconnected candidate; 197 remain ambiguous. The additional candidates retain the extra domain hypothesis and do not establish vendor routing behavior. See [VECTOR-PARTITIONS.md](VECTOR-PARTITIONS.md) for rules, counterexamples, validation scope and reproduction. Class-10 generation, shapes, permissions, costs and complete names remain encoder blockers.

### Local link-reference tails — analysis 0.14

Detailed payload modes 1–3 contain 2/3/5/6-word local-reference records. Control bit 8 adds three preserved values before the target; bit 13 adds a block ordinal after it; bit 14 continues the local list. The target is an even vector-section-relative descriptor byte offset plus a separately preserved low bit. All 159,728 references in the 19-tile fixtures resolve. An independent 48-fresh-plus-two-regression audit validates 396,330 references and 1,574,792 exact word reconstructions; this is not whole-disc coverage.

`LocalLinkTail` and `LocalLinkReference` now support structured parsing, target relocation and inverse encoding. Detailed geometry exports include checked member-relative targets, with both raw tails and unassigned fields preserved. Encoded local relationships reach all eight previously unexplained class-01 blocks, but indiscriminate inclusion creates extra blocks elsewhere. Control semantics, the longer-record values and exact dependency selection still prevent generating this data from new roads. See [LOCAL-LINK-REFERENCES.md](LOCAL-LINK-REFERENCES.md) for examples, scope, tests and remaining counterexamples.

### Reciprocal local endpoint groups — analysis 0.15

Detailed local modes encode which stored-end groups are present: mode bit 0 selects `from`, bit 1 selects `to`; records serialize `to` before `from`. Short-form control bit 5 identifies the source end, and the target low bit inversely identifies the target end. Longer-form source ends are recovered through same-width reciprocal references, with ambiguous or missing evidence reported rather than guessed.

All 92,282 discovery tails have one consistent group assignment. A distinct 48-fresh-plus-three-regression geometry audit validates 336,910 references and 217,976 tails, regenerates every mode, and preserves every raw tail with zero errors. Fresh tiles alone contribute 305,139 records. Exports now include endpoint selections and compatible reciprocal counts. The mode inverse requires established endpoint groups; it does not choose valid relationships for new geometry. Noncoincident endpoints, remaining control fields, asymmetric longer-record values and block-list counterexamples still prevent assigning routing semantics. See [LOCAL-ENDPOINT-GROUPS.md](LOCAL-ENDPOINT-GROUPS.md) for evidence, exceptions and reproduction.

### Local path summaries and length evidence — analysis 0.16

Topology alone forces 56,924 discovery walks and 160,911 walks in a separate 47-fresh-plus-three-regression audit when boundary links and immediate backtracking are excluded. The base-four third extra value matches summed ground-distance chords within the fixed 5%-or-2-m tolerance for 160,903 audited walks. Eight failures—four reciprocal short-path pairs—are retained; exact vendor distance calculation and integer rounding remain unresolved. All 220,642 audited longer records have an endpoint-compatible reciprocal with the same third value, while first/second values can differ.

Bits 11–12 of the first extra word match those bits of every expanded interior-edge attribute in all forced walks. This supplies an additional consistency constraint without assigning semantic flag meanings. The second quantity and the rest of the packed word remain unknown. All 59,731 branching references remain unresolved; no quantity-fitting path heuristic is promoted. The new analysis tracer, synthetic tests and 58 geographic examples are documented in [LOCAL-PATH-SUMMARIES.md](LOCAL-PATH-SUMMARIES.md). Production Explorer semantics and source images are unchanged.

### Source-linked summary bits — analysis 0.17

First-extra-word bits 3, 4, 10, 11 and 12 equal those bits of the source boundary link's expanded attributes, including references with branching interior paths. A 46-fresh-plus-two-regression audit validates all 215,238 longer references, packed-word reconstruction and unchanged-source updates with zero errors. Geometry exports now split these bits from the remaining unassigned bits. A limited inverse updates mask `0x1C18` only; full attribute changes may require additional regeneration.

Copying attribute bit 19 into summary bit 8 fails 1,167 audit records, all retained with source addresses, so bit 8 remains preserved. The current verified cost table matches the earlier extracted table, but the best of 80 tested numeric-layout/profile combinations explains only 4,502 of 56,924 forced-path second values within the exploratory tolerance. Neither that quantity's units nor a usable cost formula are established. See [LOCAL-SUMMARY-ATTRIBUTES.md](LOCAL-SUMMARY-ATTRIBUTES.md) for the primitive, tests, scope and remaining cases.

### Approximate local cost formula — analysis 0.18

The second longer-record quantity is closely predicted by interior chord lengths weighted by `primary[64*((attribute>>10)&7)+8*(attribute&7)+((attribute>>5)&7)]`, plus absolute heading changes in degrees weighted by `auxiliary[attribute&7]`. Include boundary transitions but exclude boundary lengths. Every evaluated path has a common auxiliary value on its interior and boundary links; selection at mixed-factor junctions remains unestablished.

The fixed, coefficient-free model passes the existing tolerance for 56,777 of 56,924 discovery paths and 159,495 of 159,711 paths in a 48-fresh-plus-two-regression audit. All 216 fresh/regression discrepancies remain recorded, and 62,161 branching references remain excluded. A limited table-index inverse is tested, alongside an analysis estimator. Only 10,876 estimates reproduce the source's cost interval under a candidate flooring policy, so approximate agreement is explicitly insufficient for a byte-exact writer. Physical cost units, exact geometry/heading arithmetic and rounding require further decoding. See [LOCAL-COST-FORMULA.md](LOCAL-COST-FORMULA.md).
