# Original global locality text — November 4, 2026

All **560** names in the retained `ED722_3.ort` frame now decode through the
original tag-0 public reader **2481720** in both admitted firmware images under
the **unchanged shipped runtime profile 1**. Nine additional lookup-order controls
give **1,138 complete public entries / 18,208 original record decodes**. Every
returned 224-byte buffer, output guard and cached 16-name block agrees with the
independent text model. Metadata/context production and native text decoding run
original instructions.

The additive [production reader](../../webapp/ntg/locality_text.py) agrees with all
1,138 native results and returns the established [locality IDs](REA-POSTCODE-LOCALITY.md),
text, raw bytes, tag bytes, opaque trailer words and preserved framing metadata.
A readable [560-name inventory](../../outputs/rea-locality-text-2026-11-04/locality-names.json)
is saved. This remains source decoding, not a generated map, complete locality
section writer or loader/device acceptance.

## Format difference established from original code

Direct reuse of the old street-name parser failed before native scoring. This
global frame has 250 ten-byte dictionary entries but a declared **2,504-byte**
dictionary region. The remaining bytes are **`5a22673a`**, retained without a
meaning assignment. They are not assumed to be padding. Passing only the entry
bytes to the unchanged old parser still failed at a later prefix.

The original tag-0 paths reveal the second difference: bit-7 trailers are
**big-endian 16-bit continuation words**, rather than the street parser's byte
varints. The high bit marks continuation. The text reader skips the words;
the block producer additionally stores low15 values and a `0xffff` terminator
in its fixed cache lists. Their external reference meaning is unresolved.

For this source:

- Low five name-word bits reuse the preceding text, including its terminator
  for exact duplicates. Every 16-name anchor resets the prefix.
- Text uses the established ten-byte dictionary entries, literal escape 1,
  end marker 2 and literal run 3. Reserved controls and empty referenced tokens
  are refused by the production reader.
- Bit 6 adds the raw tag following text. The source has **24** such records;
  their tags are two bytes at count 560. Original code selects three bytes
  only when count is **greater than 65,536**; that larger-count boundary has
  static provenance here, not a new native source trial.
- Bit 7 adds the BE16 continuation list. All 560 source names have one, totaling
  **589 words**, with at most three per name. The lists remain opaque.

There are 35 anchor blocks, 503 reused prefixes, 1,451 dictionary-token operations,
55 literal operations, three literal runs and 62 explicit terminators. Maximum
decoded name length is 21 bytes; five names contain high Latin-1 bytes. The native
public contract truncates at NUL or 223 bytes and pads to 224; every stored source
name fits without truncation. Anchor keys and the four excess dictionary bytes
are preserved, not regenerated or given new semantics.

## Runtime profile failure and supported scope

The original fast block producer consults getter **2149112** at call **2481424**
before its global BE16 trailer path. Zero branches to **2481568**, skipping that
handling. The declared option-zero source trial returns status 0 for row 1 but
produces **`A HERAHN`** instead of **`AHN`**. The complete observed failure is
retained in the [ordered discovery probe](../../outputs/rea-locality-text-2026-11-04/order-probe.json)
and failed V3 trial. Status success alone would conceal the wrong content.

Both immutable software images independently store initial runtime bytes **1,0**
at decoded offsets 4552416/4552417, as also established by the older name-profile
study. The completed V4/V5 trials remove the fixture's option overlay and use
those unchanged source bytes. No desired option getter or setter result is
hooked. The separate [static profile account](../../outputs/rea-locality-text-2026-11-04/runtime-profile-evidence.json)
checks the branch, source pair and two local initialization stores of 1. It does
not establish the containing initializer's entry, header input, full boot path
or group selection. Some observation starts cover diagnostic string data and
must not be treated as procedure entries.

The admitted reader profile is therefore explicitly **1**. Profile 0 remains a
retained failed diagnostic for this source, not a newly passing case or a
universal runtime guarantee. Earlier ZE-name both-option evidence keeps its
original scope; it does not establish global ORT trailer behavior. The text
predictions are byte-identical across V3/V4/V5: neither names nor grammar were
retuned after the option-zero failure.

## Original pipeline and checks

