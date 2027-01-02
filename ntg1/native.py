"""The compiled route search (``route_search.c``), optional.

    python3 -m ntg1 build-native        compile it for this computer (needs a C compiler)

The searches for the long-distance levels (``higher_levels``) use it when it is built and
run in Python otherwise, with the same result link for link (docs/COUNTRIES.md, "Build
time and memory"). The library sits beside this module, named for the platform and the
processor, so one checkout can serve several computers. ``NTG1_NATIVE=0`` turns it off.

``ntg1_through_kept`` (Dec 17) searches a part of a network given as a mask of its links;
a library built before serves the searches as before (``through_kept`` is None).
``ntg1_through_turns_1`` (Dec 25) does the same with turn restrictions; a network that has
some is searched in Python by a library built before it (``through_turns`` is None).

The search on a plan (``ntg1_plan_new_1`` and the rest, Dec 24) is the same search with a
part of a network laid out for it once (``route_search.c``); ``search_plan`` is None for a
library built before.

The library also holds the member checksum (``fldb_crc.c``, used by ``fldb_crc.update``
when the library has it: one built before Dec 15 does not, and still serves the search)
and the passes over the whole network of ``attribute_encode.connect_directed``
(``class_network.c``, Dec 17), and the side test of ``osm_tile.Sides.inside``
(``side_test.c``, Dec 18). A library older than any of its sources is compiled again
by ``refresh``, at the start of a build.
"""
from __future__ import annotations

