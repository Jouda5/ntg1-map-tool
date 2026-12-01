# Original XAH filename-prefix source

November5,2026. This extends the
[cold-locality checkpoint](REA-COLD-LOCALITY-LOADING.md) and resolves its supplied
root+32 prefix at a bounded original native-directory interface. No whole
implementation phase is complete.

## Established source

Original **2401238** asks2416356 for **`*.XAH`** and copies the returned name
through its **first dot or NUL** into **root+32**. It first calls2417408 with
the original `open db` label. Original directory initialization2565064 /
2918956, pattern assignment2919112, next-name2919512 /2919342, native provider
iteration, wildcard1974396 /1974256, case comparison1974212 /2010760 and name
copy2920450 /3288788 execute. No pattern, candidate, name, iterator, prefix or
operation-result hook supplies the answer.

The native FLDB runtime index determines candidate order; raw directory-row
order does not. The declared ASCII controls show case-insensitive matching and
preservation of the selected filename's case. The prefix comes from that native
member filename, separately from the optional `db_part_number` text property.

| Declared XAH names, in physical row order | Original prefix | Purpose |
| --- | --- | --- |
| `ED941.XAH` | `ED941` | Basename941 differs from partition722 |
| `Z9.XAH`, `A1.XAH` | `A1` | Native sorted order precedes physical row order |
| `tst8.xah` | `tst8` | Extension matching ignores case; copied text preserves it |
| `A.B.XAH` | `A` | Copy stops at the first dot |
| No matching member | Empty | Only the first prefix byte is cleared |

Five profiles/ten paired runs pass independent complete-state checks:
**10 producer calls, eight matches/two misses,22 candidate attempts**. Each
root-prefix field starts as24 bytes ofA5. The exact copied bytes/NUL and every
untouched tail byte agree; the no-match path preserves the23 bytes after its
first-byte clear. Guarded group table/control/request/root/collection/pool bytes,
complete80-byte iterator/name buffer, complete300-byte application state and
5,000-byte registry /135,168-byte native device blob agree. All paired reports
are identical. No XAH body is read during these producer calls.

The producer's R0 is **46** on the admitted matching paths, left by the first-dot
comparison, and0 on the absent path under the declared diagnostic services.
This is not a general success/error status API.

## Composition and initializer provenance

Two retained discovery runs additionally compose this actual producer with
16 original FE/group/locality operation entries. Actual key42 selects group3;
original2150434 constructs **`ED941_3.ort`**, completes native acquisition/read/
publication/temporary cleanup and returns0 in each firmware image. Both file
owners and their complete65,536-byte pool transitions agree with independent
predictions. There is no host prefix/filename handoff. The separately parsed
partition context remains **722**. This rules out substituting that partition
value as the prefix in these fixtures.

The single-name producer profile and the two composed discovery reports are
reused corroboration. The four additional catalog controls discriminate order,
case, first-dot and absence behavior. The FE/ORT content is reused from the
parent checkpoint, not a new map-content holdout. Warm/release/query matrices
already completed in the parent are not repeated as new evidence here.

[Static source verification](../../outputs/rea-filename-prefix-2026-11-05/static-source-verification.json)
checks nine exact byte ranges in both images and retained REA observations.
Original initializer call2396024 loads literal2396420, whose value is2401238,
then calls it without an intervening register assignment. The original wildcard,
root pointer, root+32 addition and first-dot comparison are also bound. This is
static caller provenance; **the enclosing initializer does not execute here**.

## Runtime and retained corrections

The original first application-read command initializes the supplied kernel
handle17 and sets its ready byte at4561016 to1. Its original application state
word at+144 becomes3. The full application input also includes supplied raw
word2 at+136 and inherited **CURRENT_SECTION=0xffff** at+156. Every write is
confined to the predicted root/application/iterator/startup fields and stack.
The remaining captured subsystems remain byte-exact. The `open db` command
uses a null output; no physical-sector/XAH-body read or queued worker occurs
inside the prefix producer.

The initial independent application prediction omitted that inherited current-
section field. Its failed full-byte check and the frozen supplier
`rea_name_buffer_lifetime.Fixture` are retained. ModelV2 restores that declared
input. The no-match iterator also ends with **flag10 at iterator+28**, written
by original2557878; it is not an untouched zero cursor. The second failed check,
exact observer write and original code are retained; modelV3/checkerV3 were
declared before rescoring the unchanged native reports. Neither correction is
new holdout evidence, an input adjustment or an engine change.

Four discovery prefixes stop at undeclared helper scopes2919342,1974256,
2920450 and3288788 before the complete two-image discovery. They are harness
boundaries, not firmware rejection returns. The initial code audit's six-byte
literal gap and the static checker's omitted parent capture are retained with
their observation-list corrections. No completed matrix is rerun to claim
additional coverage.

## Evidence and remaining requirements

[Independent verification](../../outputs/rea-filename-prefix-2026-11-05/independent-verification.json)
and [code audit](../../outputs/rea-filename-prefix-2026-11-05/code-audit.json) pass.
The instruction audit covers **10,583 reached locations /1,035 relative targets /
987 literal loads**, plus52 recorded BRAF transfers at ten sites against their
original paired tables. No table bytes execute as code. Preparation instructions
are included in byte/relative/literal coverage; separate preparation dynamic-
target coverage is not claimed. Three [test groups](../../outputs/rea-filename-prefix-2026-11-05/tests-v1.log)
reject12 altered reports. The [manifest](../../outputs/rea-filename-prefix-2026-11-05/manifest.json)
preserves every parent binding and all sources, declarations, corrections and
results. All checkpoint processes are terminal before freezing.

The empty XAH members are generated catalog inputs. **Their bodies are never
accepted or interpreted as valid map headers.** Multiple-dot and multiple-header
controls demonstrate selection/copy behavior, not whole-initializer acceptance.
The supported name/character/length domain is these bounded ASCII fixtures;
arbitrary names, collation profiles and prefix-length/formatter limits remain
separate requirements. This checkpoint is not a general XAH writer.

Native factory/50-node registry prefix, root readiness/epoch, raw application
word2 and inherited current-section input remain supplied as in the parent.
Existing runtime lock/diagnostic/clock/semaphore/transport services remain
explicit; the inherited diagnostic-enable predicate1999816 is modeled0.
The state13 priority/kernel boundary, real media, hardware and full boot remain
unresolved. No real ISO or new vendor/POI body was opened or changed; no
production writer, viewer or map image changed.

Next follow original XAH body acquisition and the actual semantic FE key/group
source. Required profile/sort, counts/associations, forward quantities,
relationship/legal-travel generation, hierarchy, general writing and the
licensed provider/image deliverable in both viewers remain governed by the
active [Phase1–6 goal](IMPLEMENTATION-GOAL-2026-11-05-V2.md). POIs and hardware
remain deferred. This source-assignment checkpoint is not overall completion.
