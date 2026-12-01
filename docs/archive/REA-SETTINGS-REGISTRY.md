# Original settings registry — November 3, 2026

The firmware now initializes, selects, replaces and copies settings records in
bounded execution, then produces weights and evaluates the resulting filter
collection. **37 cases / 74 paired-image runs pass** independent state checks:
17 default/lookup cases and 20 settings-write sequences. This extends the
[weight-origin checkpoint](REA-FILTER-INPUT-ORIGINS.md).

## Original contracts

Registry initializer **2064584** calls **2249040** eight times, at
`registry + 0x1cf4 + 16 * slot`. Original 2249040 clears all 16 bytes, then writes
`01 09 19`; the remaining 13 bytes are zero. The original loop
2064744–2064768 executes here with supplied registry storage. The whole registry
allocator/initializer is inspected statically, not executed. It initializes the
selected-slot word at registry +0x3c to −1.

Index mapper **2065732** returns signed keys ≥−1 unchanged. Key −2 resolves to
the selected-slot word; other negative keys log a diagnostic and return −1.
Getter **2065820** accepts only unsigned indices 0–7 and otherwise returns null.
Copy API **2249252** copies exactly 16 bytes to the destination under the original
locking-call sequence, or returns −1 on a missing slot. Original memory-fill and
copy routines execute; neither output is supplied by a helper hook.

Slot selector **2066528** uses the mapper, writes registry +0x3c, and invokes
**2066218**, which increments registry +4 modulo 32 bits. The selector does not
itself apply the getter's 0–7 range check; runtime selector controls here use
only 0 and 7. Other values remain mapper/getter controls.

Record setter **2249102** resolves a slot, copies the caller's complete 16-byte
payload into it under locking calls, and calls **2065224**. That routine compares
the changed record pointer against the current slot and invokes 2066218 only
when they match. The following **2065184** is an original no-op return.
Invalid tested setter keys 8 and −3 return −1 without changing a record.
This establishes runtime replacement and notification, not persistent storage
or the semantic validity of arbitrary payload bytes.

## Executed compositions and controls

The 17 default cases cover direct keys 0–8, −1, −3, signed minimum/maximum, and
key −2 with selected words 0, 7, 8 and `0xffffffff`. Ten cases resolve a record;
seven refuse it. Every case initializes all eight default records. Successful
copies feed original **3688834 → 3410748 → 3410274**, with no supplied weight
tables. The default leaves the first eight configured filters absent and `td`
present. Declared `td` hit/previous-mask combinations test acceptance, masks,
both accumulators and the side effect.

The 20 writer sequences cover default, `m` mode 1, all settings mode 2, and
`td`-disabled payloads; keys/selected slots 0 and 7; two invalid writes; and two
current-slot (−2) writes. Mixing controls use selectors 0/1/3 and parameters
128/255. A registry counter starting at `0xfffffffe` tests the selection increment
and wrap on an active-slot update. These are declared synthetic profiles, not
observations of a production user interface.

Checks compare all 128 initialized bytes, exact getter pointers, statuses,
16-byte copies and destination canaries, all **12,288 registry bytes** after
writer sequences, all 192 weight-table bytes and mixing state, complete 352-byte
filter storage and 80-byte globals, output masks and predicate side effects.
The registry remains unchanged during subsequent lookup/weight/filter use;
settings, owner, geometry controls and caller-preserved state are also checked.
The report verifier recomputes expectations and requires original initialization,
copy, arithmetic, configuration, notification and predicate-dispatch calls.
All nine corrected report test groups pass, including corrupted evidence checks.

## Evidence and retained failures

Evidence, declared cases/source hashes, snapshots and reports are retained in
[`outputs/rea-settings-registry-2026-11-03`](../../outputs/rea-settings-registry-2026-11-03).
The two original decoded firmware images have the same identities as the parent
checkpoint and remain reused evidence, not holdouts. The audit passes **2,453
instruction locations** (2,084 executed, 369 additional static), **474 observed
branch pairs**, and **320 literal ranges**, checking paired source bytes against
REA, relative targets and PC-relative addresses.

New principal REA captures:

| Capture | Evidence ID |
| --- | --- |
| registry.rea.json | `ev_265291dc76faeadbd537c8ef1bc7685fc8ad6ec5f9855758486df95c72c24c5d` |
| defaults.rea.json | `ev_354e1e461c8857efeab51c878b692a8563d8a4450ef2bdebe1645af224544423` |
| selection-and-copy.rea.json | `ev_64ae97247c4d59515ffc73ff3521f02404f733e5fa453ed7ee3f5575e1730e96` |
| copy-unrolled-and-notify.rea.json | `ev_e5fa945cf1814fd204b320af9ffcebaec8efdc4b92e093f676a5fce33934b0eb` |
| selection-writer.rea.json | `ev_66c2d72cfa0c6eca32b4c90fc9dea1a1abd3e2bf6d284a4ec5834e97b6dada86` |

The audit lists the additional original memory-helper and inherited filter/
weight captures. Linear disassembly data rows are not treated as executable
code. Runtime v1 stopped at a computed jump into the memory-fill unrolled block;
v2 exposed the equivalent copy-block omission. Version 3 admits the original
blocks, reusing the already established copy span, without changing the shared
instruction engine or expected model. All failure records remain intact.

An initial report checker used the wrong storage offset for the collection's
active count; checker v2 corrects it to +312. A zero-mask corruption test then
failed because zero was the correct result for that case; test v3 instead leaves
the original `0xbeef` sentinel unwritten. Both failed logs remain. No firmware
result or expected model changed to make these report checks pass.

## Boundaries and next work

Registry storage/global publication, selected-slot controls, owner type 0 and
profile payloads are explicit inputs. Locking, diagnostic and registration
services remain hooks. The cold registry lifecycle, persistence, actual user
profile selection and owner +0x74 key assignment are unverified. The original
selected-road wrapper is not part of this composition. Map predicate operands
remain controlled fields; their producer provenance is still required for legal
travel and map generation.

Paired raw pointer searches locate concrete next caller candidates: load
3337972 leads to record setter call 3337976 with a stack record; load 2245720
leads to slot-selector call 2245726. The separate `writer-callers.rea.json`
capture (`ev_9210c61883facf3b2581ff76bc261c3a71a5628bd2c687394c913d5223ac941e`)
supports these leads; those caller bodies are not included in the runtime audit
or executed here. Do not label their source as a user interface without tracing it.

Next trace those payload/key suppliers and the original metadata producers of
predicate fields, then compose the selected-road consumer with original settings
and weights. Reuse the completed default/write matrices. Quantity, relationship
generation, semantic generation, hierarchy, general writer and provider exits
remain open. No map member or ISO was written; the full goal remains active.
