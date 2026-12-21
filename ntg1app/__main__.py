"""``python3 -m ntg1app [--port N] [--token T] [--browser | --no-browser] [--stay] [--verbose]``

Starts the NTG1 Disc Builder: a local server and the UI in a window of its own (pywebview:
the system's web view, WebKit on macOS, Edge WebView2 on Windows, GTK or Qt on Linux), shown
by a second process of this program (``--window URL``) so that the server's process never
loads the GUI libraries. Where no web view can be had (pywebview not installed, or no GTK/Qt
on Linux) the UI opens in the default browser instead, as with ``--browser``. A second start
while one runs opens a window on the running one instead.

Closing the window ends the app unless a job runs: a build carries on without a window and
starting the app again shows it (the same as closing the browser tab)."""
from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import urllib.request
import threading
import time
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


TITLE = "NTG1 Disc Builder"
NO_WINDOW = 3                           # exit status of --window when no web view can be had


def window_support() -> Optional[str]:
    """Why this process can't open a window of its own (None: it can): pywebview missing,
    or its platform part (pyobjc, pythonnet, GTK or Qt) not importable."""
    try:
        import webview      # noqa: F401
    except Exception as e:  # ImportError, or a broken install
        return "pywebview not available (%s)" % e
    try:
        if sys.platform == "darwin":
            import webview.platforms.cocoa      # noqa: F401
        elif os.name == "nt":
            import webview.platforms.winforms   # noqa: F401
        else:
            try:
                import webview.platforms.gtk    # noqa: F401
            except Exception:
                import webview.platforms.qt     # noqa: F401
    except Exception as e:
        return "no web view on this system (%s)" % e
    return None


# The window's smallest size. The page fills the window without scrolling down to it
# (#app's min-width/min-height in web/css/app.css stay a little below it).
MIN_SIZE = (1060, 720)
ICON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "img", "icon.png")
ICNS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "packaging", "icons", "ntg1app.icns")
ICO = os.path.join(os.path.dirname(ICNS), "ntg1app.ico")


def show_window(url: str) -> int:
    """``--window URL``: the UI in a window of its own, in this process; returns when the
    window is closed (0), or at once with NO_WINDOW when no web view can be had."""
    if os.name == "nt":
        unblock_dlls()
    why = window_support()
    if why is not None:
        say(why)
        return NO_WINDOW
    import webview
    _log_to_file()
    try:
        webview.settings["ALLOW_DOWNLOADS"] = True          # "Save report" on the result screen
        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    except Exception:
        pass
    if sys.platform == "darwin":
        # the bundle is an agent (LSUIElement, so the server's process has no Dock icon);
        # the window's process is a regular app: Dock icon, menu bar, Cmd-Tab
        try:
            import AppKit
            nsapp = AppKit.NSApplication.sharedApplication()
            nsapp.setActivationPolicy_(AppKit.NSApplicationActivationPolicyRegular)
            if not getattr(sys, "frozen", False):
                # from source the Dock would show Python's icon; the package has its own
                image = next((p for p in (ICNS, ICON) if os.path.isfile(p)), None)
                if image:
                    nsapp.setApplicationIconImage_(AppKit.NSImage.alloc().initWithContentsOfFile_(image))
        except Exception:
            pass
    try:
        win = webview.create_window(TITLE, url, width=1280, height=900, min_size=MIN_SIZE, text_select=True)
        win.events.loaded += lambda *a: say("page loaded in the window")
        webview.start(lambda: say("window started"), icon=window_icon())
    except BaseException as e:
        import traceback
        say("the window could not be opened (%r)\n%s" % (e, traceback.format_exc()))
        return NO_WINDOW
    return 0


def unblock_dlls() -> int:
    """Take the download mark off the window's .NET libraries; returns how many it took off.

    A zip downloaded with a browser and unpacked with Explorer gives every file the
    "came from the internet" mark (the Zone.Identifier stream). The .NET Framework
    refuses to load an assembly that carries it, so pythonnet failed with "Failed to
    resolve Python.Runtime.Loader.Initialize" and the app opened the browser (Dec 21,
    Tomas's PC; GitHub's machines never download the package, so they never saw it).
    Removing the stream is what Explorer's Properties > Unblock does."""
    roots = []
    if getattr(sys, "frozen", False):
        roots.append(getattr(sys, "_MEIPASS", os.path.dirname(sys.executable)))
    else:
        import importlib.util
        for name in ("pythonnet", "clr_loader", "webview"):
            try:
                spec = importlib.util.find_spec(name)
            except (ImportError, ValueError):
                spec = None
            if spec is not None and spec.origin:
                roots.append(os.path.dirname(spec.origin))
    done = 0
    for root in roots:
        for folder, _, files in os.walk(root):
            for name in files:
                if name.lower().endswith(".dll"):
                    try:
                        os.remove(os.path.join(folder, name) + ":Zone.Identifier")
                        done += 1
                    except OSError:
                        pass            # no mark (the usual case), or not NTFS
    if done:
        say("took the download mark off %d libraries" % done)
    return done


