"""ntg1app quit rules (docs/APP.md section 4.4) and the single-instance lock."""
from __future__ import annotations

import os
import tempfile
import threading
import unittest
from unittest import mock


class QuitTests(unittest.TestCase):
    def app(self, **kw):
        from ntg1app.server import App
        from ntg1app.service import Session
        with mock.patch.dict(os.environ, {"NTG1_CACHE_DIR": self.tmp.name}):
            return App(Session(), "t", 0, **kw)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def test_bye_then_no_ping(self):
        a = self.app()
        now = a.last_request
        self.assertFalse(a.should_quit(now + 5))
        a.bye_at = now + 1
        self.assertFalse(a.should_quit(now + 10))          # within the grace period
        self.assertTrue(a.should_quit(now + 20))
        a.last_ping = now + 3                               # a reload pinged after the bye
        self.assertFalse(a.should_quit(now + 20))

    def test_idle(self):
        a = self.app()
        self.assertTrue(a.should_quit(a.last_request + 31 * 60))

    def test_never_during_a_job_or_with_stay(self):
        a = self.app()
        gate = threading.Event()
        job = a.session.runner.start("k", [("a", 1)], lambda j: gate.wait(5))
        a.bye_at = a.last_request
        self.assertFalse(a.should_quit(a.last_request + 3600))
        gate.set()
        while job.state == "running":
            pass
        self.assertTrue(a.should_quit(a.last_request + 3600))
        self.assertFalse(self.app(stay=True).should_quit(a.last_request + 3600))

    def test_quit_request(self):
        a = self.app(stay=True)
        a.quit.set()
        self.assertTrue(a.should_quit())

    def test_stale_lock_is_ignored(self):
        from ntg1app import __main__ as m, paths
        with mock.patch.dict(os.environ, {"NTG1_CACHE_DIR": self.tmp.name}):
            paths.write_json(paths.lock_path(), {"pid": 1, "port": 9, "token": "x"})
            self.assertIsNone(m.running_instance())
            m.write_lock(5555, "tok")
            m.remove_lock(5555)
            self.assertFalse(os.path.exists(paths.lock_path()))


    def test_window_that_never_showed_the_page(self):
        """The window process ending without the page ever asking for /api/state (a web
        view that failed quietly) opens the browser instead of quitting the app."""
        from ntg1app import __main__ as m

        class Proc:
            def __init__(self, status):
                self.status = status

            def wait(self):
                return self.status

            def poll(self):
                return self.status

        for status, seen, browser in ((0, None, True), (1, 1.0, True), (m.NO_WINDOW, None, True),
                                      (0, 1.0, False)):
            a = self.app()
            a.ui_seen = seen
            opened = []
            with mock.patch.dict(os.environ, {"NTG1_CACHE_DIR": self.tmp.name}), \
                    mock.patch.object(m, "start_window", return_value=Proc(status)), \
                    mock.patch.object(m, "open_browser", side_effect=opened.append):
                m.watch_window(a)
                for t in threading.enumerate():
                    if t.name == "window":
                        t.join(5)
            self.assertEqual(bool(opened), browser, (status, seen))
            self.assertEqual(a.quit.is_set(), not browser, (status, seen))

    def test_window_icon_on_windows_is_an_ico(self):
        """WinForms takes only an .ico: the PNG crashed the Windows window process."""
        from ntg1app import __main__ as m
        with mock.patch.object(m.sys, "platform", "win32"), mock.patch.object(m.os, "name", "nt"):
            icon = m.window_icon()
        self.assertTrue(icon is None or icon.endswith(".ico"), icon)

if __name__ == "__main__":
    unittest.main()
