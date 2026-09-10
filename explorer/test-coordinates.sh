#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/swift-cache
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Names.swift explorer/Sources/CoordinateAudit.swift -o work/ntg-coordinate-audit
work/ntg-coordinate-audit ntg1.iso ntg1.map outputs/coordinate-validation-v05.json
