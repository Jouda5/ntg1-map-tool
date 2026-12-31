# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""_paths.py: where the scripts of this folder find the repository and their data. None of that data is in git.
Env NTG1_POC_DIR, NTG1_FW_DIR, NTG1_FLASH and NTG1_V19_ISO move the folders and files named below."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SH = os.path.dirname(HERE)                         # tools/sh: navbox.py and the simulator's C source
REPO = os.path.dirname(os.path.dirname(SH))
for _p in (REPO, SH, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
env = lambda name, default: os.path.expanduser(os.environ.get(name, default))
SCRATCH = env("NTG1_POC_DIR", "~/.cache/ntg1/scratch/swnum")   # results (out/), logs (logs/), more program files (fw/)
SIM = os.path.join(SCRATCH, "SIMULATOR-ONLY")      # the only folder a changed package, a flash or a disc image is written to
FW = env("NTG1_FW_DIR", "~/.cache/ntg1/fw")        # B00306710.XBD.raw and B00306710.XBD.decoded.bin of the original disc
FLASH = env("NTG1_FLASH", "~/.cache/ntg1/scratch/simulator/flash-installed.bin")   # the flash after a first simulator run
V19 = env("NTG1_V19_ISO", "~/.cache/ntg1/iso/mbndvdca-entg1v19_valid.iso")         # the original V19 disc image
