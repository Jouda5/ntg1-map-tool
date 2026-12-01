# Postcode strings and indexed iteration — November 4, 2026

The additive [postcode stream encoder](../../webapp/ntg/postcode_stream.py)
generates version-3 packed text and 24-bit index boundaries from explicit
per-ID string lists. Original indexed open **3241152**, record parser
**3240242** and iterator **3240820** reproduce all **14 declared cases / 28
paired-image runs / 72 original entries / 44 decoded strings**. Complete
guarded contexts, status, ABI, original call chains and confined writes pass.

This admits string-stream/index generation. It does not admit a populated
whole postcode section or image: the populated header entry word is supplied
as a harness gate, and the IDs' association with localities or other entities
remains unresolved. The [canonical empty-section encoder](REA-EMPTY-POSTCODES.md)
retains its separate complete absence contract.

## Generated record contract

`encode_postcode_stream(owners)` accepts an explicit list/tuple of owner lists,
each containing strings in supplied order. Here, “owner” means only a logical
index ordinal; no city, locality or street identity is assigned.

| Generated component | Rule |
|---|---|
| Text | 1…15 characters, ASCII `0x20`…`0x5f` |
| Record head | `0x70 | (length - 1)`, plus `0x80` for the last string of that owner |
| Record body | Six bits per character, value `ASCII - 0x20`, most significant bits first, final byte zero-padded |
| Index | One relative byte boundary per owner plus a terminal boundary; each fits unsigned 24 bits |
| Empty owner | Repeated consecutive boundaries and no record |
| No owners | Empty boundary tuple and empty body |

At most `0x3ffff` owner slots are accepted. Payloads exceeding `0xffffff`
bytes are refused. Order, duplicates, spaces and leading zeroes are retained.
Numeric-looking strings deliberately use packed text, so `00123` stays `00123`.
This is a supported encoding policy, not a claim to reproduce vendor numeric
compression choices. Lowercase, Unicode, embedded NUL, empty strings, strings
longer than 15 characters and implicit owner lists are refused.

## Original consumption

Open projects an encoded tag-0 ID into a seven-bit group and an 18-bit ordinal
through original helpers **2395236 / 2395304**. With the supplied option enabled,
it calls metadata **2135558**, cached getter **2394684** and BE32 helper
**2394862**. Metadata supplies version at context +8, data pointer +16, positive
entry word +20, index pointer +24 and boundary count +28. The version-3 path
uses adjacent unsigned 24-bit offsets. Equal offsets reject an empty slot.
The next offset is checked for equality; the last-record flag governs later
iteration, rather than a stored end pointer.

Successful open records the encoded ID at context +4, initializes the numeric
baseline at +68 to −1 and executes the original parser. Packed text writes a
NUL-terminated buffer at +36 and advances the cursor at +52. The last-record
flag is stored at +12; iterator activity is at +60. A subsequent iterator call
returns −1 and clears activity after the final string, preserving the prior
text/cursor. Callers must honor status. The packed policy leaves the numeric
baseline unchanged. Epoch matching, supplied ready/cache state and option
selection are explicit runtime prerequisites.

The parser also has numeric and legacy-version paths. They are outside this
encoder's supported policy. Its 16-character text path truncates to 15;
generation therefore refuses 16-character strings instead of losing data.

The experimental frames start with the known empty header, place the generated
index at byte 104, align the body and move unused region pointers to the frame
end. **Header +36 is the supplied constant 1 in every populated experiment.**
These frames establish body/index consumption only; neither that word's general
meaning nor the remaining populated row families are generated or admitted.

## Verification and retained failures

The [semantic declaration](../../outputs/rea-postcode-callers-2026-11-04/stream-declaration-v2.json)
covers all four packed-character dispatch targets, lengths 1…5 and 15,
leading zeroes, punctuation/spaces, duplicate strings, multiple records,
empty slots before/after data, nonzero selected ordinals and groups 0/7/127.
Only the two lock services are hooked. Metadata, ID helpers, indexing, parsing
and iteration execute original instructions in both admitted software images.
The adapter checks caller ABI, full 80-byte contexts with 16 guard bytes,
serialized immutability and writes confined to context/stack.

[Independent verification](../../outputs/rea-postcode-callers-2026-11-04/stream-independent-verification.json)
reconstructs packed bytes through a separate bit-string implementation and
checks every 24-bit boundary from semantic input. It checks complete context
continuity through EOF, original calls, lock call sites/arguments and observed
write confinement. Both images' complete result objects agree.
All four [test groups](../../outputs/rea-postcode-callers-2026-11-04/stream-tests.log)
pass, including 13 unsupported input shapes and 11 semantic report corruptions.

The [runtime code audit](../../outputs/rea-postcode-callers-2026-11-04/stream-code-audit.json)
checks **418 executed locations, 47 encoded relative targets and 34 literal
loads** against retained REA captures and both original images. All four raw
signed-byte computed targets at 3240480/3240492/3240514/3240538 are exercised;
202 observed table reads agree with source bytes and retained branch edges.
The adapter retains cumulative observed branch sets in each call record;
they are not independent per-call edge snapshots.

V1 stopped in 12 nonempty cases because the static trace ended at the computed
dispatch and omitted valid target `0x0c319220`; the two empty cases passed.
V2 admits the four targets from the captured table. Cases, semantic model,
experimental frame construction and production encoder remain identical.
The failed records are retained as a harness admission failure, not a firmware
rejection of the generated stream. A separate first verifier mistook a lock
event's caller-PC field for its callee; its retained failure and corrected V2
checker leave the native records and semantic answers unchanged.

## Static caller leads and next work

The separate [caller audit](../../outputs/rea-postcode-callers-2026-11-04/caller-static-audit.json)
checks **429 static instruction locations, 44 relative targets and 72 literal
loads** for open, inverse finder **3241686**, ID helpers, comparison wrapper
**2436496** and FE-tag metadata stub **2135428**. It establishes no runtime
execution of the finder, comparator or FE-tag branch.

The finder constructs tag-0 group/ordinal IDs, opens each owner, iterates its
strings and compares query text with context +36. It initializes the output
to ordinal sentinel `0x3ffff`; the inspected match path writes context +4 and
sets activity +60 to 3. The comparison wrapper has initialization/framework
dependencies and is not established as ordinary `strcmp`. The inspected
FE-tag metadata branch leads to a diagnostic failure stub, so these streams
must not be assigned to detailed street-tag IDs from this evidence.

Next resolve comparator **2436496** and its actual initialization/callbacks,
then declare inverse-finder controls before execution. Establish the entity
namespace and populated header/row requirements before whole-section writing.
All source `.plz` profiles inspected previously were empty, so they provide
no populated ground truth. Reuse this completed stream matrix without treating
it as a new holdout. HNR header +36 remains a separate unresolved field; its
913-versus-940 hypothesis stays rejected.

No original member, ISO or viewer changed. There is no new map image or device
acceptance. Phase 1/2 quantity/relationship/travel generation, remaining entity/
search/address inputs, supported hierarchy, general writing and the licensed
provider conversion retain their required exits. POIs and hardware remain
deferred. Verify saved results with `PYTHONPATH=webapp:work python -m unittest
discover -s work -p test_postcode_stream.py -v`; repeat exclusive trial/report
writers only into a new version.
