"""Entry point for packaged builds (PyInstaller runs this file as a script, so it cannot
use the package-relative imports of ntg1app/__main__.py directly)."""
import multiprocessing
import sys

from ntg1app.__main__ import main

if __name__ == "__main__":
    # a process the app starts with "spawn" (the build child and its workers on Windows)
    # runs this program again: freeze_support makes it that process, not a second app
    multiprocessing.freeze_support()
    sys.exit(main())
