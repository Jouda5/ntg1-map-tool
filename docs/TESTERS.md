# Testing new map discs: a guide for testers

This guide is for drivers of a Mercedes-Benz with **COMAND APS NTG1** who own
the original **Europe 2017/2018 navigation DVD** and want to help test map
discs rebuilt from current OpenStreetMap data. It takes you from your DVD to
a new disc in the car and a report back to us.

**Everything here is experimental.** So far only one car has run these discs,
with Czechia rebuilt from OpenStreetMap. Each new test disc has shown faults
that the car tests helped fix. Your report, good or bad, is the point of
the test.

## 1. Before you start

**What you need**

- Your own original NTG1 Europe DVD, version **V19** (2017/2018, database
  `ED722`, navigation software 3067). The app checks the image of it against
  the manufacturer's checksums and tells you whether it is supported. Other
  versions are not supported yet: V16 (`ED423`) carries the same navigation
  software and is the oldest that could become a source, but the builder
  does not read its map yet; V17 and V18 are unchecked. Discs for other
  parts of the world (North America and others) need someone who owns one
  to help add and test them ([open an issue](https://github.com/Jouda5/ntg1-map-tool/issues/new/choose)).
- A car whose COMAND runs that DVD. No particular head unit version is
  needed: the new disc carries your DVD's navigation software unchanged.
- A computer with a DVD burner:
  - **macOS, Windows or Linux.** On Windows an OpenStreetMap build runs
    its steps one after another instead of in parallel, so it is slower:
    Luxembourg took about 1.5 times as long in a test, and the gap grows
    with the size of the country.
    The disc is the same byte for byte. OpenStreetMap builds on Windows
    have not yet been tried on a real Windows PC with a disc; please
    report how it goes.
  - **Memory:** an OpenStreetMap build wants
    about 6 GB plus twice the size of its downloads, at least 8 GB:
    Czechia (0.95 GB download) about 8 GB, Poland (2.4 GB) about 11 GB,
    Germany (4.9 GB) about 16 GB. Germany and Poland were built as on a
    16 GB computer (Dec 19). The build starts only as many steps at once as
    the free memory holds, so less memory makes it slower, not wrong.
  - **Free disk space:** about 5 GB for the image of your DVD and the
    new image, plus the build's working space, about 6 times the size of
    the OpenStreetMap downloads: Czechia about 6 GB, Poland about 8 GB,
    Germany about 24 GB. The app shows the estimate and warns when the
    space is short. To use another drive for the working space, start the
    app with the environment variable `NTG1_CACHE_DIR` set to a folder on
    that drive.
  - **Time:** from minutes for a small country to many hours for a big
    one. On an Intel Mac Pro with 24 threads, Czechia took about 2 hours,
    Poland 3.5 hours and Germany almost 9 hours from nothing (a restart
    reuses the finished steps). On Windows expect several times longer.
    Start with a small or medium country. France, Italy and the other
    large countries have not been built yet.
- Blank **single-layer DVD-R**, or DVD+R (see section 5).

**Rules**

- Work only from **your own** original disc, and **don't share the images**
  you make: they contain the content of the original disc. The map data from
  OpenStreetMap is © OpenStreetMap contributors (ODbL 1.0); every image
  carries the notice as the file `OSM_LICENSE.TXT`. The details are in
  [LEGAL.md](LEGAL.md).
- **Keep your original DVD** in the car during the test, so you can go back
  to it at any time.
- **Run your original DVD in the car first**, until the map is up, if the car
  has not used it yet. A unit whose navigation software is not that of the
  DVD most likely takes it from the first disc it meets, and that should be
  the original, not a burned one ([BRICK-RISK.md](BRICK-RISK.md)).
- **Safety first.** Do the map and route checks while parked. While driving,
  let a passenger operate the unit and take notes.

**Can a test disc damage the unit?** Not so far, and the design keeps the
risk low: the navigation software and the GPS data on every new disc are
copied **unchanged** from your original, so a unit that has run your original
finds nothing to update and writes nothing to its own memory. What test discs
have caused is **resets**: the navigation box reloads the disc, or the whole head unit
restarts (beeps, black screen, a boot as from the ignition key). Both
recovered by themselves each time. If a reset repeats, eject the disc, insert
your original and report it.

## 2. Make an image of your DVD

The app works with an image file (`.iso`) of the whole DVD.

- **macOS:** open Disk Utility, select the DVD, choose File → New Image →
  Image from "…", format **DVD/CD master**. Rename the `.cdr` file it makes
  to `.iso`. Or in Terminal: find the drive with `diskutil list` (say
  `/dev/disk4`), then

  ```sh
  diskutil unmountDisk /dev/disk4
  dd if=/dev/rdisk4 of=NTG1-original.iso bs=2048
  ```

- **Windows:** any disc imaging tool that saves an `.iso` of the whole DVD,
  for example ImgBurn's "Create image file from disc".
- **Linux:** `dd if=/dev/sr0 of=NTG1-original.iso bs=2048`

The image is about 4.67 GB. When you open it in the app, the app checks it
against the manufacturer's checksums, so a bad copy is found before anything
is built.

## 3. Install and start the app

Download the package for your system from the project's
[Releases](https://github.com/Jouda5/ntg1-map-tool/releases) page and unpack
it. The app opens in its own window and works offline, except for the
OpenStreetMap downloads you start yourself. (Inside, it is a small local web
server; where the system has no web view for the window, mainly some Linux
desktops, it opens its pages in your browser instead.)

The packages are **not signed** yet, so the system warns on the first start:

- **macOS:** "“NTG1 Disc Builder” Not Opened: Apple could not verify …
  is free of malware" (macOS 15 and later; older versions say "the
  developer cannot be verified"). Click **Done**, then open System
  Settings → Privacy & Security, scroll down to Security, click **Open
  Anyway** next to "NTG1 Disc Builder was blocked", and confirm with your
  password. The button shows for about an hour after the blocked start.
  On macOS 14 and older, right-click (or Control-click) the app and choose
  **Open** instead. Or, in Terminal:
  `xattr -dr com.apple.quarantine "/path/to/NTG1 Disc Builder.app"`.
- **Windows:** the app is not signed yet (signing is planned). Your browser may call the download unsafe or
  uncommon: keep it (Firefox: the download list → **Allow download**).
  SmartScreen says "Windows protected your PC": click **More info**, then
  **Run anyway**. On Windows 11, "Smart App Control blocked an app that may
  be unsafe" has no Run anyway button: turn it off in Windows Security →
  **App & browser control** → **Smart App Control settings** → **Off**
  (recent Windows updates let you turn it back on later without reinstalling).
- **Linux:** run `NTG1 Disc Builder` from the unpacked folder; if the archive
  lost the executable flag, `chmod +x "NTG1 Disc Builder"`.

From source instead (Python 3.10 or newer, numpy, and pywebview for the
window): `python3 -m ntg1app` in a checkout of this repository.

## 4. Build a disc

The app walks you through six steps.

1. **Start**, then **Your disc**: choose your `.iso`. The first time, the
   app checks it (a few minutes) and reads which area each map tile covers.
2. **Countries**: **tick the countries to rebuild** from OpenStreetMap, in
   the list or by clicking them on the map. Every other country keeps the
   original 2017/2018 map, and the disc keeps all of Europe. The size meter
   counts the OpenStreetMap roads, which take more room than the original
   ones (Germany about a third more), and the DVD has only about 30 MB to
   spare: if the disc gets too big, click **Leave out regions to make room**
   and untick regions you don't need. **Austria, France, Germany, Greece, Ireland,
   Italy, the Netherlands, Norway, Poland, Romania, Serbia and Montenegro,
   Sweden and the United Kingdom do not fit into a disc of all of Europe**:
   leave out regions when you pick one of them. Every country was built once
   on its own (Dec 24); several together may still not fit. **A good first
   test: one small or medium country you drive in, with the rest of Europe
   original.**
3. Click **Download the missing files**. The app downloads the countries'
   OpenStreetMap extracts from Geofabrik and checks them.
4. **Save as**: the folder and name of the new image. The app shows the
   time and memory the build needs.
5. **Build**: from about 20 minutes for Luxembourg to a few hours for
   Czechia. You can close the window; the build goes on, and opening the
   app again shows it.
6. **Done**: note the **SHA-256** of the image (under *Advanced*) and click
   **Save report**. Both go into your test report.

If a build fails, the screen says what failed. The log file is in the
`logs` folder of the app's cache (`~/.cache/ntg1/logs/` unless you set
`NTG1_CACHE_DIR`). Please attach it to a report (section 7).

## 5. Burn the disc

- Burn the file **as an image**, not as a file on a data disc.
- Use **single-layer DVD-R**, or DVD+R with the book type set to
  **DVD-ROM** if your burner software offers that (ImgBurn does). A burned
  copy of the original on such a disc loads in the car.
- Burn at a **low speed** the media supports, and let the software verify
  the disc after burning.
- **Use a good burner.** Discs burned in cheap portable (slim USB) drives
  gave trouble in the tests; an old, reliable full-size 5.25" desktop drive
  (a Hitachi-LG) burned discs that load and work. If a disc misbehaves,
  burn it again in another drive before you report a fault, and say which
  drive and media you used.
- **Use good blank discs.** Verbatim discs have worked well in the tests;
  cheap no-name media are more likely to give read errors in the car's
  drive.
  - macOS: `hdiutil burn NTG1-CZ-OSM-20261214.iso` (it verifies by
    default).
  - Windows: right-click the `.iso` → **Burn disc image**, tick **Verify
    disc after burning**.
  - Linux: `growisofs -dvd-compat -Z /dev/sr0=NTG1-CZ-OSM-20261214.iso`
- **Disc size:** a single-layer DVD holds 4,700,372,992 bytes; the app's
  size meter shows the estimate, with the extra room the OpenStreetMap
  roads take. All of Europe with Czechia or Luxembourg from OpenStreetMap
  fits; with Germany, Poland or another of the 13 countries named in
  section 4 it does not, so leave out regions you don't
  drive in (with only its own region, Germany's disc was 1.45 GB).
  **Dual-layer discs (DVD+R DL) have not been tried in the unit.** If you
  try one anyway, say so in the report.

To check a burned disc by hand, compare the SHA-256 of the disc with the one
the app showed (the image size in bytes divided by 2,048 gives the block
count):

```sh
# macOS (disc in /dev/disk4)
dd if=/dev/rdisk4 bs=2048 count=BLOCKS | shasum -a 256
# Linux
dd if=/dev/sr0 bs=2048 count=BLOCKS | sha256sum
```

## 6. In the car

Keep the engine running (or the battery on a charger) for long tests at
standstill.

**Before you insert the disc: saved destinations.** Write down the
destinations saved in the unit (destination memory, last destinations, the
home address) and delete them. They were saved against the old map, and
nobody has tried yet what such a destination does on a new disc (the tester
had none saved). It is a precaution; if you keep some on purpose, say so in
your report, and whether choosing one works.

**Insert the disc.**

1. Expected: the **"loading navigation data"** screen with its progress
   bars, then the map of where you are, with roads that are new since 2017.
2. If there is no loading screen and the unit says it can't read the DVD:
   note it, eject, and insert your original.

**The first route after a disc change: make it a long one.** The unit
keeps the map tiles of the previous disc in memory across a disc change. On
earlier test discs this made the first short routes after a disc change
reset the unit, until a long route (over 100 km) had loaded other tiles; after
that, every route worked. The builder gives each new disc its own database
stamp since December 14, which should end this, but no car has confirmed it
yet. So:

- Recommended: as the first route, **a long one (over 100 km)**, then go
  on with the checks below.
- If you would like to answer the open question: as the very first route, a
  **short one (under 10 km)**, and report whether the unit resets. If it
  does, do the long route and go on.
- The same applies when you go back to your original disc.

**Map** (parked):

- Zoom through **every scale step** in a town, in a village, on a
  motorway and at the border to a country with the original map. Roads are
  drawn without gaps, join their neighbours across the border, and change
  width or colour only where the road class changes. Built-up areas (the
  shaded area behind streets) cover new estates.
- **Move the map around** at the 200 m and 500 m scales for a minute or two.
  (On one test disc the whole head unit reset while the map was moved at
  those scales; note where and at which scale if it happens.)

**Destination entry** (parked):

- Country → town → the street list scrolls from A to Z without hanging,
  also in a large city.
- A street that is **new since 2017**: the speller offers its letters, it is
  found, and the map shows it in the right place.
- An address with a **house number**, and an address in a village without
  street names (the village as town and as street, then the number).

**Routes** (parked, then driving):

- A short route in town, one of 10–30 km, and a long one across the country
  on motorways: does it stay on the main roads you would expect?
- A route **into a neighbouring country** that has the original map, and
  if you left out regions, one to the edge of the regions on the disc (it
  ends at the border).
- The **blue route line** is drawn without gaps or loops at every scale.
- How long the calculation takes on a long route.

**Guidance** (driving, a passenger operates):

- Turns and **roundabouts** (the exit count) on new roads.
- The car's **position** sits on the drawn road, also on new streets
  (note the scale and roughly how far off if it doesn't).
- Leave the route on purpose: it recalculates.

**After any reset**, note: what you did just before (route to where, map at
which scale and place, how long after inserting the disc), what you saw
(the disc reloaded, or beeps and a black screen), and whether the same
action resets the unit again.

## 7. Report back

Open an issue in this repository: [new
issue](https://github.com/Jouda5/ntg1-map-tool/issues/new/choose), then
**Car test report** for a disc you tried in the car, or **Build problem** if
the app failed. The forms ask for:

- the app version, the countries rebuilt and regions kept, the image's
  SHA-256 (or attach the saved report);
- the disc and burner: media type, speed, whether the verification passed;
- the disc that was in the unit before;
- what worked and what didn't, each with **where** (a public place: a
  junction, a town, a road number), **at which scale**, and **what you did
  just before**;
- photos of the screen where something is wrong.

**Privacy:** the repository is public. Don't post your home address;
describe places by a town, road or public landmark ("the roundabout at the
north exit of …"). **Phone photos carry the GPS position** where they were
taken: remove it before uploading (on iPhone: Options → Location off when
sharing; on Android: turn off location in the camera or remove it in the
photo's details).

Thank you for testing.
