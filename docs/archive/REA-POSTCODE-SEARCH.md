# Original postcode comparison and inverse search — November 4, 2026

Original full comparison **2436496** and inverse finder **3241686** now pass
all **41 declared cases** in both admitted firmware images, with first and
repeated calls per case. This totals **164 top-level entries**, including
**84 finder entries**, **196 comparisons**, **116 indexed opens**, **80 iterator
entries** and **200 metadata calls**. All 36 finder successes and 48 misses
agree with independently derived exact string matching and first-owner order.

The original default collation object initializes through its real constructors
and virtual calls. No comparison, initialization, metadata, parser or finder
answer is hooked. Only the existing lock-service boundary is supplied. This
extends the [generated string/index contract](REA-POSTCODE-STREAM.md); it still
does not establish populated section-header generation or actual entity-table
association.

## Comparison contract

Wrapper 2436496 lazily initializes a 32-byte object at runtime address
`0x0c5810c4`, guarded by the flag at `0x0c45b8a0`. Original constructors
**2439380 / 2439368** set its vtables, mode and comparison mapping. The complete
object and all 12 initialization writes, including the flag, agree with the
predeclared model. Across both images there are 76 cold initializations; warm
calls preserve the object and perform no initialization writes.

The actual full-comparison path is:

`2436496 → 3845408 → virtual method 3834760 → virtual method 3834928 → 3835040`

The selected default mode uppercases through original **3836120**, reads the
two primary weight bytes at `3837216 + 20*character + 8`, compares their streams,
then resolves equal weights using the complete original unsigned byte strings.
The output table maps weight differences to **−4/+4**, raw-string differences
after equal weights to **−3/+3**, and exact equality to **0**. These are full
string comparisons, unlike the earlier bounded-prefix name operation. The
declared ASCII cases cover empty strings, prefixes, upper/lower case, digits,
leading zeroes, spaces/hyphens and ignored punctuation. They do not admit all
locales, high-byte query characters, alternate object modes or collators.

For example, `AB` and `A!B` have equal selected weights but compare nonzero.
Likewise `A-B` and `A B`, or `AB1` and `ab1`, are not exact matches. The generated
postcode strings remain restricted to their established packed alphabet; this
comparator study does not widen the encoder's character policy.

## Finder behavior

The [execution declaration](../../outputs/rea-postcode-search-2026-11-04/execution-declaration.json)
contains 20 standalone comparisons and 21 finder cases before execution.
Finder input is `(context, group, query, output-ID pointer)`. With the supplied
ready/cache/epoch/option state, it:

1. Initializes the output to sentinel `0x0003ffff`, records the epoch and obtains
   the group's metadata through original 2135558.
2. Enumerates owner ordinals in ascending order, constructs tag-0 IDs using
   original 2395424, and opens each with 3241152. Empty slots do not match.
3. Compares each decoded string through the complete original comparator and
   advances with 3240820 after nonmatches, including terminal EOF observation.
4. Returns the first matching owner ID and status 0, with context activity +60
   set to **3**. An ordinary open iterator uses activity 1; these states must
   not be conflated. A miss returns −1, sentinel output and activity 0.

Checks include first/middle/last records, later owners with empty slots,
duplicate records and duplicate owners, groups 0/7/127, exact 15-character text,
leading-zero/prefix/suffix/case/punctuation misses, empty query, all-empty owner
tables, the complete canonical empty section and missing cached metadata.
The finder stops at the first duplicate owner, not the last. Every case executes
twice in a persistent object: initial cold state and subsequent state, with fresh
guarded context/output buffers. Cases that never compare text leave the collation
object uninitialized in both rounds.

Experimental nonempty frames still supply **header +36 = 1** as a positive
harness gate. Its general meaning is unresolved. The empty-section control
uses the already established complete 104-byte absence profile instead. No
populated source `.plz` body, whole-section admission, actual cache publication,
device execution or new image is claimed.

## Independent verification

[Verification](../../outputs/rea-postcode-search-2026-11-04/independent-verification.json)
checks complete 80-byte contexts and 16 guard bytes, guarded output IDs, compared
text/order/results/context snapshots, cold/warm object continuity, all 32 object
bytes and exact initialization writes. A separate exact-string protocol derives
the first matching owner and miss behavior without using the collation model.
It checks complete independently reconstructed experimental frames/indexes,
unchanged query/text buffers and the full supplied cache by digest. Original
ABI and source immutability pass in the execution adapter; independent write
checks confine changes to the declared context/output/object/flag/stack regions.

All four [test groups](../../outputs/rea-postcode-search-2026-11-04/search-tests.log)
pass, including **20** semantic report corruptions. The
[instruction/data audit](../../outputs/rea-postcode-search-2026-11-04/code-audit.json)
checks **869 executed locations, 102 encoded relative targets and 76 literal
loads** against retained REA evidence and both images. The two actual virtual
edges agree with their source tables. It checks **784 vtable reads, 2,596
weight reads and 196 result-table reads**; all five signed-result entries are
exercised. Branch sets are cleared for each top-level call.

Native execution passed its declared model on the first trial. The initial
independent checker undercounted parser entries by omitting the original EOF
probe; corrected V2 accounts for each exhausted nonempty owner. The first
corruption test reassigned a query to its existing value, so it correctly
remained valid; V2 actually changes that query. Both failures and their original
sources are retained, without changing declared cases, semantic models,
production encoders or native results. The failed test source is archived in
the output directory; corrected V2 is the active test.

## Locality-ID association lead

Retained original diagnostics name finder 3241686 as
`get_first_ort_nid_of_plz` in `xac_plz.c`: an apparent locality-name-ID operation.
The [partial caller scan](../../outputs/rea-postcode-search-2026-11-04/namespace-leads.json)
finds its sole literal-reference candidate at **2661976**, with actual call
**2661984** inside entry **2661778**. No direct BSR candidate was found. This
does not exclude computed/global callers.

The [static caller audit](../../outputs/rea-postcode-search-2026-11-04/caller-association-static-audit.json)
checks **772 locations, 80 relative targets and 169 literal loads**. On the
inspected success path, the public caller passes the finder's output word at
`SP + R8` to original class accessor **2486826** at call **2662016**; it later
passes that same ID to **2496004**. The earlier [class operation](REA-MMI-ELIGIBILITY.md)
establishes a bounded ZE-kind path for 2486826, not this new tag-0 association.
Here the group argument comes from original **3278384**. None of these outer
caller/metadata compositions has executed in this study.

The initial public-caller capture omitted a tail of its traced body; a retained
additional capture closes that gap. V1 of the static checker also requested a
field supplied by `trace` from the lower `decode` API; V2 reads the decoded
literal address directly. Both failures are retained. They do not change the
native search results or establish a populated-header rule.

Next trace group producer **3278384**, the tag-0 context/class path reached
through **2486826**, and accessor **2496004** from this concrete caller. Establish
the actual global name table and ordinal association before generating links.
Also resolve required populated header/row meanings before whole-section
writing; never turn the supplied positive gate into a count formula. HNR's
separate 913-versus-940 count hypothesis remains rejected.

Phase 1/2 quantity/relationship/travel generation, remaining entity/search/
address inputs, supported hierarchy, general writing and the licensed provider
conversion remain required. The complete goal stays active. POIs and hardware
acceptance remain deferred. No original member, ISO or viewer changed.

Verify saved results with `PYTHONPATH=webapp:work python -m unittest discover
-s work -p test_postcode_search_v2.py -v`. Trial/report writers create files
exclusively; use new versions for further execution.
