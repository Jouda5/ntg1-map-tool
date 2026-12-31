# Route search numbers in the navigation program (parked proof of concept)

> **PARKED PROOF OF CONCEPT. State of 31 December 2026.** The project owner
> decided to park this work: the navigation software stays as it is. Nothing
> here is part of the disc build, and the discs we build keep carrying the
> original software archive byte for byte (ROADMAP M1a,
> [BRICK-RISK.md](BRICK-RISK.md)). Do not develop this further, and do not
> use any of it on a real unit, without a new decision by the project owner.
> It is in the repository only so that the work is tracked.

This is the write-up of an analysis done on 30 and 31 December 2026: what a
change to the route search's numbers inside the navigation program (version
3067) would give, what it would cost, and whether a changed program could be
put into a unit safely. It was asked because some long routes on OSM discs
take a detour that no change to the map fixes cleanly
([LONG-ROUTES.md](LONG-ROUTES.md)).

Everything was measured in the simulator
([tools/README.md](../tools/README.md), `tools/sh/`). Nothing was tested on
hardware. The scripts are in
[tools/sh/poc_route_numbers/](../tools/sh/poc_route_numbers/README.md). The
repository holds no program bytes, no original or changed package, no flash
image, no disc image and no console log of this work.

## Summary

Changing one number in the navigation program fixes three of the four known
detours and harms no route in 422 tested ones. The change itself is small and
cheap. The open risk is the flash write that puts any changed program into the
unit. A rehearsal in the simulator on 31 December installed the change, ran it
and took it back, and it caught one fault that would have been fatal on a real
unit.

- **The number.** A search stage ends early when eight pieces of road wait at
  both ends. Raising that eight to 16 in stages 1 to 4 lets the search look
  further before it commits to motorways. Hradec Králové to Přerov goes from
  392 km to 174 km, Frýdek-Místek to České Budějovice from 456 km to 379 km,
  Trutnov to Znojmo from 350 km to 237 km. Jičín to Zlín stays long.
- **Breadth.** On 136 Czech routes, 251 routes on the original V19 disc, 20 in
  Poland and 15 in Lithuania and Latvia, the change altered 29 routes. 19 got
  faster by more than two minutes, none got slower, and no changed route has a
  wrong-way link.
- **Cost.** 8 to 17 % more search steps, depending on the map, and at most 29
  % on one route. The program's own limits are four times higher or more.
- **Making it.** This one change needs no packer. It is five bytes of the
  packed program (one for the number, four for a checksum inside the unpacked
  program), a new version in the header and in the file name, the package
  checksum and the archive checksum. The same holds for both hardware
  versions.
- **Installing it.** The program lives in the unit's flash, not on the disc.
  The unit rewrites its flash from the disc by itself when the disc's version
  number differs from its own. So a changed program needs a new version
  number, it then installs without asking, and any original disc writes the
  old program back the same way.
- **Risk.** Each install is a flash write on a unit we cannot repair from
  outside. In the simulator the unit recovered by itself from a refused
  package, a damaged disc and a power cut during the write. It did not recover
  from a package with a wrong inner checksum. None of this is proven on
  hardware.

Conclusion when the work was parked: a changed program does not go into a car
on simulator evidence alone. The results are good enough to keep the option.
The rehearsal went well, but it also showed how little it takes to make a
package that installs and then never starts. A spare unit for a bench test is
the step to take before any real unit is touched. What the rehearsal showed
about the unit's flash holds for every disc, and
[BRICK-RISK.md](BRICK-RISK.md) was corrected with it (third pass there).

No disc image meant for a car was changed. The changed package and its disc
images exist only in a simulator-only scratch folder on the build computer,
not in `outputs/` and not in the repository. All other number changes were
made in the simulator's memory.

## Install rehearsal in the simulator, 31 December

The rehearsal worked from end to end with a corrected package. It also caught
a fault in the first package that would have left a real unit unable to start,
with no way back by disc.

The changed package and its disc images exist only in a scratch folder named
`SIMULATOR-ONLY` on the build computer. The scripts refuse to write them
anywhere else.

### What ran

