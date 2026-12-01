# Emitted Vatican rename image and current validation

October 27, 2026. The restricted writer has emitted a separate experimental
image containing `CENTRO DEL BOSCO, VIALE EXTENSION`. Independent full-image
comparison, all nine payload MD5s, both actual viewer readers and four original
firmware replays over real ISO sectors pass. Visual native/browser reopen is
still pending because the Mac is locked. Device acceptance and the main
new-road generation phases remain incomplete.

## Artifact

`outputs/restricted-rename-2026-10-27/mbndvdca-entg1v19_vatican_rename.iso`

- Actual image length: **4,670,652,416 bytes**, including the original extra
  2,048-byte sector beyond the declared ISO volume.
- SHA256: `30d5831a8968ac6dad2f3d890d06c5bd6bd311eb709f3e4376ce0f610769d34c`.
- Exactly **6,860 changed bytes** within four declared intervals; every byte
  outside those intervals matches the original source.
- Selected member: 12,136 bytes, CRC `0xC83FD2F6`.
- Selected carrier MD5: `a78907aab5dd71694fc7ceaded1d6145`.

This is the frozen Vatican street rename with unchanged graph and address
relationships. It is not a general map importer or new-road writer.

## Writer and image checks

The [emission contract](../../outputs/restricted-rename-2026-10-27/writer-contract.json)
binds the writer, independent checker and control results before emission.
The writer pins the [completed image-dependency checkpoint](REA-IMAGE-LAYOUT.md),
checks its 2,030 bindings, reconstructs the exact previously validated edited
member and refuses any other member hash or size. It leaves the older
reconstruction-only writer and its guards unchanged.

Before creating the destination, the writer checks the full source SHA256,
every patch preimage, the exact source length and generated carrier MD5. It
computes the expected output SHA256. It then creates a new file exclusively,
copies the source with only the four checked overlays and checks source
stability, emitted length and output hash. Existing destinations and the source
path are refused. A failed owned partial output is removed.

The [writer report](../../outputs/restricted-rename-2026-10-27/writer-report.json)
records the source/output identities and all intervals. The
[independent image verifier](../../outputs/restricted-rename-2026-10-27/independent-image-verification.json)
imports neither the writer nor its overlay code. It reconstructs the member
through an independent raw frame splice and CRC model, checks both filesystem
namespaces against the acquired source metadata, checks the complete carrier
prefix and manifest, and compares all **4,670,640,240 bytes outside the four
patch intervals** with the original source. All other member frames remain
byte-exact at their translated positions. It independently verifies full source
and output SHA256 and all nine emitted payload/manifest MD5 pairs.

Seven writer controls and five image-metadata controls pass. They include wrong
source identity, stale offset, corrupt member length, unsupported mutation,
overwrite, symlink/source destinations, old manifest and dropped trailing-sector
refusal. No source image was modified.

## Actual viewer readers and live web service

The native viewer was rebuilt successfully from unchanged sources. Its first
build failed because the command sandbox prevented the SwiftUI macro plugin's
nested sandbox from starting. The authorized build outside that sandbox
succeeds; both logs are retained. The web viewer's localhost listener/client
also needed the normal sandbox escalation. No application source was changed.

The [viewer-reader contract](../../outputs/restricted-rename-2026-10-27/viewer-reader-contract.json)
freezes the actual Swift/Python reader sources, the compiled Swift probe and the
comparison before opening source/edited reader pairs. Both actual readers
require nine matching manifest payloads and load 5,955 members. Complete target
framing passes. The [parity result](../../outputs/restricted-rename-2026-10-27/viewer-reader-verification-trial-1.json)
checks:

- All 48 scoped name rows and their area/tag/trailer fields; only name 1's text
  changes to the exact frozen extension.
- All 163 decoded points, 178 edges and 143 street-to-road associations.
- Complete scoped edge topology, attributes, name IDs and attached name
  metadata; six visible road labels carry the extended name.
- Python's complete existing house-number associations and one address entry.
  The native viewer does not expose the Python address decoder; its underlying
  address frame remains byte-exact in the independent member check.

The actual web viewer service at `http://127.0.0.1:5058` has opened the emitted
image through `/api/open`. Its state reports nine verified payloads and 5,955
members. The returned complete names and geometry match the independently run
Python reader. [API evidence](../../outputs/restricted-rename-2026-10-27/web-viewer-api.json)
and its [comparison](../../outputs/restricted-rename-2026-10-27/web-api-independent-comparison.json)
are saved. These are real application/reader checks; visual UI checks remain
separate.

## Original firmware over actual ISO sectors

The [four-case actual-ISO contract](../../outputs/restricted-rename-2026-10-27/actual-iso-native-contract.json)
uses original and emitted ISO files in both retained firmware images. It
reuses the earlier whole-file/native engine with its initialized runtime and
kernel boundaries. Raw-sector IO now reads the actual files opened `rb`.
Each input is first bound by full SHA256 and stable file identity.

Original CDFS code reads actual descriptor 16, actual primary root LBA 28 and
finds `KN172EUX13_2.DB_XAC` at root record byte 430. The native container reference
is `[207520188, 2, 430, 28, 2048]`. Actual container sectors begin at LBA 8130.
The actual Vatican member begins at **LBA 73163** and is delivered in six sectors.
No metadata, lookup, extent, byte or publication result is hooked.

Physical prefetch can bring unrelated bytes into RAM, but those bytes remain
undefined to the CPU guard. Only declared actual filesystem/member/padding
spans become readable. Actual acquired residual padding is known, allowing a
complete 65,536-byte pool check. The remaining scratch bytes outside the live
native index stay guarded unknown.

All four cases pass [independent checks](../../outputs/restricted-rename-2026-10-27/actual-iso-independent-verification.json)
of complete registry/live index/device table, file-core pool and collection
transitions, provider/configuration, worker queue, actual physical byte hashes,
known/unknown boundaries, optional native length/CRC outputs and original
post-cleanup name readback. The checker also rejects modeled high-level IO and
checks every physical read's association with its original API call.

The [code audit](../../outputs/restricted-rename-2026-10-27/actual-iso-code-audit.json)
passes for 9,135 executed offsets, 873 raw branch targets and 900 literal reads
using 191 retained REA captures. Seven actual-ISO report-refusal tests pass,
including wrong real file references, physical sectors/digests, CRC, text,
unknown-pool claims and modeled delivery. The strengthened physical-digest
control keeps call/IO association consistent and refuses at the actual source
byte comparison. Earlier verifier/results are retained.

This is initialized original-reader execution over real image sectors. It does
not demonstrate the head unit's complete boot, disc replacement/cache behavior
or hardware acceptance.

## Outstanding work

The computer-control tool twice reported a locked Mac and could not unlock it.
An asynchronous request asks the user to unlock it. Finish actual native GUI
and browser reopen, select the Vatican member and inspect the edited text and
map controls after the Mac is unlocked. Until then, the full Phase 5 visual
acceptance requirement remains open; compiled readers and service APIs do not
substitute for it.

The artifact is an experimental graph-preserving rename. Main Phase 1/2 graph
and quantity generation, supported new-road/hierarchy/address generation and
import remain incomplete. Hardware acceptance remains deferred. Do not mark the
overall implementation goal complete or repeat this completed native/CRC/IO
family without a new dependency or failure.
