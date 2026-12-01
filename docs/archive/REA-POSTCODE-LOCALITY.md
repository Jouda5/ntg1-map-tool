# Postcode IDs and global locality metadata — November 4, 2026

The original postcode result's **tag-0 group/ordinal ID addresses global locality
word rows** through the `GR ORTSNAMEN` metadata path. Twelve declared composed
profiles pass in both original firmware images, including class lookup and
single-parent normalization with complete context/cache/output checks. A
header-selected source member then passes every one of its **560 rows** through
the original public class and parent accessors in both images.

The additive supported [Python reader](../../webapp/ntg/locality_ids_v2.py) reproduces
every saved source class/normalized ID and all 25 rows in the 12 synthetic
profiles. This establishes a bounded class/parent ID contract. Locality text,
actual loader/file-to-group initialization, populated postcode headers and
complete section/image generation remain separate dependencies.

## Original ID and cache path

The [preceding search checkpoint](REA-POSTCODE-SEARCH.md) identified the public
caller's result flow from postcode finder 3241686 into class accessor **2486826**
and normalizer **2496004**. Original group getter **3278384** reads a selected
20-byte runtime row: current index at `0x0c464498`, row base `0x0c5e7928`, group
halfword at row +4. This study supplies that row/index explicitly; it does not
execute their initialization or selection writers.

For tag-0 IDs, original context builder **2474776** projects the seven-bit group
with 2395236, calls metadata **2130052**, and uses getter **2394628**. The getter
reads the supplied root heap at **1548 + 96 × group**. Postcodes use the same
root and stride with a different pointer slot, **1612 + 96 × group**. The lower
18 ID bits select the row ordinal in each respective operation.

Metadata request bit 1 forwards the locality frame into a context as follows:

| Context field | Source |
|---|---|
| +4, u16 | Frame version +20 |
| +8, u32 / +12, u16 | Tag 0 / supplied group |
| +20 pointer / +24 count | Frame + BE32(+28) / BE32(+24) |
| +28 pointer / +32 count | Frame + BE32(+40) / BE32(+36) |
| +36 pointer / +40 u16 | Frame + BE32(+52) / low16 BE32(+48) |
| +44 pointer / +48 count | Frame + BE32(+64) / BE32(+60) |
| +80 pointer / +84 u8, version >2 | Frame + BE32(+96) / low8 BE32(+92) |
| +80 / +84, version ≤2 | Zero / zero |

Request bit 8 additionally forwards parent pointer **frame + BE32(+76)** to
context +52 and count **BE32(+72)** to +56. No dictionary or locality text is
decoded by these metadata/class operations.

The supplied runtime owner has a current epoch and initially empty field cache.
The builder executes actual metadata, stores its 132-byte context at owner +148,
tracks requested fields at +280 and group at +284, then executes original
**651408 → 665124** to copy all 132 bytes. It replaces the returned context's
first word with the cached field mask. Requests 1 then 9 add parent fields once;
later request-1 calls can return the fuller mask-9 cached context. The complete
1,024-byte owner state is checked. Only the runtime owner handle and lock
services are supplied; metadata/materialization/copy answers are not hooked.

## Class and parent behavior

Public class accessor **2486826 → 2486618 → 2486248** checks the ordinal against
context +48, reads the name word at +28 with stride two, and returns:

- With a catalog: the low byte of the u16 row selected by the word's high byte.
- Without a catalog: the low nibble of the word's high byte.

These remain numeric class codes; no external locality taxonomy is assigned.
Flags are retained as raw bytes. Normalizer **2496004** tests word low-byte bit
`0x20`. If clear, it returns the original ID. If set, it obtains request-9
metadata, reads exactly one three-byte parent row through **2476286**, projects
its low18 bits and reconstructs a tag-0 ID with the same group. It does not walk
to a terminal ancestor. Parent upper six bits are ignored. This is separate
from name tag bit `0x40` and its single-hop tag accessor.

The synthetic chain control maps row 2 to row 1 even though row 1 itself has a
parent of row 0. Other controls cover group 0/127, selected runtime rows 0/1/99,
later and duplicate postcode owners with different classes, catalog high-byte
values, version-2 fallback, an unaligned source frame, parent upper bits and
postcode misses/empty slots. The [predeclared matrix](../../outputs/rea-postcode-locality-2026-11-04/execution-declaration.json)
passes **108 top-level entries, 68 complete context copies and 28 metadata
loads** in the paired run.

Synthetic name frames contain class/parent metadata and unused empty regions;
they are not generated complete locality-text sections. Nonempty postcode
frames retain the explicitly supplied positive **header +36 = 1** gate. No
populated postcode count rule follows.

