#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/swift-cache
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Names.swift explorer/Sources/LocalPaths.swift explorer/Sources/LocalSideMinimum.swift explorer/Sources/SideMinimumAudit.swift -o work/ntg-side-minimum
work/ntg-side-minimum "$@"