import os
import platform
import sys
from typing import Optional

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "route_search.c")
# compiled into the same library; each function of these is looked up by a numbered name
MORE_SOURCES = [os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
                for name in ("fldb_crc.c", "class_network.c", "side_test.c")]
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
    out = library_path(directory)
    try:
        from setuptools._distutils.ccompiler import new_compiler
        from setuptools._distutils.sysconfig import customize_compiler
    except ImportError:
        try:                                                    # older setuptools
            import setuptools  # noqa: F401  (puts its distutils in place)
            from distutils.ccompiler import new_compiler
            from distutils.sysconfig import customize_compiler
        except ImportError:                                     # no setuptools (Python 3.12+)
            return _build_with_cc(out, verbose)
    cc = new_compiler(verbose=verbose)
    customize_compiler(cc)
    if cc.compiler_type == "msvc":
        flags = ["/O2", "/fp:precise"]
    else:
        flags = ["-O2", "-fPIC", "-ffp-contract=off"]
    tmp = tempfile.mkdtemp(prefix="ntg1-native-")
    try:
        objects = cc.compile(_sources(), output_dir=tmp, extra_preargs=flags)
        cc.link_shared_object(objects, out + ".new")
        os.replace(out + ".new", out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    global _LIB, _TRIED
    _LIB, _TRIED = None, False
    return out


def _build_with_cc(out: str, verbose: bool = False) -> str:
    """Compile with the system C compiler directly (``$CC``, else ``cc``), for a Python
    without setuptools, such as Homebrew's 3.12+."""
    import shlex
    import subprocess
    if sys.platform == "win32":
        raise RuntimeError("build-native needs setuptools on Windows (pip install setuptools)")
    cmd = shlex.split(os.environ.get("CC", "cc")) + [
        "-O2", "-fPIC", "-ffp-contract=off", "-shared"] + _sources() + ["-o", out + ".new"]
    if verbose:
        print(" ".join(shlex.quote(c) for c in cmd))
    subprocess.run(cmd, check=True)
    os.replace(out + ".new", out)
    global _LIB, _TRIED
    _LIB, _TRIED = None, False
    return out


def _sources() -> list:
    return [SOURCE] + [p for p in MORE_SOURCES if os.path.exists(p)]


def search_joined():
    """(new, search, free, bytes, size) of the library: the search of ``search_plan`` with
    runs of links joined (``ntg1_joined_new_1`` and the rest, ``route_search.c``), or None
    when the library is not built, is turned off or was built before it. ``new`` takes the
    forbidden turns (None three times: none) and the nodes the searches start from and
    end at; ``search`` marks the sources it leaves to ``search_plan`` in a byte each."""
    lib = library()
    return getattr(lib, "_ntg1_search_joined", None) if lib is not None else None


def checksum():
    """``ntg1_fldb_crc_1(value, data, words) -> value`` of the library (``fldb_crc.c``),
    or None when the library is not built, is turned off or was built without it."""
    lib = library()
    return getattr(lib, "_ntg1_checksum", None) if lib is not None else None


def refresh() -> Optional[str]:
    """Compile the library again when it is there but older than its source (a checkout
    updated since ``build-native``): ``library()`` does not load such a library, and the
    searches would run in Python, some hundred times slower, without a word. Returns what
    to tell: None when nothing was to do, else a line. A computer without the library is
    left without (it is optional). To be called before any job is forked."""
    path = library_path()
    if os.environ.get("NTG1_NATIVE", "1") == "0" or not os.path.exists(path) \
            or os.path.getmtime(path) >= _source_time():
        return None
    try:
        build()
    except Exception as e:                                      # no compiler here any more, or it failed
        return ("the compiled route search is older than its source and could not be compiled again (%s): "
                "the searches run in Python (python3 -m ntg1 build-native)" % (str(e).splitlines() or [type(e).__name__])[0])
    return "the compiled route search was older than its source: compiled again"


def class_network():
    """(core, reach, stranded) of the library (``class_network.c``: the passes of
    ``attribute_encode.connect_directed`` over the whole network), or None when the
    library is not built, is turned off or was built without them."""
    lib = library()
    return getattr(lib, "_ntg1_class_network", None) if lib is not None else None


def side_test():
    """``ntg1_side_nearest_1`` of the library (``side_test.c``: the nearest old point
    of ``osm_tile.Sides.inside``), or None when the library is not built, is turned off
    or was built before it was there."""
    lib = library()
    return getattr(lib, "_ntg1_side_nearest", None) if lib is not None else None


def through_kept():
    """``ntg1_through_kept`` of the library (the search in a part of a network given as a
    mask of its links), or None when the library is not built, is turned off or was built
    before it was there."""
    lib = library()
    return getattr(lib, "_ntg1_through_kept", None) if lib is not None else None


def through_turns():
    """``ntg1_through_turns_1`` of the library (the search with turn restrictions, in the
    whole network or a part of it), or None when the library is not built, is turned off
    or was built before it was there."""
    lib = library()
    return getattr(lib, "_ntg1_through_turns", None) if lib is not None else None


def search_plan():
    """(new, search, free, bytes) of the library: the search of ``through_kept`` on a plan
    of a part of a network (``route_search.c``), or None when the library is not built, is
    turned off or was built before they were there."""
    lib = library()
    return getattr(lib, "_ntg1_search_plan", None) if lib is not None else None


def search_plan_turns():
    """``ntg1_plan_new_2`` of the library: a plan as ``search_plan``'s ``new`` makes, with
    the forbidden turns of ``through_turns`` (``search_plan``'s search, free and bytes
    take it), or None when the library is not built, is turned off or was built before it
    was there."""
    lib = library()
    return getattr(lib, "_ntg1_plan_turns", None) if lib is not None else None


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
    try:
        kept = lib.ntg1_through_kept
    except AttributeError:                                      # built before Dec 17: the search as it was
        kept = None
    else:
        kept.restype = ctypes.c_int
        kept.argtypes = lib.ntg1_through.argtypes[:-1] + [ctypes.POINTER(ctypes.c_uint8)] * 2
    lib._ntg1_through_kept = kept
    try:
        turns = lib.ntg1_through_turns_1
    except AttributeError:                                      # built before Dec 25
        turns = None
    else:
        turns.restype = ctypes.c_int
        turns.argtypes = lib.ntg1_through.argtypes[:-1] + [ctypes.POINTER(ctypes.c_uint8), i32, i32, i32,
                                                           ctypes.POINTER(ctypes.c_uint8)]
    lib._ntg1_through_turns = turns
    try:
        plan_new, plan_search, plan_free, plan_bytes = (lib.ntg1_plan_new_1, lib.ntg1_plan_search_1,
                                                        lib.ntg1_plan_free_1, lib.ntg1_plan_search_bytes_1)
    except AttributeError:                                      # built before Dec 24
        lib._ntg1_search_plan = None
    else:
        plan_new.restype = plan_search.restype = ctypes.c_int
        plan_new.argtypes = lib.ntg1_through.argtypes[:11] + [ctypes.POINTER(ctypes.c_uint8),
                                                              ctypes.POINTER(ctypes.c_void_p)]
        plan_search.argtypes = [ctypes.c_void_p, i32, ctypes.c_int32, i32, ctypes.c_int32,
                                ctypes.POINTER(ctypes.c_uint8)]
        plan_free.restype, plan_free.argtypes = None, [ctypes.c_void_p]
        plan_bytes.restype, plan_bytes.argtypes = ctypes.c_int64, [ctypes.c_void_p]
        lib._ntg1_search_plan = (plan_new, plan_search, plan_free, plan_bytes)
    try:
        plan_turns = lib.ntg1_plan_new_2
    except AttributeError:                                      # built before Dec 28
        plan_turns = None
    else:
        plan_turns.restype = ctypes.c_int
        plan_turns.argtypes = lib.ntg1_through.argtypes[:11] + [ctypes.POINTER(ctypes.c_uint8), i32, i32, i32,
                                                                ctypes.POINTER(ctypes.c_void_p)]
    lib._ntg1_plan_turns = plan_turns
    try:
        joined_new, joined_search, joined_free, joined_bytes, joined_size = (
            lib.ntg1_joined_new_1, lib.ntg1_joined_search_1, lib.ntg1_joined_free_1,
            lib.ntg1_joined_search_bytes_1, lib.ntg1_joined_size_1)
    except AttributeError:                                      # built before Jan 1
        lib._ntg1_search_joined = None
    else:
        joined_new.restype = joined_search.restype = ctypes.c_int
        joined_new.argtypes = lib.ntg1_through.argtypes[:11] + [ctypes.POINTER(ctypes.c_uint8), i32, i32, i32,
                                                                i32, ctypes.c_int32, ctypes.POINTER(ctypes.c_void_p)]
        joined_search.argtypes = [ctypes.c_void_p, i32, ctypes.c_int32, i32, ctypes.c_int32,
                                  ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8)]
        joined_free.restype, joined_free.argtypes = None, [ctypes.c_void_p]
        joined_bytes.restype, joined_bytes.argtypes = ctypes.c_int64, [ctypes.c_void_p]
        joined_size.restype, joined_size.argtypes = ctypes.c_int64, [ctypes.c_void_p, ctypes.c_int32]
        lib._ntg1_search_joined = (joined_new, joined_search, joined_free, joined_bytes, joined_size)
    try:
        crc = lib.ntg1_fldb_crc_1
    except AttributeError:                                      # built before the checksum was there
        crc = None
    else:
        crc.restype = ctypes.c_uint32
        crc.argtypes = [ctypes.c_uint32, ctypes.c_char_p, ctypes.c_size_t]
    lib._ntg1_checksum = crc
    u8, i8, i32v = ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_int8), ctypes.c_int32
    try:
        core, reach, stranded = lib.ntg1_class_core_1, lib.ntg1_class_reach_1, lib.ntg1_class_stranded_1
    except AttributeError:                                      # built before they were there
        lib._ntg1_class_network = None
    else:
        core.restype = reach.restype = ctypes.c_int
        core.argtypes = [i32v, i32v, i32, i32, i32, i32, i32, dbl, u8, u8, i32v, u8, dbl]
        reach.argtypes = [i32v, i32, i32, i32, dbl, u8, i8, i32v, ctypes.c_double, ctypes.c_double, u8, dbl, i32, i32]
        stranded.restype = i32v
        stranded.argtypes = [i32v, i32v, i32, i32, u8, u8, i32v, u8, i32, i32]
        lib._ntg1_class_network = (core, reach, stranded)
    try:
        side = lib.ntg1_side_nearest_1
    except AttributeError:                                      # built before it was there
        side = None
    else:
        side.restype = ctypes.c_int
        side.argtypes = [ctypes.POINTER(ctypes.c_int64), i32v, ctypes.POINTER(ctypes.c_uint32), u8, u8, u8, i32v,
                         ctypes.c_double, ctypes.c_double, i32v, i32v, ctypes.c_int64, ctypes.c_int64, i32v]
    lib._ntg1_side_nearest = side
    _LIB = lib
    return lib


def _source_time() -> float:
    """The time of the newest source, 0 when none is there (a packaged app carries only
    the library)."""
    newest = 0.0
    for path in [SOURCE] + MORE_SOURCES:
        try:
            newest = max(newest, os.path.getmtime(path))
        except OSError:
            pass
    return newest


def reset() -> None:
    """Load (or not) the library again at the next search (tests)."""
    global _LIB, _TRIED
    _LIB, _TRIED = None, False
