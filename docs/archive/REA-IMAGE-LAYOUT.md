# Fixed rename: actual image layout, allocation and integrity dependencies

October 27, 2026. Read-only acquisition of the actual source image confirms that
the fixed Vatican rename retains its existing sector allocation. Both ISO9660
and Joliet reference the same ten files, all 256 FLDB payload allocations form
a contiguous sector partition, and the 596 bytes consumed by the edited member
are acquired source zeros. The edited carrier's regenerated MD5 is
`a78907aab5dd71694fc7ceaded1d6145`, independently reproduced with raw splices.
No changed carrier or image has been emitted yet.

This extends the [source native-delivery checkpoint](REA-SOURCE-EXTENT.md).
All 2,001 bindings in that checkpoint are preserved. The new work uses ordinary
filesystem parsing and hashing; the completed firmware/native caller matrices
are reused.

## Source identity and acquisition

The source is `mbndvdca-entg1v19_valid.iso`, 4,670,652,416 bytes. Its independently
verified full SHA256 is:

```
2ac3b6086f895dd9bd14c4410756c45c79658ade9b88572522c5e34059947505
```

The [bounded acquisition contract](../../outputs/rea-image-layout-2026-10-27/acquisition-contract.json)
permits volume descriptors, both directory trees/path tables, manifests, the
retained target metadata/member, and the target's 748 padding bytes. The
[trial](../../outputs/rea-image-layout-2026-10-27/acquisition-trial-1.json) captures
32,799 exact bytes. The source is opened `rb`; file identity is checked before
and after acquisition and independent verification.

The [complete independent check](../../outputs/rea-image-layout-2026-10-27/acquisition-complete-verification.json)
rechecks captured bytes against the source, verifies both raw namespace
inventories and all four endian path-table copies, and compares Joliet files
and manifest parsing with the existing Python viewer. Its independent raw
directory check is explicitly scoped to this source's flat root.

No unrelated member body is decoded or saved. A separate declared
[opaque-hash contract](../../outputs/rea-image-layout-2026-10-27/opaque-hash-contract.json)
reads source bytes for integrity digests only. All nine current source payloads
match the vendor MD5 manifest. The full source SHA256 and all nine payload MD5s
are independently recomputed.

## Filesystem and physical ownership

Primary descriptor 16 and Joliet descriptor 17 declare a 4,670,650,368-byte
volume. The actual source image has **one additional 2,048-byte sector** beyond
that volume. A writer must retain the full actual image length and that sector.

The source has one root directory in each namespace. Both reference exactly
the same ten physical file extents, including the manifest. There are no
in-namespace file aliases, file-sector overlaps, metadata/file-body overlaps,
extended/interleaved/multi-extent files, or nonempty directory system-use data
in the acquired source. Primary names and Joliet names can differ; file
association uses the identical physical extent, not guessed filename rewriting.

The selected carrier begins at ISO byte 16,650,240 and remains 133,203,968 bytes.
Its 9,760-byte retained metadata ends before the first payload allocation at
10,240. Every payload's rounded end equals the following payload's start, and
the final rounded end equals the exact carrier length. Thus all 256 payload
allocations partition the carrier's payload sector range without gaps or
aliases.

For `ED722_VA01_1.xac`, the parent native-delivery study already proves the
unchanged six-sector read footprint. Actual source acquisition additionally
confirms all 748 bytes from its old logical end to the next member are zero.

| Layout | Member bytes | Consumed source zeros | Remaining padding |
| --- | ---: | ---: | ---: |
| Original | 11,540 | 0 | 748 |
| Baseline | 12,124 | 584 | 164 |
| Edited | 12,136 | 596 | 152 |

Together, exclusive filesystem ownership, the complete FLDB sector partition,
the native read footprint and acquired padding support reuse of this existing
allocation for the frozen edit. Scope is the exact selected member and saved
layouts with unchanged start and rounded extent. The ordinary writer and
changed-image acceptance checks remain to be implemented.

## Exact image dependency ledger

The [ledger](../../outputs/rea-image-layout-2026-10-27/extent-and-image-ledger.json)
identifies four length-preserving patch intervals for the edited image:

| ISO byte offset | Width | Generated content |
| --- | ---: | --- |
| 16,659,896 | 4 | Member length, little endian: `682f0000` |
| 16,659,924 | 4 | Proven firmware CRC, little endian: `f6d23fc8` |
| 149,837,824 | 12,136 | Frozen edited whole member; replaces the old member plus 596 acquired zero bytes |
| 61,856 | 32 | Lowercase ASCII carrier MD5: `a78907aab5dd71694fc7ceaded1d6145` |

All ISO/Joliet directory records, path tables, volume descriptors and lengths
remain byte-exact because neither file extent nor either file length changes.
The manifest remains 471 bytes; its other eight digest entries, filenames,
ordering and CRLF endings remain byte-exact. The carrier header, other 255
directory rows and all bytes outside these intervals remain byte-exact.

The [hash trial](../../outputs/rea-image-layout-2026-10-27/opaque-hash-trial-1.json)
generates these carrier digests without writing a carrier or ISO:

| Layout | Carrier MD5 |
| --- | --- |
| Original | `5296bac4de5698f0d0ea4602a768b5da` |
| Baseline | `c4c7f264859329364394db4142e2bcf1` |
| Edited | `a78907aab5dd71694fc7ceaded1d6145` |

The [independent verification v2](../../outputs/rea-image-layout-2026-10-27/opaque-hash-independent-verification-v2.json)
reconstructs members through a separate raw frame splice, computes the CRC with
the independent model, and applies raw field/body edits using different chunk
boundaries. It checks all reported patch offsets, lengths and before/after
identities, the exact manifest patch, each source payload digest and the full
source hash. It imports neither the hash producer nor the byte-overlay module.
The earlier verification and its producer remain preserved.

## Implemented components and validation

`iso_layout.py` inventories both namespaces, endian path tables and directory
records through caller-controlled reads. `byte_patch.py` provides in-memory
length-preserving overlays with exact before-byte preconditions and overlap/
extent refusal. It performs no file IO or mutation admission. The hash producer
uses those overlays only to derive candidate digests.

Six ISO controls pass, six byte-overlay controls pass, and seven metadata-report
refusal tests pass. They exercise endian/path-table inconsistencies, directory
sector framing, extended records, chunk crossings, source precondition failure,
overlap, resize, namespace aliases, false padding and incorrect image extent.

No changes were made to the production reconstruction-only writer or the
frozen native engine. The new acquisition and hash contracts, complete results,
independent checks and prior source checkpoint are bound by the new manifest.

## Next implementation

Implement the restricted writer using the exact source SHA256, frozen member
hash, acquired padding and four explicit preimage-checked patches. Emit one
separate edited image, preserving the actual image length and every other byte.
Independently compare unchanged spans, verify all nine resulting payload MD5s,
parse both namespaces and the changed member, and exercise stale-offset and
corrupted-length refusal. Reopen the image in both NTG1 viewers and validate
edited text/search and preserved graph/address associations. Record software
validation separately from device acceptance.

The older handoff documents remain frozen parent inputs. This document is the
current image-dependency handoff; the main new-road generation phases and
overall implementation goal remain incomplete.
