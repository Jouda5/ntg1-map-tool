"""``python3 -m ntg1app [--port N] [--token T] [--no-browser] [--stay] [--verbose]``

Starts the NTG1 Disc Builder: a local server and the UI in the default browser. A second
start while one runs opens the running one instead."""
from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import urllib.request
import webbrowser
from typing import Optional

from . import __version__, paths


def say(text: str) -> None:
    """Print when there is a console (a windowed build has none); always log."""
    try:
        if sys.stdout is not None:
            print(text, flush=True)
    except (OSError, ValueError):
        pass
    try:
        with open(os.path.join(paths.logs_dir(), "app.log"), "a", encoding="utf-8") as f:
            import time
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")
    except OSError:
        pass


def running_instance() -> Optional[str]:
    """The URL of a running instance (from the lock file) that answers a ping."""
    try:
        with open(paths.lock_path(), encoding="utf-8") as f:
            lock = json.load(f)
        port, token = int(lock["port"]), str(lock["token"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    req = urllib.request.Request("http://127.0.0.1:%d/api/ping" % port, data=b"{}", method="POST",
                                 headers={"X-NTG1-Token": token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=2) as r:
            if r.status == 200:
                return "http://127.0.0.1:%d/?t=%s" % (port, token)
    except Exception:
        return None
    return None


def write_lock(port: int, token: str) -> None:
    try:
        paths.write_json(paths.lock_path(), {"pid": os.getpid(), "port": port, "token": token})
    except OSError:
        pass


def remove_lock(port: int) -> None:
    try:
        with open(paths.lock_path(), encoding="utf-8") as f:
            lock = json.load(f)
        if lock.get("pid") == os.getpid() and lock.get("port") == port:
            os.remove(paths.lock_path())
    except (OSError, ValueError):
        pass


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ntg1app", description="NTG1 Disc Builder %s" % __version__)
    p.add_argument("--port", type=int, default=0, help="port on 127.0.0.1 (default: any free port)")
    p.add_argument("--token", default="", help="access token (default: a random one)")
    p.add_argument("--no-browser", action="store_true", help="do not open the browser")
    p.add_argument("--stay", action="store_true", help="keep running when the page is closed (development)")
    p.add_argument("--verbose", action="store_true", help="log every request")
    p.add_argument("--check-children", action="store_true", help=argparse.SUPPRESS)  # CI: processes start
    args = p.parse_args(argv)

    if args.check_children:
        from .osm import check_children
        result = check_children()
        say("child processes: %s" % ", ".join("%s %s" % (m, "ok" if ok else "FAILED") for m, ok in result))
        return 0 if all(ok for _, ok in result) else 1

    if not args.port and not args.token:
        url = running_instance()
        if url:
            say("NTG1 Disc Builder is already running at %s" % url)
            if not args.no_browser:
                webbrowser.open(url)
            return 0

    from .server import App, make_server, serve
    from .service import Session
    app = App(Session(), args.token or secrets.token_urlsafe(24), args.port, verbose=args.verbose,
              stay=args.stay)
    try:
        make_server(app)
    except OSError as e:
        say("Could not start the server on port %d: %s" % (args.port, e))
        return 1
    write_lock(app.port, app.token)
    say("NTG1 Disc Builder is running at %s" % app.url)
    if not args.no_browser:
        try:
            webbrowser.open(app.url)
        except Exception:
            pass
    try:
        serve(app)
    finally:
        remove_lock(app.port)
        say("NTG1 Disc Builder stopped")
    return 0


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    sys.exit(main())
