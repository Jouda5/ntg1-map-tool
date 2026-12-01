# Original physical vector loading and publication

November 8, 2026. Both firmware builds now execute original area wrapper
2467320 → generic loader 2151798 → range accumulator 2151162 → partial-file
reader 2426260, through the established native mounted-file and queued-read
pipeline. Original dispatcher 2434588 → 2434016 publishes the generated
`VEKTORBLOCK` frames; original 2155920 registers their runtime pointers.
The generic call and enclosing area wrapper return zero normally.
[Independent corroboration](../../outputs/rea-vector-loading-2026-11-08/independent-corroboration-v2.json)

## Executed loading contract

The declared member has a 64-byte prefix followed by three generated frames
of 128, 152 and 176 bytes, containing 15 nodes and 12 physical roads. Runtime
IDs are 256–258. Original filename construction emits `ED722_VA01_1.xac`
from the supplied root prefix and collection tile label. The range accumulator
selects offset 64, length 456. Actual original stat and read receive that same
stack filename; no host filename handoff occurs.

Original native CDFS/FLDB registration and provider activation precede the
load. The application read submits one queued job, whose original worker
reaches the physical-sector service at 1126348. The service supplies sector 33
to aligned pool address `0x16007e40`. The worker pauses at the established
scheduling boundary 2554988 after completion; this is not a worker return.
The source member bytes and zero sector padding remain intact in the pool.

The publication callback transfers ownership of the selected slice rather
than copying geometry. Its final owner at collection row +88 has cursor/base
`0x16007e80`, length 456, type `0x23`, area 1 and layer 1. The retained owner
links directly between the original pool head and tail after temporary-source
cleanup. Original registration writes the three frame origins to the global
runtime pointer table, in source order. Every other pointer remains zero.

Original default context construction uses insertion state 6 and the declared
no-dbinfo mounted carrier, obtaining partition fallback zero. The reference
cache is cleared after its final release. The outer wrapper temporarily sets
pool flag `0x2000`, derives masks `0xd8` and `0x13d8`, and clears the flag on
return. The original generic loader uses the already-satisfied empty-section
metadata to request only the vector bytes in this fixture.

## Controls and verification scope

Six paired cases contain seven original stages per build: direct cold loading,
cold followed by a warm repeat on the same live memory, the enclosing area
wrapper, not-ready, exclusive area-bound and missing-filename controls.
All paired reports are identical. The warm call performs no physical read,
formatting or publication and preserves every captured subsystem byte. The
three refusal controls return −1 without publishing a frame or acquiring
physical bytes. Changing only the supplied prefix to `ED999` selects the
missing filename through original formatting and lookup.

Complete independently specified root, pool, collection, global, pointer-table,
context/cache and additional runtime-storage bytes agree before and after each
stage. The entire mounted registry/device blob agrees with the retained
independent model. Each actual load checks 152 physical source-buffer reads
and all three ordered runtime-pointer writes. The three load executions per
build reuse the same authored geometry; they are not three frame holdouts.
Raw framing/IDs and Python/Swift readers agree on every authored point, road,
reciprocal descriptor and expanded attribute.

The coarse filename/window/publication/warm/refusal predictions were declared
before execution. The detailed ownership byte model was written after
discovery and independently corroborates those saved reports; it is not fresh
forward validation. Application, queue and native states are retained and
checked for relevant continuity/physical operands, but are not fully predicted
by a new independent model. Not every ordered write has an independent model.
The execution harness checks the original caller ABI at return.

Eight corrupted reports are rejected for owner length, source bytes, runtime
pointers, context cleanup, physical sector, partial-read window, return status
and worker pause. A separate diagnostic supplement rejects an added diagnostic
and verifies original call arguments. It also checks 52 actual computed
transfers per build against eleven original dispatch tables.
[Dispatch and diagnostic audit](../../outputs/rea-vector-loading-2026-11-08/dispatch-diagnostic-audit-v1.json)

The paired code audit covers 6,492 executed locations. REA capture
`ev_61d58d6e8cdd48a44a8c50d2d16c507828cc8d099b94106917c5a661ebb7a932`
adds the 818 previously uncaptured instruction locations and 304 literal bytes;
the remaining captures are reused. Both source images, signed direct branches,
literals and actual computed destinations agree.
[Original code audit](../../outputs/rea-vector-loading-2026-11-08/code-audit-v1.json)

## Preserved stops and explicit inputs

The first probe stopped before firmware execution because a reused Python
method's `super()` required its own subclass. A versioned correction fixes
that harness error. The next probe returned zero without loading: the supplied
layer-presence word was zero, so original code correctly considered vectors
absent. Its report is retained. The corrected declaration supplies bit 15.

Further saved attempts stop at the unmapped range-end accumulator, then at
unadmitted release/status-wrapper entries. Extensions map the original
accumulator and quiet runtime status word and admit source-backed original
code. They add no loader-result or kernel-status-result hook. Original
1200828 reads status bit 7 as clear. The first independent verifier also
failed because it inspected filename stack bytes after later stack reuse;
version 2 observes them at original 2426260 entry. No original replay was
needed for that verifier correction.

Supplied inputs remain the root prefix, tile label, readiness, epoch, collection
source ranges, cutoff lengths, layer counts/bases/presence bits, pointer-table
storage, empty related-area list, application branch field and quiet runtime
status. The retained kernel/lock/clock/semaphore/medium services and registry
prefix boundary remain explicit. There is no application stat/read, catalog,
native extent, formatter, publication or loader-success hook. Original ISOs
are neither opened nor changed by these generated-fixture controls.

## Next implementation dependency

Bind these collection ranges, cutoffs and layer metadata to the generated
XAC/XAH header and its original initialization path. Then compose corridor
requests, actual loading and compaction using that initialized state, including
filtered/partial and relocation controls. The existing generated path writer,
compact codec and completed continuation checks remain reusable.

Independent class 01/class 10 membership, the 35 selected-end overinclusions,
coarse partitions/boundaries/duplicates and supported quantity aggregation
remain open. Provider conversion, integrated image generation, viewer
acceptance for new maps and every complete phase exit remain unclaimed.
The [additive checkpoint](../../outputs/rea-vector-loading-2026-11-08/manifest.json)
preserves the 9,844-binding compaction parent and all declared sources,
stops and corrections from this investigation.
