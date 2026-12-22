# Packaging the NTG1 Disc Builder

The app is packaged with [PyInstaller](https://pyinstaller.org) as a one-folder,
windowed program: no Python installation is needed on the user's computer. PyInstaller
cannot cross-compile, so every target is built on its own operating system and CPU.
`.github/workflows/app-build.yml` does this for six targets (macOS arm64 and x64,
Windows x64 and ARM64, Linux x64 and ARM64) on tags `app-v*` or by hand.

## Making a release

Actions run only on demand, never on a plain push.

1. Set the version in `ntg1app/__init__.py` (and `pyproject.toml`); the spec reads
   it for the macOS bundle. Update [RELEASE-NOTES.md](RELEASE-NOTES.md).
2. Optional trial: run the workflow by hand (Actions → app-build → Run workflow);
   the six packages are the run's artifacts.
3. Tag the commit `app-v<version>` (for example `app-v0.2.0`) and push the tag. The
   workflow checks that the tag matches the version, builds the six packages, and
   makes a **draft** pre-release with them, `SHA256SUMS.txt` and the release notes.
4. Check the draft on the Releases page, then publish it.

Every module of `ntg1` and `ntg1app` goes into the package (the spec lists them):
the OpenStreetMap build hashes the code of its stages by module name, and the
packaged app has no source files, so it hashes their compiled code
(`osm_country._module_code`). Worker processes use `fork` on macOS and Linux;
`launch.py` calls `multiprocessing.freeze_support()` for any that start the program
again.

## Building by hand

From the repository root, with Python 3.12 (3.8 or newer works for running from
source; packaged builds use 3.12):

```bash
python3.12 -m venv .venv
```

```bash
.venv/bin/python -m pip install pyinstaller numpy setuptools
```

```bash
.venv/bin/python -m pip install pywebview
```

The app's icon is `packaging/icons/ntg1app.icns` (macOS) and `ntg1app.ico` (Windows);
`ntg1app/web/img/icon.png` is the page's favicon and the window's icon on Linux. All three
are made from `packaging/icons/icon.svg` by `python3 packaging/icons/make_icons.py`
(needs Node with Playwright and Pillow; the results are committed).

pywebview gives the app its own window (WKWebView on macOS, WebView2 on Windows);
the spec takes it into the package when it is installed. Without it, or where the
system has no web view, the app opens its pages in the default browser. On Linux
the CI leaves it out (it would need GTK or Qt in the package); the Linux packages
open the browser. The windows-arm64 package has pywebview but its .NET bridge finds
no `System.Windows.Forms` there (Dec 21 CI), so it opens the browser too.

```bash
.venv/bin/python -m ntg1 build-native
```

The second step compiles the route search of the OpenStreetMap builds
(`ntg1/route_search.c`, needs the platform's C compiler: Xcode's command line
tools, gcc, or Visual Studio's build tools); the spec takes the library into the
app when it is there. Without it the app searches in Python: the same result,
about 30 times slower in that step.

```bash
.venv/bin/pyinstaller --noconfirm packaging/ntg1app.spec
```

On Windows use `.venv\Scripts\python` and `.venv\Scripts\pyinstaller`.

Result:

| OS | Output |
|---|---|
| macOS | `dist/NTG1 Disc Builder.app` |
| Windows | `dist/NTG1 Disc Builder/NTG1 Disc Builder.exe` (ship the whole folder) |
| Linux | `dist/NTG1 Disc Builder/NTG1 Disc Builder` (ship the whole folder) |

Check that the package has its window (prints `window: ok`, or says why not):

```bash
"dist/NTG1 Disc Builder.app/Contents/MacOS/NTG1 Disc Builder" --check-window
```

Check a build without a window (server only):

```bash
"dist/NTG1 Disc Builder.app/Contents/MacOS/NTG1 Disc Builder" --no-browser --port 5099 --token test
```

then open `http://127.0.0.1:5099/?t=test`.

Checked Dec 6 on an Apple-silicon Mac (PyInstaller 6.22.3, Python 3.12.2, numpy
2.5.5): the `.app` is 31 MB and builds in about 20 s; started with
`--no-browser`, it opened the V19 image and built regions 0,1,2,3,5,14 with the
same SHA-256 as `python3 -m ntg1 subset` (`2011cd32…08c793`). Keep `--workpath` and
`--distpath` on a local disk when the repository is on a network share.

## Unsigned builds

The builds are not signed yet, so the systems warn on first start:

- **macOS:** "cannot be opened because the developer cannot be verified". Right-click
  (or Control-click) the app, choose **Open**, then **Open** again. On recent macOS
  versions: System Settings → Privacy & Security → **Open Anyway**.
- **Windows:** SmartScreen shows "Windows protected your PC". Click **More info**,
  then **Run anyway**. Windows 11's Smart App Control blocks an unsigned app with no
  way to run it: it has to be turned off (Windows Security → App & browser control →
  Smart App Control settings). Browsers (Firefox, via Google Safe Browsing) may also
  call the download unsafe, as they do for many new unsigned PyInstaller programs.
- **Linux:** make the file executable if the archive lost the flag
  (`chmod +x "NTG1 Disc Builder"`).

Signing and notarisation (Apple Developer ID, a Windows code-signing certificate) are a
later step; they need the project owner's accounts. For Windows the plan (Dec 21) is to
apply to the SignPath Foundation's free signing for open-source projects now that the
repository is public (since Dec 21).

## What is inside

The `ntg1` library, the `ntg1app` package with its `web/` folder, Python and numpy. No
map data: the app reads the map data from the user's own disc image. The ownership
analysis it caches (`~/.cache/ntg1/analysis-*.npz`) is derived from that disc and stays
on the user's computer.
