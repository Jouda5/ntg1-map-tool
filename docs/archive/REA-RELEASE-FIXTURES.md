# Release-specific inputs for REA routing studies

October 20, 2026. This implements the release-fixture preparation in [R1/R2](REA-RESEARCH-PLAN.md) and [the V16 execution sequence](V16-RELEASE-COMPARISON.md#next-execution-sequence). It prepares actual serialized input records for a subsequent producer/consumer harness. It does not implement relationship generation, candidate policy, or a legal-travel rule.

The six exact detailed members and the selection/scenario algorithm were [declared](../../outputs/rea-release-fixtures-2026-10-20/declaration.json) before their new relationship inventory was decoded. That declaration has SHA-256 `366160e5e1d9535a616f7516e1024fcdcc1359271314ff6fef3afdb69cca3900`. All are exposed discovery material: their vectors were previously decoded, and V19 also has prior relationship studies. None is a held-out semantic test. Matching VA01/MO00/FI2G labels are not used to match roads, records, partition boundaries or geography between releases.

## Implemented input boundary

[The standalone fixture builder](../../work/rea_release_fixtures.py) loads `ED423.xah` for V16 and `ED722.xah` for V19 explicitly. Each complete version-1 ATTRIBUTE payload is 8,200 bytes, containing an eight-byte header and 2,048 big-endian words. Independent `int.from_bytes` and `struct.unpack` reads agree on every dictionary entry. The dictionary member and section locations, member/payload hashes, header identity word and complete table are retained in the [validated fixtures](../../outputs/rea-release-fixtures-2026-10-20/fixtures.json).

| Release | ATTRIBUTE payload SHA-256 | Header identity word |
|---|---|---:|
| V16 / ED423 | `8b61094a2952c0f023a14d5f1994b5075c4d384e300d5dae8abe20c851156d9f` | 1,401,090,203 |
| V19 / ED722 | `dac706f8fd27f99258e0e83d9b54ba3c216d9d95c9bfd91234c2d776b456686a` | 1,499,061,669 |

The builder calls the production vector-block decoder, topology resolver and attribute primitives directly, supplying the correct table. It does not call the full map decoder or either ED722-hardcoded dictionary loader. No production code or ED722 geographic/writer guard changes are required.

For every selected member, the independent raw backlink/vector scanner and production primitives agree on every node coordinate and source address; every reciprocal link and its endpoints; direct/shared attribute association, expanded dictionary word, pair/list fields and local mode; and every physical local-record offset, control word, target, source/target endpoint, complete wide prefix and compatible reciprocal multiplicity. The independent scanner does not import the production geometry/attribute parsers. Complete vector payload hashes and section framing additionally match the frozen Swift release captures. This is independent raw/production relationship agreement, with existing Swift vector parity; a new native relationship implementation was not added.

| Member | Nodes | Links | Local records | Wide records | Bounded source descriptors |
|---|---:|---:|---:|---:|---:|
| `ED423_VA01_1.xac` | 101 | 106 | 26 | 10 | 9 |
| `ED423_MO00_1.xac` | 2,776 | 3,260 | 809 | 308 | 12 |
| `ED423_FI2G_1.xac` | 50,944 | 53,723 | 7,119 | 6,288 | 11 |
| `ED722_VA01_1.xac` | 163 | 178 | 76 | 12 | 8 |
| `ED722_MO00_1.xac` | 2,105 | 2,332 | 841 | 296 | 12 |
| `ED722_FI2G_1.xac` | 32,768 | 34,093 | 4,644 | 4,458 | 9 |
| Total | 88,857 | 93,692 | 13,515 | 11,372 | 61 |

There are no omitted nodes, unmatched links, unresolved local endpoints or decoder notes in these six inventories. This admits the sampled ED423 storage forms to these structural primitives; it does not establish general V16 routing support or geographic alignment.

## Bounded fixtures and physical order

Before decoding new outcomes, selection was fixed to the first two source descriptors in each category, in ascending member byte order, with at most 32 local records per descriptor: no local records, short-only, wide-present, mixed widths, both source-end groups, shared attribute, and cross-block target. Selected descriptors can satisfy several categories; duplicates are retained only within the actual source list, not introduced by overlapping selection categories. Every category is present in every sampled member. Category totals and any size exclusions are reported, rather than silently extending the selection.

Each selected descriptor retains its complete local list in physical tail order. No target/rank sort or record deduplication occurs. Exported fields include:

- The descriptor, shared-attribute descriptor, dictionary index and exact dictionary-word ISO address; own/shared raw payloads and override/scalar values.
- The local tail's member byte address and each record's physical ordinal, tail word index, member/ISO byte address and complete raw words.
- Exact control word, all three wide-prefix words where present, source/target endpoint bits, target-word source address and value, explicit block word where present, and resolved member-relative descriptor target.
- Every vector section's member offset, size, payload hash and complete 76-byte header, preserving a bridge to block ordinals.

An additional direct-byte export auditor, using neither local-reference parser, checks the actual exported words, locators, list endings, complete tail coverage and physical order against source bytes. Eight refusal/control tests cover reordered records, changed source words, changed targets, dictionary substitution, a wrong release dictionary, version/length errors and section truncation, plus an exact two-record source case and complete endian table check.

The declaration also fixes four reader-input scenario templates: source endpoint 0/1 crossed with record class 3/7. A caller can select short/wide records for the indicated source endpoint while preserving their physical relative order. Empty selections are legitimate inputs. This preparation does not run those cases through the firmware or infer the remaining caller state. The fixture records expose storage identity; they do not supply a runtime packed target ID, candidate rank limit, policy, cache state, desired comparison list or expected decision.

## Reproduction and boundary

From the repository root, use a fresh output filename; existing outputs are never overwritten:

```sh
python3 work/rea_release_fixtures.py \
  --declaration outputs/rea-release-fixtures-2026-10-20/declaration.json \
  --output NEW_FIXTURES.json
PYTHONPATH=work:webapp python3 -m unittest work/rea_release_fixtures_test.py -v
```

Each run verifies both full ISO SHA-256 identities and each release's own eight-/nine-file vendor manifest, and checks the frozen native report identities and declared member allocations. [Evidence metadata](../../outputs/rea-release-fixtures-2026-10-20/evidence.json) pins the builder, tests, reused parsers, declaration and result. Source images are read-only. Integrity hashing and whole-member framing may read other sections, but only the declared vectors and global ATTRIBUTE tables are semantically decoded; POI/reserve/name bodies remain outside this study.

The current R1 producer trace separately identifies a type-4 name-list/TMC record namespace. These local relationship fixtures do **not** establish its input lists: a local descriptor target or wide-prefix word must not be substituted for a TMC/name row merely because both consumers handle four-byte records. That source namespace needs its own provenance and declared extraction before comparison replay.

R2 and the established local-record-reader boundary can use these locators where their firmware contracts prove the transformation and runtime namespace. Counts, physical record replay and matching raw bytes do not generate new relationships, establish rank/bit-8 applicability, determine travel permissions, or close Phase 2. Straight/branch/reversed-endpoint forward generation and declared independent semantic challenges remain separate requirements.
