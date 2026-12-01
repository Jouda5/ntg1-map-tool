#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/swift-cache
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Names.swift explorer/Sources/BoundaryAudit.swift -o work/ntg-boundary-audit
work/ntg-boundary-audit ntg1.iso ntg1.map outputs/boundary-validation-v05.json
