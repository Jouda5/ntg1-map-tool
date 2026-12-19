**Test release.** The NTG1 Disc Builder makes a new navigation disc image from
your own original COMAND APS NTG1 Europe DVD (2017/2018): it keeps the map
regions you choose, and, as an experiment, rebuilds chosen countries from
current OpenStreetMap data while the rest of their region keeps the original
map. Read the [tester guide](https://github.com/Jouda5/ntg1-map-tool/blob/master/docs/TESTERS.md)
before you burn a disc, and report what you find with the
[issue forms](https://github.com/Jouda5/ntg1-map-tool/issues/new/choose).

**Packages:** macOS (Apple silicon `macos-arm64`, Intel `macos-x64`), Windows
(`windows-x64`, `windows-arm64`) and Linux (`linux-x64`, `linux-arm64`). They are
not signed: see the guide for the first start. `SHA256SUMS.txt` lists the checksums
of the packages. The packages hold no map data; the app reads it from your disc.

**Limits of this version**

- Only one car has run discs from this project so far (Czechia from OpenStreetMap).
  Discs are experimental; keep your original DVD.
- Rebuilding from OpenStreetMap needs 12–16 GB of memory. It works on macOS, Linux and
  Windows; on Windows it runs one step at a time and is slower (Luxembourg about
  1.5 times as long), and it has not been tried on a real Windows PC yet. Large
  countries (Germany, France, Italy, Poland …) have not been built yet and may need
  more than 100 GB of working space.
- Use only your own disc, and don't share the images: they contain its content. Map
  data from OpenStreetMap is © OpenStreetMap contributors, ODbL 1.0; every image
  carries the notice as `OSM_LICENSE.TXT`. See the
  [legal notes](https://github.com/Jouda5/ntg1-map-tool/blob/master/docs/LEGAL.md).
  The app is free software under the GPL-3.0-or-later.
