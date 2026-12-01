# Modern block-name viewer integration

November 14, 2026. The modern ZE block-name reader now supplies the normal
name-table and geometry-label entry points in separate browser and native
viewer builds. Historical source files, binaries and applications remain
unchanged. This completes the viewer adoption left open by the
[escaped-trailer checkpoint](GENERATED-ESCAPED-TRAILERS.md).

The old general decoder treated metadata as a base-128 scalar. It could stop
or silently corrupt following names when an escaped block ordinal occurred.
The new profile consumes continuation bits only on the lead byte and keeps
extension bytes separate. Both viewers retain ordered block ordinals, exact
trailer bytes, text, name identity, prefix reuse, area and tag. No invented
scalar meaning is assigned to the block list. POI anchor handling is unchanged.

## Validation

Two small authored ISO fixtures wrap the retained 128-vector and 383-vector
members. All 96 name-table entries, 26 name/road assignments, 511 vectors and
four address queries agree through normal browser handlers and the native
Disc/name/geometry/address APIs. Every geometry point and road identity is
compared in order, including physical offsets. An independent raw association
walk checks labels against the actual road descriptors.

Both ISO9660 and Joliet directories pass the existing independent layout
reader. Each image passes its generated MD5 manifest and both FLDB member CRCs.
The entire original member body remains byte-identical after a 196-byte header
is added; address physical offsets move by exactly 196. The four points and
road references agree with the retained paired original firmware executions.
Those executions are reused evidence, not a new firmware matrix.

The browser UI uses a real localhost HTTP server. Both visible interfaces show
the escaped names and following records, including `BETA ROAD`, `EAST ONLY`,
`ÉCOLE` and `1ST ROAD`. The native and browser address controls select road
`062D0064` and point `(1015772, 5559991)` in the larger fixture. Screenshots and
accessibility observations are retained. The signed native app passes strict
signature verification.

## Build and use

The prepared native application is
`outputs/block-name-viewers-2026-11-14/NTG1 Block Name Explorer v2.app`.
The browser launcher is
`outputs/block-name-viewers-2026-11-14/browser/address_numeric_app.py`:

```sh
PORT=5063 webapp/.venv/bin/python outputs/block-name-viewers-2026-11-14/browser/address_numeric_app.py
```

Open either `fixtures/at126/fixture.iso` or `fixtures/at381/fixture.iso` under
that output folder. Select `ED722_MO00_1.xac`, then the Names or Map tab.
Street IDs 35 and 39 exercise the tested fallback queries. In the larger
fixture their local block ordinals cross 381/382.

The builder copies browser dependencies and substitutes only the sequential
ZE decoder. Its Swift overlay changes that decoder and adds typed record
fields; normal app and geometry call sites use it without injected answers.
The final audit verifies every copied dependency against its original and
recreates both overlay transforms exactly.

## Retained corrections and limits

The first fixture attempt refused a 17-byte L1 tag before emitting any image.
V2 removes its extra trailing space. The first app build included test programs
with their own entry points; the corrected build lists the five normal UI
sources explicitly. The first verifier stopped before image opening because
the existing Flask environment uses Python 3.8; V2 uses an equivalent supported
path-ancestry check. All original sources, failed logs and correction records
remain retained. An intermediate native observation captured the neighbor menu;
the explicitly named V2 and escaped-name observations contain the actual table.

These are isolated viewer fixtures. The remaining XAC metadata and isolated
L1 runtime bases are supplied test inputs. Their generated MD5s establish
fixture integrity, not vendor authorship or complete head-unit initialization.
The work does not establish a complete database, provider conversion, legal
route generation, complete entity metadata or physical device acceptance.
Every remaining Phase 1–6 exit in the full implementation goal remains active.

[Verification](../../outputs/block-name-viewers-2026-11-14/verification-v2.json),
[independent audit](../../outputs/block-name-viewers-2026-11-14/independent-audit.json),
[checkpoint](../../outputs/block-name-viewers-2026-11-14/manifest.json).
