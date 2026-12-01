# Generated global locality records through original loading and readers

November 4, 2026. A new additive writer builds **ORTSNAMEN** frames from ordered
semantic records, without a source frame, dictionary, word rows, offsets or
stored parent IDs. Original whole-file loading, publication, text, numeric-class
and one-parent readers agree with all **492 records in 16 declared profiles**
in both firmware images. Insertions, removal, reversal and expansion rebuild
parent ordinals and all affected regions.

This advances the remaining Phase4 storage-generation work. It is separate from
the older per-tile **ZF-NAMEN** generator. Anchor-key meaning, sort/search
construction, group initialization and complete locality/image admission remain
open. It does not complete the non-POI implementation goal.

## Inputs and generated storage

The API is
[`ntg.global_locality_writer.encode_global_localities`](../../webapp/ntg/global_locality_writer.py).
Each `GlobalLocality` supplies a stable identifier, text, numeric class,
optional parent identifier, explicit one-hop-normalization policy, optional
opaque tag and opaque low15-bit trailer values. Ordered records, group,
the uninterpreted header profile word and eight-byte anchor keys are explicit
inputs. The returned table maps stable identifiers to the newly assigned
group/ordinal IDs. Missing parents and duplicate identifiers refuse.

The writer generates:

- A deterministic 250-entry, ten-byte dictionary selected from input text;
  unused slots are zero. Tokens, literals and runs encode the remaining suffix.
- Low5-bit shared prefixes, reset every sixteen records; class catalog ordinals
  and normalization/tag/trailer flags in each two-byte word.
- BE16 continuation trailers from low15 values, and two-byte tags through
  count65,536, three-byte tags above that threshold.
- Twelve-byte anchors with generated stream offsets and supplied opaque keys.
- Three-byte parent rows resolved by stable identifier, a sorted numeric class
  catalog, counts, aligned region addresses, framed size and zero alignment.

The supported new minimal frame is version3 with an empty supplementary region
at header84/88 and exactly 2,500 dictionary bytes. It does not copy or discard
the old source's opaque four dictionary-excess bytes. Their meaning for existing
files, other consumers or integrity remains unresolved; new minimal-frame
loading/reading does not establish that old-file excess can be removed.

Text input is Latin-1 bytes32–255, at most223 bytes, including the empty string.
This is a byte-range check, not a Unicode-printability claim. Other encodings
and controls refuse. Numeric classes are bytes, with at most127 distinct catalog
entries. Trailer lists contain at most15 low15-bit values. Tags/trailers and
numeric classes retain their established storage/consumer interpretation; no
geographic type or cross-table tag meaning is invented. One-hop normalization
does not mean terminal ancestry. A terminal parent remains a qualified sentinel.

Order and anchor keys are supplied; this API does not sort names or derive valid
search keys. It emits no ISO or image and does not enter either viewer's export
flow. Its explicit opaque inputs remain dependencies of the general writer.

## Declared semantic and native validation

The controls precede serialization and native scoring. Counts **0,1,15,16,17,
31,32,33** distinguish empty, partial and complete cache blocks. Other profiles
exercise repeated/empty names, 31-byte prefixes, Latin-1/case/punctuation,
223-byte names, class codes0/255,127 distinct catalog entries, tags0/65,535,
15 trailer values, terminal/one-hop/cyclic storage references and five related
edit layouts. All fields and counts come from the semantic inputs.

Every generated frame first passes a separate structural/semantic inverse that
imports no encoder, firmware engine or production reader. It checks every
region/padding byte, dictionary-entry structure, actual decoded text/prefix,
word flags/class, tag/trailer value, rebased parent, catalog, anchor and count.
The public Python reader independently checks every text/ID/class/flag/parent/
catalog/tag/trailer/stream-boundary field for all492 records.

Both unchanged firmware images then execute the existing pool-initializer prefix,
whole-file core, original allocation/alignment/trim/ORT callback, temporary-view
cleanup, getter/metadata, every text/class/normalizer call and final release.
Actual root/pool/file arrays feed the readers; parallel prototype root/source
regions are discarded. The application filesystem stat/read services,
owner/cache-backing/locks and supplied root/group/ready/epoch remain the
established boundaries from [the loading checkpoint](REA-LOCALITY-PUBLICATION.md).