The simulated unit ran the unit's own code at every step: the installer inside
the running program, the start-up code that sits in front of each package in
the flash, and the loader. Two things were stand-ins. The first-stage code
that runs at power-on is not on the disc, so the same start-up code was placed
at the start of the flash to do its search. And the simulator has no watchdog,
so the restart that the start-up code asks for was done by hand, keeping
memory and flash.

| Step | What the simulated unit did |
| --- | --- |
| Original program in flash, changed disc inserted | Saw version 3068 on the disc against 3067 in flash and wrote the package by itself. The flash then holds the package exactly, 10 bytes different from the original. The loader's part of the flash was not touched. |
| Next start, from flash | The start-up code unpacked the program, accepted its checksum and started it. Nothing was written. |
| Routes from the installed program | All 136 Czech routes are the same as in the runs of 30 December with the number changed in memory: 16 differ from the unchanged program. The 23 changed routes, run to the end, have no wrong-way link. |
| Original disc inserted afterwards | Wrote version 3067 back by itself. The flash is byte for byte the original. |
| Package for the other hardware version | Passes the same start-up code, and the program starts. |

### What the rehearsal corrected

- **There is a second checksum, and the installer does not check it.** The
  unpacked program carries its own checksum in its last four bytes. The
  start-up code checks it at every start. The installer in the running program
  checks only the package checksum. The first package had the right package
  checksum and the wrong inner one. The simulated unit installed it without
  complaint. At the next start it printed `BOLO_II-CRCERROR: Invalid
  application crc attached` and ran into data. It never reached the loader,
  because the search at start-up picks the program by the package checksum,
  which was right. On a real unit this would most likely mean a unit that does
  not start and that no disc can repair.
- **The corrected package** changes five bytes of the packed program: one for
  the number and four for the inner checksum. It also changes the version, the
  package checksum and the archive's checksum. It still needs no packer. The
  build script now refuses to write a package whose inner checksum is wrong.
- **The disc's version number is the file name.** The unit compares the number
  in the name, `B00306710.XBD`, with the number in the header of its flash
  copy. A package with 3068 in its header under the old name was not
  installed. Renamed to `B00306810.XBD` it was. Name and header have to agree,
  or the unit would most likely rewrite its flash at every start.
- **The installer makes the old program invalid before it reads the new one.**
  It erases the first 64 KB of the program in flash and only then reads the
  package from the disc. A bad package or an unreadable disc therefore leaves
  the unit without a program until the next start.

### Failure cases

| Case | State of the flash | What happened next in the simulator |
| --- | --- | --- |
| Package on the disc has a wrong package checksum | Old program made invalid, new one refused, unit in state `FATAL_ERROR` | At restart the search skipped the program and started the loader. The loader took the program from the disc in the drive. With the original disc the flash came back byte for byte. |
| One byte of the package damaged on the disc | Same | Same |
| Power cut in the middle of the write | Half written | Same. With the original disc the original came back. With the changed disc the install completed. |
| Package checksum right, inner checksum wrong (the first package) | Installed as valid | The program never starts again and the loader is never reached. No way back was found. |

### What the rehearsal cannot show

- The real first-stage code. Its search was done by the start-up code we have,
  which contains such a search. Whether the real one behaves the same is not
  known.
- The watchdog restart, the real flash chip and its timing, and real read
  errors of the drive.
- What the head unit shows or does while the unit is in its software-load
  state.
- Which hardware version the car's unit is. Both packages were built and both
  pass the start-up code.

## What was tested and how

The original program, version 3067, ran in the simulator, and a script
overwrote a few table numbers in the simulator's memory just before each
route. In these runs no changed program was written to any file. The one
changed package was made afterwards, for the rehearsal only.

- **Number sets:** 28 in all. They change the waiting counts, the first and
  upper budgets, or all budgets together.
- **Czech routes:** 136 town pairs on the Czech OSM disc with the slip-road
  rule. 55 of them are the lists the Hradec work used, with the four known
  detours. 81 are pairs the number sets had not seen before.
- **Other maps:** the original V19 disc with the same 55 Czech pairs and 206
  pairs across Europe, the Poland disc and the Lithuania and Latvia disc.
