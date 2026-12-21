"""Local HTTP server: JSON API under /api/, the UI's static files elsewhere
(docs/APP.md sections 4.3, 4.4 and 6).

Safety: binds 127.0.0.1 only, checks the Host header (DNS rebinding) and a random token
on every /api/ request, serves static files only from ``web/``, sends no CORS headers."""
from __future__ import annotations

import json
import os
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlsplit

from . import fsbrowse
from .errors import ApiError
from .service import Session

MAX_BODY = 1 << 20
CONTENT_TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                 ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8",
                 ".svg": "image/svg+xml", ".png": "image/png", ".json": "application/json",
                 ".ico": "image/x-icon", ".txt": "text/plain; charset=utf-8"}
CSP = "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'"
BYE_GRACE = 15.0
IDLE_LIMIT = 30 * 60.0


def web_root() -> str:
    """``ntg1app/web`` from source, or inside a PyInstaller bundle."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        p = os.path.join(base, "ntg1app", "web")
        if os.path.isdir(p):
            return p
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")


class App:
    def __init__(self, session: Session, token: str, port: int = 0, root: Optional[str] = None,
                 verbose: bool = False, stay: bool = False):
        self.session, self.token, self.port = session, token, port
        self.root = os.path.realpath(root or web_root())
        self.verbose, self.stay = verbose, stay
        self.last_request = time.time()
        self.last_ping = time.time()
        self.bye_at: Optional[float] = None
        # when the UI first asked for /api/state: the window process reports success by
        # its exit status only, so a window that never showed the page is told apart by this
        self.ui_seen: Optional[float] = None
        self.quit = threading.Event()
        # set by /api/quit, which sets ``quit`` only once its answer is written: the
        # process ends soon after ``quit``, and a reply cut off halfway (the CI smoke
        # test on linux-arm64, Dec 21) would read as a failure to the caller
        self.quit_requested = threading.Event()
        self.httpd: Optional[ThreadingHTTPServer] = None

    @property
    def url(self) -> str:
        return "http://127.0.0.1:%d/?t=%s" % (self.port, self.token)

    def should_quit(self, now: Optional[float] = None) -> bool:
        """Quit on request; after ``bye`` with no ping for BYE_GRACE seconds; after
        IDLE_LIMIT without requests. Never while a job runs."""
        if self.quit.is_set():
            return True
        if self.stay or self.session.runner.running:
            return False
        now = time.time() if now is None else now
        if self.bye_at is not None and self.last_ping <= self.bye_at and now - self.bye_at > BYE_GRACE:
            return True
        return now - self.last_request > IDLE_LIMIT


Route = Callable[[App, dict, dict], object]
ROUTES: Dict[Tuple[str, str], Route] = {}


def route(method: str, path: str):
    def deco(fn):
        ROUTES[(method, path)] = fn
        return fn
    return deco


def _q(query: dict, key: str, default: str = "") -> str:
    v = query.get(key)
    return v[0] if v else default


@route("GET", "/api/state")
def _state(app, q, b):
    if app.ui_seen is None:
        app.ui_seen = time.time()
    return app.session.state()


@route("PUT", "/api/settings")
def _settings(app, q, b):
    return {"settings": app.session.update_settings(b)}


@route("GET", "/api/fs/list")
def _fs_list(app, q, b):
    mode = _q(q, "mode", "iso")
    s = app.session.settings
    fallback = s.get("last_source_dir" if mode == "iso" else "last_output_dir") or ""
    return fsbrowse.list_dir(_q(q, "path"), mode, fallback)


@route("POST", "/api/fs/reveal")
def _fs_reveal(app, q, b):
    fsbrowse.reveal(str(b.get("path") or ""))
    return {"ok": True}


@route("POST", "/api/disc/open")
def _disc_open(app, q, b):
    job = app.session.open_disc(b.get("path"), bool(b.get("use_cache", True)))
    return {"job": job.to_json()}


@route("POST", "/api/disc/close")
def _disc_close(app, q, b):
    app.session.close_disc()
    return {"ok": True}


@route("GET", "/api/analysis")
def _analysis(app, q, b):
    return app.session.require_analysis().to_json()


@route("GET", "/api/preview/countries.png")
def _countries_png(app, q, b):
    return ("image/png", app.session.preview_png())


@route("POST", "/api/estimate")
def _estimate(app, q, b):
    return app.session.estimate(b)


@route("GET", "/api/preview/coverage.png")
def _coverage_png(app, q, b):
    return ("image/png", app.session.coverage_png(_q(q, "sel")))


@route("POST", "/api/output/check")
def _output_check(app, q, b):
    return app.session.check_output(b)


@route("POST", "/api/build")
def _build(app, q, b):
    return {"job": app.session.build(b).to_json()}


@route("POST", "/api/osm/plan")
def _osm_plan(app, q, b):
    return app.session.osm_plan(b)


@route("POST", "/api/osm/download")
def _osm_download(app, q, b):
    return {"job": app.session.osm_download(b).to_json()}


@route("GET", "/api/job")
def _job(app, q, b):
    job = app.session.runner.current
    return {"job": job.to_json() if job else None}


@route("POST", "/api/job/cancel")
def _job_cancel(app, q, b):
    app.session.runner.cancel()
    job = app.session.runner.current
    return {"job": job.to_json() if job else None}


@route("POST", "/api/cache/clear")
def _cache_clear(app, q, b):
    return app.session.clear_cache()


@route("POST", "/api/ping")
def _ping(app, q, b):
    app.last_ping = time.time()
    return {"ok": True, "job_running": app.session.runner.running}


@route("POST", "/api/bye")
def _bye(app, q, b):
    app.bye_at = time.time()
    return {"ok": True}


@route("POST", "/api/quit")
def _quit(app, q, b):
    if app.session.runner.running and not b.get("force"):
        raise ApiError("job_running", 409)
    app.quit_requested.set()            # the handler sets ``quit`` after the answer
    return {"ok": True}


class Handler(BaseHTTPRequestHandler):
    server_version = "NTG1DiscBuilder"
    protocol_version = "HTTP/1.1"

    @property
    def app(self) -> App:
        return self.server.app          # type: ignore[attr-defined]

    def log_message(self, fmt, *args):
        if self.app.verbose and sys.stderr is not None:
            sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    # -- responses -----------------------------------------------------------------------
    def _send(self, status: int, ctype: str, data: bytes, api: bool = False) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store" if api else "no-cache")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _json(self, status: int, payload) -> None:
        self._send(status, "application/json; charset=utf-8",
                   json.dumps(payload, ensure_ascii=False).encode("utf-8"), api=True)

    def _error(self, e: ApiError) -> None:
        self._json(e.status, {"error": e.to_json()})

    # -- checks --------------------------------------------------------------------------
    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").strip().lower()
        port = self.app.port
        return host in ("127.0.0.1:%d" % port, "localhost:%d" % port)

    def _token_ok(self, query: dict) -> bool:
        import hmac
        given = self.headers.get("X-NTG1-Token") or _q(query, "t")
        return bool(given) and hmac.compare_digest(given.encode(), self.app.token.encode())

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise ApiError("bad_request", 413, detail="request too large")
        if not n:
            return {}
        raw = self.rfile.read(n)
        try:
            body = json.loads(raw.decode("utf-8"))
        except ValueError:
            raise ApiError("bad_request", detail="body is not JSON")
        if not isinstance(body, dict):
            raise ApiError("bad_request", detail="body must be a JSON object")
        return body

    # -- dispatch ------------------------------------------------------------------------
    def _handle(self, method: str) -> None:
        parts = urlsplit(self.path)
        query = parse_qs(parts.query)
        if not self._host_ok():
            self._error(ApiError("forbidden", 403, detail="bad Host header"))
            return
        if parts.path.startswith("/api/"):
            self.app.last_request = time.time()
            if not self._token_ok(query):
                self._error(ApiError("forbidden", 403, detail="missing or wrong token"))
                return
            fn = ROUTES.get((method, parts.path))
            if fn is None:
                known = any(p == parts.path for _, p in ROUTES)
                self._error(ApiError("not_found", 405 if known else 404))
                return
            try:
                body = self._body() if method in ("POST", "PUT") else {}
                out = fn(self.app, query, body)
            except ApiError as e:
                self._error(e)
                return
            except Exception as e:
                self._error(ApiError("internal", 500, message=str(e), detail=traceback.format_exc()))
                return
            if isinstance(out, tuple):
                self._send(200, out[0], out[1], api=True)
            else:
                self._json(200, out)
            if fn is _quit and self.app.quit_requested.is_set():
                self.wfile.flush()
                self.app.quit.set()
            return
        if method not in ("GET", "HEAD"):
            self._error(ApiError("not_found", 405))
            return
        self._static(parts.path)

    def _static(self, path: str) -> None:
        if path in ("", "/"):
            path = "/index.html"
        root = self.app.root
        full = os.path.realpath(os.path.join(root, *[p for p in path.split("/") if p]))
        ext = os.path.splitext(full)[1].lower()
        if (not (full == root or full.startswith(root + os.sep)) or ".." in path.split("/")
                or not os.path.isfile(full) or ext not in CONTENT_TYPES):
            self._send(404, "text/plain; charset=utf-8", b"not found")
            return
        with open(full, "rb") as f:
            data = f.read()
        self._send(200, CONTENT_TYPES[ext], data)

    def do_GET(self):
        self._handle("GET")

    def do_HEAD(self):
        self._handle("HEAD")

    def do_POST(self):
        self._handle("POST")

    def do_PUT(self):
        self._handle("PUT")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # rebinding a fixed port right after a restart (TIME_WAIT); on Windows SO_REUSEADDR
    # would let two servers share a port, so it stays off there
    allow_reuse_address = os.name != "nt"


def make_server(app: App) -> Server:
    httpd = Server(("127.0.0.1", app.port), Handler)
    httpd.app = app                     # type: ignore[attr-defined]
    app.port = httpd.server_address[1]
    app.httpd = httpd
    return httpd


def serve(app: App) -> None:
    """Serve until ``app.should_quit()``; returns after the server stopped."""
    httpd = app.httpd or make_server(app)
    t = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.5}, daemon=True)
    t.start()
    try:
        while not app.should_quit():
            app.quit.wait(1.0)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.shutdown()
        httpd.server_close()
        from .osm import stop_all
        stop_all()                      # a forced quit during an OpenStreetMap build
