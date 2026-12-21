"""Builds the app's icons from icon.svg (run from anywhere; needs Node with Playwright
and Pillow; the results are committed, so a package build needs neither):

    ntg1app.icns              macOS (16 to 1024 px, from the 824-on-1024 macOS grid)
    ntg1app.ico               Windows (16 to 256 px, the body filling the square)
    ../../ntg1app/web/img/icon.png      256 px: the page's favicon and the window's
                                        icon on Linux and Windows
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FILL = 1000 / 824          # the macOS body (824 px of 1024) zoomed to fill the square


def render(out: str, size: int, scale: float = 1.0) -> Image.Image:
    subprocess.run(["node", os.path.join(HERE, "render.js"), os.path.join(HERE, "icon.svg"),
                    out, str(size), "%.4f" % scale], check=True)
    return Image.open(out).convert("RGBA")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        mac = render(os.path.join(tmp, "mac.png"), 1024)
        mac.save(os.path.join(HERE, "ntg1app.icns"), format="ICNS")
        full = render(os.path.join(tmp, "full.png"), 1024, FILL)
        full.save(os.path.join(HERE, "ntg1app.ico"), format="ICO",
                  sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
        os.makedirs(os.path.join(ROOT, "ntg1app", "web", "img"), exist_ok=True)
        full.resize((256, 256), Image.LANCZOS).save(os.path.join(ROOT, "ntg1app", "web", "img", "icon.png"),
                                                     optimize=True)
    for name in ("ntg1app.icns", "ntg1app.ico"):
        print(name, os.path.getsize(os.path.join(HERE, name)), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