- **Measured per route:** kilometres, the driving time the unit expects,
  search steps, the time the search takes in the simulator, the program's own
  counters for expansion calls and created nodes, and the longest waiting
  queue.
- **Reference:** the same route with the unchanged program on the same disc,
  and V19's own route for the 55 Czech pairs.

Most runs stop at the first route the unit reports. That route has the final
length and time, but not the detailed road list. The routes that changed were
run again to the end for the wrong-way check.

## Where the numbers are and what each one does

All numbers that decide when a search stage ends sit in two small tables of
the program, 60 bytes together. They are at the same place in the programs for
both hardware versions, which differ in only 220 bytes.

The search runs from both ends of the route in stages. Each stage allows fewer
road classes than the one before. For each end, a stage is over when one of
two things is true:

- enough pieces of road wait in that end's queue for the next stage, and the
  stage has used its first budget of search steps;
- the stage has used its upper budget of search steps.

When both ends are done, the search runs on for a short fixed number of steps
and then the next stage starts.

| Stage | Road classes allowed | Pieces that must wait | First budget | Upper budget | Give-up limit | Run-on |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 to 4 | 10 | 120 | 350 | 3,500 | 40 |
| 1 | 0 to 3 | 8 | 120 | 350 | 1,500 | 60 |
| 2 | 0 to 2 | 8 | 200 | 450 | 1,500 | 60 |
| 3 (main roads) | 0 and 1 | 8 | 300 | 700 | 2,800 | 60 |
| 4 | 0 only | 8 | 420 | 800 | 1,000 | 2 |
| 5 | 0 only | none | 380 | 2,500 | 10,000 | 0 |

The program adds to these budgets by the straight-line distance of the trip.
The stage that fits the distance gets 80 more steps in both budgets, the stage
before it 40 and the stage after it 20. The distance steps are 3, 12, 45, 130
and 300 km. For Hradec Králové to Přerov this gives 340 and 740 steps in stage
3, which is what the earlier work saw in memory.

The four known detours all leave stage 3 at the first budget, because eight
pieces already wait at both ends. From those waiting motorway pieces, stages 4
and 5 can only build the long way round.

The program holds a second set of budgets for another route type. It uses that
set when its mix between time and distance is above 156 of 255. The mix is 51
for one route type and 205 for another, most likely the fast and the short
route. All runs here used the first set. The waiting counts are the same for
both sets.

## Results on the 55 Czech routes

Raising the waiting count of the main-roads stage from 8 to 16 fixes three of
the four known detours, makes six routes faster and none slower. The fourth
detour needs the count switched off and a larger upper budget as well.

The map is the Czech OSM disc with the slip-road rule of PR 67. "Fixed" means
the route is within 10 % of the V19 route's length. Faster and slower count
routes whose driving time changed by more than two minutes. Search steps are
the total over all 55 routes against the unchanged program.

| Number set | Known detours fixed, of 4 | Routes faster | Routes slower | Total km | Total hours | Search steps |
| --- | --- | --- | --- | --- | --- | --- |
| Unchanged program | 0 |  |  | 13,694 | 148.6 |  |
| Stage 3 waits for 12 | 1 | 1 | 0 | 13,466 | 147.1 | +2 % |
| **Stage 3 waits for 16** | 3 | 6 | 0 | 13,278 | 145.7 | +6 % |
| Stage 3 waits for 24 | 3 | 5 | 1 | 13,215 | 146.0 | +9 % |
| Stage 3 waiting rule off | 3 | 5 | 2 | 13,226 | 146.1 | +9 % |
| One byte: stages 1 to 4 wait for 12 | 1 | 1 | 0 | 13,466 | 147.1 | +3 % |
| **One byte: stages 1 to 4 wait for 16** | 3 | 6 | 0 | 13,278 | 145.7 | +10 % |
| One byte: stages 1 to 4 wait for 24 | 3 | 5 | 5 | 13,437 | 148.4 | +23 % |
| One byte: stages 1 to 4 wait for 32 | 3 | 6 | 4 | 13,174 | 146.5 | +28 % |
| Stage 3 first budget 300 to 450 | 2 | 3 | 0 | 13,395 | 146.5 | +4 % |
| Stage 3 first budget 300 to 600 | 3 | 5 | 1 | 13,300 | 146.0 | +7 % |
| Stage 3 rule off and upper budget 700 to 1,000 | 4 | 6 | 1 | 13,065 | 145.1 | +14 % |
| All budgets times 1.5 | 2 | 3 | 0 | 13,395 | 146.5 | +11 % |
| All budgets doubled | 3 | 5 | 0 | 13,256 | 145.8 | +23 % |

