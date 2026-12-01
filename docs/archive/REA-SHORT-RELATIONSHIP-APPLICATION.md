# Original short relationship fallback

The original ranked selector reaches its fallback at 3779704 when no
wide row qualifies. The fallback reads the physical row order, admits
rows whose internal class is 2, and optionally matches the forced
descriptor key. Disk classes 2 and 6 both publish that internal class.
The original loop calls the short target consumer at 3780116.
[Independent verification](../../outputs/rea-short-relationship-application-2026-11-06/verification-v1.json)

For the tested nonself targets, it checks two indices from row flags.
The first is bits 21–22 and the second is bits 12–13. Each index must
pass the selected row of this original table.

| Index | Normal | Inverted |
|---|---:|---:|
| 0 | 1 | 1 |
| 1 | 1 | 0 |
| 2 | 0 | 1 |
| 3 | 0 | 0 |

The prior short reader transfers serialized control bits 6–7 to row
bits 21–22. It transfers high-byte bits 2–3 to row bits 12–13. The
table tests apply before the target is materialized. Same-current-link
special cases have separate branches.
[REA table and continued instruction evidence](../../outputs/rea-short-relationship-application-2026-11-06/cost-path-v2.rea.json)

Both original firmware images pass 16 predeclared fallback scenarios.
For the west group, the first of two short records to the same target
fails the second table test. The next record reaches the consumer.
For the east control, changing two physical short control words changes
the original reader row and admits it through the tables. The original
target reader materializes the one-way link. Normal mode continues.
Inverted mode returns 0 and the fallback exhausts its list. The
diagnostic bypass reaches the cost call. Matching and missing forced
keys exercise the short loop's independent key filter.
[Fallback trial declaration](../../outputs/rea-short-relationship-application-2026-11-06/declaration-v1.json)

Six continued runs execute the original short cost helper at 3699412
in the same live machine. The declared neutral profile returns two
zero cost words. The consumer fills the target's scalar, heading,
metadata and final fields, returns 1 and reaches the outer acceptance
branch at 3780130. All 512 bytes of the target object agree with the
independent model. The arithmetic of the nonneutral cost branches
and the following whole-route publication remain open.
[Cost continuation declaration](../../outputs/rea-short-relationship-application-2026-11-06/cost-declaration-v2.json)

The fixture starts with an initialized current object. It transfers
actual local reader rows into the original selector frame and uses
the existing buffer, cache, lock and copy services. The synthetic
coefficients and neutral runtime settings are explicit. The original
selection, table lookups, direction check, cost helper, consumer return
and enclosing branch all execute without result hooks. The next gate
is generating supported direct-turn controls from a declared graph
and checking the resulting original acceptance and refusal. Compiler
applicability for general relationships, stored quantities and complete
provider routes remain open.
[Checkpoint manifest](../../outputs/rea-short-relationship-application-2026-11-06/manifest.json)
