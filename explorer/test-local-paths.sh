#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/swift-cache
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Names.swift explorer/Sources/Costs.swift explorer/Sources/LocalPaths.swift explorer/Sources/LocalPathAudit.swift -o work/ntg-local-paths
work/ntg-local-paths "$@"