The four known detours with the unchanged program and with "stage 3 waits for
16":

| Route | V19 disc | Unchanged program | Stage 3 waits for 16 |
| --- | --- | --- | --- |
| Hradec Králové to Přerov | 166 km | 392 km, 3.69 h | 174 km, 2.26 h |
| Frýdek-Místek to České Budějovice | 379 km | 456 km, 4.51 h | 379 km, 3.90 h |
| Trutnov to Znojmo | 240 km | 350 km, 4.13 h | 237 km, 3.73 h |
| Jičín to Zlín | 254 km | 392 km, 3.99 h | 389 km, 3.96 h, not fixed |

Jičín to Zlín comes down to 259 km and 3.27 h only with the rule off and the
upper budget at 1,000 or more.

Three things to know about the larger changes:

- **Waiting counts of 24 and more in the earlier stages break a good route.**
  Pardubice to Ostrava goes from 234 km to 486 km when stage 2 also waits for
  24 or more. With 16 it stays at 234 km.
- **The effect is not smooth.** A count of 32 leaves Pardubice to Ostrava
  alone, 24 and 100 break it. Small steps in these numbers can flip single
  routes either way, so a set is only as good as the routes it was tested on.
- **Two more detours are in the list that no small change fixes.** Nový Jičín
  to Liberec is 445 km against 308 km on V19, and Pardubice to Liberec is 156
  km against 123 km. Only doubling all budgets fixes the second one.

## Cost: search steps, calculation time, memory

The "16" sets cost 4 to 17 % more search work, depending on the map, and at
most 29 % on a single route. They stay far below the program's own limits.

Three sets went through all checks: stage 3 waits for 16, the one-byte change
(stages 1 to 4 wait for 16), and stage 3 rule off with upper budget 1,000.

| Map and routes | Stage 3 waits for 16 | One byte, 16 | Rule off, upper budget 1,000 |
| --- | --- | --- | --- |
| Czech OSM disc, 136 routes: steps / time | +6 % / +5 % | +10 % / +8 % | +13 % / +11 % |
| V19 disc, 251 routes: steps / time | +5 % / +4 % | +8 % / +6 % | +16 % / +12 % |
| Poland OSM disc, 20 routes: steps / time | +4 % / +3 % | +8 % / +6 % | +30 % / +23 % |
| Lithuania and Latvia OSM disc, 15 routes: steps / time | +7 % / +5 % | +17 % / +15 % | +14 % / +11 % |
| Largest rise on one route, all maps | +28 % | +29 % | +37 % |

Time is the search time in the simulator. It is not the unit's real time, but
the percentages carry over. A Czech search takes 0.8 to 2.8 simulated seconds
with the unchanged program and up to 3.0 with the one-byte change.

Against the limits the program checks itself, measured over all maps:

| Counter | Program's limit | Unchanged program, highest | One byte 16, highest |
| --- | --- | --- | --- |
| Search steps | 18,000 | 3,441 | 3,891 |
| Expansion calls | 41,300 | 3,968 | 4,431 |
| Nodes created | not found | 14,291 | 14,737 |

**Memory.** The size of the search's memory pool was not found in the code.
The measured stand-in is the number of nodes a search creates. On the Czech
disc the one-byte change raises the highest value from 7,857 to 8,313. The
unchanged program already creates up to 14,291 on long trips across Europe on
its own V19 map, and the change adds 3 % to that. No search in any run failed,
gave up or needed a second try that the unchanged program did not need.

