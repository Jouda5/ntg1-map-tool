#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p ../work/swift-cache
module_cache="${SWIFT_MODULE_CACHE_PATH:-$(cd ../work && pwd)/swift-cache-parity}"
swiftc -swift-version 5 -O -module-cache-path "$module_cache" Sources/Core.swift Sources/Geometry.swift Sources/Attributes.swift Sources/Costs.swift Sources/Names.swift Sources/Directory.swift Sources/References.swift Sources/Tests.swift -o ../work/ntg-tests
../work/ntg-tests
