"""The compiled route search (``route_search.c``), optional.

    python3 -m ntg1 build-native        compile it for this computer (needs a C compiler)

The searches for the long-distance levels (``higher_levels``) use it when it is built and
run in Python otherwise, with the same result link for link (docs/COUNTRIES.md, "Build
time and memory"). The library sits beside this module, named for the platform and the
processor, so one checkout can serve several computers. ``NTG1_NATIVE=0`` turns it off.
"""
from __future__ import annotations

import os
import platform
import sys
from typing import Optional

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "route_search.c")
_LIB = None
_TRIED = False


def library_path(directory: Optional[str] = None) -> str:
    suffix = ".dll" if sys.platform == "win32" else ".dylib" if sys.platform == "darwin" else ".so"
    name = "_route_search-%s-%s%s" % (sys.platform, platform.machine().lower(), suffix)
    return os.path.join(directory or os.path.dirname(os.path.abspath(__file__)), name)


def build(directory: Optional[str] = None, verbose: bool = False) -> str:
    """Compile ``route_search.c`` into ``library_path(directory)``; returns the path."""
    import shutil
    import tempfile
    try:
        from setuptools._distutils.ccompiler import new_compiler
        from setuptools._distutils.sysconfig import customize_compiler
    except ImportError:                                         # older setuptools
        import setuptools  # noqa: F401  (puts its distutils in place)
        from distutils.ccompiler import new_compiler
        from distutils.sysconfig import customize_compiler
    out = library_path(directory)
    cc = new_compiler(verbose=verbose)
    customize_compiler(cc)
    if cc.compiler_type == "msvc":
        flags = ["/O2", "/fp:precise"]
    else:
        flags = ["-O2", "-fPIC", "-ffp-contract=off"]
    tmp = tempfile.mkdtemp(prefix="ntg1-native-")
    try:
        objects = cc.compile([SOURCE], output_dir=tmp, extra_preargs=flags)
        cc.link_shared_object(objects, out + ".new")
        os.replace(out + ".new", out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    global _LIB, _TRIED
    _LIB, _TRIED = None, False
    return out


def library():
    """The loaded library (ctypes), or None when it is not built or turned off."""
    global _LIB, _TRIED
    if _TRIED:
        return _LIB
    _TRIED = True
    if os.environ.get("NTG1_NATIVE", "1") == "0":
        return None
    path = library_path()
    if not os.path.exists(path) or os.path.getmtime(path) < _source_time():
        return None
    import ctypes
    try:
        lib = ctypes.CDLL(path)
    except OSError:
        return None
    i32, dbl = ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_double)
    lib.ntg1_through.restype = ctypes.c_int
    lib.ntg1_through.argtypes = [ctypes.c_int32, ctypes.c_int32, i32, i32, dbl, dbl, i32, i32, dbl, i32, i32,
                                 i32, ctypes.c_int32, i32, ctypes.c_int32, ctypes.POINTER(ctypes.c_uint8)]
    _LIB = lib
    return lib


def _source_time() -> float:
    """The source's time, 0 when it is not there (a packaged app carries only the library)."""
    try:
        return os.path.getmtime(SOURCE)
    except OSError:
        return 0.0


def reset() -> None:
    """Load (or not) the library again at the next search (tests)."""
    global _LIB, _TRIED
    _LIB, _TRIED = None, False
