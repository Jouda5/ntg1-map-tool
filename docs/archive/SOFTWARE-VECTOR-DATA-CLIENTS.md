# Vector cached-data clients — v141–v146, October 6, 2026

These finalized investigations extend [the dispatcher/data checkpoint](SOFTWARE-DISPATCH-AND-DATA.md). They establish source associations and bounded local instruction contracts. They do not complete Phase 1 quantities or Phase 2 relationship/travel generation. Production readers, apps and the public writer are unchanged.

## Results

| Study | Established | Remaining limitation |
|---|---|---|
| [v141](../../work/software-vector-getter-v141-evidence.json) | Getter entry 2,394,104 accesses the shared collection's cached word at +88 after internal type/level checks. Seven aligned entry-pointer words have eight PC-relative uses; the bounded local scope has 40 instruction rows. | Caller readiness tests do not identify serialized relationship fields. Internal marker 35 is not a travel permission. |
| [v142](../../work/software-vector-buffer-v142-evidence.json) | Broader getter 2,394,008 has 14 aligned entry-pointer words / 15 PC-relative uses and a 43-row local scope. | Alternate cache/level handling does not establish map-field semantics. |
| [v143](../../work/software-vector-field-v143-evidence.json) | An actual client calls that getter and reads an unsigned byte at returned-pointer +59. Its range check admits 1–135; all 256 byte cases were checked independently. | Buffer origin and byte meaning remain unknown. Converting this to a framed/payload offset would require an established origin. No quantity or relationship input is admitted. |
| [v144 failed trial](../../work/software-diagnostic-strings-v144-evidence.json) | The declared ASCII-only diagnostic-string gate rejects byte `A7`; the failure and [log](../../outputs/software-diagnostic-strings-v144/report.log) remain preserved. | No ASCII report was produced; the failed producer was not repaired in place. |
| [v145](../../work/software-diagnostic-bytes-v145-evidence.json) | Separately captured raw bytes at the two source-associated diagnostic pointers show numeric format strings: four `%d` conversions separated by `A7`, and one `%d` conversion. | These bytes provide no field name or semantic identification. |
| [v146](../../work/software-vector-outputs-v146-evidence.json) | The actual call to helper 2,137,416 passes adjacent output pointers, SP and SP+2. The helper reads internal collection words at +352/+354 plus a level stride, rather than the serialized vector header. | Output meanings remain unproved. Stop this helper path as a lead to serialized field reads. |

The getter scopes and selected client/helper scopes have independent instruction, literal and conditional control-flow checks. Conditional continuation after calls does not prove complete runtime behavior, caller returns or the initial memory/MMU state. No protected map, reserved class or POI bodies were inspected for these studies.

## Validation and current queue

The recorded v146 full Python suite passes **1,087 tests**. This phase-order review additionally reran **36 existing quantity/geometry/path/applicability/repacker tests**, all passing, and rechecked all **4,587 v146 evidence bindings**, with no mismatches. No GUI or hardware test was performed in this review.

V147 is now finalized in [the forward-attribute consumer follow-up](SOFTWARE-FORWARD-ATTRIBUTE-CLIENT.md). That follow-up supersedes the next-task paragraph below: it stops the internal-metadata loop path and reaches an actual descriptor/attribute client with a verified local-mode bit predicate. No phase exit follows.

The next foundation question remains an actual source-associated relationship or quantity field contract. Follow a direct cached-vector data access from the existing source-reference inventory, establish buffer origin, and distinguish serialized reads from internal cache bookkeeping. Stop a lead if it only supplies readiness/diagnostics/internal metadata. Reopen Phase 1 quantity models only when new independently associated inputs or an aggregation relationship justify it.

See [the all-phase review](PHASE-DEPENDENCY-REVIEW.md#every-phase-checked-against-its-exit) for the required encoder exits and [the plan](IMPLEMENTATION-PLAN.md#execution-order-and-decision-gates) for execution order.
