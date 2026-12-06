"""Folder listing for the in-app file browser (docs/APP.md section 6.2)."""
from __future__ import annotations

import glob
import os
import shutil
import string
import subprocess
import sys
from typing import Optional

from .errors import ApiError


def home() -> str:
    return os.path.expanduser("~")


def roots() -> list:
    """Shortcuts: home folders that exist, then volumes and drives."""
    h = home()
    out = [{"name": "Home", "path": h}]
    for name in ("Desktop", "Documents", "Downloads"):
        p = os.path.join(h, name)
        if os.path.isdir(p):
            out.append({"name": name, "path": p})
    if sys.platform == "darwin":
        for p in sorted(glob.glob("/Volumes/*")):
            if os.path.isdir(p) and not os.path.basename(p).startswith("com.apple."):
                out.append({"name": os.path.basename(p), "path": p})
        out.append({"name": "/", "path": "/"})
    elif os.name == "nt":
        for letter in string.ascii_uppercase:
            p = letter + ":\\"
            if os.path.exists(p):
                out.append({"name": letter + ":", "path": p})
    else:
        out.append({"name": "/", "path": "/"})
        user = os.path.basename(h)
        for pattern in ("/media/%s/*" % user, "/media/*", "/mnt/*", "/run/media/%s/*" % user):
            for p in sorted(glob.glob(pattern)):
                if os.path.isdir(p) and not any(r["path"] == p for r in out):
                    out.append({"name": os.path.basename(p), "path": p})
    return out


def free_bytes(path: str) -> Optional[int]:
    try:
        return shutil.disk_usage(path).free
    except OSError:
        return None


def is_writable(path: str) -> bool:
    return os.path.isdir(path) and os.access(path, os.W_OK)


def _hidden(name: str, full: str) -> bool:
    if name.startswith("."):
        return True
    if os.name == "nt":
        try:
            import stat
            return bool(os.stat(full).st_file_attributes & stat.FILE_ATTRIBUTE_HIDDEN)
        except (OSError, AttributeError):
            return False
    return False


def list_dir(path: str, mode: str = "iso", fallback: str = "") -> dict:
    """The folder's entries: folders first, then (``mode="iso"``) ``.iso`` files, each
    group in case-insensitive order; hidden entries skipped. An empty ``path`` lists
    ``fallback`` (the last used folder) or the home folder."""
    if mode not in ("iso", "dir"):
        raise ApiError("bad_request", detail="mode must be iso or dir")
    if not path:
        path = fallback if fallback and os.path.isdir(fallback) else home()
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isdir(path):
        raise ApiError("fs_unreadable", detail="not a folder: %s" % path, vars={"path": path})
    try:
        names = os.listdir(path)
    except OSError as e:
        raise ApiError("fs_unreadable", detail=str(e), vars={"path": path})
    dirs, files = [], []
    for name in names:
        full = os.path.join(path, name)
        if _hidden(name, full):
            continue
        try:
            if os.path.isdir(full):
                dirs.append({"name": name, "type": "dir"})
            elif mode == "iso" and name.lower().endswith(".iso") and os.path.isfile(full):
                files.append({"name": name, "type": "file", "size": os.path.getsize(full)})
        except OSError:
            continue
    key = lambda e: e["name"].casefold()
    parent = os.path.dirname(path)
    return {"path": path, "parent": parent if parent != path else None, "sep": os.sep,
            "roots": roots(), "entries": sorted(dirs, key=key) + sorted(files, key=key),
            "writable": is_writable(path), "free_bytes": free_bytes(path)}


def reveal(path: str) -> None:
    """Show a file (or folder) in the system file manager."""
    path = os.path.abspath(path)
    if not os.path.exists(path):
        raise ApiError("fs_unreadable", detail="does not exist: %s" % path, vars={"path": path})
    if sys.platform == "darwin":
        cmd = ["open", "-R", path]
    elif os.name == "nt":
        cmd = ["explorer", "/select,", path]
    else:
        cmd = ["xdg-open", path if os.path.isdir(path) else os.path.dirname(path)]
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        raise ApiError("internal", 500, detail=str(e))
