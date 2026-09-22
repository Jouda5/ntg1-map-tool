#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work
module_cache="${SWIFT_MODULE_CACHE_PATH:-$(pwd)/work/swift-cache-parity}"
swiftc -swift-version 5 -O -module-cache-path "$module_cache" explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift explorer/Sources/ReaderParityTests.swift -o work/ntg-reader-parity
work/ntg-reader-parity "$@"
