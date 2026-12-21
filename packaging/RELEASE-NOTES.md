**Test release.** The NTG1 Disc Builder makes a new navigation disc image from
your own original COMAND APS NTG1 Europe DVD (2017/2018): as an experiment, it
rebuilds the countries you choose from current OpenStreetMap data while the rest
of Europe keeps the original map. It runs in its own window, and its size meter
counts the extra room the OpenStreetMap roads take: the DVD has only about 30 MB
to spare, so with a big country (Germany, Poland) it leaves out regions you don't
need. Read the [tester guide](https://github.com/Jouda5/ntg1-map-tool/blob/master/docs/TESTERS.md)
before you burn a disc, and report what you find with the
[issue forms](https://github.com/Jouda5/ntg1-map-tool/issues/new/choose).

**New in 0.2.1:** a Lithuania build no longer fails at the end of destination entry.
The original Lithuanian street list has one name that leads to a set rather than to
a street record, and the check after the rebuild took it for a fault. The check now
accepts such names when the original disc already has them.

**Packages:** macOS (Apple silicon `macos-arm64`, Intel `macos-x64`), Windows
(`windows-x64`, `windows-arm64`) and Linux (`linux-x64`, `linux-arm64`). They are
not signed: see the guide for the first start. `SHA256SUMS.txt` lists the checksums
of the packages. The packages hold no map data; the app reads it from your disc.
The app has been tested by hand on macOS (Apple silicon and Intel) and Windows x64; the
Windows ARM and Linux packages are built and checked by CI only.

**Limits of this version**

- Only one car has run discs from this project so far (Czechia from OpenStreetMap).
  Discs are experimental; keep your original DVD.
- Rebuilding from OpenStreetMap wants about 6 GB of memory plus twice the size of the
  country's download, at least 8 GB (Germany about 16 GB, Czechia 8 GB), and working
  space of about 6 times the download (Germany about 24 GB, Czechia about 6 GB). Germany
  and Poland have been built (Dec 19, also as on a 16 GB computer) but not tried in a
  car; France, Italy and the other large countries have not been built yet. A big
  country takes many hours. It works on macOS, Linux and Windows; on Windows it runs
  one step at a time and is slower (Luxembourg about 1.5 times as long), and it has not
  been tried on a real Windows PC yet.
- Discs can make the navigation system or the whole head unit restart, and not every
  cause is known yet. The tool is still in development: it is not yet a reliable
  replacement for the original map DVD, and you use it at your own risk.
- Use only your own disc, and don't share the images: they contain its content. Map
  data from OpenStreetMap is © OpenStreetMap contributors, ODbL 1.0; every image
  carries the notice as `OSM_LICENSE.TXT`. See the
  [legal notes](https://github.com/Jouda5/ntg1-map-tool/blob/master/docs/LEGAL.md).
  The app is free software under the GPL-3.0-or-later.
