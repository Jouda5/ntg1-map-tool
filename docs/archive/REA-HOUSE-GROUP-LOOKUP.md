# Original address-group iteration and candidate selection

October 27, 2026. The original caller at decoded offset **3248552** now executes
with original HNR publication, metadata, indexed open, number membership and
group iteration. It returns the index of the **first street candidate containing
a matching group**, or -1. The new additive API implements this behavior for
supported right-side groups, including multiple groups and relative road
references between them. Address-point and route-destination selection remain
unfinished.

This extends [the verified number predicate](REA-HOUSE-NUMBER-MATCHING.md) and
[indexed HNR lookup](REA-HOUSE-NUMBER-CONSUMER.md). Their historical sources,
checks and checkpoint bindings remain unchanged.

## Original caller and iterator

The caller ABI is `R4 = encoded street-ID array`, `R5 = signed candidate count`,
`R6 = requested number`. It opens candidates in input order using original
3325380, checks each group with original 3326216, and advances with **3325070**.
That iterator takes the context pointer, locks, checks the epoch, calls the
original numeric parser 3323630, checks the epoch again and unlocks. A stable
initialized epoch 7 is explicit in this profile. Epoch changes and wider
initialization are outside the admitted operation.

The caller allocates **80 bytes** for its context on the stack. Both complete
source and synthetic checks predict that allocation byte-for-byte from an A5
initial state. The earlier 128-byte harness remains valid for its allocated
context and extra untouched guards; this caller establishes the smaller actual
allocation used on this path.

The first discovery pilot stopped at previously undeclared code 3325070. This
was a harness boundary, not firmware rejection. The initial producer and failure
are retained. After the exact iterator code and literal targets were inspected,
its reached instructions were added, with no iterator result hook. The second
pilot demonstrates a later group whose reference continues from the previous
group's absolute road reference.

## Independent controls and actual source

The [frozen control declaration](../../outputs/rea-house-group-lookup-2026-10-27/controls-declaration.json)
contains **34 profiles in both images: 68 original caller cases**. They include
first/later group, first/later/reordered street, early return, duplicates, empty
records, zero/negative candidate counts, wrong encoded tag, chained aliases,
ascending/descending run and step-2 range, parity, multi-reference groups,
negative relative references and word-index wrap.

The independent model imports no engine or producer. It parses the raw index,
aliases, numeric groups and reference chains, predicts the returned index and
all 80 final context bytes, and predicts the complete consumed reference
sequence. The [control check](../../outputs/rea-house-group-lookup-2026-10-27/controls-independent-verification.json)
also checks the exact candidate input prefix, original open/predicate/iterator/
parser call counts, complete publication collection and descriptor, input array
canaries, and that all consumer writes stay within the stack. Existing locking
and diagnostic services remain explicit. Metadata, numbers, references and
selection results are not hooked.

After those controls passed, the [source declaration](../../outputs/rea-house-group-lookup-2026-10-27/source-declaration.json)
froze **16 profiles in both images: 32 cases** over the existing Vatican and
Monaco members. Vatican tests put empty street 17 before and after street 18,
for queries 1 and 3, with the original and same-width numeric edit. Monaco tests
alias/canonical order, the 1–3 step-2 range and single 5. This reuses exposed
source data and is not held-out validation.

The [strict source check](../../outputs/rea-house-group-lookup-2026-10-27/source-independent-verification-strict.json)
passes all 32 complete contexts, collections and descriptors. It independently
reconstructs every source byte and the exact one-byte Vatican edit, checks
physical namespace and frame extent, and associates **all 54 consumed native
reference writes** with actual road descriptors owned by the queried streets.
There are 18 successful list calls. No HNR entry word or source image changes.

## Implemented multi-group API

[read_house_number_groups / find_house_number_group](../../webapp/ntg/house_groups.py)
support a complete framed version-5 HNR section and logical street IDs in that
one namespace. Supported records contain positive right-side single, consecutive
run or same-parity step-2 groups. The first reference must be absolute; subsequent
references can continue within or between groups, including native 15-bit word
wrap. Backward aliases keep the queried ID and expose the canonical ID/chain.

`find_house_number_group` preserves candidate order and selects the first matching
group in the first matching street. The result includes the selected group,
serialized offsets, numeric range and its complete existing road-reference
chain. An empty list or no match returns index -1. Malformed and unsupported
profiles raise `InvalidError` as host profile boundaries, not as claims about
firmware handling of malformed input.

The [API comparison](../../outputs/rea-house-group-lookup-2026-10-27/api-native-verification.json)
passes **98 original native cases** in the API domain. It checks returned list
index, query identity, actual selected group's numeric endpoints, serialized
cursor/chain pointer and every original selected-group reference write. The two
wrong-tag native cases are explicitly excluded because this API takes logical
IDs, rather than malformed encoded tags. Eight focused API tests and seven
checker tests pass. The checker tests include a positive complete report and
rehashed index/context/reference/iterator/list/collection corruption refusals.

This is an additive independently callable reader API. It is not integrated
into the historical section-wide viewer API and does not alter the restricted
repacker or admit address image export. Left sides, other numeric forms,
delta-only first records and unsupported modifiers remain explicit boundaries.
The HNR header-count rule, locality/postcode associations and relocation rules
remain required for address generation.

## Evidence and next dependency

The [code audit](../../outputs/rea-house-group-lookup-2026-10-27/code-audit.json)
checks **1,096 executed offsets, 145 raw direct branch targets and 68 literal
reads** against both firmware images and **203 retained REA captures**. The
original instruction engine is unchanged. This is initialized original code
over retained HNR frame windows, not a complete boot or new whole-file HNR read.

A new [outer-caller capture](../../outputs/rea-house-group-lookup-2026-10-27/outer-address-caller.rea.json)
and [bounded static trace](../../outputs/rea-house-group-lookup-2026-10-27/outer-address-caller-static.json)
establish a concrete next path at **3253916**: indexed open at call site 3253990,
number predicate at 3254028, then **3327658** at 3254044 and **2166072** at 3254088.
The latter helpers receive the matching context/reference-derived values.
Their exact reference/result ownership and address-position semantics still
need to be established. Static call relationships are not runtime acceptance.

The full implementation goal remains active. Main routing/quantity generation,
hierarchy, broader addresses and import remain incomplete. The experimental
[restricted rename image](REA-RESTRICTED-RENAME-IMAGE.md) remains available;
its native/browser visual acceptance is pending the previously locked Mac.
Hardware acceptance remains deferred.
