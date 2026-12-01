# Original cold locality loading and mounted partition metadata

November 5, 2026. This bounded execution checkpoint extends
[selected-group loading](REA-SELECTED-LOCALITY-LOADING.md). It establishes an
original cold enclosing return for insertion state6 on both admitted firmware
images. It does not complete any implementation-plan phase.

## Result

Original **2150434 →2154918 →2425864** now constructs the selected-group
filename, obtains the native member, allocates storage, submits the queued read,
publishes ORT through2431152 and cleans up its temporary source. There is no
host filename handoff, application stat/read result hook, catalog result hook,
formatter result hook, partition result hook or loader success hook on these
completed paths. The worker executes original native CDFS/FLDB operations and
reaches the declared physical-sector transport service.

| Generated carrier | Insertion state | Two-image result | Partition |
| --- | --- | --- | --- |
| No optional dbinfo | 6, standard_navcd | Cold return0, warm return0, both owners released | 0 fallback |
| Populated dbinfo | 6, standard_navcd | Cold return0, warm return0, both owners released | 722 parsed |
| No optional dbinfo | 13, same-set_navcd | Suspended before kernel1981756 | 0 fallback |
| Populated dbinfo | 13, same-set_navcd | Suspended before kernel1981756 | 722 parsed |

The four profiles/eight paired runs contain **76 operation entries**, including
four complete cold calls, four warm calls and four suspended cold controls.
There are12 checked physical read operations /16 sectors and1,200 checked
logical FE/ORT source reads. Each run first loads the generated64-byte FE file,
builds its table and selects key42, obtaining actual group3. Completed runs
then retain both FE and the2,780-byte ORT file in the same actual65,536-byte
pool until separate original releases. Full paired reports agree.

The same two generated FE/ORT frames were already used in discovery. Four
state6 eight-entry prefixes equal their retained discovery reports exactly;
they are reused corroboration. One populated state13 discovery prefix was also
already observed. This is composition, lifecycle-boundary and independent
checking evidence, not a new frame holdout or expanded locality-content matrix.

## Partition metadata and native index

**2564400 returns the disc insertion state**, not thread identity. Original
2554434 supplies states6/13 in these fixtures. The label getter2276856 and its
original14-case table distinguish their meanings.

Default acquisition2422012 →2421556 →2421624 →2415106 consults that state.
Original2353096 obtains a native root reference through2564468 and reads the
mounted-device text property **`db_part_number `** using3056784/3056976/3057048,
then646676 →624364 and the original unsigned division616674. Recorded radix is
10. The unsupported zero-divisor trap616672 remains outside executable scope
and never executes; no arithmetic result is hooked.

The generated populated FLDB header contains this exact42-byte LF text at+32:

```text
!dbinfo0001
db_part_number 722
!enddbinfo
```

Native3289552 retains the closing marker and replaces its final LF with NUL.
No `skip_db update` line is supplied. The native optional-key/default path runs.
Without the optional text, the same operation falls back to partition0. The
otherwise identical carrier retains an empty member named `db_part_number 722`
in both cases; **that filename does not supply the property**.

The synthetic container has three36-byte little-endian directory rows at544:
the empty marker, `FE_META.XAC`, and `ED722_3.ort`, with independently calculated
member CRC inputs. The original converter packs names and constructs/sorts its
16-byte native index. Original3388740 swaps records. The complete5,000-byte
registry and135,168-byte device blob, including optional text, original-order
temporary entries, sorted final entries, pointers, padding and runtime word
checksums, agree with an independent byte specification at every captured
component boundary. These runtime descriptor checksums do not establish a
general map/disc integrity generator.

Both cases still use the **supplied** root+32 prefix `ED722`. The different
parsed partition values do not establish its producer or its semantic relation
to a database partition. Original `%s_%d.ort` construction and the actual selected
group are established separately from physical prefix/key provenance.

## Ownership and the state13 boundary

