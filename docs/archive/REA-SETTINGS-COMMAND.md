# Numeric settings command — November 3, 2026

Original routine **3336956** constructs the routing settings record from a
counted list of numeric options and passes it to original setter **2249102**.
The complete option-table domain and declared order/limit/error controls pass
**262 cases / 524 paired runs**. There are 261 distinct cases: one 33-word clamp
control was inadvertently declared twice and is counted only once as distinct
evidence. The initial runtime/model comparison passes without correction.

This extends the [settings registry](REA-SETTINGS-REGISTRY.md). The independent
[command model](../../work/settings_command_model.py) does not execute or decode
instructions. Original construction, option dispatch, record copying and
notification execute in the [harness](../../work/rea_settings_command.py).

## Input and record contract

Argument r4 points to a command block; signed count is at +4 and u32 option
words begin at +8. Argument r5 is the registry key. A null block or key −1
returns −1 before invoking the setter. Counts greater than 32 are clamped;
negative/zero counts process no options. The routine creates a fresh default
16-byte record (`01 09 19`, then zeros), processes options in order, and replaces
the selected destination record. It does not merge with its previous contents.

| Record byte / original filter label | Set to 2 | Set to 1 | Set to 3 |
| --- | ---: | ---: | ---: |
| 7 / m | 4 | 10 | 176 |
| 8 / f | 5 | 11 | 177 |
| 9 / to | 6 | 12 | 178 |
| 10 / tu | 7 | 13 | 179 |
| 11 / ct | 131 | 147 | 183 |
| 12 / sc | 130 | 146 | 182 |
| 13 / up | 133 | 149 | 185 |
| 14 / bc | 134 | 150 | 186 |

Option 1 sets byte 5 to 0; option 2 sets it to 1. Through the separately verified
weight producer, those selectors mean mixing fractions 51 and 205. This command
does not supply selector 3 or an arbitrary byte-6 mixing fraction. Option 128
sets byte 4 to 2. Option 240 sets bit 0 of byte 3. Those fields' wider purposes
are not established here. No option in this command changes byte 15 (`td`).
Repeated assignments use the last encountered value.

The dispatch table contains 241 signed relative entries for option values
0–240. Other unsigned option words take the default diagnostic path. Source
diagnostics explicitly name these options and leave their settings unchanged:

- 0: `Reserved`.
- 3: `ScenicRoute`.
- 9, 15, 181: `Slopes`.
- 8, 14, 180: `LeftRightTurn`.

These labels identify this command's unsupported options. In particular, they
do not justify expanding predicate `sc` as ScenicRoute. The source diagnostic
file string references `mmi_most_kdv.cpp`; a production user-interface flow or
real protocol exchange was not observed.

After processing options, call **3337976 → 2249102** receives the key and stack
record. The command then returns **0 regardless of the setter's return value**.
Tested keys 8 and −3 consequently leave the registry unchanged yet return 0;
key −1 is rejected earlier. Key −2 uses the established current-slot behavior.
Consumers of this command must not treat its return value alone as evidence of
a successful record update.

## Validation and evidence

The cases cover every option 0–240, four out-of-range values, empty/negative
counts, ordering/repeated options, the 32-word cap, active/inactive/current and
invalid slot keys, and null inputs. Checks compare status and all **12,288
registry bytes**, including unmodified slots, canaries and the update counter's
wrap on an active-slot write. Input blocks, registry global, caller-preserved
registers and stack are checked unchanged where required. Source/model records
agree between both original images.

The source-bound audit passes **541 instruction locations, 156 observed branch
pairs and 55 literal ranges**. It also compares all 482 table bytes between the
images, verifies every table target is exercised, and checks the exact diagnostic
label strings. Retained source evidence is
[`command.rea.json`](../../outputs/rea-settings-command-2026-11-03/command.rea.json),
REA ID `ev_88ddb2e259d0117c4435e03de3ab5e92c0785069198d877144e5f858c1b68f6d`,
plus the inherited registry/memory-helper captures listed in the audit. Static
branch decoding uses original instruction bytes rather than Rizin's unreliable
textual rendering of some backward branches.

The first report checker incorrectly expected the eight harness-entered default
initializations to appear as original call edges. They execute as top-level
entries; only the command's own default initialization supplies an original call
edge. Verifier v2 corrects that distinction, retains the failed report/test log,
and checks both entry coverage and actual calls. All six corrected report test
groups pass. The original runtime, expected model and cases are unchanged.

## Boundaries and next step

Warm registry storage/publication, selected slot and command block are declared
inputs. Diagnostics and locking services remain hooks. This is original command
behavior under bounded execution, not a cold boot, persistent settings writer,
observed UI session or semantic interpretation of road flags.

Next compose this command's actual settings with the original weight producer,
initialized filters and selected-road reader/consumer. Independently check
acceptance, masks, penalty storage and final cost, using the established
[serialized predicate fields](REA-PREDICATE-FIELD-ORIGINS.md). Do not repeat the
completed option table as new evidence. Road-feature meanings, full legal travel,
forward quantities, graph/hierarchy/semantic generation, general image writing
and provider conversion remain open. No map member or ISO was written; the
full goal remains active.
