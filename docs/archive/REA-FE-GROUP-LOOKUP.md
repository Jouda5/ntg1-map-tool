# Actual FE LD membership consumer

October21,2026. Original routine **2,194,712**, reached by the configuration1 ZE root classifier, reads the serialized `FE GRUPPEN` LD lists and returns the first matching LD record's group field. The [implementation](../../work/rea_fe_group_lookup.py) and [source report](../../outputs/rea-fe-group-lookup-2026-10-21/report.json) reproduce all **4,099 declared queries in both software images**:8,198 original entries, zero failures/refusals. The source contains38 LD records and2,905 member IDs; all IDs **0…2,904** return a group, and1,194 declared queries are absent. This establishes membership lookup, not group generation, travel permission or incidence-escape semantics.

## Named source and fields

The [retained association](../../outputs/rea-fe-group-lookup-2026-10-21/registry-association.json) independently checks both firmware images. The exact sixteen-byte `FE GRUPPEN` record at2,432,908 points to callback2,431,272. Its original literal supplies root-object offset204 to the common cache receiver. Getter2,134,584 reads the first pointer at that same offset and passes it to the membership routine. The callback/helper captures establish these operands; complete cache loading is not executed. The harness supplies an initialized root/cache pointer to the exact previously exposed source section.

The admitted version4 source has:

| Location | Actual consumer use |
|---|---|
| Section+20, BE16 | Version gate; this contract admits4 |
| Section+28, BE32 | Offset of the first LD record |
| Section+32, BE16 | Number of physical LD records |
| LD+2, BE16 | Inclusive record byte extent used to advance |
| LD+4, BE16 | Nonzero group value returned on membership |
| LD+12, BE16 | Number of member IDs |
| LD+14 onward, BE16 array | Sorted member IDs searched for the supplied signed16 section ID |

The routine uses the first/last member bounds before a sequential membership search. It returns the first matching physical LD record's group and0 for absence/unavailable initialized data. Synthetic overlapping membership confirms physical-first behavior; the source lists partition the2,905 observed IDs. LD bytes+6…+11 remain uninterpreted. Versions1/2 take another helper path and are unsupported here; version3 has not been source-validated. Negative generation/diagnostic and unstable-epoch cases remain outside the admitted source replay.

The independent model expresses physical list membership, without reusing the instruction decoder. It requires valid framing, nonempty sorted member lists, member IDs≤32,767, exact admitted row extents and nonzero groups. That is a validation domain, not a claim that firmware rejects every other form the same way.

## Evidence and configuration1 integration

Five synthetic tests cover membership/absence, overlapping rows, changed group/member fields, empty tables, unavailable initialization, invalid source storage and mutation detection. The [frozen source declaration](../../outputs/rea-fe-group-lookup-2026-10-21/declaration.json) selects signed extrema/−1 plus0…4,095 before source scoring, reusing complete previously captured v62 bytes. No source ISO, reserve or POI body is opened. The report byte-checks all209 executed offsets; the separate [branch audit](../../outputs/rea-fe-group-lookup-2026-10-21/branch-audit.json) checks30 unique added raw/structured branch targets. Selected helper bytes agree between firmware images. Runtime locks, epoch and initialized cache ownership remain explicit fixture boundaries.

The [configuration1 composition audit](../../outputs/rea-fe-group-lookup-2026-10-21/profile-one-operation-report.json) adds four complete lookup tests,96 entries per configuration and40 actual group-lookup entries. Actual LD data produces both0 and42 in synthetic fixtures; ZE result IDs/bitsets agree with configuration0 and the independent model for those cases. No group-return hook supplies the result. The [complete configuration1 source trial](../../outputs/rea-name-profile-one-2026-10-21/declaration.json) now runs all7,025 retained source queries against the same model and prior configuration0 results. Its live/partial log is not complete acceptance. Fixtures still use the established initialized section1 alias; physical tile/loader identity and other runtime locales are separate boundaries.

For [REA R5 / road hierarchy](REA-RESEARCH-PLAN.md#r5--road-hierarchy-cross-level-references-and-feincidence), this supplies an actual consumer for LD membership/count/group fields that were previously preserved as storage. It does not generate LD assignments, interpret the other LD metadata or explain coarse-path selection. For R4, it removes an opaque configuration1 callee and enables full search validation under both explicit option values. The fixed rename and container/writer gates remain open.
