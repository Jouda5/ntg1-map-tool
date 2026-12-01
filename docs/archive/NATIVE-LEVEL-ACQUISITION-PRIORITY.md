# Original same-area level acquisition priority — November 15, 2026

The failed detailed-to-coarse reload is now explained by original publication
policy. With a detailed level-1 vector resident, the default loader reads a
level-2 file but consumes its vector without replacing the detailed owner.
This is not a source-file, range-read or callback failure. It is not yet a
complete mixed-area routing or eviction/reacquisition contract.

The [preceding coarse route checkpoint](NATIVE-COARSE-ROUTE-COMPOSITION.md)
remains unchanged. The new
[paired verification](../../outputs/native-mixed-level-reacquisition-2026-11-15/paired-verification-v1.json)
and [source audit](../../outputs/native-mixed-level-reacquisition-2026-11-15/paired-source-audit-v1.json)
check the actual original policy in both firmware builds.

## Source-backed decision

Original 2151162 completes the physical read and calls 2434588, which builds
the default request and dispatches the vector to 2429636. In the declared
default-request profile, the existing vector descriptor is at
`collection + 376 * area + 88`. Its data pointer is at +4, tag at +25 and
resident level at +28. Both levels use that same area vector owner.

Original 2429730 tests whether the owner is populated. For a populated tag-35
vector, 2429774/2429776 read the incoming and resident levels. The strict
comparison at 2429778 and equal-level comparison at 2429850 produce this
source-derived policy:

| Resident vector | Incoming level | Original action |
| --- | --- | --- |
| Empty | Supported level | Adopt |
| Larger numeric level | Smaller numeric level | Release/replace |
| Equal numeric level | Same level | Continue adoption path |
| Smaller numeric level | Larger numeric level | Consume vector without publication |

The retained failed V2 request and both fresh controls have resident level 1
and incoming level 2. They take 2429780 → 2429850 → 2429854, call the skip
consumer 2429140 at 2429860 and return through 2429864. Their live coarse
getter correctly remains zero while the detailed getter retains its pointer.
Nondefault request flags, locks and all other level/range profiles are outside
this bounded model. The equal-level action is source analysis, not a fresh
runtime control in this study.

## Fresh execution and independent state prediction

The fixed declaration schedules twelve operations per original build after
the inherited two lifecycle calls and eleven initialization stages:

1. Accumulate and load coarse data; query coarse and detailed live pointers.
2. Load detailed data; query both pointers again.
3. Accumulate and read coarse data again; query both live pointers.
4. Request detailed data once more and verify the warm no-I/O result.

Both original builds complete all twelve operations with normal returns and
preserved ABI. All operation report fields agree without canonicalization.
Initialization reports agree after removing only the top-level image ordinal.
The second build was reserved until the first passed the independent model.

Every operation checks the complete captured state outside the inherited task
queue boundary. The original cold-coarse and coarse-to-detailed transitions
reuse the earlier independent publication model. The new skip model predicts
that only the temporary 2,048-byte source sector changes: its destination is
the next 16-byte boundary after the final detailed allocation, and its bytes
are the complete coarse file followed by zero padding. All descriptor,
runtime-pointer, generation, reference, ATTRIBUTE, ETA and other captured
state stays unchanged. The final detailed request preserves all captured
state and performs no physical I/O. Full task queue and complete application
startup state are not independently predicted.

Each build checks 542 actual source-buffer reads across the three physical
loads, exact formatted filenames, native windows, sectors and worker
completion. Pool replay checks 16,132 reads and 29,912 writes per build.
The source audit checks 11,435 locations, 1,095 branch targets and 1,102 literal
references against both original binaries using 497 retained captures,
including two new captures. The old V2 reload independently matches the new
skip-state model as reused discovery corroboration, not a reserved holdout.

The original skip path still republishes the retained tag-44 reference owner.
It does not publish a tag-35 vector. The first verifier lacked the convenience
`reference_length` field; its correction reads the unchanged declared reference
file length. The next verifier incorrectly classified the generic 2384404
publisher as vector-only; its correction discriminates the actual tag operand.
Both stops and corrected source versions are retained. Neither correction
changed any prospective state value or required rerunning native operations.

## Implementation consequence

Do not force a coarse pointer into an area that still owns detailed data.
The supported acquisition schedule must respect original area ownership and
priority. Establish original eviction/cleanup when a true reverse transition
is needed, and distinct-area acquisition for mixed-level routing. The prior
coarse-first route result remains valid within its declared profile.

The next foundation work remains independent forward geometry/candidate/key
arrays, native primary/transfer costs and legal mixed-level routing, followed
by cost-preserving hierarchy. Observed 12021 and 866 and the frozen 819/853
failure remain unpredicted. Entity/address generation, integrated images,
both viewer-image checks and the licensed provider conversion remain required.
No phase exit or complete implementation goal is claimed.

Original ISOs were not reopened. Frozen source/output evidence and failed
controls are preserved. The
[new manifest](../../outputs/native-mixed-level-reacquisition-2026-11-15/manifest.json)
extends the preceding checkpoint additively; its
[verification](../../outputs/native-mixed-level-reacquisition-2026-11-15/manifest-verification.json)
records the actual binding count and hash.
