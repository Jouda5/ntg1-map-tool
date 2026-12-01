# V16 / V19 comparison and execution plan — October 7, 2026

**The older ISO is useful as a second map dataset, but supplies no different navigation executable.** All four software packages, and the complete software/GPS/voice archives, are byte-identical between the images. Continue the existing firmware investigation; do not repeat decompression or search for version differences in these identical bytes. Use V16 to challenge specific decoder/generator rules and test release assumptions.

## Admission and contents

Both images were opened read-only and independently admitted by the production Swift and Python core readers against each image's own manifest. Every manifest payload passes. Complete container/member locations agree, with a separate raw FLDB directory reconstruction. Vendor MD5 agreement establishes internal consistency, not external authenticity of the ISO's marketing/version label.

| Property | `Comand.NTG1.V16.iso` | `mbndvdca-entg1v19_valid.iso` |
|---|---:|---:|
| Source bytes | 4,697,147,392 | 4,670,652,416 |
| Map dataset identity | ED423 | ED722 |
| Verified manifest payloads | 8 | 9 |
| Archive members | 5,505 | 5,955 |
| XAC members | 5,360 | 5,810 |
| Navigation software members | 4 | 4 |

V16 contains the software archive `E10-40_3067_EU.DB`, two GPS archives, the eleven-package voice archive `SDB_1873b.DB`, and four map archives: GDB, LIT and two XAC archives under the `kN142EUx18…` names. Directory inventory also exposes global/header, locality, postcode, POI, raster and other companion members. These names are inventory observations; their presence does not extend decoded semantics.

The common archives have identical current SHA-256 values as well as identical verified vendor MD5 values. All four complete `B00306710` / `B00306790`, `.XB1D` / `.XBD` package hashes independently agree between Swift and Python and between releases. There is no reason to expect another decode of these packages to reveal new code.

There are **5,352 shared XAC tile/level labels**, eight labels only in V16 and 458 only in V19. These counts strip only the release prefix. Matching a label does not establish equal bounds, equal partitioning, the same road or interchangeable record offsets. The older-only labels are CH16, CH17, LV0G and NO1W, each at levels 1 and 2.

ISO SHA-256 identities:

```text
V16  8cf76b8d765687152640fbeaf7a422cdd08bf952f0486d831f174c10a6b0723f
V19  2ac3b6086f895dd9bd14c4410756c45c79658ade9b88572522c5e34059947505
```

## Bounded decoder checks

Three detailed tile labels were chosen before reading their vector bodies: VA01, MO00 and FI2G. They correspond to existing V19 writer/quantity studies. The probe calls the production vector-block decoders directly; it does not call the complete map decoder that also parses POIs.

| Detailed tile | V16 vector blocks / decoded points / declared links | V19 vector blocks / decoded points / declared links |
|---|---:|---:|
| VA01 | 3 / 101 / 106 | 3 / 163 / 178 |
| MO00 | 3 / 2,776 / 3,260 | 3 / 2,105 / 2,332 |
| FI2G | 28 / 50,944 / 53,723 | 18 / 32,768 / 34,093 |

Swift and Python agree on every vector payload hash, decoded coordinate, declared count, skipped-node count and note: **58 vector blocks / 88,857 decoded points**, no vector decode failures and no skipped nodes. Section framing accounts for every byte of all six sample members. The sampled XAC header is version 9, vectors version 3, street names/MMI version 2, and locality names version 3. House-number sections are version 5 where present; V16 VA01 lacks the house-number section present in V19 VA01.

This checks native-coordinate vector decoding and section structure. Declared links are header counts; this probe does not independently reconstruct all reciprocal links, local summaries, street text, house records or routes. The changed node/link counts cannot be read as roads added/removed without establishing matching spatial scope and entities.

**ED423 is not admitted by the apps' ED722 geographic projection guard.** Both readers correctly leave automatic geographic alignment unrecognised for V16. The existing structural decoder can parse these sample vectors; geographic/OSM alignment must be validated separately before broadening that guard. Both production attribute-dictionary loaders also name `ED722.xah` explicitly, so the vector-only result must not be presented as full V16 attribute/routing support. The ED722-only writer likewise remains restricted. No app GUI test, app change, member mutation or derived image was produced here.

## How this changes our chances

V16 helps expose release-specific assumptions and provides changed inputs to a common navigation program. It can supply useful counterexamples for name/search storage, optional sections, relationships and quantities. A future supported rule can be tested unchanged on the other dataset.

It does **not** provide another firmware implementation, the original map compiler, or proof of how its map quantities were produced. The releases may share much source geography, so a cross-release pass is not automatically an independent geographic validation. VA01/MO00/FI2G are now exposed discovery samples. Remaining map bodies have received integrity hashing and directory inventory only, and remain unscored for semantic hypotheses.

## Next execution sequence

### 0. Establish the second input — completed

Keep the two source identities, manifests, native/Python/raw inventory agreement and bounded vector results above. The production readers already accept the differing manifest count; old research tools hard-coded to nine files or ED722 must not be run against V16 as if those assumptions held. Parameterize new audit entry points using the admitted manifest and explicit release identity while preserving historical evidence.

### 1. Complete one consumer behavior — Phase 2, bounded operation completed

The [candidate-selection contract](ROUTING-CANDIDATE-CONSUMER.md) now follows summary bit 8 into a complete selection operation, including the conditional gate, equal-rank physical ordering, forced-target bypass, eligibility and success/fallback. A separate instruction engine matches the behavioral model in 102,448 cases; all 65,536 summary words in both groups match the original transfer instructions. Four source mutations are detected. Runtime inputs and external callee assumptions are explicit.

