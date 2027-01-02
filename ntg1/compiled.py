"""The package's own modules compiled with Cython: an optional step for a computer that
builds much (``python3 -m ntg1 build-modules``). Nothing is compiled unless that command
is run, and nothing else needs Cython.

The modules are compiled as they are, with no types added: the same statements in the
same order, without the interpreter between them. A tile's jobs of an OSM build take
about three quarters of their time that way (docs/PERFORMANCE.md, Dec 24), and write the
same bytes. The compiled modules live in ``ntg1/_compiled`` (not in git), beside a
manifest that names the source each one was made from. A module is loaded from there
only while its source is still that source (``_Finder``): after an update of the code the
changed modules run as Python again, without a word wrong, until the command is run
again. ``NTG1_COMPILED=0`` runs everything as Python.

What is not compiled: this module, ``__init__``, ``__main__``, ``native`` (it finds the C
library beside its own file), ``core`` (below), a module with a C file of its own name,
and whatever Cython cannot compile (it stops at some constructs; such a module stays
Python).

One thing compiled code does differently: a built-in's name (``open``, ``len``) is taken
from the built-ins, not looked up in the module first. A test that puts its own ``open``
into a module (``patch("ntg1.core.open", create=True)``, the disc opened once after a
fork) does not reach a compiled module, so ``core`` stays Python: it reads the disc and
holds nothing a build spends its time in. A module's own names are looked up as ever.
"""
from __future__ import annotations

import hashlib
import importlib.abc
import importlib.machinery
import importlib.util
import json
import os
import sys
from typing import Optional

PACKAGE = os.path.dirname(os.path.abspath(__file__))
DIRECTORY = os.path.join(PACKAGE, "_compiled")
MANIFEST = "manifest.json"
LEFT_OUT = ("__init__", "__main__", "native", "compiled", "core")
# as Python reads the code: an annotation is no type (``tail: list = ()`` takes a tuple)
DIRECTIVES = {"language_level": 3, "annotation_typing": False}


def modules(package: str = PACKAGE) -> list:
    """The names of the modules that may be compiled."""
    return sorted(n[:-3] for n in os.listdir(package)
                  if n.endswith(".py") and n[:-3] not in LEFT_OUT and not os.path.exists(os.path.join(package, n[:-3] + ".c")))


