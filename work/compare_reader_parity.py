"""Compare Swift reader snapshots to the independent Python application.

Usage: python3 work/compare_reader_parity.py ISO SWIFT_OUTPUT_DIRECTORY
The ISO must pass the production Python reader's vendor MD5 admission checks.
No generated report or source image is modified.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "webapp"))
from ntg.core import Disc
from ntg.costs import CostTables
from ntg.directory import VectorBlockPartitions
from ntg.geometry import GeometryDecoder
from ntg.names import NameDecoder
from ntg.pois import PoiDecoder


def normalized(value):
    # Swift's synthesized Encodable omits nil; Python emits JSON null.
    if isinstance(value, dict):
        if value.get("trailerBytes"):
            value = dict(value)
            value["trailer"] = sum((byte & 127) << (7 * index)
                                   for index, byte in enumerate(value.pop("trailerBytes")))
        return {key: normalized(item) for key, item in value.items() if item is not None}
    if isinstance(value, list):
        return [normalized(item) for item in value]
    return value


def same(swift, python, label):
    if normalized(swift) != normalized(python):
        raise AssertionError("Swift/Python mismatch: " + label)


def main():
    disc = Disc(Path(sys.argv[1]))
    output = Path(sys.argv[2])

    def load(name):
        return json.loads((output / name).read_text())

    global_pois = PoiDecoder.decode_global(disc)
    same(load("global-pois.json"), global_pois, "all global POIs")
    costs = CostTables.decode(disc)
    same(load("costs.json"), vars(costs), "cost tables")
    total_names = total_pois = total_edges = 0
    edge_keys = ["from", "to", "recordOffset", "crossBlock", "nameIDs", "streetNames",
                 "roadTier", "speedCategory", "laneHint", "bit16", "dirTravelHint",
                 "multiplyDigitisedHint", "costPrimaryIndex", "costPrimaryValue"]
    for snapshot in sorted(output.glob("*.xac.json")):
        name = snapshot.name[:-5]
        item = next(m for m in disc.members if m.name == name)
        swift = load(snapshot.name)
        python = GeometryDecoder.decode(disc, item).to_json()
        same(swift["points"], python["points"], name + " points/grade hints")
        same(swift["pois"], python["pois"], name + " POIs")
        same([{k: e.get(k) for k in edge_keys} for e in swift["edges"]],
             [{k: e.get(k) for k in edge_keys} for e in python["edges"]], name + " roads/names/hints/costs")
        reference_keys = ["resolvedTargetByteOffset", "targetLowBit", "explicitBlockOrdinal", "controlWord"]
        for s, p in zip(swift["edges"], python["edges"]):
            sr = (s.get("attributeDecoding") or {}).get("localReferences") or []
            pr = (p.get("attributeDecoding") or {}).get("localReferences") or []
            same([{k: r.get(k) for k in reference_keys} for r in sr],
                 [{k: r.get(k) for k in reference_keys} for r in pr], name + " local references")
        section = next(s for s in disc.inspect(item).sections if s.name == "ZE-NAMEN")
        names = NameDecoder.decode_all(disc.read(item.offset + section.offset + 20, section.size - 20), section)
        same(load(name + ".names.json"), names, name + " complete name table")
        partitions = VectorBlockPartitions.decode(disc, item)
        same(load(name + ".partitions.json"), vars(partitions), name + " vector partitions")
        total_names += len(names)
        total_pois += len(python["pois"])
        total_edges += len(python["edges"])
        print(name + ": exact agreement", flush=True)
    print(f"Parity passed: {total_names} street names, {total_pois} local POIs, "
          f"{len(global_pois)} global POIs, {total_edges} roads; costs, partitions and local references agree.")


if __name__ == "__main__":
    main()
