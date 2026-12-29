"""NTG1 map DVD toolkit.

Readers: ``core`` (ISO/FLDB/sections/manifest), ``geometry``, ``attributes``,
``names``, ``pois``, ``housenumbers``, ``directory``, ``costs``.
Integrity/firmware: ``fldb_crc``, ``firmware``.
Writers (prototypes, validated on Vatican/Monaco and synthetic graphs only):
the ``*_writer`` modules and related encoders. See docs/FORMAT.md.
"""

import os as _os

# modules compiled with Cython, where ``python3 -m ntg1 build-modules`` made some (compiled.py)
if _os.environ.get("NTG1_COMPILED", "1") != "0" and _os.path.exists(
        _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "_compiled", "manifest.json")):
    from . import compiled as _compiled
    _compiled.install()
