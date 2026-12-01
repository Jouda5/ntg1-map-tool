# Configured travel-filter origins — November 2, 2026

The empty-filter boundary in [selected relationships](REA-SELECTED-RELATIONSHIP.md)
now has concrete original constructor, configuration and predicate entry points.
This is **static provenance**, not executed initialization or complete legal-travel
semantics. No member or ISO was written.

All addresses below are image offsets unless written as hexadecimal absolute
addresses. Both decoded software images use load base `0x0c002000`; they are
reused evidence, not held-out validation. The
[static audit](../../outputs/rea-travel-filter-origin-2026-11-02/static-audit.json)
checks 1,305 instruction locations and 146 literal ranges against retained REA
disassembly, original bytes and identical paired-image traces. All checks pass.

## Collection ownership and configuration

Original initialization entry **3410748** conditionally calls nine constructors
**3412060, 3412112, 3412164, 3412216, 3412268, 3412320, 3412372,
3412424, 3412476**. Each calls shared helper 3412516 and stores its concrete
virtual table into a four-byte object. Their object addresses run from
`0x0c5ea348` through `0x0c5ea368`. Initialization flags and service 646640
remain lifecycle dependencies; static calls do not prove their runtime order.

Stores at 3411074–3411122 publish the nine objects through global slots
`0x0c464730`–`0x0c464750`. Store **3411128** publishes collection
`0x0c5ea370` through **`0x0c464754`**, the exact pointer read by wrapper
3411352. Initial collection setup clears its state and initializes sixteen
16-byte slots starting at collection +8. The callback pointer is slot +4;
this matches the earlier harness's collection +12 callback boundary.

Call **3411132 → 3408196** passes the collection and the initializer's original
input pointer. Configuration reads byte settings, selects concrete objects,
stores active descriptors and updates collection +264 (count) and +4 (mode).
Its first selection reads input +7; later branches and settings need a declared
runtime control matrix. It also reads external runtime constants and invokes
virtual label methods and service 1999844. Those constants are not present as
initialized data in the decoded image. Their provenance remains unresolved.

Wrappers 3411440, 3411504 and 3411532 expose additional mode/configuration
changes through helpers 3410092, 3410136 and 3410234. The wrapper instruction
bytes are audited; the helpers' complete behavior is not claimed by this study.

## Concrete predicates

The consumer 3410274 dispatches through virtual-table +16/+20 (signed adjustment
and method pointer). All nine recovered adjustments are zero. The following
labels are literal firmware strings, **not expanded semantic names**. `current`
and `target` below mean the predicate's incoming r5 and r6 pointers; their full
caller-owned layouts still need composition with the selected consumer.

| Label | Entry | Static predicate expression or dependency |
|---|---:|---|
| `m` | 3407820 | `(u32(target+16) & 0x1c00) == 0` |
| `f` | 3407856 | Bit 10 of `u32(target+20)` |
| `ct` | 3407888 | Bit 9 of `u32(target+20)` |
| `tu` | 3407916 | Bit 27 of `u32(target+20)` |
| `to` | 3407952 | Bit 8 of `u32(target+20)` |
| `up` | 3407984 | Bit 16 of `u32(target+20)` |
| `sc` | 3408012 | Low two bits of `u16(target+26)`, signed r7 direction and `current+54`; branching needs runtime controls |
| `bc` | 3408108 | Inequality of bytes at `current+31` and `target+31` |
| `td` | 3408140 | Bit 28 of `u32(target+20)`; a true result also stores byte 1 to `0x0c646810` |

These methods classify supplied fields. How the source map compiler assigns
those fields is a separate question. A predicate result alone is not the final
collection acceptance result; modes, configured slots, accumulated outputs and
caller direction also matter.

## Evidence and limits

- Owner and wrapper evidence: `ev_884740829dcd09c59888bef94e2485079eff7fcf911b5d63e03a1e2f51669222`.
- Configuration and constructor evidence: `ev_616daab8d8cd79b8df63c9e3238b3c50118cd33d99cee00b7d256f951f7a4d4f`.
- Predicate, constructor and table evidence: `ev_039dc2eabe1950735010c9c1976854456de8edfc0f46f9874d24671d0bd541b9`.
- Earlier consumer evidence: `ev_1d380725fc2212a68527f0983fb6afdc00e1ef42370f79292bfa6a7bbadb2d96`.

Full REA records and the prior declaration are retained in
[the investigation directory](../../outputs/rea-travel-filter-origin-2026-11-02).
The initial `global-owner.rea.json` command omitted an explicit Rizin block
size and yielded an invalid disassembly tail. It remains retained and is excluded
from the audit; later bounded captures supply the relevant instructions.
Raw literal searches are candidate discovery, not exhaustive typed references.
The audit covers reached instruction bytes, branch targets and literal addresses;
it does not independently prove every instruction's execution semantics.

## Next executable investigation

Declare synthetic controls before scoring. Execute original constructors and
configuration into explicit mapped memory, exposing rather than inventing the
external constant and lifecycle-service boundaries. Independently verify complete
collection state, active count/order and virtual dispatch. Exercise each concrete
predicate, including direction combinations and the `td` side effect, then compose
nonempty collections with the established selected-relationship consumer.
Use Monaco/Vatican only as reused corroboration. Resolve upstream configuration
and map-field provenance before claiming legal-travel generation. Quantity
generation and the other Phases 1–6 exits remain open.
