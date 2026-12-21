# PyInstaller spec for the NTG1 Disc Builder (one-folder, windowed).
# Build from the repository root:  pyinstaller packaging/ntg1app.spec
# Output: dist/NTG1 Disc Builder/ (Windows, Linux) or dist/NTG1 Disc Builder.app (macOS).
import glob
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(SPECPATH, os.pardir))
NAME = "NTG1 Disc Builder"
# the app's icon (packaging/icons/make_icons.py makes them from icon.svg)
ICNS = os.path.join(ROOT, "packaging", "icons", "ntg1app.icns")
ICO = os.path.join(ROOT, "packaging", "icons", "ntg1app.ico")


def _version():
    with open(os.path.join(ROOT, "ntg1app", "__init__.py")) as f:
        return re.search(r'__version__ = "([^"]+)"', f.read()).group(1)


def _modules(package):
    """Every module of a package: some are only imported by name at run time (the OSM
    build hashes the code of its stages, osm_country.STAGE_MODULES)."""
    return [package + "." + os.path.splitext(os.path.basename(p))[0]
            for p in sorted(glob.glob(os.path.join(ROOT, package, "*.py")))
            if not os.path.basename(p).startswith("__")]


def _webview():
    """pywebview, for the app's own window (ntg1app/__main__.py ``--window``), when it is
    installed; without it the packaged app opens the browser."""
    try:
        import webview  # noqa: F401
    except Exception:
        print("pywebview not installed: the app will open the browser")
        return [], []
    from PyInstaller.utils.hooks import collect_data_files, collect_submodules
    return collect_submodules("webview"), collect_data_files("webview")


WEBVIEW_IMPORTS, WEBVIEW_DATAS = _webview()

a = Analysis(
    [os.path.join(ROOT, "packaging", "launch.py")],
    pathex=[ROOT],
    # the compiled route search, when `python -m ntg1 build-native` made it (ntg1/native.py)
    binaries=[(p, "ntg1") for p in glob.glob(os.path.join(ROOT, "ntg1", "_route_search-*"))],
    datas=[(os.path.join(ROOT, "ntg1app", "web"), os.path.join("ntg1app", "web"))] + WEBVIEW_DATAS,
    hiddenimports=_modules("ntg1app") + _modules("ntg1") + WEBVIEW_IMPORTS,
    excludes=["tkinter", "unittest", "pydoc", "numpy.tests", "matplotlib", "flask", "IPython", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name=NAME,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    icon=ICO if sys.platform == "win32" else None,
)
coll = COLLECT(exe, a.binaries, a.datas, name=NAME)
if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name=NAME + ".app",
        bundle_identifier="io.github.ntg1.discbuilder",
        icon=ICNS,
        # LSUIElement: the server's process shows no Dock icon; the window's process makes
        # itself a regular app (ntg1app/__main__.py show_window)
        info_plist={"CFBundleShortVersionString": _version(), "NSHighResolutionCapable": True,
                    "LSMinimumSystemVersion": "11.0", "LSUIElement": True},
    )
