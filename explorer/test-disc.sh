#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/swift-cache
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Names.swift explorer/Sources/RegressionAudit.swift -o work/ntg-regressions
work/ntg-regressions ntg1.iso ntg1.map outputs/full-disc/geometry-validation.json outputs/link-regressions-v05.json