## Check on more routes and other maps

On 422 routes over four maps the one-byte change altered 29 routes: 19 became
faster by more than two minutes and none became slower.

| Map | Routes | Set | Routes changed | Faster | Slower | Total km | Total hours |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Czech OSM disc | 136 | Stage 3 waits for 16 | 16 | 13 | 1 | 31,253 to 30,622 | 350.6 to 345.5 |
|  |  | One byte, 16 | 16 | 13 | 0 | 31,253 to 30,599 | 350.6 to 345.4 |
|  |  | Rule off, upper budget 1,000 | 19 | 15 | 1 | 31,253 to 30,305 | 350.6 to 344.3 |
| Original V19 disc | 251 | Stage 3 waits for 16 | 5 | 2 | 0 | 87,157 to 86,880 | 938.2 to 936.7 |
|  |  | One byte, 16 | 8 | 3 | 0 | 87,157 to 86,858 | 938.2 to 936.6 |
|  |  | Rule off, upper budget 1,000 | 5 | 2 | 0 | 87,157 to 86,880 | 938.2 to 936.7 |
| Poland OSM disc | 20 | all three | 0 | 0 | 0 | 6,726 | 70.1 |
| Lithuania and Latvia OSM disc | 15 | Stage 3 waits for 16 | 1 | 1 | 0 | 4,718 to 4,428 | 69.2 to 63.4 |
|  |  | One byte, 16 | 5 | 3 | 0 | 4,718 to 4,412 | 69.2 to 62.9 |
|  |  | Rule off, upper budget 1,000 | 1 | 1 | 0 | 4,718 to 4,428 | 69.2 to 63.4 |

What changed, in routes:

- **New Czech pairs.** Jičín to Brno goes from 299 km to 199 km. Zlín to České
  Budějovice goes from 387 km and 3.86 h to 310 km and 3.25 h. Šumperk to
  Liberec goes from 329 km to 263 km. Vysoké Mýto to Liberec goes from 178 km
  to 147 km. None of these were on the lists the sets were chosen on.
- **The one slower route.** With "stage 3 waits for 16", Šumperk to Ústí nad
  Labem gets 22 km and 4 minutes longer. The one-byte change leaves that route
  as it is.
- **The original V19 map has a detour of its own.** Hradec Králové to Ostrava
  is 479 km and 4.49 h on the V19 disc with the unchanged program. All three
  sets bring it to 240 km and 3.08 h. The other changed V19 routes move by 1
  to 27 km and none gets slower.
- **Lithuania.** Vilnius to Šiauliai goes from 761 km and 11.5 h to 471 km and
  5.6 h with all three sets.
- **Against V19's own routes.** Of the 55 Czech pairs, seven are more than 15
  % longer than V19's route with the unchanged program. Four remain with
  either "16" set: Jičín to Zlín, Nový Jičín to Liberec, Pardubice to Liberec
  and Hradec Králové to Šumperk.
- **Wrong-way links.** The 23 Czech routes that changed were run to the end
  with all three sets and resolved against the disc. None has a link against
  its one-way direction.

The count of 16 has some room on both sides. With 14 in the one-byte change, 7
Czech routes get faster and none slower. With 18, 12 get faster and one
slower. With 20, three get slower. With 24, a good route breaks.

## How a changed program would reach the unit

The program runs from the unit's own flash memory, and the unit rewrites that
memory from the disc by itself when the version number on the disc differs.
Both points come from the simulator. They changed the picture
`docs/BRICK-RISK.md` gave, and that document now carries them.

### Where the program lives

The flash holds two packed programs: a small loader (551,868 bytes) and the
navigation program (2,337,312 bytes). The disc carries a copy of each, once
per hardware version, in the archive `E10-40_3067_EU.DB`. The V16 and V19
discs carry exactly the same four files.

The unit does not load the program from the disc at every start. The loader
reads the disc only when the flash holds no valid navigation program. Its
first message then is "The system is missing a valid HIGH application".
`docs/BRICK-RISK.md` said the program runs from the disc. That reading came
from the loader's messages alone and did not hold.

### When the unit rewrites its flash

