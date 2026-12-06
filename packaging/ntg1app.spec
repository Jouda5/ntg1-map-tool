# PyInstaller spec for the NTG1 Disc Builder (one-folder, windowed).
# Build from the repository root:  pyinstaller packaging/ntg1app.spec
# Output: dist/NTG1 Disc Builder/ (Windows, Linux) or dist/NTG1 Disc Builder.app (macOS).
import glob
import os
import sys

ROOT = os.path.abspath(os.path.join(SPECPATH, os.pardir))
NAME = "NTG1 Disc Builder"

a = Analysis(
    [os.path.join(ROOT, "packaging", "launch.py")],
    pathex=[ROOT],
    # the compiled route search, when `python -m ntg1 build-native` made it (ntg1/native.py)
    binaries=[(p, "ntg1") for p in glob.glob(os.path.join(ROOT, "ntg1", "_route_search-*"))],
    datas=[(os.path.join(ROOT, "ntg1app", "web"), os.path.join("ntg1app", "web"))],
    hiddenimports=["ntg1app.server", "ntg1app.service", "ntg1app.pipeline", "ntg1app.analysis",
                   "ntg1.subset", "ntg1.subset_gdb", "ntg1.subset_lit", "ntg1.gdb", "ntg1.gdb_writer",
                   "ntg1.lit", "ntg1.lit_writer", "ntg1.lit_records", "ntg1.lit_build", "ntg1.lit_country",
                   "ntg1.rasterinfos", "ntg1.xac_vector", "ntg1.xac_relayout", "ntg1.build", "ntg1.fldb",
                   "ntg1.fldb_crc", "ntg1.iso", "ntg1.native", "ntg1.higher_levels"],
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
)
coll = COLLECT(exe, a.binaries, a.datas, name=NAME)
if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name=NAME + ".app",
        bundle_identifier="io.github.ntg1.discbuilder",
        info_plist={"CFBundleShortVersionString": "0.1.0", "NSHighResolutionCapable": True,
                    "LSMinimumSystemVersion": "11.0"},
    )