This meets the bounded consumer milestone with a concrete generation constraint: equal-rank relationship order can affect selection, so a generator cannot freely reorder or deduplicate records. Applicability, rank and bit-8 generation inputs are still missing. Neither the whole enclosing routine nor legal travel is claimed complete. Phase 2 remains open.

### 2. Validate relationship inputs, then supported generation — Phase 2, next task

First declare a bounded V16/V19 relationship fixture selection and runtime scenarios before inspecting target outcomes. Reconstruct the selected records independently, preserve their order and replay the established consumer. Use each release’s own ATTRIBUTE dictionary; production `AttributeDictionary.decode` currently hardcodes `ED722.xah` in both Swift and Python, so V16 attribute support must be validated explicitly. A vector-only pass does not establish attribute or routing parity.

Then construct a minimal controlled graph and derive the supported relationship fields without passing the desired stored relationship list as input. Check a straight connection, a branch and a reversed endpoint where applicable; refuse unsupported forms explicitly. Validate the fixed rule on declared discovery and disjoint held-out cases, including V16 where its format is admitted. Field semantics and legal travel remain separate claims until both are established.

For Phase 1, use release comparisons only when an independently established input or aggregation relationship appears. Match nodes/edges through demonstrated spatial/topological identity and full relevant inputs, never record addresses or tile labels alone. If quantities differ, first account for changed inputs, partitioning and preprocessing. Do not restart the stopped rounding/coefficient searches simply because another ISO is available.

### 3. Deliver a restricted edit — Phase 4 plus scoped Phase 5

The first user-visible partial-encoder target remains one street rename preserving the road graph. Continue the existing MMI/search metadata dependency work, then admit a precisely defined operation and integrate container length/allocation/integrity updates. Use V19 as the initial established writer target. Bring V16 into testing only after its name/MMI/association contract is verified; its absent VA01 house section is already a useful optional-section case.

The deliverable is a changed member, followed by a derived image whose intended name change and unchanged required graph/references pass independent readback in both viewers. Preserve existing POIs for a rename. Empty-POI generation remains a separate requirement for new-map fixtures, not a reason to delete sections during a rename. This restricted operation can progress without all new-road rules being solved, but does not complete the full Phase 5 exit.

### 4. Extend to new roads in dependency order

| Phase | V16 contribution | Required completion gate remains |
|---|---|---|
| 1 — Quantities | Another dataset to test fixed input/arithmetic/packing contracts | Supported forward quantity rule and independent changed-value validation |
| 2 — Relationships | Changed records consumed by the same executable | Applicability, order/multiplicity, controls/FE and supported travel/generation semantics |
| 3 — Hierarchy | Later release comparison of admitted detailed/coarse relationships | Generate hierarchy from supported detailed paths and quantities; cannot copy source selections |
| 4 — Names/addresses | Optional-section and metadata/search variation | Generate required associations/search metadata for each admitted edit |
| 5 — Writer/image | Eight-payload release versus nine-payload release; optional-section cases | Supported edits, relocation/container/manifest generation and both-viewer readback |
| 6 — Import | Regression dataset for the finished generator | Small provider graph converted using supported Phase 1–5 operations |
| 7 — POIs | Inventory only | Remains parked; hardware acceptance is also deferred |

The new-road dependency order remains **1 + 2 → 3**, required **4** alongside, then **5 → 6**. Report progress as supported behavior, generated fields and admitted operations. Test totals and hash counts stay supporting evidence. No phase exit is newly satisfied by this inventory.

## Evidence and reproduction

- [Comparison report](../../outputs/iso-v16-review/comparison.json), [run log](../../outputs/iso-v16-review/comparison.log), [small provenance manifest](../../work/map-release-review-evidence.json).
- [Native V16 capture](../../outputs/iso-v16-review/native-v16.json), [native V19 capture](../../outputs/iso-v16-review/native-v19.json).
- [Swift probe](../../work/MapReleaseReview.swift), [Python/raw comparison](../../work/map_release_review.py). This review introduces no new research-model unit tests; validation is the complete selected source comparison. The previously recorded 1,124-test suite was not rerun for these standalone probes/docs.

Build and run using fresh output paths:

```sh
swiftc -swift-version 5 -O -module-cache-path work/swift-cache-parity \
  explorer/Sources/Core.swift explorer/Sources/Geometry.swift \
  explorer/Sources/Attributes.swift explorer/Sources/Costs.swift \
  explorer/Sources/Names.swift explorer/Sources/Directory.swift \
  explorer/Sources/References.swift work/MapReleaseReview.swift \
  -o NEW_NATIVE_BINARY
NEW_NATIVE_BINARY Comand.NTG1.V16.iso NEW_NATIVE_V16.json
NEW_NATIVE_BINARY mbndvdca-entg1v19_valid.iso NEW_NATIVE_V19.json
PYTHONPATH=work:webapp python3 work/map_release_review.py \
  Comand.NTG1.V16.iso mbndvdca-entg1v19_valid.iso \
  NEW_NATIVE_V16.json NEW_NATIVE_V19.json NEW_COMPARISON.json
```

All writes target new artifacts. Both source ISOs and earlier frozen studies are unchanged. POI/class/reserved bodies were not semantically parsed or scored; full archive integrity hashing necessarily reads their bytes. Native/Python agreement is port parity, with an additional raw directory check; it is not independent proof of every field's meaning.