The complete fast path is **2481720 → 2481944 → 2483164 → 2482776 → 2480128**,
with original context builder **2474776**, metadata **2130052**, getter **2394628**,
132-byte context copy, decompressor **2479350** and native string operations.
All tag-0 ID-to-row/group associations retain the prior checkpoint's contract.

Only runtime owner handle, lock services and fresh zeroed 16-KiB text-cache
backing are supplied. Each public call receives a fresh cache from the service;
actual cache-controller allocation/reuse or application lifecycle is not claimed.
The global root/cache pointer, group 3, ready state and current epoch are explicit
inputs. No context, text, dictionary token, field count or decoder result is
supplied by a hook. Actual ORTSNAMEN file publication has not executed.

[Independent verification](../../outputs/rea-locality-text-2026-11-04/independent-verification.json)
checks every complete public buffer and all **18,208 cache text slots** against
semantic predictions, plus **18,208 opaque trailer lists** against source words.
It checks complete 132-byte contexts, the owner's 1,024-byte metadata prefix,
full-owner hash continuity, cache flags/count, exact service arguments/call sites,
every original output-byte write and non-stack write confinement. Complete cache
bytes, owner hashes, original call records, branch sets and outputs agree across
both images. Each source read matches the frozen frame; none reads its four
dictionary-excess bytes in this bounded text path. That does not prove those
bytes irrelevant to loading, integrity or writing.

The [code audit](../../outputs/rea-locality-text-2026-11-04/code-audit.json) checks
**1,314 executed locations, 162 encoded relative targets and 131 literal loads**
against retained REA captures and both source images. It accounts for all 18,208
original record decodes and **37,554 original runtime-profile reads**. No shared
machine instruction semantics changed.

The original executable-range list was slow because it contained 3,584 repeated
or adjacent intervals. V5 merges them to 56 only after proving identical
admission for every address: **9,672 bytes**, address-set SHA-256
`8f448b33813500e794ef06268e960fe07911dc604c75c07eb6c96e19f8ef91f0`.
All **152** written V4 records exactly equal the V5 prefix, including full cache
and state hashes/calls. V4 was deliberately interrupted after V5 completed;
its terminal exit 130 and complete written prefix are retained. It has no
completion report. This is a performance/equivalence control, not another
source holdout or added semantic coverage.

All five [test groups](../../outputs/rea-locality-text-2026-11-04/text-tests.log)
pass, including **22** semantic report corruptions, **18** malformed/profile
refusals and explicit preservation of opaque profile/key/dictionary fields.
The production reader admits version 3 and runtime profile 1, validates all used
region extents/overlap/counts and exact stream/anchor consumption, and preserves
raw text plus the native public buffer. No Swift reader or viewer changed.

The current Python executable is **3.8.18**. The preceding frozen locality-ID
checkpoint incorrectly identified its annotation compatibility issue as Python
3.9; postponed evaluation is required for the installed version too. That
earlier failure/version text remains historical. The corrected identification
does not alter any code, native result or reader behavior.

## Next implementation dependency

Follow actual **ORTSNAMEN publication callback 2431152 → 2429240**, using the
already established request/pool/dispatcher contracts. Validate the original
root +1548 +96×group descriptor and its lifetime before claiming that the actual
loader establishes the source pointer. Group/format initialization remains a
separate supplier dependency; the original map-wide initializer's local stores
are leads, not completed execution.

Then generate supported locality text/word/anchor/trailer streams from semantic
inputs, resolving required dictionary-excess/key, class/catalog, parent/tag and
search-index meanings before full-section writing. Whole postcode +36 generation
and HNR's separate rejected 913-versus-940 hypothesis remain unresolved. The new
decoded inventory does not authorize complete locality or map export.

The full Phase 1–6 goal remains active: independent quantity/relationship/travel
generation, other entity/search/address inputs, supported hierarchy, general
writing and the licensed provider conversion still require their actual exits.
No source member, original ISO or viewer changed. No new map image or device
acceptance is claimed. POIs and hardware stay deferred.

Verify saved results with `PYTHONPATH=webapp:work python -m unittest discover
-s work -p test_locality_text.py -v`. Exclusive trial/report writers require new
versions; preserve all declared inputs, failures and frozen checkpoints.
