"""Hardware test discs for ROADMAP M1c, generated on demand from the source ISO.

    python3 -m ntg1 testdisc SOURCE.iso KIND OUT.iso

Kinds (all keep the software and GPS archives byte-identical):

  copy        unchanged rebuild of the source (must equal it; sanity check)
  rename      Vatican street "CENTRO DEL BOSCO, VIALE" -> "... VIALE EXTENSION"
              (needs the member from the legacy rename image under outputs/)
  bad-crc     the rename disc with the stored CRC of ED722_VA01_1.xac inverted
  bad-md5     the rename disc with the manifest MD5 of its XAC archive inverted
  missing-tile     ED722_VA01_1.xac (detailed Vatican tile) removed from its archive (M6b)
  missing-country  all four ED722_VA* tiles removed (M6b)

Only use them after the M1a/M1b checks in docs/ROADMAP.md.
"""
from __future__ import annotations

import os

from . import fldb
from .build import DiscBuilder
from .core import Disc

RENAME_ISO = "outputs/restricted-rename-2026-10-27/mbndvdca-entg1v19_vatican_rename.iso"
RENAME_MEMBER = "ED722_VA01_1.xac"
KINDS = ("copy", "rename", "bad-crc", "bad-md5", "missing-tile", "missing-country")
VATICAN_TILES = ("ED722_VA00_1.xac", "ED722_VA00_2.xac", "ED722_VA01_1.xac", "ED722_VA01_2.xac")


def _rename_member(repo_root: str) -> bytes:
    path = os.path.join(repo_root, RENAME_ISO)
    disc = Disc(path, require_full_integrity=False)
    m = next(x for x in disc.members if x.name == RENAME_MEMBER)
    return disc.read(m.offset, m.size)


def builder(source: Disc, kind: str, repo_root: str = ".") -> DiscBuilder:
    if kind not in KINDS:
        raise ValueError(f"unknown test disc kind {kind!r}; choose from {', '.join(KINDS)}")
    b = DiscBuilder(source)
    if kind == "copy":
        return b
    if kind == "missing-tile":
        b.remove_member(RENAME_MEMBER)
        return b
    if kind == "missing-country":
        for name in VATICAN_TILES:
            b.remove_member(name)
        return b
    b.replace_member(RENAME_MEMBER, _rename_member(repo_root))
    container = b.container_of(RENAME_MEMBER)
    if kind == "bad-crc":
        archive = b.archive(container)
        member = next(m for m in archive.members if m.name == RENAME_MEMBER)
        member.crc = member.compute_crc() ^ 0xFFFFFFFF
    elif kind == "bad-md5":
        good = b._archive_md5(container)
        b._md5_cache[container] = "%032x" % (int(good, 16) ^ (2**128 - 1))
    return b
