# Ferry, car-train and avoid/exclude option semantics

November 4, 2026. Original labeled route-notification code now establishes the
firmware meaning of two previously abbreviated travel options: **`f` is Ferry
and `ct` is Cartrain**. Mode **1** is classified as **Exclude**, and mode **2**
as **Avoid**, for these options. This association follows actual settings-byte
use and executed diagnostic arguments; it does not come from expanding the
abbreviations by guesswork.

All **20 declared cases / 40 paired-image runs** pass independent complete-state
checks, including **120 notice entries and 196 diagnostic events**. The
instruction audit passes **840 locations** (730 executed and 110 additional
static), **147 branch edges and 72 literal ranges**. All six report-test groups
and 15 deliberate corruptions pass.

## Connection to the existing map-field evidence

| Firmware label | Settings byte | Command options for modes 1 / 2 / 3 | Original predicate | First optional vector word |
|---|---:|---|---:|---|
| Ferry (`f`) | 8 | 11 / 5 / 177 | 3407856 | bit 10 (`0x400`) |
| Cartrain (`ct`) | 11 | 147 / 131 / 183 | 3407888 | bit 9 (`0x200`) |

The [settings command](REA-SETTINGS-COMMAND.md) supplies the byte/option mapping;
the [filter contract](REA-TRAVEL-FILTER-RUNTIME.md) supplies the settings-to-
predicate mapping; the [field-origin study](REA-PREDICATE-FIELD-ORIGINS.md)
supplies the serialized origin. The first optional word is present under
expanded ATTRIBUTE bit 30. Its continuation bits are removed with
`0x7fff7fff`; it becomes cache C+56, exported E+32, or predicate operand P+20.
Both semantic bits survive that normalization.

The new connection is original 2909296, which reads byte 8 and byte 11 of the
same 16-byte settings-record layout, followed by original 2909532, which passes
the explicit labels `Ferry` and `Cartrain` for those corresponding state slots.
The original active-slot supplier prefix at 2284414–2284422 calls 2249252 with
key −2 and destination `0x0c647d70`; this prefix executes in the new harness.
The selected-road composition separately uses the same original registry-copy
API to populate `0x0c646300`. Their enclosing application lifecycles are not
claimed to run together here.

This supports interpreting those bits as the firmware's ferry and car-train
properties in the established vector profile. It does not establish external
provider classifications, route legality in every mode, or all dependent
summaries needed when editing a map. The other short predicate labels remain
unassigned. In particular, `sc` is not established as ScenicRoute.

## Original route-summary and notification behavior

Packer **2224792** converts twelve nonzero 16-bit summary fields into a two-byte
property value. The cases here vary summary +22 and +30, including values 1 and
65535. They set first-byte bit 4 and bit 1 respectively. Original **2909296**
reads these two bits, combines them with settings bytes 8 and 11, and updates
the Ferry state at +0x60 and Cartrain state at +0x68. The route-summary fields
are declared inputs: their production from a graph is still unproven.

Classifier **2909040** stores a severity byte at each state slot +4:

| Property present | Settings mode | Severity |
|---|---:|---:|
| No | Any tested mode | 3 |
| Yes | 1 | 64 |
| Yes | 2 | 32 |
| Yes | 0 or 3 | 16 |

It clears slot +6, then sets it when a non-3 severity exceeds the previous
unsigned severity. The general Avoid and Exclude states receive 32 and 64
respectively when either property supplies that classification; otherwise they
receive 3. Mixed cases independently cover simultaneous avoid and exclude.

Original **2909532 → 2909126** checks the labeled slots against thresholds:

| Label passed by original code | Threshold | Returned event bit |
|---|---:|---:|
| Cartrain | 32 | `0x4` |
| Ferry | 16 | `0x2` |
| General Avoid-RouteOption violated | 32 | `0x40000000` |
| General Exclude-RouteOption violated | 64 | `0x80000000` |

Slot +5 latches an emitted event. An unchanged repeated notice returns no new
event bit; severity 3 clears the latch. A below-threshold severity logs its
comparison but does not clear an existing latch. Ferry's lower threshold means
its notice can occur in tested modes 0/3 as well; an event bit is not itself a
travel rejection. Modes 0 and 3 are not assigned an additional user-facing name.

The earlier [selected-road checkpoint](REA-COMMAND-SELECTED-FILTER.md) proves
mode-1 rejection only for a newly entered hit in the admitted kind-0 collection.
It does not make Exclude an unconditional physical access prohibition. Avoid
is a preference classification, not proof that a road is illegal.

## Experiment and evidence

Sixteen cases cross both property presences with shared settings modes 0–3.
Four mixed-mode cases distinguish the settings fields and both general labels.
Each case runs original default initialization and numeric-command replacement,
the original active-slot copy prefix, original property packing/classification,
two consecutive notices, then original clearing/classification and a final
notice. The settings command is reused corroboration, not a new holdout.

The independent model compares the complete 12,288-byte registry, copied
16-byte settings, four-byte packed buffer including guard bytes, and complete
160-byte state after all three notices, as well as results and diagnostic
label/line/severity/threshold arguments. Checks require original call edges,
profile-buffer ownership, preserved source/command/settings/registry bytes and
caller-preserved registers. Locking and diagnostic services remain hooks.
The independent model is never used to seed original outputs.

New REA evidence, acquired across November 3–4 and retained in the directory
named for its start date:

| Capture | Evidence ID |
|---|---|
| route-labels.rea.json | `ev_0017479942d4a5367f799a2ce0588c2675b5a9edf67d836d24798658ec12383a` |
| route-label-helper.rea.json | `ev_440d1b1f582e42bb5c2ec90bfc9028295b0f9f7b9d76c9775df95ad95b9c9104` |
| road-property-api.rea.json | `ev_96777b2e6547f961c4674e9004dce542149847b0ca7a580fec2bd1623083d25a` |
| profile-and-packer.rea.json | `ev_0665fcb34b9ecc636b741c8ad6501db09696f1eb63a3f5f7849c011dbfd089ab` |
| profile-suppliers.rea.json | `ev_c999b3c4821689c69c2c496f5859eca62be0aacc687bc0818370279c72ba0e69` |

The [evidence directory](../../outputs/rea-route-option-semantics-2026-11-03/)
contains declarations, snapshots, paired results, the audit and corruption
tests. Its additive checkpoint inherits all 5,327 bindings from the
[command-to-selected-road checkpoint](../../outputs/rea-command-selected-filter-2026-11-03/manifest.json)
unchanged. Original ISOs and map members are untouched.

## Next discriminating input

The additional static path **2909674 → 2225042 → 2224792** locates the route-
property API. API 2225042 admits a record only when its generation matches
2066180 and its type is 1, then passes record +16 to the packer. Thus the two
summary words occur at complete-record +38 and +46. Its null/stale/type paths
and generation lifecycle have not been executed in this study.

Trace the writers of those actual summary fields and their graph/vector inputs
before claiming summary generation or admitting map feature edits. Reuse the
completed option and notification contracts; further synthetic notice matrices
will not resolve the missing producer. Independent quantities, relationship
generation and remaining travel semantics stay on the critical path, followed
by hierarchy, name/address generation, the general writer and licensed provider
conversion. No Phase 1–6 exit is completed by this study; POIs/hardware remain
deferred and the full implementation goal stays active.
