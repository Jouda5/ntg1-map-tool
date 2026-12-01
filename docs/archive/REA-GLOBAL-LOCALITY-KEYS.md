# Default global locality keys, ordering and original anchor lookup

November 5, 2026. The original global-name lookup now executes its anchor
binary search, query-key production, selected cache blocks and exact text scan
on newly generated ORTSNAMEN data in both firmware images. Correct generated
keys find the declared first/middle/last names; a raw-text-key control misses
the first two. An additive API generates default weight/raw-tie order and
anchor keys, then rebuilds all locality storage and parent IDs.

This continues [global locality generation](REA-GLOBAL-LOCALITY-GENERATION.md).
The investigation began November4; its output paths retain that date. This is
a bounded default-profile component, not complete locality/search/image
generation or a Phase1–6 exit.

## Actual key production

Original **2435064 → 2438528 → 3846048 → 3836596** executes default object
initialization and an actual virtual dispatch. The initialized mode1 selects
the first/secondary bytes at **3837216 +20×raw_byte +8/+9**. A zero first weight
contributes nothing; otherwise the first and nonzero secondary weight are
appended. No speculative punctuation or uppercase stage is added. Case folding,
deletions, spaces, weighted digits and Latin-1 expansions come from the actual
immutable table. Alternate engine/locale selection remains outside admission.

The wrapper's capacity **9 limits source bytes**, reserving one for the
terminator. Eight input characters can therefore emit sixteen weight bytes
plus NUL. The core returns emitted size including NUL, negative when source
input remains; the wrapper returns the destination pointer. A nine-byte output
allocation would be insufficient for arbitrary expansions.

All **277 predeclared profiles** pass in both images, each cold wrapper then
warm core: **1,108 entries /554 real initializations /554 warm cores**. They
include every nonzero byte1–255, ignored characters, expansions, long prefixes,
and source capacities1,2,3,8,9,10,16,224. There are **no hooked services** in
this key family. Independent verification checks full outputs/unused bytes/
guards, every emitted write, each actual table-byte read, complete initialized
objects/ready state, all cold-only stores, ABI and exact paired access/call
records. The instruction engine is unchanged.

The retained exposed ED722_3.ort provides corroboration: all **35 anchor keys**
match the first eight full-text weights, NUL padded. All559 adjacent name pairs
are nondecreasing by full weights and raw-text tie, while raw-byte order has
four descents. This is reused data, not a holdout. The source-prefix and
single-weight controls also match all35 anchors; this source alone does not
distinguish those alternatives. Raw/uppercase prefixes match34. Native producer
controls separately establish secondary expansions, and the generated lookup
control below distinguishes raw keys from working weighted keys.

## Original global lookup

Function **3244522** receives runtime owner, base encoded group, query and
mode0, plus a stack output pointer. It materializes real locality context,
copies/prepares the query, creates its key, compares the twelve-byte anchors,
selects a starting block and scans actual reconstructed text. Important original
paths include:

| Operation | Original entries |
| --- | --- |
| Query key | 2435064 →2438528 →3846048 →3836596 |
| Anchor key length/comparison | 2437640 /2436940 |
| In-place query normalization | 2434824 →2438084 →3845958 →3836264 |
| Context, text blocks, candidate comparison | 2474776 /2480128 /2434880 |

The separately declared probe builds49 new `TOWN 000`…`TOWN 048` records,
numeric class2, group3, profile0, no tag/parent normalization/explicit trailers.
Its four anchors use either generated weights or deliberately raw prefixes.
Original pool-prefix/whole-file allocation, ORT callback and temporary cleanup
precede lookup. Queries are `TOWN 000`, `TOWN 016`, `TOWN 048`, `TOWN 999`, `ZZZ`.
Expected correct-key IDs0/16/48 and two misses were declared before execution.

| Independent result across both images | Count |
| --- | ---: |
| Original lookup entries | 20 |
| Original anchor comparisons /candidate comparisons | 70 /84 |
| Complete original cache blocks /populated records | 24 /144 |
| Correct-key successes /raw-control successes | 6 /2 |

Raw keys miss records0 and16 in both images, while record48 still succeeds.
The verifier independently reconstructs each binary-search/backtrack decision,
starting block and candidate sequence from the actual anchor bytes and query.
No stored target ID selects the answer.

