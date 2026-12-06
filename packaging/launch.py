"""Entry point for packaged builds (PyInstaller runs this file as a script, so it cannot
use the package-relative imports of ntg1app/__main__.py directly)."""
import sys

from ntg1app.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
