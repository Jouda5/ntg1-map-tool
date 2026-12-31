# poc_route_numbers: PARKED proof of concept

> **PARKED PROOF OF CONCEPT. State of 31 December 2026.** The project owner
> decided to park this work: the navigation software stays as it is. Nothing
> in this folder is part of the disc build, and nothing in `ntg1/` imports
> it. Do not develop it further, and do not use any of it on a real unit,
> without a new decision by the project owner. It is here only so that the
> work is tracked.

The write-up with all results is
[docs/POC-ROUTE-NUMBERS.md](../../../docs/POC-ROUTE-NUMBERS.md). Read it
first. In short: the scripts change the route search's numbers of the
navigation program (version 3067) in the simulator, measure what that does to
routes, and rehearse in the simulator how a changed program would get into a
unit and out again.

## Rules

- **Simulator only.** `mkpkg.py` writes a changed program package and
  `mkdisc.py` a disc image that carries it. A unit that reads such a disc
  rewrites its flash by itself, without asking. Both scripts refuse to write
  anywhere but into a folder named `SIMULATOR-ONLY`. Keep it that way. Never
  burn such an image, and never copy it to `outputs/` or next to discs meant
  for a car.
- **A wrong package can end a unit.** The first package made here had a right
  package checksum and a wrong checksum inside the unpacked program. The
  simulated unit installed it and could then not start any more, and no disc
  could repair it. `mkpkg.py` now sets and checks both. Other faults of that
  kind may exist that only a real unit would show.
- **Nothing of the unit's software goes into git:** no package (original or
  changed), no unpacked program, no flash image, no disc image, no console
  log. The same holds for result files, which carry console lines. The
  scripts read all of these from folders outside the repository.
- The discs the toolkit builds keep the original software archive byte for
  byte (ROADMAP M1a). Nothing here changes that.

## Files the scripts need (none of them in git)

`_paths.py` names the folders. The defaults are the ones used on the build
computer; four environment variables move them.

| File | Where (default) | Made by |
| --- | --- | --- |
| `B00306710.XBD.raw`, the package as on the disc | `~/.cache/ntg1/fw/` (`NTG1_FW_DIR`) | `python3 -m ntg1 extract ISO B00306710.XBD FILE` |
| `B00306710.XBD.decoded.bin`, the unpacked program | same | `python3 -m ntg1 firmware ISO DIR` |
| `B00306710.XB1D.raw`, `B00306710.XB1D.decoded.bin`, `B00306790.XBD.decoded.bin` (other hardware version, loader) | `~/.cache/ntg1/scratch/swnum/fw/` (`NTG1_POC_DIR`) | the same two commands |
| The flash of a simulated unit with the original program installed | `~/.cache/ntg1/scratch/simulator/flash-installed.bin` (`NTG1_FLASH`) | a first simulator run with `--flash-out`, see [tools/README.md](../../README.md) |
| The original V19 disc image | `~/.cache/ntg1/iso/` (`NTG1_V19_ISO`) | |
| Results `out/`, logs `logs/`, and `SIMULATOR-ONLY/` | under `NTG1_POC_DIR` | the scripts |

## Number sets on routes

A number set is a line `label|spec` (`lists/v-*.txt`), a route a line
`name|FROM|TO` with places as `CC/TOWN` in the disc's spelling or as
`lat, lon` (`lists/CZ2.txt` and the others). `base|` is the unchanged program.
The spec is explained at the top of `swbatch.py`.

    CAP=20 sh run2.sh NAME DISC.iso out/NAME lists/CZ2.txt lists/v-val.txt 20 quick
    python3 cmp.py out/NAME [out/V19NAME] --routes     # routes and totals per set against "base"
    python3 cost.py out/NAME lit16 t16                 # search cost per set
    python3 ww.py DISC.iso out/NAME lit16              # wrong-way links (results without "quick" only)

