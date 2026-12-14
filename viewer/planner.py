"""The viewer's route planner: routes calculated by the original navigation software in the
simulator (tools/sh/navbox.py --serve), one simulated box per disc.

A box is started the first time a route is asked for on a disc: the application package is
taken from that disc (the same software is on every disc this tool makes), decoded for the
simulator and put into its empty flash, and the software starts and opens the disc's map
database, which takes about half a minute. Each route is then calculated in a copy of the
started box, about a minute and a half each, several at a time. The firmware never leaves
the temporary folder of the running viewer.
"""
from __future__ import annotations

import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NAVBOX = os.path.join(ROOT, "tools", "sh", "navbox.py")
PACKAGE = "B00306710.XBD"              # the application package the simulator runs (V19 software)

if os.path.join(ROOT, "tools", "sh") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "tools", "sh"))
import navbox                            # noqa: E402  (stdlib only; nothing is compiled on import)


def application_package(disc) -> bytes:
    for m in disc.members:
        if m.name.upper() == PACKAGE:
            return disc.read(m.offset, m.size)
    raise LookupError(f"the disc has no {PACKAGE}: the simulator needs the navigation software from the disc")


class Box:
    """One simulated navigation box serving one disc: a navbox.py --serve process.
    state: "starting", "ready" or "failed" (with message)."""

    def __init__(self, disc, path: str, workdir: str, jobs: int = 4, command=None):
        self.path, self.state, self.message, self.started = path, "starting", "Starting the navigation software…", time.time()
        self.directory = os.path.join(workdir, "routes")
        self._lock = threading.Lock()
        self._proc = None
        threading.Thread(target=self._start, args=(disc, workdir, jobs, command), daemon=True).start()

    def _start(self, disc, workdir, jobs, command):
        try:
            if command is None:
                from ntg1 import firmware
                raw = application_package(disc)
                image, _ = firmware.decode_package(raw)
                with open(os.path.join(workdir, "package.raw"), "wb") as f:
                    f.write(raw)
                with open(os.path.join(workdir, "image.bin"), "wb") as f:
                    f.write(image)
                command = [sys.executable, NAVBOX, os.path.join(workdir, "image.bin"), "--dvd", self.path,
                           "--package", os.path.join(workdir, "package.raw"), "--serve", self.directory,
                           "--jobs", str(jobs)]
            os.makedirs(self.directory, exist_ok=True)
            self._proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                          stderr=subprocess.PIPE, cwd=workdir)
            line = self._proc.stdout.readline()
            answer = json.loads(line) if line.strip() else {}
            if "ready" in answer:
                self.state, self.message = "ready", f"Ready (the software started in {answer['ready']:.0f} simulated seconds)."
            else:
                err = answer.get("failed") or (self._proc.stderr.read().decode(errors="replace").strip()[-400:]
                                               or "the simulator ended")
                self.state, self.message = "failed", "The simulator did not start: " + err
        except Exception as e:
            self.state, self.message = "failed", f"The simulator did not start: {e}"

    def ask(self, request: dict):
        with self._lock:
            if self._proc is None or self._proc.poll() is not None:
                raise RuntimeError("the simulator is not running")
            self._proc.stdin.write((json.dumps(request) + "\n").encode())
            self._proc.stdin.flush()

    def answer(self, request: dict, timeout: float = 30.0) -> dict:
        """Ask a question of the destination entry and wait for its answer (about a second)."""
        self.ask(request)
        path, end = os.path.join(self.directory, f"{request['id']}.json"), time.time() + timeout
        while time.time() < end:
            found = self.result(request["id"])
            if found and found.get("state") in ("done", "failed"):
                try:
                    os.remove(path)
                except OSError:
                    pass
                return found
            if not self.alive():
                raise RuntimeError(self.message)
            time.sleep(0.02)
        raise TimeoutError("the navigation software did not answer within %d s" % timeout)

    def result(self, request_id) -> dict | None:
        try:
            with open(os.path.join(self.directory, f"{request_id}.json")) as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def alive(self) -> bool:
        if self.state == "ready" and self._proc is not None and self._proc.poll() is not None:
            self.state, self.message = "failed", "The simulator ended."
        return self.state != "failed"

    def stop(self):
        if self._proc is None:
            return
        try:
            self._proc.stdin.close()
            self._proc.wait(5)
        except Exception:
            self._proc.kill()
        for stream in (self._proc.stdout, self._proc.stderr):
            if stream:
                stream.close()