Independent predictions check complete root, collection, both descriptors,
65,536-byte pool, guarded group table, controls and explicit FE request across
every transition. They cover the second allocation, both file bodies, owner
links and separate releases. The actual native-ready byte adjacent to group
controls is preserved; a20-byte overlay would destroy it, so only16 control
bytes are overlaid.

State13 first attempts inactive provider0, then derives the partition from
active provider1. It reaches original2009520 →1985844 with priority25 and stops
**before1981756**, an undeclared kernel scope. This is a harness boundary, not
an original error return, worker completion or firmware rejection. No ORT
physical read, CRC forwarding, publication, post-read request construction or
release tail is claimed for these four controls.

At that boundary the temporary source owns the original rounded4,096-byte
allocation after FE. The FE next link points to that source; the ORT root slot
and allocation body remain zero. The explicit FE request and dirty status2
remain unchanged: the stack request is constructed only after the application
read completes. These complete file-subsystem bytes are independently checked.

The original partition cache holds `(partition, reference_count=1)` while the
call is suspended. Completed state6 calls also execute2422088, releasing the
reference and clearing the cache. The independent checker originally assumed
an empty cache on suspension. The failed check, exact2421880/2422060 observer
writes and original release code are retained; modelV3/checkerV4 were declared
before rescoring the unchanged native reports. No new holdout claim follows.

On successful cold paths the native member CRC is forwarded through2384762 to
the temporary source. **2385304 body verification does not execute**; the
published ORT view's CRC word remains zero. This proves extraction/forwarding,
not body integrity acceptance.

## Evidence and reservations

[Independent verification](../../outputs/rea-cold-locality-loader-2026-11-05/cold-independent-verification.json),
[code audit](../../outputs/rea-cold-locality-loader-2026-11-05/cold-code-audit.json),
[negative checks](../../outputs/rea-cold-locality-loader-2026-11-05/tests-v2.log) and
[frozen manifest](../../outputs/rea-cold-locality-loader-2026-11-05/manifest.json)
retain the results and sources. Four test groups reject16 altered reports,
covering ownership/control bytes, metadata/index/context, physical IO/filename/
CRC/cleanup/warm behavior and the suspended boundary.

The instruction audit checks **10,348 reached locations /998 relative targets /
974 literal loads** against retained REA captures and both firmware images.
There are132 recorded computed transfers at ten branch sites in component and
shared worker accesses; their targets derive from complete original tables.
No table byte executes as code. Preparation instructions are included in byte/
relative/literal coverage; no separate preparation dynamic-target coverage is
claimed. Initial audit missing-capture/literal refusals and its omitted inherited
computed-table specifications are retained with their explicit corrections.

Earlier generic-provider and native discovery scope stops, the native-ready
overlay failure, declarationV1's missing input-path error and matrixV2's missing
runtime wrapper are retained. Early coarse preparation failures lack complete
prefix records; no full-prefix equality is claimed for them. All final matrix,
check, audit and test processes are terminal before freezing.

Native factory initialization and its50-node registry prefix (suspended2548580)
are reused. Root prefix/ready/epoch and application field6321868+12 raw value2
are supplied; value2 selects the known fast branch, with no wider lifecycle
meaning established. Runtime locks, diagnostics, task/clock/semaphore services,
worker scheduling pause2554988, physical transport and medium status3 remain
explicit services. Native/platform/application/queue states are retained and
paired, but are not newly fully independently predicted. This is not full boot,
real optical-media transport or hardware execution.

No new vendor/POI body or real ISO was opened or changed. No production writer,
viewer or map image changed. Root-prefix provenance, semantic FE key/group
assignment, locale/sort and required metadata/count/association generators remain
open. Phase1/2 forward quantities and relationship/legal-travel generation,
hierarchy, general writing, rebuilt containers/disc integrity and the licensed
provider/image deliverable in both viewers remain required by the active
[Phase1–6 goal](IMPLEMENTATION-GOAL-2026-11-05-V2.md). POIs and hardware remain
deferred. A checkpoint is not completion of that goal.