def window_icon() -> Optional[str]:
    """The icon file for webview.start. GTK and Qt take the PNG. Windows (WinForms) needs
    an .ico: given the PNG its window process died at once with an unhandled .NET
    ArgumentException (Dec 21, the "EXE does nothing" report), so there it gets the .ico
    from source and nothing in the package, where the window takes the exe's own icon.
    macOS sets the Dock icon itself (show_window)."""
    if sys.platform == "darwin":
        return None
    if os.name == "nt":
        return ICO if os.path.isfile(ICO) else None
    return ICON if os.path.isfile(ICON) else None


def _log_to_file() -> None:
    """pywebview reports its problems (no WebView2, a failed page load) through logging,
    which a windowed build has no console for: send it to app.log too."""
    import logging
    try:
        handler = logging.FileHandler(os.path.join(paths.logs_dir(), "app.log"), encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S"))
        handler.setLevel(logging.INFO)
        logging.getLogger("pywebview").addHandler(handler)
    except OSError:
        pass


def own_command() -> list:
    """The command that starts this program again (packaged or from source)."""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    return [sys.executable, "-m", "ntg1app"]


def start_window(url: str):
    """The window in a process of its own: the server's process never loads the GUI
    libraries, so the OpenStreetMap build can still fork from it (on macOS a fork after
    Cocoa has started is not safe). None when it could not start."""
    import subprocess
    try:
        return subprocess.Popen(own_command() + ["--window", url], stdin=subprocess.DEVNULL)
    except OSError as e:
        say("the window process did not start (%s)" % e)
        return None


def open_browser(url: str) -> None:
    try:
        webbrowser.open(url)
    except Exception:
        pass


def open_ui(url: str, mode: str) -> None:
    """For a second start: show the running instance in a window (or the browser)."""
    if mode == "window":
        proc = start_window(url)
        if proc is not None and proc.wait() != NO_WINDOW:
            return
    open_browser(url)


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
    p.add_argument("--browser", action="store_true", help="open the UI in the default browser, not in a window")
    p.add_argument("--no-browser", action="store_true", help="open no window and no browser (the server only)")
    p.add_argument("--stay", action="store_true", help="keep running when the page is closed (development)")
    p.add_argument("--verbose", action="store_true", help="log every request")
    p.add_argument("--check-children", action="store_true", help=argparse.SUPPRESS)  # CI: processes start
    p.add_argument("--check-window", action="store_true", help=argparse.SUPPRESS)    # CI: a web view is there
    p.add_argument("--window", metavar="URL", help=argparse.SUPPRESS)               # the window process
    args = p.parse_args(argv)
    if args.window:
        return show_window(args.window)
    mode = "none" if args.no_browser else "browser" if args.browser else "window"

    if args.check_window:
        if os.name == "nt":
            unblock_dlls()
        why = window_support()
        say("window: %s" % ("ok" if why is None else why))
        return 0 if why is None else 1

    if args.check_children:
        from .osm import check_children
        result = check_children()
        say("child processes: %s" % ", ".join("%s %s" % (m, "ok" if ok else "FAILED") for m, ok in result))
        return 0 if all(ok for _, ok in result) else 1

    if not args.port and not args.token:
        url = running_instance()
        if url:
            say("NTG1 Disc Builder is already running at %s" % url)
            if mode != "none":
                open_ui(url, mode)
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
    window = watch_window(app) if mode == "window" else None
    if mode == "browser":
        open_browser(app.url)
    try:
        serve(app)
    finally:
        remove_lock(app.port)
        if window is not None and window.poll() is None:    # Quit in the UI: the window goes too
            window.terminate()
        say("NTG1 Disc Builder stopped")
    return 0


def watch_window(app):
    """Start the window process and follow it: when the window is closed the app quits,
    unless a job runs (it finishes first, as when a browser tab is closed); when no window
    can be had, the browser shows the UI instead."""
    proc = start_window(app.url)
    if proc is None:
        open_browser(app.url)
        return None

    def wait():
        status = proc.wait()
        say("window process ended (status %s, page %s)" % (status, "shown" if app.ui_seen else "never loaded"))
        if status != 0 or app.ui_seen is None:
            # no web view (NO_WINDOW), a crash, or a window that never showed the page
            # (Dec 21: the Windows x64 package seemed to do nothing): the browser instead
            say("opening the browser instead")
            open_browser(app.url)
            return
        app.bye_at = time.time()
        if app.stay:
            return
        if app.session.runner.running:
            say("window closed; the running job carries on (start the app again to see it)")
        else:
            app.quit.set()
    threading.Thread(target=wait, name="window", daemon=True).start()
    return proc


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    sys.exit(main())