About three seconds after start, with a disc in the drive, the running program
compares its flash copy with the disc. Eleven cases were run in the simulator
(`xbtest.py`). The flash content was changed in the simulator's memory only,
and the disc was the unchanged V19 or V16 disc.

| Flash copy of the navigation program | What the simulated unit did |
| --- | --- |
| Same as on the disc (V19 disc) | Nothing written |
| Same as on the disc (V16 disc) | Nothing written |
| One byte of the packed body wrong, so the checksum fails | Wrote the disc's program to flash |
| Checksum bytes wrong | Wrote the disc's program to flash |
| Version or date byte wrong, so the checksum fails | Wrote the disc's program to flash |
| Different content, same version 3067, checksum correct (two cases) | Nothing written |
| Version 3066, checksum correct | Wrote the disc's program to flash |
| Version 3068, checksum correct | Wrote the disc's program to flash |
| Navigation program erased from flash, as after an interrupted write | Wrote the disc's program to flash |

So the rule is: the unit writes the disc's program into flash when its own
copy is damaged, or when its version number is not the disc's. It does not
matter whether the disc's number is higher or lower. No command from the head
unit was needed. `docs/BRICK-RISK.md` said a flash write needs a head-unit
command. That is true for one path in the code, but the start-up check is a
second path.

The write took about 15 seconds of simulated time. The unit first makes the
old copy invalid, then writes 2.3 MB, then goes on with its start.

Two consequences follow. A disc whose program has another version number would
install that program without asking. And an original disc, put in afterwards,
would write version 3067 back in the same way.

### What a changed package needs

- **Checksum: solved.** The last four bytes of each package are the same
  checksum the map archives use, taken over the whole package before them. All
  three packages tested match. The archive's own member checksum is known too.
  The unpacked program has a checksum of its own in its last four bytes, found
  in the rehearsal. Its four bytes are four separate packed bytes, so they can
  be set without a packer.
- **Packing: one useful change is possible without a packer.** The program
  body is packed and we have only the unpacker. `littrace.py` traces which
  packed bytes each table byte comes from. The four "8" of stages 1 to 4 come
  from one single packed byte. Changing that byte sets the waiting count of
  stages 1 to 4 together to any value up to 255. It also changes one small
  addition to a give-up limit. The "one byte" number sets in the results
  include that side effect. Every other number in the tables shares its packed
  bytes with other parts of the program, so changing those needs a real
  packer.
- **Both hardware versions: same change.** The tables are at the same address
  in both programs, and the single packed byte exists in both packages.
- **A new version number.** With number 3067 the unit would not install the
  package. It needs another number in the package header and in the file name.
  The unit reads the number of the disc from the file name.

One such package was made, for the rehearsal in the simulator only. It was
never put on a disc for a unit.

## Risks and the way back

The risk is not in the numbers. It is in the flash write that any changed
program needs, on a unit we cannot repair from outside.

| Risk | What is known | What is not known |
| --- | --- | --- |
| The flash write is interrupted, for example by switching off | The small loader is a separate part of the flash and is not touched. In the simulator a unit with an erased or damaged program wrote the disc's program back by itself. | Whether the real unit's loader then starts the program from the disc. In the simulator the loader did, see the rehearsal. We do not have the unit's first start-up code, so it is not tested. |
| The changed program does not start | Only table numbers change, no code. The start-up is the same as today. A wrong package checksum makes the unit treat the copy as damaged, which leads to the case above. A wrong inner checksum does not: the unit installs such a package and then cannot start it. See the rehearsal. | Whether a real unit has any way out of the second case. |
| The search needs more time or memory than the program was built for | Measured per number set, see the cost section. | The size of the search's memory pool was not found in the code. |
| Discs with different program versions | Every disc built so far, and every original disc, carries version 3067. With a changed program in the unit, each of them would write 3067 back at the next start. | How many rewrites the flash chip stands. |
| Two hardware versions | The unit picks its own file by hardware type. Both files would get the same change. | Which type the car's unit is. |

