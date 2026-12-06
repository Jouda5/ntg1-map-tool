"""Where the app keeps its files: the cache folder (docs/APP.md section 7.1)."""
from __future__ import annotations

import json
import os

DEFAULT_SETTINGS = {"advanced": False, "last_source_dir": "", "last_output_dir": ""}


def cache_dir(create: bool = True) -> str:
    """``$NTG1_CACHE_DIR`` or ``~/.cache/ntg1`` (the folder ``ntg1.core`` uses too)."""
    path = os.environ.get("NTG1_CACHE_DIR") or os.path.join(os.path.expanduser("~"), ".cache", "ntg1")
    if create:
        os.makedirs(path, exist_ok=True)
    return path


def logs_dir() -> str:
    path = os.path.join(cache_dir(), "logs")
    os.makedirs(path, exist_ok=True)
    return path


def settings_path() -> str:
    return os.path.join(cache_dir(), "app-settings.json")


def lock_path() -> str:
    return os.path.join(cache_dir(), "app.lock")


def analysis_path(fingerprint: str) -> str:
    return os.path.join(cache_dir(), "analysis-%s.npz" % fingerprint)


def write_json(path: str, data) -> None:
    """Write JSON atomically (temporary file, then rename)."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
    os.replace(tmp, path)


def load_settings() -> dict:
    out = dict(DEFAULT_SETTINGS)
    try:
        with open(settings_path(), encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            out.update({k: data[k] for k in DEFAULT_SETTINGS if k in data
                        and isinstance(data[k], type(DEFAULT_SETTINGS[k]))})
    except (OSError, ValueError):
        pass
    return out


def save_settings(settings: dict) -> None:
    try:
        write_json(settings_path(), {k: settings.get(k, v) for k, v in DEFAULT_SETTINGS.items()})
    except OSError:
        pass                    # settings are a convenience; never fail on them
