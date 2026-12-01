# Original house-number lookup and bounded reader implementation

October 27, 2026. C2 address work now has original-firmware evidence for HNR
publication, metadata, indexed street lookup, numeric parsing and road-reference
chains. A same-width Vatican edit changes the native right-side number from 1
to 3. Monaco's two formerly opaque `00 00` records are backward aliases. An
additive Python lookup API implements the supported cases. Address generation,
header-count generation, locality/postcode semantics and address image export
remain unfinished.

The [restricted rename image](REA-RESTRICTED-RENAME-IMAGE.md) remains available.
This study does not alter that image, its writer, the old section-wide viewer
reader, or the historical checkpoint-bound planning documents.

## Original consumer path

All offsets below are decoded firmware file offsets, with runtime base
`0x0c002000`. Both retained v117 images execute the same relevant instructions.

| Offset | Observed role |
|---|---|
| 2430756 | Original `HAUSNUMMERN` publication callback, request mask `0x200`; publishes the frame into collection row +248 |
| 2394472 | Getter for that published frame |
| 2134904 | Metadata API, independently associated with diagnostic `acdbm_fe_hnr_infos` |
| 2137416 | Original section/level metadata helper |
| 2149112 | Original option reader; reads explicitly initialized configuration byte 1 |
| 2395236 / 2395304 | Original namespace/street-ID extraction |
| 3325380 | Indexed open and first numeric group |
| 3323630 | Numeric sides, complete reference chain and subsequent EOF |

Metadata forwards the stored header +36 word into context +12. Indexed open
requires that word and the index count to be **signed-positive**. This establishes
a consumer gate, not how the original offline compiler generated the word.
Version 5 uses three-byte big-endian index entries. An empty record returns -1.
Successful open preserves the queried encoded street ID at context +0, including
when the payload comes from an alias target.

The execution fixtures use original dispatch, metadata, namespace, index,
numeric and link-reference instructions. They provide an initialized collection,
ready root, configuration byte 1, stable epoch 7, locking and diagnostic services.
No metadata, numeric, index, reference or option result is hooked. The caller
supplies the retained HNR frame window. This is not a new whole-file HNR request,
complete boot, cache replacement, UI or device acceptance result.

## Paired synthetic controls and Vatican edit

The [controls declaration](../../outputs/rea-house-number-2026-10-27/controls-declaration.json)
precedes 16 profiles in both images: **32 cases, 74 consumer calls**. They cover
right numbers 1/3/255, left single, signed entry-word boundaries, empty index
range, wrong tag, missing published pointer, old version, section metadata,
null output and invalid section. The [strict independent check](../../outputs/rea-house-number-2026-10-27/controls-independent-verification-strict.json)
checks complete 128-byte contexts, collection/descriptor state, all synthetic
frame/index/padding bytes and the original refresh call chain.

The [source declaration](../../outputs/rea-house-number-2026-10-27/source-declaration.json)
then binds the retained Vatican member, namespace 2904 and frame at 7308/204.
Three profiles in both images produce **six sequences and 16 consumer calls**:
street 18's original right number 1, the byte-7505 edit to number 3, and empty
street 17. Every other serialized byte stays unchanged; header +36 remains 1.

The original parser writes both references: block 0 / byte offsets 1008 and
1060, resolving to actual road descriptors **1388 and 1440**. Both belong to
street 18's complete set of **seven** named road associations. The number edit
changes the numeric endpoints and preserves both selected roads. The
[strict source check](../../outputs/rea-house-number-2026-10-27/source-independent-verification-strict-2.json)
also verifies complete contexts, all 1,092,280 collection bytes, descriptor,
input identities and the EOF transition. EOF returns -1 but copies the current
reference into the previous-reference slots; it is not a no-write operation.

An initial strict checker mistakenly required the street's entire road list to
equal the two address references. Its positive case failed, making its seven
negative tests vacuous. The [failure record](../../outputs/rea-house-number-2026-10-27/source-strict-failure-1.json)
and original checker/tests are retained. The correction checks membership in
the seven-road set and adds a positive baseline. The corrected **eight tests**
pass; only the corrected log is accepted as semantic-refusal evidence.