def source_hash(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()


def manifest(directory: Optional[str] = None) -> dict:
    """{module: {"file": its compiled file, "source": the hash of the source it was made
    from}} of the compiled modules in ``directory``; empty when there are none."""
    try:
        with open(os.path.join(directory or DIRECTORY, MANIFEST), encoding="utf-8") as f:
            found = json.load(f)
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def suffix() -> str:
    """What this Python ends an extension module's file with (its version and platform)."""
    import sysconfig
    return sysconfig.get_config_var("EXT_SUFFIX") or importlib.machinery.EXTENSION_SUFFIXES[0]


def enabled() -> bool:
    return os.environ.get("NTG1_COMPILED", "1") != "0"


class _Finder(importlib.abc.MetaPathFinder):
    """Finds ``ntg1.<module>`` in the compiled modules, while the module's source is the
    one it was compiled from and the file is one this Python loads. Everything else is
    left to the finders after it: the module's ``.py``."""

    def __init__(self, package: str = PACKAGE, directory: Optional[str] = None, name: str = "ntg1"):
        self.package, self.directory, self.name = package, directory or os.path.join(package, "_compiled"), name
        self.entries = manifest(self.directory)
        self.used, self.stale = [], []

    def path_of(self, module: str) -> Optional[str]:
        entry = self.entries.get(module)
        if not isinstance(entry, dict) or module in LEFT_OUT:
            return None
        if entry.get("file") != module + suffix():
            return None                 # of another Python or another computer
        path = os.path.join(self.directory, module + suffix())
        if not os.path.exists(path):
            return None
        try:
            fresh = source_hash(os.path.join(self.package, module + ".py")) == entry.get("source")
        except OSError:
            fresh = False
        if not fresh:
            if module not in self.stale:
                self.stale.append(module)
            return None
        return path

    def find_spec(self, fullname, path=None, target=None):
        head, _, module = fullname.rpartition(".")
        if head != self.name or not self.entries or not enabled():
            return None
        found = self.path_of(module)
        if found is None:
            return None
        self.used.append(module)
        return importlib.util.spec_from_file_location(fullname, found)


_FINDER: Optional[_Finder] = None


def install() -> Optional[_Finder]:
    """Put the finder first (``ntg1/__init__.py`` calls this). Nothing to do, and nothing
    is put anywhere, on a computer without compiled modules."""
    global _FINDER
    if _FINDER is None and enabled() and os.path.exists(os.path.join(DIRECTORY, MANIFEST)):
        _FINDER = _Finder()
        if _FINDER.entries:
            sys.meta_path.insert(0, _FINDER)
        else:
            _FINDER = None
    return _FINDER


def told() -> Optional[str]:
    """A line for the start of a build: how many modules run compiled, and which were
    compiled from another source and run as Python; or that none does, and why. A build
    that runs as Python on a computer set up for compiled modules looks like any other
    in its log otherwise (every build clone of Dec 31 did, a week after the step was
    there)."""
    if not enabled():
        return "the modules run as Python (NTG1_COMPILED=0)"
    if _FINDER is None or not _FINDER.entries:
        return ("the modules run as Python: none is compiled here (optional: python3 -m ntg1 build-modules, "
                "a build then takes about 15 % less time)")
    for module in _FINDER.entries:      # those not yet imported are looked at too
        if module not in _FINDER.used:
            _FINDER.path_of(module)
    stale = sorted(_FINDER.stale)
    fresh = sum(1 for m in _FINDER.entries if m not in stale and _FINDER.path_of(m))
    line = "%d modules run compiled (ntg1/_compiled)" % fresh
    if stale:
        line += "; %d changed since and run as Python: %s (python3 -m ntg1 build-modules)" % (
            len(stale), ", ".join(stale[:8]) + (" ..." if len(stale) > 8 else ""))
    return line


def source_path(module) -> Optional[str]:
    """The ``.py`` of a module that runs compiled from ``ntg1/_compiled``; None for any
    other module (its ``__file__`` is its source, or it has none)."""
    file = getattr(module, "__file__", None) or ""
    if os.path.dirname(os.path.abspath(file)) != DIRECTORY or not file.endswith(suffix()):
        return None
    path = os.path.join(PACKAGE, os.path.basename(file)[:-len(suffix())] + ".py")
    return path if os.path.exists(path) else None


# -- compiling -----------------------------------------------------------------------------------

def _flags() -> list:
    """As for the C search (``native.build``): no fused multiply-add, so a sum of products
    is the same number on every processor."""
    return ["/O2", "/fp:precise"] if sys.platform == "win32" else ["-O2", "-ffp-contract=off"]


def compile_one(module: str, tree: str, out: str) -> str:
    """Compile ``tree/ntg1/<module>.py`` into ``out``; returns the compiled file's name.
    Raises what Cython or the C compiler raise."""
    import setuptools                                           # noqa: F401  (its distutils, before Cython's)
    from setuptools import Distribution, Extension
    from setuptools.command.build_ext import build_ext
    from Cython.Build import cythonize
    here = os.getcwd()
    os.chdir(tree)
    try:
        ext = cythonize([Extension("ntg1." + module, [os.path.join("ntg1", module + ".py")], extra_compile_args=_flags())],
                        compiler_directives=DIRECTIVES, quiet=True, force=True)
        dist = Distribution({"ext_modules": ext, "script_args": []})
        cmd = build_ext(dist)
        cmd.build_lib, cmd.build_temp = os.path.join(tree, "lib"), os.path.join(tree, "tmp-" + module)
        cmd.ensure_finalized()
        cmd.run()
    finally:
        os.chdir(here)
    name = module + suffix()
    made = os.path.join(tree, "lib", "ntg1", name)
    if not os.path.exists(made):
        raise RuntimeError("no compiled file for %s" % module)
    os.replace(made, os.path.join(out, name + ".new"))
    os.replace(os.path.join(out, name + ".new"), os.path.join(out, name))
    return name


def build(names: Optional[list] = None, jobs: Optional[int] = None, report=None,
          package: str = PACKAGE, directory: Optional[str] = None) -> dict:
    """Compile the package's modules (``names``: only these) into ``directory`` and write
    the manifest; ``jobs`` at a time, each in a process of its own (Cython ends some
    modules with an error inside itself). Returns {module: None when compiled, else why
    not in one line}. The manifest keeps the modules compiled before that were not
    compiled again now."""
    import shutil
    import subprocess
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    try:
        import Cython                                           # noqa: F401
    except ImportError as e:
        raise RuntimeError("build-modules needs Cython (python3 -m pip install Cython); "
                           "without it everything runs as Python, as before") from e
    directory = directory or os.path.join(package, "_compiled")
    names = modules(package) if names is None else [n for n in names if n in modules(package)]
    jobs = jobs or max(1, min(8, (os.cpu_count() or 2) // 2))
    os.makedirs(directory, exist_ok=True)
    tree = tempfile.mkdtemp(prefix="ntg1-modules-")
    result, entries = {}, manifest(directory)
    try:
        os.makedirs(os.path.join(tree, "ntg1"))
        open(os.path.join(tree, "ntg1", "__init__.py"), "w").close()
        hashes = {}
        for n in names:                                         # the sources as they are now
            shutil.copyfile(os.path.join(package, n + ".py"), os.path.join(tree, "ntg1", n + ".py"))
            hashes[n] = source_hash(os.path.join(tree, "ntg1", n + ".py"))
        code = ("import sys; sys.path.insert(0, %r); from ntg1 import compiled; "
                "print('made ' + compiled.compile_one(sys.argv[1], sys.argv[2], sys.argv[3]))" % os.path.dirname(PACKAGE))

        def one(n):
            p = subprocess.run([sys.executable, "-c", code, n, tree, directory], capture_output=True, text=True,
                               env=dict(os.environ, NTG1_COMPILED="0"))
            made = [l[5:] for l in p.stdout.splitlines() if l.startswith("made ")]
            if p.returncode == 0 and made:
                return n, made[-1], None
            lines = [l for l in (p.stderr + p.stdout).splitlines() if l.strip()]
            why = next((l for l in lines if l.startswith("ntg1" + os.sep + n + ".py:") or l.startswith("ntg1/" + n + ".py:")),
                       lines[-1] if lines else "failed")
            return n, None, why.strip()[:200]
        with ThreadPoolExecutor(jobs) as pool:
            for n, made, why in pool.map(one, names):
                result[n] = why
                if made:
                    entries[n] = {"file": made, "source": hashes[n]}
                else:
                    entries.pop(n, None)
                if report:
                    report("%-28s %s" % (n, "compiled" if made else "stays Python: " + why))
        with open(os.path.join(directory, MANIFEST + ".new"), "w", encoding="utf-8") as f:
            json.dump(entries, f, indent=1, sort_keys=True)
        os.replace(os.path.join(directory, MANIFEST + ".new"), os.path.join(directory, MANIFEST))
    finally:
        shutil.rmtree(tree, ignore_errors=True)
    return result


def remove(directory: Optional[str] = None) -> bool:
    """Take the compiled modules away (everything runs as Python again)."""
    import shutil
    directory = directory or DIRECTORY
    if not os.path.isdir(directory):
        return False
    shutil.rmtree(directory)
    return True
