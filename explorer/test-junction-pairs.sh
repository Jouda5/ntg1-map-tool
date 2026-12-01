#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/swift-cache
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Names.swift explorer/Sources/Costs.swift explorer/Sources/LocalPaths.swift explorer/Sources/LocalCosts.swift explorer/Sources/JunctionCosts.swift explorer/Sources/JunctionPairCosts.swift explorer/Sources/JunctionPairAudit.swift -o work/ntg-junction-pairs
work/ntg-junction-pairs "$@"