**The way back** is any original disc or any disc built so far. The unit sees
that its version is not 3067 and writes the original program back by itself.
The simulator did this for a lower and for a higher version number. No tool is
needed. This holds only for a package that the start-up code accepts, or one
that it rejects by its package checksum. A package with a wrong inner checksum
blocks this way back. We have no copy of the car unit's own flash, so the disc
is the only way back.

**For the discs we build today nothing changes.** They carry the original
software archive byte for byte, so the version matches and the unit writes
nothing. The rule is now better understood: a disc with another software
version number would start a flash write without any question.

## Open points

Not established:

- The size of the search's memory pool.
- The real first-stage code. In the simulator its job was done by the start-up
  code we have. Whether a real unit finds and starts the loader the same way
  after a failed flash write is not tested.
- Whether a real unit has any way out when the program in flash has a right
  package checksum and a wrong inner one.
- The hardware type of the car's unit.
- The second budget set, most likely for the short route setting, was not
  tested.
- All results are for program version 3067.
- Whether a package whose file name and header carry different version numbers
  makes the unit rewrite its flash at every start. It is expected from the
  code path, and was not run.

## State when parked, and what a restart would need

The work was parked on 31 December 2026 after the rehearsal. Nothing needs
upkeep. If it is ever taken up again, by a new decision of the project owner,
these are the steps that were left, in the order they would matter:

1. ~~Correct `docs/BRICK-RISK.md`.~~ Done on 31 December, in the same pull
   request as this write-up. Three of its statements did not hold: the program
   runs from flash and not from the disc, the start-up check writes flash
   without a head-unit command when the version in the file name differs from
   the flash copy's, and the installer makes the old program invalid before it
   reads the new one. This is independent of any change to the program, and it
   is the reason the rule "original software archive, byte for byte" matters
   as much as it does. That document is not parked.
2. **A spare unit on the bench.** This is the only real proof of the flash
   write and of the way back before a car's own unit is touched. The rehearsal
   gives the exact package and the cases to repeat on it.
3. **A packer for the program body**, only if single numbers are wanted, such
   as the stage 3 count alone or the upper budget that fixes Jičín to Zlín.
4. **A decision on the discs.** With a changed program in the unit, every disc
   that carries version 3067 writes the original back. Using the change for
   good would mean putting the changed package on the discs we build, which
   the brick-risk rule forbids today.

## Where the work is

The scripts are in `tools/sh/poc_route_numbers/`, with a README that says how
each was run. They are kept as they were used, apart from the paths. Nothing
in `ntg1/` or in the disc build imports them.

| What | Script |
| --- | --- |
| Runner for number sets: one simulator start, one process per route, one copy per number set at the start of the route set-up | `swbatch2.py` (with `swbatch.py`, `run2.sh`) |
| Comparison and cost tables, wrong-way check | `cmp.py`, `cost.py`, `ww.py` |
| Route lists and number sets | `lists/` |
| What the running program does when its flash copy differs from the disc (the eleven cases), and who calls the flash writer | `xbtest.py`, `xbtrace.py` |
| Packed bytes behind each table byte and behind the inner checksum | `littrace.py`, `origin.py` |
| The changed package and a simulator-only disc image with it. Both scripts refuse to write outside a folder named `SIMULATOR-ONLY` | `mkpkg.py`, `mkdisc.py` |
| One start of the unit with a given flash and disc, the loader alone, and a start through the start-up code in flash | `xbinst.py`, `xbloader.py`, `bootflash.py` (with `simlib.py`) |

The program files, flash images, disc images, results and console logs are not
in the repository. They were kept in a scratch folder on the build computer
(`~/.cache/ntg1/scratch/swnum/`), the changed package and its disc images in
its subfolder `SIMULATOR-ONLY`.

Addresses in program version 3067, the same for both hardware versions:
waiting counts at `0x0c388144`, budget records at `0x0c388244`, distance
additions at `0x0c3882a4`, the routine that applies them at `0x0c3882c4`, the
stage-end decision at `0x0c33fcd8` to `0x0c33fe30`. The start-up code is the
first 3,184 bytes after the 2,048-byte header of every package; its checksum
routine is at offset `0xa94` in it.