## Complete selected source corroboration

The [header-only inventory](../../outputs/rea-postcode-locality-2026-11-04/ort-header-inventory.json)
read the first 24 bytes of all 16 `.ort` members and selected the smallest by
directory size, then filename. The 9,068-byte **ED722_3.ort** body stayed reserved
until the metadata model and synthetic execution controls were declared. Its
later bounded read reverified all nine vendor payload MD5 checks by streaming.
Other ORT bodies were not inspected. The disc has historical exposure, so no
never-seen or representative holdout claim is made.

The [retained source](../../outputs/rea-postcode-locality-2026-11-04/source/ED722_3.ort)
has SHA-256 `f1d34412cca191e2c79245ca8336577015b8e36756a65e205f80f638d0f43e62`.
Its `ORTSNAMEN` frame has version 3, header profile word 3, 560 word/parent rows
and a 22-entry catalog. The supplied cache points to that complete frame with
explicit runtime group **3**. The native metadata does not inspect its tag; this
replay does not establish the actual loader's registration or imply a general
header/filename-to-group rule.

The [complete source replay](../../outputs/rea-postcode-locality-2026-11-04/source-independent-verification.json)
passes **1,120 paired row runs / 2,240 public accessor entries / 2,288 context
copies**. All 24 flagged-parent rows execute one original parent read per image.
Complete contexts, cache continuity, guarded output, every aligned copy write,
source read bytes and both images' complete per-row result records agree.
There are 3,604 retained deduplicated source-read entries; original execution
enforces ABI, source immutability and confined writes. The source study does not
run postcode lookup against vendor postal codes: all previously read vendor
postcode sections were empty.

The [synthetic code audit](../../outputs/rea-postcode-locality-2026-11-04/code-audit.json)
checks **1,506 executed locations, 170 relative targets and 128 literal loads**.
The [source audit](../../outputs/rea-postcode-locality-2026-11-04/source-code-audit.json)
checks **733 locations, 85 relative targets and 72 literal loads**, including all
2,288 original copies and 48 parent reads. The admitted computed memcpy edge
is **665208 → 665450**, derived from its raw MOVA anchor 665456 and the aligned
132-byte length. Other generic libc copy profiles are not admitted by this
study. Retained REA captures and both source images supply the byte evidence.

## Reader and verification

`ntg.locality_ids_v2.read_locality_ids(frame, group)` returns immutable records
with encoded ID, class code, raw flags, parent ordinal, one-hop ID and full
catalog word where present. A qualified terminal-parent sentinel remains in the
raw one-hop result; `one_hop_valid` identifies its absence. The frame's profile
word is preserved without assigning its meaning. Supported versions are 2/3
with equal word/parent counts, bounded nonoverlapping row regions and valid
catalog/parent references. Unsupported profiles are refused explicitly.

[Reader verification](../../outputs/rea-postcode-locality-2026-11-04/reader-verification.json)
matches every selected source row against both original class/normalization
results: **2,240 result comparisons**, plus all 25 semantic rows. All four
[test groups](../../outputs/rea-postcode-locality-2026-11-04/locality-tests.log)
pass, including **17** semantic state/copy/ID corruptions and **18** malformed
input/group refusals. No Swift reader or viewer change is included here.

V1 of the production reader failed to import under installed Python 3.9 because
its union annotation was evaluated immediately. V2 adds postponed annotation
evaluation; class/function ASTs are identical. The failed source, declaration
and diagnosis remain retained. No native trial, semantic model or supported
reader policy was retuned.

## Next work and limits

Use the established tag-0 metadata path to execute the original text reader
**2481720** and its cache/decompression helpers on this same selected ORT frame.
Verify complete decoded text and ID association before adding text/name search
or generation claims. Separately follow actual `ORTSNAMEN` publication callback
**2431152 → 2429240** and group registration to remove the supplied cache-pointer
boundary where required. Static registry evidence alone does not close it.

Resolve populated postcode header/row requirements before whole-section writing.
HNR's separate 913-versus-940 count hypothesis remains rejected. Phase 1/2
quantity/relationship/travel generation, other entity/search/address inputs,
hierarchy, general writing and the licensed provider conversion retain their
actual exits. No original member, ISO or viewer changed; no new map image or
hardware acceptance follows. The full goal stays active, with POIs and hardware
deferred.

Verify saved results with `PYTHONPATH=webapp:work python -m unittest discover
-s work -p test_postcode_locality.py -v`. Exclusive trial/report writers require
new output versions; preserve all declared and frozen inputs.
