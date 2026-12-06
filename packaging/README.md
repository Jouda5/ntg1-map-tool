# Packaging the NTG1 Disc Builder

The app is packaged with [PyInstaller](https://pyinstaller.org) as a one-folder,
windowed program: no Python installation is needed on the user's computer. PyInstaller
cannot cross-compile, so every target is built on its own operating system and CPU.
`.github/workflows/app-build.yml` does this for six targets (macOS arm64 and x64,
Windows x64 and ARM64, Linux x64 and ARM64) on tags `app-v*` or by hand.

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

Check a build without a browser:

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
  then **Run anyway**.
- **Linux:** make the file executable if the archive lost the flag
  (`chmod +x "NTG1 Disc Builder"`).

Signing and notarisation (Apple Developer ID, a Windows code-signing certificate) are a
later step; they need the project owner's accounts.

## What is inside

The `ntg1` library, the `ntg1app` package with its `web/` folder, Python and numpy. No
map data: the app reads the map data from the user's own disc image. The ownership
analysis it caches (`~/.cache/ntg1/analysis-*.npz`) is derived from that disc and stays
on the user's computer.