| Independently verified operation/state | Count |
| --- | ---: |
| Paired generated files | 32 |
| Original loading/lifetime top-level entries | 352 |
| Public text entries, including lookup-order controls | 1,096 |
| Numeric class and one-hop entries | 1,968 |
| Actual original record decodes | 16,506 |
| Populated cache text slots and opaque trailer lists | 16,468 each |
| Original runtime-profile reads | 19,064 |
| Original long-text fallback paths | 4 |

Full65,536-byte pool hashes, root/collection/global/metadata/descriptor states,
filesystem ABI and actual call-site correspondence pass at every lifecycle
transition. Text checks include full224-byte outputs/guards, every populated
cache slot/list and untouched remainder, zero unpopulated slots, cache counts,
complete contexts/owner-prefix and owner-hash continuity, source reads, actual
service arguments, confined writes and every output-byte write. ID checks
include full guarded results, each original132-byte copy and mask overwrite,
complete owner/cache continuity, rebased semantic IDs and confined writes.
All paired state summaries and per-record streams are byte-identical.

The new empty/partial cases establish original populated cache count
`min(16, count - (ordinal & ~15))`. For rows without trailer bit128, the native
cached list defaults to **[group, ffff]**, from context+12; explicit lists replace
it. No further meaning is assigned to that default numeric group value.

The two223-byte names exercise original public-reader fallback: capacity224
exceeds literal223 at2482022, and cached strlen223 exceeds literal222 at2482036.
The original code obtains a second owner/context and decodes from the anchor
through the selected row again, producing the same correct public text. Those
38 additional decoder calls are included above, separately from populated-cache
slots. Existing shorter-source results remain unchanged.

The code audit reuses retained complete REA observations and verifies every
actually executed opcode, paired byte, signed relative target and literal:
**3,073 locations /362 targets /289 literal loads**. No instruction-engine
semantics changed. All32 original cores and32 ORT callbacks are accounted for.

## Storage-only width boundary and retained corrections

A separate predeclared check generates **65,536 and65,537 records**, with tagged
first records65,535 and`0x123456`, respectively. Independent inverse and public
reader check all **131,073 storage rows**, confirming two-/three-byte tag
widths at the exact threshold. These383,540/383,560-byte frames are **not**
executed in the declared small file pool; they contribute zero native rows.
The new model uses the correct `<=65536` threshold; the earlier frozen
source-specific text model is unchanged.

All native trials passed their first attempt. The first two checker versions
are retained: V1 overgeneralized the source's all-trailer profile-read count;
V2 assumed one context even for the newly exercised223-byte fallback. V3 corrects
those operation accounts against actual firmware branches/literals and also
requires the original default cached group list. Declared semantic inputs,
generator, generated artifacts, independent inverse/context model, pool model
and native records are unchanged. No names, IDs or outputs were fitted.

Six test groups pass **27 malformed/unsupported-input refusals and49 corruption
controls**. They also verify deterministic artifact bytes, stable-key edits,
public-reader parity and fallback accounting. A first test version changed an
unused dictionary token, which remained semantically valid. V2 changes only
that mutation to the token actually referenced by the first stream opcode;
the producer and inverse checker are unchanged. Both versions/logs are retained.

```sh
python3 work/test_global_locality_generation_v2.py
```

Execution, emission and storage-boundary scripts use exclusive output creation;
use a newly declared version/path for another experiment. Evidence and generated
files are in the
[generation checkpoint](../../outputs/rea-locality-generation-2026-11-04/manifest.json).
It inherits all bindings from the preceding publication checkpoint. Original
ISOs/source members are unchanged and are not re-read; no new vendor bodies are
opened. All execution/check processes for this checkpoint are terminal.

## Remaining implementation

Next trace the **global ORT anchor comparison/key and search path** through the
original code to replace explicit key/sort inputs. Do not transfer the old
unvalidated ZF punctuation/key hypothesis to ORT. Establish actual group ownership
when needed, and resolve required supplementary/profile/excess/integrity and
cross-table tag/trailer dependencies before claiming complete locality writing.
Whole populated postcode header+36, other name/MMI/language/search generation,
address counts/sides and relocated associations remain required.

Independent quantity, relationship and legal-travel generation remain critical
Phase1/2 exits before hierarchy/new-road claims. The supported hierarchy,
general writer, reproducible images and appropriately licensed provider-map
conversion still need their full independent geometry/entity/address/legal-route,
integrity and both-viewer checks. This component checkpoint is not a phase exit.
POIs and hardware acceptance remain deferred.
