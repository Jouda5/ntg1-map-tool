# NTG1 encoder requirements and evidence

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
| Street associations | Name IDs grouped by block, pointing to forward-link byte addresses | Full name text decoding and associated metadata; update associations when graph records relocate |
| Name compression | 250 ten-byte dictionary slots and search anchors | Full control/prefix grammar, language/variant handling, stable sorting, dictionary construction and search-key generation |
| Tile directory | Tile IDs, directed `NACHBARN` lists, and boundary peer-node addresses validated across files | Slot roles, hierarchy construction, travel permissions and semantics of asymmetric neighbor lists |
| Attributes and costs | Attribute dictionary indexing, escaped high/low words, optional pair/list fields and shared-record resolution; higher-level two-word suffix identified | Semantic packed-field meanings, local mode/shape grammar, suffix units, cost rules, travel permissions and turn restrictions |
| Display | Partial node/link view, source provenance and automatic ED722/OSM geographic background | Intermediate shapes, broader projection validation, label placement, road styling and other feature geometry |
| Address/POI search | Name tables and named sections | Entity records, positions, categories, house-number interpolation, locality/postcode associations and references |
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