Success checks all268 output bytes and guards: encoded ID, class2, catalog-high0,
default `[group, ffff]` list, untouched gaps and the full224-byte text buffer.
Miss leaves the output untouched. Every output write, actual service argument,
original context/cache prefix, full cold/warm collation object, block argument,
decoded cache text/class/list field, zero unpopulated slot and source read is
checked. Independent full65,536-byte pool hashes and complete root/collection/
descriptor/global/metadata snapshots establish loading and read-only lookup.

The application stat/read helpers, runtime owner/cache backing/locks, root,
group and ready/epoch retain the previously declared boundaries. Filesystem
driver acquisition and full initialization are not executed. The pool prefix
stops2380350. These are bounded original-instruction executions, not device use.

## Additive generation API

[`ntg.global_locality_index`](../../webapp/ntg/global_locality_index.py) exposes
`default_locality_weights`, `default_locality_anchor_key` and
`encode_global_localities_indexed(records, group, profile_word=...)`.
The last function sorts by full default weights then raw Latin-1 text,
preserves duplicate-text input order, derives each block's key and delegates
complete storage/parent rebasing to the preceding writer. Its512 constant
weight bytes match all256 paired firmware table rows and the original key
profiles. No firmware file is needed when using the API.

A reversed49-record input compiles **byte-identically** to the correct-key
frame exercised above, including every dictionary, key, word and address.
This establishes that complete compiled artifact under the original lookup;
it is corroboration of the same queries, not another native matrix. Additional
tests check digit-versus-letter ordering, stable duplicate order and parent
rebasing after sorting.

The API generates the declared default storage order. It does **not** establish
arbitrary query preparation, wildcard/nonzero mode, all Latin-1/case/punctuation
lookup outcomes, metadata combinations or locale switching. The new full lookup
admission is exact uppercase ASCII letters, spaces and digits in this four-anchor
layout. Other name profiles retain their earlier reading/storage evidence but
need their own search controls. Profile semantics and cross-table associations
remain explicit dependencies.

## Evidence, corrections and reproduction

The [checkpoint](../../outputs/rea-global-locality-search-2026-11-04/manifest.json)
inherits the preceding generation manifest. Fresh complete REA captures retain
the original key/query/search functions, virtual selectors/targets, initialization
and entire256-row weight table. Code audits verify paired opcode bytes, signed
relative targets and every literal: **157 /11 /16** key locations/targets/literals,
and **3,310 /371 /284** for whole-file loading plus lookup.

All277 key trials passed first attempt. Lookup V1 failed a host snapshot before
lookup; it read48 bytes starting at the object instead of object−8. V2–V5 stopped
on omitted original executable ranges: constructor3842336, tag helper2395360,
actual normalization target3836264 and prefix virtual3845576. Each correction
adds exact original code or fixes the snapshot origin, without changing engine
semantics, hooks, input keys/queries or expectations. These are harness stops,
not firmware rejections. V6 completes lookup. V7 retains full lifecycle/root/
pool/object and intermediate-cache state needed for independent verification;
its outputs equal V6 exactly. V7 is state-complete corroboration, not new query
coverage. Every failed version, declaration and result is preserved.

The initial key checker reused the full comparator's cold-store order. The key
entry stores object+28 before+24; its final object was already correct. Checker
V2 changes only that ordering expectation, retaining every original write/value.
Native key data and declared key/capacity models are unchanged.

All **six test groups /28 report corruptions /three input refusals** pass:

```sh
python3 work/test_global_locality_keys.py
```

Execution writers use exclusive output creation; declare a new version/path for
another run. The mutable latest handoff is not bound. Original ISOs/members and
all parent checkpoints are unchanged; only the already retained ORT body is
read for source corroboration. No new vendor/POI body or ISO is opened. All
execution/audit/check processes for this checkpoint are terminal.

Next broaden the original global lookup controls for query normalization,
weight-prefix collisions, repeated keys/duplicates, Latin-1/case/punctuation,
wildcards, nonzero mode and relevant metadata before expanding search admission.
Keep unresolved group/profile/excess/supplementary/integrity and cross-table
tag/trailer inputs explicit. Populated postcode header+36 and remaining name/
MMI/language/address generation are still required. Independent Phase1/2
quantity/relationship/legal-travel generation remains critical before hierarchy,
general writer and the independently verified licensed provider conversion.
The full goal stays active; POIs and hardware remain deferred.
