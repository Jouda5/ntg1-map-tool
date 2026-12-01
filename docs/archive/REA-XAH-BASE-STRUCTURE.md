# Generated XAH base structure

The original initializer in both firmware images reads a generated
`XAC-STRUKTUR` version 3 frame and fills the expected collection records.
The [bounded encoder](../../webapp/ntg/xah_base_structure.py) writes one raw
84-byte record per section. It rejects a mismatch with the header count.
It does not derive the map values within those records.

The frame name occupies 16 bytes, followed by the big-endian payload
length, version at +20 and byte stride at +22. Records begin at +24. In
the [original loop capture](../../outputs/rea-xah-base-structure-2026-11-05/base-structure-source-v1.rea.json),
2397524 reads the stride. The original root +56 section count controls
iteration. The runtime collection has stride 376. The alternate original
path for a nonpositive serialized stride was not executed by these tests.

| Source record offsets | Runtime collection row offsets |
| --- | --- |
| +0, +8, +16 | +0, +4, +8 |
| +20 through +48, every four bytes | +28 through +56, every four bytes |
| +60, +64 | +60, +64 |

Original 651408 copies the first four bytes; 2394862 reads each other
mapped field as a big-endian DWORD. The loop does not read the gaps or
the source bytes after +67. Their later meaning and admissible values
remain open. The loop clears bit 0x20000000 of runtime DWORD +84. The
original helpers initialize descriptors at row offsets 88, 120, 152,
184, 216, 248, 280 and 312, with tags 35, 37, 44, 39, 40, 41, 43 and 45
respectively. Each receives its actual row index. The first three get
status 0xffff at descriptor +28 and the rest get zero.

The two controls use counts 1 and 4, with deliberately different raw
bytes. Each reaches the base loop via actual native XAH delivery,
compaction, supported version 5 header, allocations, and the original
framed lookup. Across four paired runs, independent checks cover ten
record loads, all 520 ordered record bytes read, every captured object
and the complete 64 KiB pool after the loop. Stage boundaries retain
CPU and RAM, and four reached allocator admissions have exact original
opcode, target and ABI witnesses. No service supplies the section or the
record loop results. The code audit checks 289 reached instructions,
10 relative targets and 15 literal loads in the loop and its helpers.

The first checker expected the first four bytes to be read in ascending
address order. The [original copy path](../../outputs/rea-xah-base-structure-2026-11-05/base-structure-copy-direction.rea.json)
reads them backwards at 665100. The v2 checker changes that order
prediction only; it preserves the failed report check and scores the
same original observations.

All four runs stop at 2398060, before original formatting and lookup
of the first layered frame. These are internal stops. The fixture
reuses the previous FE input, and neither an original initializer return
nor valid semantic content is claimed. The next experiment is to compose
the base rows with coherent generated L1–L4 ranges and check the
original count, start and presence-bit stores, then follow subsequent
metadata gates. Prior source-backed range reads are in the
[mapped trailer contract](REA-NAME-MAPPED-TRAILERS.md).

The [checkpoint manifest](../../outputs/rea-xah-base-structure-2026-11-05/manifest.json)
extends the [header checkpoint](REA-XAH-HEADER-INITIALIZATION.md).
No original ISO, viewer, or derived map image changed. No phase exit,
complete database acceptance, provider conversion or hardware result is
claimed.
