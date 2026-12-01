#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/swift-cache
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Names.swift explorer/Sources/ProjectionAudit.swift -o work/ntg-projection-audit
work/ntg-projection-audit ED722_MO00_1.xac ED722_VA01_1.xac ED722_CZ00_1.xac ED722_UK00_1.xac ED722_FI00_1.xac ED722_FI03_1.xac ED722_FI04_1.xac ED722_FI09_1.xac ED722_FRDX_1.xac
# Existing OSM extracts are used; this command does not access the network.
# Python dependencies: numpy and Pillow.
python3 work/validate_projection.py