`swbatch2.py` starts the simulated unit once, then forks one process per
route and, at the start of the route set-up, one per number set. Each copy
overwrites the numbers in its own memory. `PARALLEL` (20 above) is routes at
a time, `CAP` the most simulator processes working at once. `quick` stops
each route at the first route the program reports. Without it the run waits
for the final detailed route, which `ww.py` needs. `run2.sh` writes
`logs/NAME.log`, which ends with an `EXIT` line. Results that exist are
skipped, so a batch can be started again.

Lists: `CZ2.txt` Czech town pairs (136 have both places on the test disc),
`V19all.txt` the pairs run on the original V19 disc (251 with known places),
`chg.txt` the 23 Czech routes that some set changed, `LTLV.txt` Lithuania and
Latvia. `v-sweep1.txt` and `v-sweep2.txt` are the first sweeps, `v-val.txt`
the sets around the chosen one, `v-v19.txt` and `v-full.txt` the sets of the
checks on other maps and of the runs to the end. The `lit` sets are what one
changed byte of the packed program gives.

## How the unit updates itself, and the packed bytes

    python3 xbtest.py DISC.iso CASE [SECONDS]    # the running program against a flash copy changed in memory
    python3 xbtrace.py CASE                      # who calls the flash writer
    python3 littrace.py                          # packed bytes behind each byte of the tables
    python3 origin.py PACKAGE.raw                # packed bytes behind the last bytes of the unpacked program

These write nothing but their output.

## The install rehearsal

All outputs go to `$NTG1_POC_DIR/SIMULATOR-ONLY/` (`S` below). `BASE.iso` is
any disc image with the original software archive.

    python3 mkpkg.py XBD 16 3068 $S/B00306810.XBD.sim
    python3 mkpkg.py XB1D 16 3068 $S/B00306810.XB1D.sim
    python3 mkdisc.py BASE.iso $S/SIMULATOR-ONLY-disc.iso \
        "B00306710.XBD>B00306810.XBD=$S/B00306810.XBD.sim" \
        "B00306710.XB1D>B00306810.XB1D=$S/B00306810.XB1D.sim"

    # install: the original program in flash meets the changed disc
    python3 xbinst.py $S/SIMULATOR-ONLY-disc.iso $NTG1_FLASH $S/flash-installed-sim.bin 40
    # the next start, through the start-up code in flash
    python3 bootflash.py $S/SIMULATOR-ONLY-disc.iso $S/flash-installed-sim.bin 30000 fffffffe 30
    # routes from the installed program
    FW=$S/B00306810.XBD.sim.decoded.bin FLASH=$S/flash-installed-sim.bin QUICK=1 CAP=20 \
        python3 swbatch2.py $S/SIMULATOR-ONLY-disc.iso out/inst lists/CZ2.txt lists/v-base.txt 20
    # the way back: the original disc
    python3 xbinst.py BASE.iso $S/flash-installed-sim.bin $S/flash-back.bin 40

    # failure cases: a damaged member, a stale archive checksum, a power cut after N flash words
    BREAK=B00306810.XBD:1000000 python3 mkdisc.py BASE.iso $S/SIMULATOR-ONLY-damaged.iso ...
    python3 xbinst.py $S/SIMULATOR-ONLY-disc.iso $NTG1_FLASH $S/flash-powercut.bin 40 500000
    # recovery: a stand-in first stage looks through the flash, the loader takes the program from the disc
    BOOT0=1 ENTRY=fac python3 bootflash.py BASE.iso $S/flash-powercut.bin 0 0 90 $S/flash-recovered.bin
    python3 xbloader.py BASE.iso $S/flash-powercut.bin 20      # the loader alone

`xbinst.py` starts the program that is in the given flash (unpacked in
Python) and prints what the flash looks like before and after. `bootflash.py`
instead enters the unit's own start-up code inside the flash, which unpacks
and checks the program itself. That difference matters: only the second way
showed the fault of the first package. `simlib.py` builds a copy of the
simulator that can run code in the flash and read the flash back; `tools/sh`
itself is not changed.

What the simulator does not have, and the rehearsal therefore cannot show:
the unit's first-stage code (it is not on the disc; `BOOT0=1` puts the
start-up code we have in its place), a watchdog (`bootflash.py` emulates the
reset by a new machine that keeps memory and flash), the real flash chip and
the real drive.