## Version 5 backward aliases

Original indexed open at 3325642–3325700 interprets a nonempty record beginning
with zero as an alias. It reads the following big-endian base-128 distance and
continues at:

```
target street = current street - 1 - distance
```

Resolution repeats for chained aliases. Ten paired native controls cover a
canonical record, previous-record alias, distance 1, a chain and multi-byte
distance 129 (`00 81 01`). Complete open/EOF contexts match the independent model.
The host model additionally refuses incomplete markers, trailing data and
out-of-bounds targets. Those strict host refusals do not establish firmware
behavior on malformed inputs.

The two existing Monaco records are corroborated in **eight actual native opens**
(two alias/canonical pairs in both images):

| Alias → canonical | Shared street text | Actual selected descriptor | Numeric result |
|---|---|---|---|
| 6 → 5 | `ALSACE, AVENUE D` | 12002 | Right step-2 range 1–3 |
| 256 → 255 | `SAINTE-DEVOTE, PLACE` | 10374 | Right single 5 |

For each pair, complete 128-byte contexts match except the retained query ID.
Each selected descriptor belongs to the actual queried street's road
associations. [Independent alias verification](../../outputs/rea-house-number-2026-10-27/alias-independent-verification-2.json)
checks raw index/alias resolution, complete contexts, street text and roads.
This reuses exposed source members; it is not held-out validation. Version 4's
static alternate path is outside the admitted profile.

## Rejected count hypothesis

The native alias discovery supplied a concrete reason to test exactly one new
[predeclared count hypothesis](../../outputs/rea-house-number-2026-10-27/alias-count-hypothesis.json):
count nonempty side descriptors for every logical street after resolving aliases.
The rule predicts Vatican's 1 but predicts **913 for Monaco's stored 940**.
Its two aliases contribute one side each, not the required 29.

The complete [failed source result](../../outputs/rea-house-number-2026-10-27/alias-count-source-trial-1.json)
is retained and independently recomputed. There is no fitted correction,
alternative-count sweep or generator admission. The entry-word production rule
remains unresolved despite the now established consumer gate.

## Additive lookup API

[lookup_house_numbers](../../webapp/ntg/house_lookup.py) is an independently callable
reader for a complete version-5 frame and logical street ID. It returns the
queried ID, canonical ID, alias chain, numbers and road word references. It
supports one right single/step-2 group with an absolute first reference and
subsequent relative references. Empty records and the signed entry-word gate
return status -1. Malformed or unsupported profiles raise `InvalidError`.

The [adapter verification](../../outputs/rea-house-number-2026-10-27/lookup-adapter-native-verification.json)
compares **24 saved original native opens**: ten synthetic aliases, eight Monaco
opens and six Vatican original/edit/empty opens. It checks numeric endpoints,
expanded numbers, retained query and every original reference write. Nine
focused adapter tests cover positive lookups, chained/multi-byte aliases,
signed gates, frame/index bounds and unsupported profiles.

The adapter is not wired into the historical section-wide viewer API. That
reader and the restricted repacker remain byte-exact frozen dependencies.
Unsupported sides, multiple groups and delta-only starts are explicit boundaries;
this component does not claim general address coverage or write admission.

## Code evidence and next dependencies

The [code audit](../../outputs/rea-house-number-2026-10-27/code-audit.json) checks
**969 executed offsets, 124 raw branch targets and 63 literal reads** against
both firmware images and 199 retained REA captures. Initial instruction coverage
was complete but two namespace-helper literal words were missing from the saved
byte captures. Their exact 12-byte window was acquired once; the completed audit
passes. All 31 declared prior input bindings also pass.

Next follow a real requested-number filter and selected-link consumer, using
the now established context layout. The UI diagnostic near 2529605 and other
getter references at 2189868/2470964 are concrete leads, not established callers.
Locality/postcode association, relocation dependencies and header-count
production remain required for address-capable import. A1/B1 independent routing
and quantity inputs still gate general new-road generation; hierarchy and import
retain their original dependency order. Visual rename acceptance remains pending
the previously reported locked Mac; hardware acceptance remains deferred.
