# Original global-locality publication and whole-file loading

November 4, 2026. The original ORTSNAMEN callback now publishes a live group
descriptor, and the original getter, metadata API and text reader consume that
descriptor. The whole-file core also works with the retained locality file:
original allocation, alignment, trimming, dispatch and temporary-view cleanup
leave a readable locality view. Releasing it clears the getter and recovers the
pool interval. These results remove the earlier supplied-frame-pointer boundary
for this composition; initialization and filesystem boundaries remain explicit.

This extends [the complete retained locality-text reader](REA-LOCALITY-TEXT.md)
and reuses the existing street-name loader/pool contracts. It does not repeat
their matrices or claim new-source validation. The source is the already exposed
9,068-byte `ED722_3.ort`, SHA-256
`f1d34412cca191e2c79245ca8336577015b8e36756a65e205f80f638d0f43e62`.
Both original firmware images run unchanged. No source member or ISO is written.

## Publication and lifetime

The registry selects ORTSNAMEN callback **2431152 → 2429240** with mask
`0x01000000`. Original request constructor **2433676** supplies its group
descriptor through request +20. Dispatcher **2434588 → 2434016** executes the
callback, which borrows the source into **root +1548 +96×group**. Original getter
**2394628** returns its first word; metadata **2130052** reads the published
frame into a guarded 132-byte context.

Four cases were declared before execution: source group3, diagnostic aliases
group0 and group127, and group3 with disjoint mask128. Each executes 17 original
entries in both images: absent getter/metadata, request/allocation/dispatch,
present getter/metadata, pool-gap and secondary-allocation controls, release,
absent getter/metadata, then reallocation and complete gap recovery. The
disjoint mask consumes and cleans the temporary source without publishing ORT.
Aliases reuse the same bytes; they establish descriptor indexing, not source
filenames, country assignments or actual group selection.

All **136 publication/lifetime entries** pass an independently declared model
of all descriptor words, the full 16,384-byte root, 1,504-byte collection,
148-byte metadata output/guards, globals and critical-lock bytes. Release clears
pointer/link words while retaining length/status fields; no all-zero descriptor
assumption is made. The final original gap equals the initial capacity.

The group3 case additionally reads ordinals **0,1,16,559,0** from the actual
published buffer after temporary-view cleanup. The reader fixture's parallel
root/source regions are discarded; actual root/pool/source arrays are shared.
Only the previously declared runtime owner, cache-backing and lock services
remain supplied. The original metadata, getter, context copies, text/cache
producer and decoder execute.

## Whole-file composition

A separate declaration/model preceded one original whole-file run per image.
The prior pool-initializer prefix **2379932 → 2380350** executes and its entire
reserved prefix matches the independent byte specification. It stops before
later initialization or completion markers. Runtime partition, root/namespace,
ready state, epoch7 and group3 remain explicit inputs.

The application filename is `ED722_3.ort`. Original core **2425148** calls the
modeled application stat/read helpers **2415638 / 2413876**. Stat reports the
retained 9,068 bytes; a five-block read copies those bytes, clipped at EOF, into
the destination selected by original allocation. It is neither a supplied reader
pointer nor an executed operating-system filesystem/driver path.

For the declared 65,536-byte partition at `0x16000000`, the reserved prefix is
`0x7e34` bytes. Original allocation requests **10,256 bytes**, alignment advances
12 bytes, and the read destination is **`0x16007e40`**. Original trimming and
ORT callback publication retain exactly 9,068 bytes. Temporary cleanup
**2434516 → 2390064** removes the parent descriptor while leaving ORT linked.
Getter/metadata and the same five text lookups then use that actual allocation.
Final release clears publication and restores the complete available interval.

Both whole-file sequences pass **22 original top-level entries**, two pool
prefix executions, complete independent 65,536-byte backing hashes at every
transition, all descriptors, full root/collection/globals/metadata, exact
stat/read ABI and actual call-site correspondence, immutable filename/source,
confined writes and complete paired results.

Across publication and whole-file composition, **20 text calls / 320 original
record decodes** verify every full public buffer and guard, all **320 cache text
slots and 320 opaque trailer lists**, relocated metadata contexts, owner-prefix
and full-owner-hash continuity, cache flags/counts, actual service arguments,
source-read values and every output-byte write. These five-lookup sequences
corroborate the preceding exhaustive 560-name checkpoint; they are not an
additional exhaustive source test or a holdout.

## Verification and reproducibility

Evidence is in
[`outputs/rea-locality-publication-2026-11-04`](../../outputs/rea-locality-publication-2026-11-04/manifest.json).
Execution/model declarations precede their respective runs. All native runs
passed their first trial. Fresh ORT callback/borrow observations and prior exact
REA captures account for every executed instruction, paired opcode, signed
relative branch and literal:

| Composition | Locations | Relative targets | Literal loads | ORT callbacks |
| --- | ---: | ---: | ---: | ---: |
| Publication/lifetime plus text | 2,061 | 248 | 178 | 6 |
| Whole-file/pool prefix plus text | 2,552 | 291 | 228 | 2 |

The four test groups pass **35 semantic corruption controls** spanning root
neighbors, group slots, metadata pointers, retained descriptor words, callbacks,
pool bytes/hashes, filesystem destinations/counts/call sites, source reads,
cache slots/trailers, owner continuity, service arguments and forbidden writes.
The first test version has one retained failure: it replaced an already-zero
pool byte with zero, so no corruption occurred. V2 changes only that mutation
to one. Native records, declared models and checker logic were not retuned for
this test failure. Both test versions and logs are preserved.

Run the read-only checks from the repository root:

```sh
python3 work/test_locality_publication_v2.py
```

The execution scripts use exclusive output creation. Do not rerun their current
`run` action into existing paths; declare a new version for new experiments.
The checkpoint inherits every binding from the preceding text manifest and
adds this study. The mutable latest handoff is outside its bindings. Original
ISOs inherit their existing verification without another whole-image read.

## Remaining work

This is bounded loading/reading evidence, not complete locality generation.
Actual group suppliers/initializers, full root/file initialization, native
filesystem acquisition, warm replacement, integrity enforcement and thread-cache
invalidation after unpublication remain unproved. The retained runtime profile
is the unchanged shipped default1. No stale cached reader is called after
release; fresh getter and direct metadata absence are checked instead.

Next establish supported forward generation of locality word/text/anchor/trailer
streams from semantic inputs, retaining explicit dictionary-excess/key/catalog/
parent/tag/search dependencies. The four dictionary-excess bytes remain opaque;
do not discard or regenerate them without evidence. Follow the actual group
supplier when necessary for file/ID ownership. Other name/MMI/language/sort,
address counts/sides/postcode and relocation dependencies remain open.

The full non-POI Phase 1–6 goal stays active. Independent quantity, relationship
and travel generation, supported hierarchy, the general writer, reproducible
edited images and the licensed provider conversion still require their actual
exits and independent validation in both viewers. No viewer or production
reader changed in this study; no new map image or hardware acceptance is claimed.
