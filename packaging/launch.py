"""Entry point for packaged builds (PyInstaller runs this file as a script, so it cannot
use the package-relative imports of ntg1app/__main__.py directly)."""
import multiprocessing
import sys

from ntg1app.__main__ import main

if __name__ == "__main__":
    # a worker process started with "spawn" runs this program again: let it do its work
    # instead of starting a second app (the builds use "fork" where the system has it)
    multiprocessing.freeze_support()
    sys.exit(main())