class Planner:
    """The routes asked for in this viewer session, each on one or two discs."""

    def __init__(self, workdir: str | None = None, jobs: int = 4, command=None):
        self.workdir = workdir or tempfile.mkdtemp(prefix="ntg1-planner-")
        self.jobs, self.command = jobs, command
        self.boxes: dict[str, Box] = {}
        self.plans: list[dict] = []
        self._ids = itertools.count(1)
        self._questions = itertools.count(1)
        self._lock = threading.Lock()

    def box(self, disc, path: str) -> Box:
        path = os.path.abspath(path)
        with self._lock:
            box = self.boxes.get(path)
            if box is None or not box.alive():
                if box is not None:
                    box.stop()
                d = os.path.join(self.workdir, f"box{len(self.boxes) + 1}-{int(time.time())}")
                os.makedirs(d, exist_ok=True)
                box = self.boxes[path] = Box(disc, path, d, self.jobs, self.command)
            return box

    def entry(self, disc, path: str, ask: str, pairs: list, limit: int = navbox.LIST_MOST) -> dict:
        """A question of the destination entry (navbox.NavBox.entry) put to the disc's box:
        {"state": "ready", "answer": ...}, or the box's state while it starts."""
        box = self.box(disc, path)
        if box.state != "ready":
            return {"state": box.state, "message": box.message}
        for _ in range(2):              # "ask again": it was waiting behind a question the software did not answer
            found = box.answer({"id": f"q{next(self._questions)}", "ask": ask, "entry": pairs, "limit": limit})
            if found.get("error") != "ask again":
                break
        if found.get("state") != "done":
            raise LookupError(found.get("error") or "no answer")
        return {"state": "ready", "answer": found["answer"]}

    @staticmethod
    def _place(where):
        """A place as typed (COUNTRY/TOWN or a point) or as the head unit app gives it:
        {"entry": [[criterion, text], ...], "label": text} or {"lon", "lat", "label"}.
        Returns (what the box is asked with, label)."""
        if isinstance(where, dict):
            label = str(where.get("label") or "").strip()
            if where.get("entry"):
                pairs = [[int(c), str(t)] for c, t in where["entry"]]
                return {"entry": pairs}, label or ", ".join(t for _, t in pairs[1:] or pairs)
            if "lon" in where and "lat" in where:
                lon, lat = float(where["lon"]), float(where["lat"])
                return {"lon": lon, "lat": lat}, label or f"{lat:.5f}, {lon:.5f}"
            raise ValueError("a place needs an address or a point")
        return navbox.place(where), (where or "").strip()

    def ask(self, start_text, destination_text, discs: list) -> dict:
        """discs: (Disc, path) pairs, the open disc first. Returns the new plan."""
        (start, start_label), (destination, destination_label) = self._place(start_text), self._place(destination_text)
        plan = {"id": next(self._ids), "start": start_label, "destination": destination_label,
                "places": [start, destination], "discs": [os.path.abspath(p) for _, p in discs], "sent": []}
        for disc, path in discs:
            self.box(disc, path)
        with self._lock:
            self.plans.append(plan)
        self.send_waiting()
        return plan

    def send_waiting(self):
        """Hand plans to boxes that have become ready since they were asked for."""
        for plan in list(self.plans):
            for path in plan["discs"]:
                box = self.boxes.get(path)
                if box is not None and box.state == "ready" and path not in plan["sent"]:
                    box.ask({"id": plan["id"], "start": plan["places"][0], "destination": plan["places"][1]})
                    plan["sent"].append(path)

    def outcome(self, plan: dict, path: str) -> dict:
        box = self.boxes.get(path)
        if box is None:
            return {"state": "failed", "error": "no simulator for this disc"}
        if box.state == "failed":
            return {"state": "failed", "error": box.message}
        if path not in plan["sent"]:
            return {"state": "waiting", "note": box.message}
        return box.result(plan["id"]) or {"state": "calculating", "seconds": 0}

    def find(self, plan_id: int) -> dict | None:
        return next((p for p in self.plans if p["id"] == plan_id), None)

    def forget(self, plan_id: int):
        with self._lock:
            self.plans = [p for p in self.plans if p["id"] != plan_id]

    def stop(self):
        for box in self.boxes.values():
            box.stop()
        shutil.rmtree(self.workdir, ignore_errors=True)
